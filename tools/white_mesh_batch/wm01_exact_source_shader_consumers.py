"""WM01 exact-source shader consumer admission census. Read-only, bounded.
The engine redirect is not an original shader key. No provider expansion, raw
payload publication, Unity build, raster replay or production admission.
"""
import argparse,gc,json,tempfile,unittest
import yaml
from unittest.mock import patch
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_preserved_consumer_source_bridge as bridge
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx

need=tx.need;load=tx.load
BASE=Path("clients/WHITE_MESH")

def history():
    bridge.history()
    def receipt(run,job,head,steps):
        p=load(BASE/f"actual-{run}.json")
        need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(run,job,head,"success",steps))
        return p
    p=receipt(48017081378,147308642930,"1826f786e21c47e81c5bd23630dde91c7d3655e8",25)
    q=p["observation"];v=p["full_verify"]
    need(q["candidate_source_identity_exact"] and q["candidate_control_module_pairs_exact"]==564 and q["exact_rollback"] and not q["production_modified"])
    need(v["decoded_pairs"]==v["source_compatible_pairs"]==v["source_named_graph_exact_pairs"]==564 and v["diagnostic_exact_io_pairs"]==40 and v["original_exact_io_pairs"]==484)
    p=receipt(48088059007,147553893931,"6cf66af277c71b6f3c42e5dc730de67790f73514",35)["observation"]
    need(p["case_index"]==0 and p["full_observed_program_aba_views"]==p["unique_candidate_key_views"]==2 and not p["game_runtime"] and not p["white_mesh_repair_verified"])
    p=receipt(48105126330,147614672262,"9ea3c46063ef9c016d2446df2c8b4988d4b497ca",36)["aggregate"]
    need(p["cases"]==[1,2] and p["full_observed_program_aba_views"]==p["unique_candidate_key_views"]==4 and not p["case0_replayed"] and not p["game_runtime"] and not p["white_mesh_repair_verified"])

def classify_pointer(source,owner,p,staged):
    need(type(p) is dict and type(p.get("m_FileID")) is int and type(p.get("m_PathID")) is int)
    if p["m_PathID"]==0:
        return ("null" if p["m_FileID"]==0 else "unresolved"),None
    k=source.resolve(owner,p)
    if k is None:return "unresolved",None
    need(type(k) is tuple and len(k)==2 and isinstance(k[0],str) and type(k[1]) is int and k[1]!=0)
    return ("resolved" if k[0] in staged else "outside_staged"),k

def scan(source,staged,target,known,progress=None):
    if progress is None:progress={}
    progress['phase']='staged_material_shader_scan'
    need(0<len(staged)<=256 and target[0] in staged and len(known)==5)
    stats=Counter();matches={};material_keys=set()
    for owner in sorted(staged):
        f=source.file(owner);stats["material_owners_read"]+=1
        for pid,obj in f.objects.items():
            if obj.type.name!="Material":continue
            k=(owner,pid);need(k not in material_keys);material_keys.add(k)
            stats["materials_scanned"]+=1;need(stats["materials_scanned"]<=50000)
            try:
                tree=obj.read_typetree(check_read=False)
                kind,p=classify_pointer(source,owner,tree["m_Shader"],staged)
            except Exception:
                stats["material_shader_schema_unresolved"]+=1;continue
            if kind!="resolved":stats["material_shader_"+kind]+=1;continue
            if p!=target:stats["different_source_shader_materials"]+=1;continue
            # Exact owner/path_id, never redirect, name, or saved keywords.
            matches[k]=None
            try:matches[k]=tuple(sorted(bridge.graph.keywords(tree)))
            except Exception:stats["matching_material_keywords_unresolved"]+=1
        source.cache.pop(owner,None);del f;gc.collect()
    need(known<=set(matches) and len(matches)<=4096)
    stats["matching_source_materials"]=len(matches)
    stats["additional_source_materials"]=len(set(matches)-known)
    stats["known_source_materials"]=len(known)
    need(stats["materials_scanned"]==sum(stats[k] for k in ("material_shader_schema_unresolved","material_shader_null","material_shader_unresolved","material_shader_outside_staged","different_source_shader_materials","matching_source_materials")))
    progress.update(phase='staged_renderer_slot_scan',material_scan_completed=True,materials_scanned=stats['materials_scanned'],matching_source_materials=stats['matching_source_materials'],additional_source_materials=stats['additional_source_materials'])
    hits={}
    for owner in sorted(staged):
        f=source.file(owner);stats["renderer_owners_read"]+=1
        for pid,obj in f.objects.items():
            cls=obj.type.name
            if not cls.endswith("Renderer"):continue
            stats["renderers_scanned"]+=1;need(stats["renderers_scanned"]<=250000)
            try:
                m=obj.read_typetree(check_read=False)["m_Materials"]
                need(type(m) is list and len(m)<=4096)
            except Exception:
                stats["renderer_schema_unresolved"]+=1
                if cls in ("MeshRenderer","SkinnedMeshRenderer","ParticleSystemRenderer","LineRenderer","TrailRenderer","SpriteRenderer"):stats["known_material_renderer_schema_unresolved"]+=1
                continue
            row=[]
            for index,p in enumerate(m):
                stats["renderer_slots_scanned"]+=1;need(stats["renderer_slots_scanned"]<=1000000)
                try:kind,k=classify_pointer(source,owner,p,staged)
                except Exception:kind,k="unresolved",None
                if kind=="resolved" and k not in material_keys:kind="unresolved"
                if kind!="resolved":stats["renderer_slot_"+kind]+=1
                elif k in matches:
                    row.append((index,k));stats["matching_renderer_slots"]+=1
                else:stats["other_renderer_slots"]+=1
            if row:
                need((owner,pid) not in hits);hits[(owner,pid)]=(cls,row)
                stats["matching_renderers"]+=1
                if cls=="MeshRenderer":stats["matching_mesh_renderers"]+=1
                else:stats["matching_other_renderers"]+=1
        source.cache.pop(owner,None);del f;gc.collect()
    need(stats["renderer_slots_scanned"]==sum(stats[k] for k in ("renderer_slot_null","renderer_slot_unresolved","renderer_slot_outside_staged","matching_renderer_slots","other_renderer_slots")))
    need(stats["matching_renderers"]==stats["matching_mesh_renderers"]+stats["matching_other_renderers"])
    progress.update(phase='staged_renderer_slot_scan_complete',renderer_scan_completed=True,renderers_scanned=stats['renderers_scanned'],renderer_slots_scanned=stats['renderer_slots_scanned'],matching_renderer_slots=stats['matching_renderer_slots'],matching_renderers=stats['matching_renderers'])
    return matches,hits,stats

def export_audit(project,w,t,source_shader,matches,hits,stats,progress=None,details=None):
    if progress is None:progress={}
    progress['phase']='same_export_material_trace'
    targets=tx.join.inspect_targets(w,{(48,*source_shader)}|{(21,*k) for k in matches})
    st=targets[(48,*source_shader)]
    need(st[0]["classification"] in ("engine_redirect","exportable_physical_candidate") and st[1] is not None)
    # Count duplicate physical pointers before reading files; no alias acceptance.
    physical={}
    for k in matches:
        info,p,_=targets[(21,*k)]
        if info["classification"]=="exportable_physical_candidate" and p is not None and p[0]==2100000 and str(p[2]) in ("2","3"):
            physical[k]=(p[0],p[1],str(p[2]))
    counts=Counter((p[0],p[1]) for p in physical.values())
    unique={k:p for k,p in physical.items() if counts[p[:2]]==1}
    # Reject aliases to ANY other original material in W1, not just this cohort.
    reverse=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"]==21 and r["exportable"]:
            p=tx.traces.row_pointer(r);reverse[p[:2]].add(tx.traces.row_source(r))
    unique={k:p for k,p in unique.items() if reverse[p[:2]]=={k}}
    stats["material_unique_export_trace"]=len(unique)
    stats["material_export_trace_unproved"]=len(matches)-len(unique)
    progress.update(phase="same_export_material_body",material_unique_export_trace=stats["material_unique_export_trace"],material_export_trace_unproved=stats["material_export_trace_unproved"])
    ix=tx.resources.file_index(project,{p[1] for p in unique.values()}) if unique else {}
    exact={}
    body_failures=Counter()
    for k,p in unique.items():
        phase="material_file_or_source_keywords_unavailable"
        try:
            need(p[1] in ix and matches[k] is not None)
            asset=ix[p[1]][0];need(asset.is_file() and not asset.is_symlink() and 0<asset.stat().st_size<=8*1024*1024)
            phase="typed_material_parse"
            raw=asset.read_bytes();need(len(raw)<=8*1024*1024);fid,typed=tx.selective.material_body(raw)
            phase="saved_keywords_or_file_id_mismatch"
            need(fid==p[0] and tuple(sorted(bridge.graph.keywords(typed)))==matches[k])
            # Pointer comparison requires lexical YAML strings, not typed ints.
            # As in bridge.observe, read the exact class21 document via the
            # existing strict document and duplicate-key gates.
            phase="lexical_material_parse"
            body=yaml.load(tx.resources.document(asset,fid,21),Loader=tx.fanout.UniqueLoader)
            need(set(body)=={"Material"} and type(body["Material"]) is dict)
            phase="source_shader_pointer_mismatch"
            need(tx.join.compare_pointer(body["Material"]["m_Shader"],p[1],st[1]) in ("exact_engine_reference","exact_physical_reference"))
            phase="material_read_drift"
            need(asset.read_bytes()==raw)
            exact[k]=p
        except Exception:
            stats["material_export_body_unproved"]+=1;body_failures[phase]+=1
    for reason,count in body_failures.items():stats["material_body_unproved_"+reason]=count
    stats["material_export_body_exact"]=len(exact)
    need(stats["material_export_body_exact"]+stats["material_export_body_unproved"]==len(unique))
    # Only trace presence for MeshRenderer; never call it ordered export proof.
    progress.update(phase="same_export_renderer_trace",material_export_body_exact=stats["material_export_body_exact"],material_export_body_unproved=stats["material_export_body_unproved"])
    meshkeys={(23,*k) for k,(cls,_) in hits.items() if cls=="MeshRenderer"}
    rt,_=tx.prior.trace_targets(t,meshkeys)
    stats["mesh_renderer_unique_physical_trace"]=len(rt)
    stats["mesh_renderer_trace_unproved"]=len(meshkeys)-len(rt)
    stats["renderer_slots_with_exact_material_export"]=sum(k in exact for _,row in hits.values() for _,k in row)
    stats["renderer_slots_without_exact_material_export"]=stats["matching_renderer_slots"]-stats["renderer_slots_with_exact_material_export"]
    if details is not None:
        details.update(targets=targets,physical=physical,unique=unique,exact=exact,mesh_traces=rt)
    return stats

def merge_inspection(stats,inspection):
    # Counter.update performs arithmetic even for strings and booleans.
    # Keep counts separate from metadata; do not coerce booleans or add
    # inspection counters to existing counts with a different meaning.
    need(type(inspection) is dict and not set(stats)&set(inspection))
    need(all(type(k) is str and type(v) in (int,bool,str) for k,v in inspection.items()))
    return dict(stats)|inspection

def observe(source,chosen,progress=None,inspection_hook=None):
    if progress is None:progress={}
    progress["phase"]="exact_five_material_source_bridge"
    captured=[];result={}
    old_mat=bridge.source_material;old_census=bridge.renderer_census
    def material(src,mk,tk,typed,tp):
        shader,keywords,uv=old_mat(src,mk,tk,typed,tp)
        captured.append((mk,shader,keywords));return shader,keywords,uv
    def census(src,t,fifth,export_ptr,project,**kw):
        progress["phase"]="source_bridge_cohort_admission"
        need(len(captured)==5 and len({r[0] for r in captured})==5 and len({r[1] for r in captured})==1 and captured[-1][0]==fifth)
        key=captured[0][1];src.obj(key,"Shader")
        folder=src.a.original/"Raft_Data"
        staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in src.records and not p.name.endswith((".resS",".resource"))}
        snap=tx.transfer.inventory(project)
        w=load(tx.ROOT/"w1.json");plan=load(tx.ROOT/"plan.json")
        need(w["export_instance"]==t["export_instance"]==plan["export_instance"])
        matches,hits,stats=scan(src,staged,key,{r[0] for r in captured},progress)
        progress["phase"]="known_material_and_fifth_slot_reconciliation"
        need(all(matches[r[0]]==r[2] for r in captured))
        need(sum(k==fifth for _,row in hits.values() for _,k in row)==3)
        details={} if inspection_hook is not None else None
        export_audit(project,w,t,key,matches,hits,stats,progress,details)
        if inspection_hook is not None:
            # Source access and known ordered five identities stay in-memory only.
            details.update(source=src,known_ordered=tuple(captured))
            inspection=inspection_hook(project,w,t,key,matches,hits,stats,details,progress)
            progress["phase"]="inspection_metadata_merge"
            stats=merge_inspection(stats,inspection)
        progress["phase"]="asset_inventory_rehash"
        need(tx.transfer.inventory(project)==snap)
        result.update(dict(stats),staged_serialized_owner_candidates=len(staged),source_shader_exact_identity=True,known_five_materials_recovered=True,fifth_three_source_slots_recovered=True,inventory_unchanged=True)
        return {}
    try:
        bridge.source_material=material;bridge.renderer_census=census
        b=bridge.observe(source,chosen)
    finally:
        bridge.source_material=old_mat;bridge.renderer_census=old_census
    progress["phase"]="source_bridge_final_reconciliation"
    need(b["source_shader_trace_exact"]==5 and b["selected_original_shader_count"]==1 and b["exact_inventory_unchanged"] and result["inventory_unchanged"])
    return result

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,full_game_fanout_verified=False,ordered_renderer_export_slots_verified=False,production_admitted=False,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);result["phase"]="same_source_shader_consumer_census"
        captured.update(observe(src,chosen,result));result["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True)
        result.update(captured,status="OBSERVED_BOUNDED_EXACT_SOURCE_SHADER_CONSUMER_CENSUS",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_SOURCE_SHADER_CONSUMERS "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_inspection_metadata_merge(self):
        base=Counter(matching_renderer_slots=3)
        evidence=dict(exact_slots=2,unproved_material_classification="engine_redirect",cohort_projection_only=True,all_renderer_order_verified=False)
        with self.assertRaises(TypeError):Counter(base).update(evidence)
        result=merge_inspection(base,evidence)
        self.assertEqual(result,dict(base)|evidence)
        self.assertIs(result["cohort_projection_only"],True);self.assertIs(result["all_renderer_order_verified"],False)
        self.assertEqual(base,Counter(matching_renderer_slots=3))
        with self.assertRaises(ValueError):merge_inspection(base,{"matching_renderer_slots":2})
    def test_pointer_identity_and_outside(self):
        s=SimpleNamespace(resolve=lambda owner,p: (owner if p["m_FileID"]==0 else "external",p["m_PathID"]))
        p=lambda f,k:dict(m_FileID=f,m_PathID=k)
        self.assertEqual(classify_pointer(s,"a",p(0,7),{"a"}),("resolved",("a",7)))
        self.assertEqual(classify_pointer(s,"a",p(1,7),{"a"}),("outside_staged",("external",7)))
        self.assertEqual(classify_pointer(s,"a",p(0,0),{"a"}),("null",None))
        self.assertEqual(classify_pointer(s,"a",p(1,0),{"a"}),("unresolved",None))
        with self.assertRaises(ValueError):classify_pointer(s,"a",{"m_FileID":False,"m_PathID":7},{"a"})
    def test_material_scope_is_source_not_alias(self):
        def obj(cls,tree):return SimpleNamespace(type=SimpleNamespace(name=cls),read_typetree=lambda **kw:tree)
        p=lambda f,k:dict(m_FileID=f,m_PathID=k)
        objs={i:obj("Material",dict(m_Shader=p(0,20),m_ShaderKeywords="")) for i in range(1,7)}
        objs[7]=obj("Material",dict(m_Shader=p(1,20),m_ShaderKeywords=""))
        objs[8]=obj("MeshRenderer",dict(m_Materials=[p(0,1),p(0,6),p(0,7),p(0,0)]))
        f=SimpleNamespace(objects=objs)
        s=SimpleNamespace(file=lambda owner:f,cache={},resolve=lambda owner,p:(owner if p["m_FileID"]==0 else "other",p["m_PathID"]))
        matches,hits,q=scan(s,{"a"},("a",20),{("a",i) for i in range(1,6)})
        self.assertEqual((q["matching_source_materials"],q["additional_source_materials"],q["matching_renderer_slots"],q["other_renderer_slots"]),(6,1,2,1))
        self.assertEqual(q["material_shader_outside_staged"],1)
        self.assertEqual(hits[("a",8)][1],[(0,("a",1)),(1,("a",6))])
        self.assertNotIn(("a",7),matches)

    def test_export_audit_real_three_field_trace_and_alias(self):
        from scripts.verify_exported_material_texture_links import BUILTIN
        g=sorted(BUILTIN)[0];mg="1"*32
        k=("fixture",1);sk=("fixture",2);outside=("unrelated",3)
        def row(cls,key,fid,guid,kind,exportable):
            return dict(class_id=cls,source=dict(owner=key[0],path_id=key[1]),export=dict(file_id=fid,guid=guid,type=kind),exportable=exportable,collection_type="AssetExportCollection" if exportable else "RedirectExportCollection")
        w=dict(objects=[row(48,sk,48,g,0,False),row(21,k,2100000,mg,2,True)])
        hits={("fixture",8):("MeshRenderer",[(0,k)])}
        with tempfile.TemporaryDirectory() as d:
            project=Path(d);mat=project/"test.mat"
            raw=tx.selective.fixture().replace(b"Material:\n",("Material:\n  m_Shader: {fileID: 48, guid: "+g+", type: 0}\n  m_ShaderKeywords: FIXTURE\n").encode(),1)
            mat.write_bytes(raw)
            stats=Counter(matching_renderer_slots=1);progress={}
            with patch.object(tx.resources,"file_index",return_value={mg:(mat,None)}):
                export_audit(project,w,dict(objects=[]),sk,{k:("FIXTURE",)},hits,stats,progress)
            self.assertEqual((stats["material_unique_export_trace"],stats["material_export_body_exact"],stats["renderer_slots_with_exact_material_export"],stats["mesh_renderer_trace_unproved"]),(1,1,1,1))
            self.assertEqual(progress["phase"],"same_export_renderer_trace")
            # A typed PPtr is not lexical evidence; a wrong actual shader
            # must be counted, not promoted to a successful body.
            self.assertEqual(tx.join.compare_pointer(tx.selective.material_body(raw)[1]["m_Shader"],mg,(48,g,"0")),"invalid_actual_reference")
            mat.write_bytes(raw.replace(b"fileID: 48,",b"fileID: 49,"))
            stats=Counter(matching_renderer_slots=1)
            with patch.object(tx.resources,"file_index",return_value={mg:(mat,None)}):
                export_audit(project,w,dict(objects=[]),sk,{k:("FIXTURE",)},hits,stats)
            self.assertEqual((stats["material_export_body_exact"],stats["material_body_unproved_source_shader_pointer_mismatch"]),(0,1))
            mat.write_bytes(raw)
            w["objects"].append(row(21,outside,2100000,mg,2,True))
            stats=Counter(matching_renderer_slots=1)
            with patch.object(tx.resources,"file_index",side_effect=AssertionError("aliased file must not be read")):
                export_audit(project,w,dict(objects=[]),sk,{k:("FIXTURE",)},hits,stats)
            self.assertEqual((stats["material_unique_export_trace"],stats["material_export_trace_unproved"],stats["renderer_slots_without_exact_material_export"]),(0,1,1))

if __name__=="__main__":raise SystemExit(main())
