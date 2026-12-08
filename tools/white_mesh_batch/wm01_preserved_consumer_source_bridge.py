"""Resolve the preserved material back to authenticated original objects.

Run only inside the existing private source identity hook. No install, new
providers, shader execution, or payload publication. Exported shader aliases
are not evidence of original shader identity.
"""
import argparse,gc,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
import yaml
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_preserved_normal_consumer as scope
from tools.gt_top_original_renderer import probe as graph
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

need=tx.need;load=tx.load

def history():
    scope.history()
    p=load(Path("clients/WHITE_MESH/actual-47989597029.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(47989597029,147218345601,"48144c9bca8f3d1e35f14cb491a4a9404a5750a9","success",17))
    need(q["status"]=="OBSERVED_BOUNDED_PRESERVED_NORMAL_CONSUMER_CENSUS" and q["shared_normal_case_index"]==0 and q["typed_occurrence_count"]==5 and q["bounded_material_slots_scanned"]==7454 and q["protected_existing_asset_files"]==27078)
    need(q["preserved_slot_is_bump_map"] and q["preserved_uv_matches_selected"] and q["preserved_serialized_shader_pointer_matches_selected"] and q["exact_inventory_unchanged"] and not q["preserved_material_is_selected"])
    need(q["preserved_consumer_admitted_for_repair"] is q["full_game_fanout_verified"] is False)

def unique_source(rows,cls):
    need(len(rows)==1 and rows[0]["class_id"]==cls and rows[0]["exportable"] is True)
    return tx.traces.row_source(rows[0])

def source_material(source,matkey,texturekey,typed,texture_ptr):
    obj=source.obj(matkey,"Material").read_typetree(check_read=False)
    before=normalize_texenvs(obj["m_SavedProperties"]["m_TexEnvs"])
    after=normalize_texenvs(typed["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need("_BumpMap" in before and "_BumpMap" in after and after["_BumpMap"][0]==texture_ptr)
    (fid,pid),uv=before["_BumpMap"];need(pid!=0)
    resolved=source.resolve(matkey[0],dict(m_FileID=fid,m_PathID=pid))
    need(resolved==texturekey and tx.resources.uv_equal(uv,after["_BumpMap"][1]))
    source.obj(texturekey,"Texture2D")
    shader=source.resolve(matkey[0],obj["m_Shader"]);need(shader is not None)
    source.obj(shader,"Shader")
    return shader,tuple(sorted(graph.keywords(obj))),uv

def renderer_census(source,t,key,export_ptr,project,*,inspection_hook=None):
    # Scan only owners already staged by the authenticated source gate. The
    # source API rechecks the manifest; never follow a raw external path.
    folder=source.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    need(0<len(staged)<=256)
    stats=Counter();matches=[]
    for n in sorted(staged):
        try:f=source.file(n)
        except Exception:
            stats["owner_unreadable"]+=1;continue
        stats["owners_read"]+=1
        for rid,obj in f.objects.items():
            cls=obj.type.name
            if not cls.endswith("Renderer"):continue
            stats["renderers_scanned"]+=1;need(stats["renderers_scanned"]<=250000)
            try:
                m=obj.read_typetree(check_read=False)["m_Materials"]
                need(type(m) is list and len(m)<=4096)
            except Exception:
                stats["renderer_schema_unresolved"]+=1;continue
            hit=[]
            for i,p in enumerate(m):
                stats["material_slots_scanned"]+=1;need(stats["material_slots_scanned"]<=1000000)
                try:
                    k=source.resolve(n,p)
                    if k is None:
                        stats["null_slots"]+=1
                        if p["m_FileID"]!=0:stats["unresolved_pointer_slots"]+=1
                    elif k[0] not in staged:stats["outside_staged_owner_slots"]+=1
                    elif k==key:hit.append(i)
                except Exception:stats["unresolved_pointer_slots"]+=1
            if hit:
                stats["matching_renderers"]+=1;stats["matching_slots"]+=len(hit)
                if cls=="MeshRenderer":matches.append(((23,n,rid),hit))
                else:stats["matching_other_renderer_classes"]+=1
        source.cache.pop(n,None);del f;gc.collect()
    need(stats["owners_read"]+stats["owner_unreadable"]==len(staged))
    need(stats["matching_renderers"]==len(matches)+stats["matching_other_renderer_classes"])
    keys={k for k,_ in matches};rt,classes=tx.prior.trace_targets(t,keys)
    if inspection_hook is not None:
        measured=inspection_hook(project,matches,rt,export_ptr)
        for k in ("matching_mesh_renderer_export_exact","matching_mesh_renderer_export_slots_exact","matching_mesh_renderer_export_unproved"):
            need(type(measured[k]) is int and measured[k]>=0)
            stats[k]=measured[k]
    else:
        ix=tx.resources.file_index(project,{v[0] for v in rt.values()}) if rt else {}
        for k,slots in matches:
            target=rt.get(k)
            if target is None or target[0] not in ix:
                stats["matching_mesh_renderer_export_unproved"]+=1;continue
            try:
                doc=yaml.load(tx.resources.document(ix[target[0]][0],target[1],23),Loader=tx.fanout.UniqueLoader)
                refs=doc["MeshRenderer"]["m_Materials"]
                need(type(refs) is list and all(i<len(refs) for i in slots))
                need(all(tx.join.compare_pointer(refs[i],target[0],(export_ptr[0],export_ptr[1],str(export_ptr[2])))=="exact_physical_reference" for i in slots))
                stats["matching_mesh_renderer_export_exact"]+=1
                stats["matching_mesh_renderer_export_slots_exact"]+=len(slots)
            except Exception:stats["matching_mesh_renderer_export_unproved"]+=1
    need(stats["matching_mesh_renderer_export_exact"]+stats["matching_mesh_renderer_export_unproved"]==len(matches))
    fields=("owners_read","owner_unreadable","renderers_scanned","renderer_schema_unresolved","material_slots_scanned","null_slots","outside_staged_owner_slots","unresolved_pointer_slots","matching_renderers","matching_slots","matching_other_renderer_classes","matching_mesh_renderer_export_exact","matching_mesh_renderer_export_slots_exact","matching_mesh_renderer_export_unproved")
    return dict(staged_serialized_owner_candidates=len(staged),**{k:stats[k] for k in fields})

def observe(source,chosen):
    project=tx.PROJECT;plan=load(tx.ROOT/"plan.json")
    w,b,t=(load(tx.ROOT/name) for name in ("w1.json","b02.json","renderer.json"))
    need(all(x["schema_version"]==1 and x["export_instance"]==plan["export_instance"] for x in (w,b,t)))
    by_ptr,_,materials=tx.traces.trace_indexes(w,b)
    q=scope.scan(project,plan)
    need(q["shared_normal_case_index"]==0 and q["preserved_slot_is_bump_map"] and q["preserved_uv_matches_selected"] and q["preserved_serialized_shader_pointer_matches_selected"] and not q["preserved_material_is_selected"])
    snap=tx.transfer.inventory(project);files,dirs=snap
    idx=tx.transfer.meta_index(project,files,dirs)
    by_path={rel:g for g,(rel,folder) in idx.items() if not folder}
    rows=plan["rows"];selected={r["material"]:r for r in rows};targets={r["texture_guid"] for r in rows}
    occurrences,total=tx.target_occurrences(project,files,targets)
    paths={k[0] for k in occurrences}
    need(total==7454 and len(paths)==5 and set(selected)<paths)
    extra=next(iter(paths-set(selected)));ordered=[r["material"] for r in rows]+[extra]
    source_rows=[]
    for i,rel in enumerate(ordered):
        hits=[k for k in occurrences if k[0]==rel]
        need(len(hits)==1 and occurrences[hits[0]]==1)
        _,di,si,tf,tg,tt=hits[0];tp=(tf,tg,tt)
        need(di==0 and tp==(2800000,tg,3) and tg==(rows[i]["texture_guid"] if i<4 else rows[0]["texture_guid"]))
        raw=tx.transfer.path(project,rel).read_bytes();fid,typed=tx.selective.material_body(raw)
        mg=by_path[rel];need(fid==2100000)
        ms=materials.get((fid,mg),[]);mk=unique_source(ms,21)
        mp=tx.traces.row_pointer(ms[0]);need(mp[:2]==(fid,mg) and mp[2] in (2,3))
        tk=unique_source(by_ptr.get(tp,[]),28)
        need(len([r for r in b["objects"] if tx.traces.row_pointer(r)==tp and tx.traces.row_source(r)==tk])==1)
        if i<4:need(mk==tuple(chosen[i]["material"]) and mg==rows[i]["material_guid"])
        shader,keywords,uv=source_material(source,mk,tk,typed,tp)
        st=tx.join.inspect_targets(w,{(48,*shader)})[(48,*shader)]
        need(st[1] is not None and st[0]["classification"] in ("engine_redirect","exportable_physical_candidate"))
        doc=yaml.load(tx.resources.document(tx.transfer.path(project,rel),fid,21),Loader=tx.fanout.UniqueLoader)["Material"]
        need(tx.join.compare_pointer(doc["m_Shader"],mg,st[1]) in ("exact_engine_reference","exact_physical_reference"))
        source_rows.append((mk,tk,shader,keywords,uv,mp))
    need(len({r[0] for r in source_rows})==5)
    a,z=source_rows[0],source_rows[4]
    need(a[1]==z[1] and tx.resources.uv_equal(a[4],z[4]))
    result=dict(selected_material_source_identities_exact=4,preserved_material_source_identity_exact=True,shared_source_texture_identity_exact=True,source_uv_matches_selected=True,source_shader_trace_exact=5,selected_original_shader_count=len({r[2] for r in source_rows[:4]}),preserved_original_shader_matches_case0=z[2]==a[2],preserved_source_keywords_match_case0=z[3]==a[3],preserved_consumer_admitted_for_repair=False)
    result.update(renderer_census(source,t,z[0],z[5],project))
    need(tx.transfer.inventory(project)==snap)
    result.update(exact_inventory_unchanged=True)
    return result

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="prior_receipts_and_source_gate",run_id=a.run_id,production_modified=False,full_game_fanout_verified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        result["phase"]="original_identity_and_renderer_bridge"
        try:captured.update(observe(src,chosen))
        except Exception as e:
            result["bridge_failure_type"]=type(e).__name__;raise
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("exact_inventory_unchanged") is True)
        result.update(captured,status="OBSERVED_PRESERVED_CONSUMER_ORIGINAL_SOURCE_BRIDGE",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_PRESERVED_SOURCE_BRIDGE "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_unique_reverse_class_and_alias_rejection(self):
        r=dict(class_id=21,exportable=True,source=dict(owner="fixture",path_id=7))
        self.assertEqual(unique_source([r],21),("fixture",7))
        for rows,cls in (([],21),([r,r],21),([r],28),([dict(r,exportable=False)],21)):
            with self.assertRaises(ValueError):unique_source(rows,cls)
    def test_source_slot_and_uv_and_shader_identity(self):
        p=lambda fid,pid:dict(m_FileID=fid,m_PathID=pid)
        mk=("fixture",1);tk=("fixture",2);sk=("fixture",3)
        src=dict(m_SavedProperties=dict(m_TexEnvs=[dict(m_First="_BumpMap",m_Second=dict(m_Texture=p(0,2),m_Scale=dict(x=2,y=3),m_Offset=dict(x=.25,y=-.5)))]),m_Shader=p(0,3),m_ShaderKeywords="")
        _,exp=tx.selective.material_body(tx.selective.fixture())
        class Fake:
            def obj(self,k,cls):
                need((k,cls) in ((mk,"Material"),(tk,"Texture2D"),(sk,"Shader")))
                return SimpleNamespace(read_typetree=lambda **kw:src)
            def resolve(self,owner,ptr):return owner,ptr["m_PathID"]
        self.assertEqual(source_material(Fake(),mk,tk,exp,(2800000,tx.selective.G,3))[0],sk)
        with self.assertRaises(ValueError):source_material(Fake(),mk,("fixture",9),exp,(2800000,tx.selective.G,3))
        src["m_SavedProperties"]["m_TexEnvs"][0]["m_Second"]["m_Scale"]["x"]=4
        with self.assertRaises(ValueError):source_material(Fake(),mk,tk,exp,(2800000,tx.selective.G,3))
if __name__=="__main__":raise SystemExit(main())
