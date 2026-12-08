"""Actual Unity Android baseline import of three fifth-consumer reduced scenes.

Only tolerate signed-zero representation differences with exact local and
accumulated matrices. Preserve source/exported material bytes and shader
redirect. No shader replacement, scene drawing, or production admission.
All scene coordinates, identifiers, payload and editor logs stay private.
"""
import argparse,json,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_preserved_consumer_scene_scope as scope
from tools.white_mesh_batch import wm01_preserved_consumer_hierarchy_gap as gap
from tools.white_mesh_batch import wm01_astc_scene_join as join
from tools.white_mesh_batch import wm01_astc_scene_import as prior
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch.d_android_native_bundle import numeric_values
from scripts import gt_verify_original_mesh_export as geo
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS

need=tx.need;load=tx.load;sha=tx.sha
ROOT=Path("wm01-fifth-scene-import-private")

def history():
    gap.history()
    p=load(Path("clients/WHITE_MESH/actual-48012645721.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(48012645721,147294052144,"b30cae5892cdf1f5f4343ccda825a134fb42902c","success",16,55))
    need(q["status"]=="OBSERVED_PRESERVED_CONSUMER_HIERARCHY_GAP" and q["local_vector_classes"]=={"bit_exact":58,"signed_zero_only":11} and q["world_matrices_within_existing_tolerance"]==q["all_local_matrices_within_existing_tolerance"]==3)
    need(q["source_rehash_gate_passed"] and q["inventory_unchanged"] and q["scene_packet_admitted"] is False)
    for r in q["rows"]:need(zero_only(r))
    p=load(Path("clients/WHITE_MESH/actual-48009212412.json"));q=p["observation"]
    need(p["conclusion"]=="success" and q["status"]=="OBSERVED_FIFTH_FULL_UNITY_IMPORT" and q["diagnostic_exact_io_pairs"]==40 and q["source_named_graph_exact_pairs"]==564 and q["original_per_pass_io_nonregression"])
    need(q["preserved_consumer_admitted_for_repair"] is q["engine_routes_verified"] is False)

def zero_only(r):
    return (all(r[k] is True for k in ("depth_exact","active_hierarchy_exact","layer_exact","all_local_matrices_within_prior_tolerance"))
        and all(set(v)<={"bit_exact","signed_zero_only"} for v in r["vector_classes"].values())
        and all(x["local_matrix_max_absolute_error"]==0 for x in r["levels"])
        and r["world_matrix"] is not None and r["world_matrix"]["exact_components"]==16 and r["world_matrix"]["max_absolute_error"]==0)

def capture(a,source,chosen):
    plan=load(tx.ROOT/"plan.json");snap=tx.transfer.inventory(tx.PROJECT)
    need(plan["run_id"]==a.run_id and not ROOT.exists())
    need(plan["inventory_sha"]==sha(json.dumps([snap[0],sorted(snap[1])],sort_keys=True,separators=(",",":")).encode()))
    idx=tx.transfer.meta_index(tx.PROJECT,*snap);occupied=set(idx);fresh=set()
    ROOT.mkdir(mode=0o700);payload=ROOT/"payload";payload.mkdir(mode=0o700)
    files={};rows=[];materials=[];textures={}
    def add(rel,raw):
        p=payload/rel;need(not p.exists() and rel not in files)
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);files[rel]=sha(raw)
    def packet(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr,key,project):
        r=gap.classify(orig,h,c)
        need(zero_only(r) and len(rows)<3)
        need(all(q.get(k) is True for k in ("source_graph_exact","source_renderer_enabled","export_renderer_enabled","single_material_slot","ordered_material_edges_exact","mesh_geometry_exact","reduced_scene_closed")))
        need(len(matptr)==1 and key in matptr and q["mesh_geometry_fields"]==q["mesh_geometry_matched"]==10)
        mp=matptr[key];fid,g,k=mp;need(fid==2100000 and g in ix)
        if not materials:
            path=ix[g][0];rel=join.stage.copy_asset(project,payload,path,g,files)
            raw_mat=path.read_bytes();n,typed=tx.selective.material_body(raw_mat);need(n==fid)
            slots=join.stage.slot_packet(typed,g);need(len(slots)==9 and sum(x["file_id"]!=0 for x in slots)==4)
            shader=typed["m_Shader"];sp=(shader["fileID"],shader["guid"],str(shader["type"]))
            source_shader=source.resolve(key[0],source.obj(key,"Material").read_typetree(check_read=False)["m_Shader"]);need(source_shader is not None)
            w=load(tx.ROOT/"w1.json");tr=tx.join.inspect_targets(w,{(48,*source_shader)})[(48,*source_shader)]
            need(tr[0]["classification"]=="engine_redirect" and tuple(tr[1])==sp)
            for x in slots:
                if not x["file_id"]:continue
                tg=x["guid"];need(x["file_id"]==2800000 and tg in idx and not idx[tg][1] and tg not in textures)
                pp=tx.transfer.path(project,idx[tg][0]);need(pp.suffix.lower()==".png")
                tp=join.stage.copy_asset(project,payload,pp,tg,files)
                textures[tg]=dict(path=tp,guid=tg,file_id=2800000,address=f"wm01_fifth_tex_{len(textures)}")
            materials.append(dict(path=rel,guid=g,file_id=fid,address="wm01_fifth_material",sha256=sha(raw_mat),shader_file_id=sp[0],shader_guid=sp[1],shader_type=sp[2],source_shader=list(source_shader),source_shader_sha256=sha(source.obj(source_shader,"Shader").get_raw_data()),keywords=sorted(scope.graph.keywords(typed)),slots=slots))
        else:need((materials[0]["file_id"],materials[0]["guid"])==(fid,g))
        i=len(rows);mesh=join.stage.copy_asset(project,payload,ix[mm[0]][0],mm[0],files)
        geometry=geo.export_geometry(payload/mesh,mm[1]);need(len(geometry)==10 and geometry["vertex_count"]==q["source_vertices"] and len(geometry["submesh_ranges"])==1)
        sg=sha(("wm01-fifth-scene:"+a.run_id+":"+str(i)+":"+rr[0]+":"+str(rr[1])).encode())[:32]
        need(sg not in occupied|fresh|set(RESERVED_META_GUIDS));fresh.add(sg)
        rel=f"Assets/Wm01FifthScene{i}.unity";need(rel not in snap[0] and rel+".meta" not in snap[0])
        add(rel,raw);add(rel+".meta",("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())
        world=join.hier.draw.world([(True,"",v) for v in orig["chain"]])
        rows.append(dict(case_index=i,scene=rel,scene_guid=sg,renderer_id=rr[1],filter_id=ff[1],go_id=ego[1],layer=orig["layer"],chain=prior.chain_spec([(True,v) for v in orig["chain"]]),world=world,mesh=dict(path=mesh,guid=mm[0],file_id=mm[1]),vertex_count=geometry["vertex_count"],index_count=geometry["submesh_ranges"][0][1],retained_documents=q["reduced_document_count"],signed_zero_only_vectors=r["local_trs_vectors_expected"]-r["local_trs_vectors_exact"]))
    result=scope.observe(source,chosen,packet_hook=packet)
    need(len(rows)==3 and len(materials)==1 and len(textures)==4 and len(fresh)==3)
    need(result["mesh_geometry_exact"]==result["ordered_material_graphs_exact"]==result["reduced_scene_closure_exact"]==3 and result["hierarchy_exact"]==0 and result["inventory_unchanged"])
    need(result["fifth_material"]["material_saved_values_and_texture_edges_exact"] and result["fifth_material"]["texture_top_exact"]==4)
    need([r["signed_zero_only_vectors"] for r in rows]==[3,3,5] and sorted(r["vertex_count"] for r in rows)==[12,160,280])
    need(len(files)==22 and tx.transfer.inventory(tx.PROJECT)==snap)
    data=dict(run_id=a.run_id,export_instance=plan["export_instance"],files=[dict(path=k,sha256=h) for k,h in sorted(files.items())],material=materials[0],textures=list(textures.values()),scenes=rows)
    (ROOT/"input.json").write_text(json.dumps(data,sort_keys=True)+"\n")
    return dict(scenes=3,materials=1,textures=4,mesh_geometry_fields_exact=30,private_files=len(files),source_scene_documents=sum(r["retained_documents"] for r in rows),signed_zero_only_vectors=11,source_calculated_world_matrices_exact=3,independent_ancestor_identities_verified=False,export_inventory_unchanged=True)

def stage(a,o):
    history();old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        r=old(cfg,src,chosen);o["phase"]="private_fifth_scene_packet"
        try:captured.update(capture(cfg,src,chosen))
        except Exception as e:o["packet_failure_type"]=type(e).__name__;raise
        return r
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("scenes")==3)
    finally:tx.identity_plan=old
    o.update(captured,status="PREPARED_FIFTH_BASELINE_SCENE_IMPORT",phase="complete",source_rehash_gate_passed=True)

def open_bundle(path,r):
    import UnityPy
    raw=path.read_bytes();need(0<len(raw)==r["bundle_bytes"]<=256*1024**2 and sha(raw)==r["bundle_sha256"])
    objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=5000)
    return objects,binary.Resolver(objects)

def material_check(res,obj,p,control=None,shader_name=None,*,expected_texture_count=4):
    m=p["material"];t=obj.read_typetree();shader=res.ptr(obj,t["m_Shader"],"Shader",engine=True)
    need(shader is not None)
    if isinstance(shader,tuple):need(shader[2]==m["shader_file_id"]);sk=shader
    else:sk=("packaged_shader",binary.shader_name(shader));need(shader_name==sk[1])
    _,doc=tx.selective.material_body((ROOT/"payload"/m["path"]).read_bytes())
    need(numeric_values(t,exported=False)==numeric_values(doc,exported=True) and sorted(scope.graph.keywords(t))==m["keywords"])
    slots=binary.bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);want={x["name"]:x for x in m["slots"]};need(set(slots)==set(want) and len(slots)==9)
    sig={};seen={}
    for k,(pp,uv) in slots.items():
        x=want[k];need(binary.uv_bits(uv)==binary.uv_bits(x["scale"]+x["offset"]))
        tex=res.ptr(obj,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
        if not x["file_id"]:need(tex is None);continue
        need(tex is not None);g=x["guid"];tk=binary.objkey(tex);need(tk not in seen and g not in sig);seen[tk]=g;sig[g]=binary.texture_sig(tex)
        if control is not None:need(sig[g]==control[g])
    need(1<=expected_texture_count<=24 and len(sig)==expected_texture_count)
    return sig,sk,seen

def verify(a,o):
    history();s=load(a.stage);need(s["status"]=="PREPARED_FIFTH_BASELINE_SCENE_IMPORT" and s["source_rehash_gate_passed"] and s["source_calculated_world_matrices_exact"]==3)
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    o.update(editor_status=r["status"],editor_phase=r["phase"],editor_failure_category=r.get("failure_category"),editor_rows=[{k:v for k,v in x.items() if k not in ("bundle_sha256",)} for x in r.get("scenes",[])])
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] and r["private_guard"] and r["tracked_exact"] and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text())==0)
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    o["phase"]="material_control_bundle"
    objects,res=open_bundle(ROOT/"control"/"wm01-fifth-control",r["control"])
    own=[x for x in objects if x.type.name=="AssetBundle"];need(len(own)==1)
    want={x["address"]:(x,"Texture2D") for x in p["textures"]};want[p["material"]["address"]]=(p["material"],"Material")
    targets={}
    for e in own[0].read_typetree()["m_Container"]:
        k,v=e if isinstance(e,(list,tuple)) else (e["first"],e["second"]);need(k in want and k not in targets)
        targets[k]=res.ptr(own[0],v["asset"],want[k][1])
    need(set(targets)==set(want) and len(set(map(binary.objkey,targets.values())))==5)
    obj=targets[p["material"]["address"]];sig,sk,seen=material_check(res,obj,p,shader_name=r["shader_name"])
    for x in p["textures"]:need(seen[binary.objkey(targets[x["address"]])]==x["guid"] and sig[x["guid"]]==binary.texture_sig(targets[x["address"]]))
    o["binary_rows"]=[];need(len(p["scenes"])==len(r["scenes"])==3)
    for i,(q,z) in enumerate(zip(p["scenes"],r["scenes"],strict=True)):
        o.update(phase="binary_scene",case_index=i)
        need(q["case_index"]==z["case_index"]==i and z["phase"]=="complete" and z["world_exact"] and z["local_vectors_numeric_exact"]==len(q["chain"])*3 and z["slots_exact"]==9 and z["unexpected_dependencies"]==0)
        objects,res=open_bundle(ROOT/"scenes"/f"case{i}"/"wm01-fifth-scene",z)
        containers=[e[0] if isinstance(e,(list,tuple)) else e.get("first",e.get("m_First")) for x in objects if x.type.name=="AssetBundle" for e in x.read_typetree().get("m_Container",[])]
        need(any(isinstance(x,str) and x.casefold()==q["scene"].casefold() for x in containers))
        rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(rr)==len(ff)==1)
        mr,mf=rr[0],ff[0];rd,fd=mr.read_typetree(),mf.read_typetree()
        need(rd["m_Enabled"] in (True,1) and binary.objkey(res.ptr(mr,rd["m_GameObject"],"GameObject"))==binary.objkey(res.ptr(mf,fd["m_GameObject"],"GameObject")))
        chain,n=binary.hierarchy_check(res,mr,rd,q);need(n==len(q["chain"])*3)
        mesh=res.ptr(mf,fd["m_Mesh"],"Mesh");actual=binary.mesh_geometry(mesh);expected=geo.export_geometry(ROOT/"payload"/q["mesh"]["path"],q["mesh"]["file_id"]);diff,_=geo.compare_geometry(expected,actual)
        row=dict(case_index=i,binary_local_vectors_numeric_exact=n,binary_mesh_geometry_fields_exact=10-len(diff),geometry_differing_fields=sorted(diff),binary_material_slots_exact=0);o["binary_rows"].append(row)
        need(len(rd["m_Materials"])==1)
        m=res.ptr(mr,rd["m_Materials"][0],"Material");t,k,_=material_check(res,m,p,control=sig,shader_name=r["shader_name"]);need(t==sig and k==sk)
        row.update(binary_material_slots_exact=9,binary_texture_payloads_match_control=4,source_shader_redirect_unchanged=True)
        need(not diff)
    o.update(status="OBSERVED_FIFTH_BASELINE_SCENE_IMPORT",phase="complete",actual_unity_scene_imports=3,actual_unity_world_matrices_within_tolerance=3,editor_local_vectors_numeric_exact=69,binary_local_vectors_numeric_exact=69,binary_mesh_geometry_fields_exact=30,binary_material_slots_exact=27,binary_texture_payload_matches=12,android_scene_bundles=3,material_control_bundles=1,source_shader_redirect_unchanged=True,private_payload_unchanged=True)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_zero_only(self):
        r=dict(depth_exact=True,active_hierarchy_exact=True,layer_exact=True,all_local_matrices_within_prior_tolerance=True,vector_classes={"rotation":{"signed_zero_only":1}},levels=[{"local_matrix_max_absolute_error":0}],world_matrix={"exact_components":16,"max_absolute_error":0})
        self.assertTrue(zero_only(r));r["vector_classes"]["rotation"]={"one_ulp":1};self.assertFalse(zero_only(r))
        r["vector_classes"]["rotation"]={"signed_zero_only":1};r["world_matrix"]["max_absolute_error"]=1e-8;self.assertFalse(zero_only(r))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,preserved_consumer_admitted_for_repair=False)
    try:stage(a,o) if a.mode=="stage" else verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_BASELINE_SCENE_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
