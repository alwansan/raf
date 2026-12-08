"""Private source-bound 564-route candidate and three-scene shader-only A/B/A.
No production changes or renderer/player claims. Publish aggregate receipts only.
"""
import argparse,copy,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_preserved_consumer_scene_import as baseline
from tools.white_mesh_batch import wm01_preserved_consumer_full_unity as full
from tools.white_mesh_batch import wm01_fifth_route_evidence as route
from tools.white_mesh_batch import wm01_scene_shader_transaction as shader
from tools.white_mesh_batch import wm01_astc_shader_factorial_contract as factor
from tools.white_mesh_batch import wm01_scene_bundle_probe as catalog
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch.d_android_native_bundle import serialized_container
from scripts import gt_verify_original_mesh_export as geo

tx=baseline.tx;ROOT=baseline.ROOT;P=full.P;need=full.need;load=full.load;sha=full.sha
NAMES=("A","B","A_rollback")

def history():
    baseline.history();route.history();full.history()
    p=load(Path("clients/WHITE_MESH/actual-48014433670.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(48014433670,147299929736,"974f38e1fa2bbc7b61123e84cf1c626be2eb03c2","success",20,68))
    need(q["status"]=="OBSERVED_FIFTH_BASELINE_SCENE_IMPORT" and q["actual_unity_scene_imports"]==q["actual_unity_world_matrices_within_tolerance"]==3 and q["binary_mesh_geometry_fields_exact"]==30 and q["binary_local_vectors_numeric_exact"]==69 and q["binary_material_slots_exact"]==27 and q["binary_texture_payload_matches"]==12 and q["private_payload_unchanged"])
    p=load(Path("clients/WHITE_MESH/actual-48015820023.json"));q=p["observation"]
    need(p["conclusion"]=="success" and p["source_free"] and q["status"]=="AUTHORED_FIFTH_ROUTE_EVIDENCE_CONTROLS" and q["controls"]==5 and not q["failures"] and not q["errors"] and q["actual_draw_capture_observed"] is False)

def stage(a,o):
    history()
    old=tx.identity_plan;old_measure=full.routes.route_measure;captured={};identity={};occupied=set();paths=set()
    def hook(cfg,src,chosen):
        b=old(cfg,src,chosen)
        captured.update(baseline.capture(cfg,src,chosen))
        p=load(ROOT/"input.json");m=p["material"]
        identity.update(owner=m["source_shader"][0],path_id=m["source_shader"][1],raw_sha256=m["source_shader_sha256"])
        snap=tx.transfer.inventory(tx.PROJECT);occupied.update(tx.transfer.meta_index(tx.PROJECT,*snap));paths.update(k.casefold() for k in (*snap[0],*snap[1]))
        return b
    def measure(src,rows,**kw):
        need(len(rows)==5 and all(list(r[1])==[identity["owner"],identity["path_id"]] for r in rows))
        p=load(ROOT/"input.json");need(tuple(p["material"]["keywords"])==tuple(rows[4][2]))
        need(sha(src.obj((identity["owner"],identity["path_id"]),"Shader").get_raw_data())==identity["raw_sha256"])
        return old_measure(src,rows,**kw)
    try:
        tx.identity_plan=hook;full.routes.route_measure=measure
        rc=full.stage(a);need(rc==0 and captured.get("scenes")==3)
    finally:tx.identity_plan=old;full.routes.route_measure=old_measure
    p=load(P/"input.json");raw=(P/"candidate.shader").read_bytes()
    need(p["run_id"]==a.run_id and p["name"]=="Hidden/WM01/FifthFullDiagnostic" and sha(raw)==p["sha256"])
    route.route_specs(p)
    guid=sha(("wm01-fifth-aba-v1:"+identity["raw_sha256"]+":"+sha(raw)).encode())[:32]
    rel="Assets/Wm01FifthRecovered.shader"
    private=load(ROOT/"input.json")
    # Include synthetic scene metadata in collision checks as well as full export.
    need(guid not in occupied|{q["scene_guid"] for q in private["scenes"]}|set(baseline.RESERVED_META_GUIDS))
    need(rel.casefold() not in paths and (rel+".meta").casefold() not in paths)
    need(guid.encode() not in (ROOT/"payload"/private["material"]["path"]).read_bytes().lower())
    (ROOT/"candidate-binding-private.json").write_text(json.dumps(dict(run_id=a.run_id,source=identity,candidate_sha256=sha(raw),scene_input_sha256=sha((ROOT/"input.json").read_bytes()),guid=guid,path=rel,namespace_screened=True),sort_keys=True)+"\n")
    o.update(captured,status="PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE",phase="complete",same_instance_source_shader_bound=True,candidate_keys=564,namespace_screened=True,source_rehash_gate_passed=True)

def prepare(a,o):
    history();s=load(a.source);v=load(a.candidate_verify)
    need(s["status"]=="PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE" and s["same_instance_source_shader_bound"] and s["source_rehash_gate_passed"])
    need(v["status"]=="OBSERVED_FIFTH_FULL_UNITY_IMPORT" and v["decoded_pairs"]==v["source_compatible_pairs"]==v["source_named_graph_exact_pairs"]==564 and v["diagnostic_exact_io_pairs"]==40 and v["original_exact_io_pairs"]==484 and v["candidate_bundle_verified"])
    p=load(ROOT/"input.json");b=load(ROOT/"candidate-binding-private.json");candidate=load(P/"input.json");build=load(P/"build.json");raw=(P/"candidate.shader").read_bytes()
    need(p["run_id"]==b["run_id"]==candidate["run_id"]==build["run_id"]==a.run_id and b["namespace_screened"] and b["scene_input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    m=p["material"];need(b["source"]==dict(owner=m["source_shader"][0],path_id=m["source_shader"][1],raw_sha256=m["source_shader_sha256"]))
    need(sha(raw)==b["candidate_sha256"]==candidate["sha256"] and build["input_sha256"]==sha((P/"input.json").read_bytes()) and (P/"editor-output-private").read_text().strip()==a.run_id and (P/"editor-exit-code").read_text().strip()=="0")
    route.route_specs(candidate)
    payload=ROOT/"payload";need(len(p["files"])==22)
    for f in p["files"]:need(sha((payload/f["path"]).read_bytes())==f["sha256"])
    original=(payload/m["path"]).read_bytes();need(sha(original)==m["sha256"])
    redirect=(m["shader_file_id"],m["shader_guid"],m["shader_type"])
    changed=shader.patch(original,m["file_id"],redirect,b["guid"],m["guid"])
    need(changed!=original and factor.exact_shader_reverse(changed,original)==original)
    for name,data in (("material-a.mat",original),("material-b.mat",changed)):
        dst=ROOT/name;need(not dst.exists());dst.write_bytes(data)
    for rel,data in ((b["path"],raw),(b["path"]+".meta",shader.meta(b["guid"]))):
        dst=payload/rel;need(not dst.exists());dst.write_bytes(data);p["files"].append(dict(path=rel,sha256=sha(data)))
    m["b_sha256"]=sha(changed)
    p.update(candidate=dict(path=b["path"],guid=b["guid"],file_id=4800000,address="wm01_fifth_candidate"),candidate_name=candidate["name"],candidate_lanes=candidate["lanes"])
    need(len(p["files"])==24 and len({x["path"] for x in p["files"]})==24)
    (ROOT/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    o.update(status="PREPARED_FIFTH_SHADER_TRANSACTION_ABA",phase="complete",private_files=24,source_shader_identity_exact=True,material_nonshader_bytes_exact=True,byte_exact_inverse=True,ordered_arms=3,scene_cases=3,candidate_keys=564)

def reference(a):
    import UnityPy
    packet=load(P/"input.json");r=load(P/"build.json")
    raw=(P/"bundle"/"wm01-integrated-original").read_bytes();need(sha(raw)==r["bundle_sha256"] and packet["run_id"]==a.run_id)
    env=UnityPy.load(raw);owners=[x for x in env.objects if x.type.name=="AssetBundle"];need(len(owners)==1)
    assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},{})
    ref=route.actual_catalog(assets["wm01_integrated_shader"].read_typetree(),packet,a.decoder);need(len(ref)==564)
    return packet,ref

def material(res,obj,objects,p,arm,packet,ref,decoder,control=None):
    b=arm["name"]=="B";sig,k,seen=baseline.material_check(res,obj,p,control=control,shader_name=arm["shader_name"])
    sh=res.ptr(obj,obj.read_typetree()["m_Shader"],"Shader",engine=True)
    selected=[x for x in objects if x.type.name=="Shader" and binary.shader_name(x)==packet["name"]]
    if b:
        need(not isinstance(sh,tuple) and len(selected)==1 and binary.objkey(sh)==binary.objkey(selected[0]))
        actual=route.actual_catalog(sh.read_typetree(),packet,decoder);route.compare_catalogs(packet,ref,actual)
    else:need(not selected and arm["shader_name"]!=packet["name"])
    return sig,k,seen,sh

def control(p,arm,packet,ref,decoder):
    b=arm["name"]=="B";objects,res=baseline.open_bundle(ROOT/"arms"/arm["name"]/"control"/"wm01-fifth-control",arm["control"])
    own=[x for x in objects if x.type.name=="AssetBundle"];need(len(own)==1)
    want={x["address"]:(x,"Texture2D") for x in p["textures"]};want[p["material"]["address"]]=(p["material"],"Material")
    if b:want[p["candidate"]["address"]]=(p["candidate"],"Shader")
    targets={}
    for e in own[0].read_typetree()["m_Container"]:
        k,v=e if isinstance(e,(list,tuple)) else (e["first"],e["second"]);need(k in want and k not in targets)
        targets[k]=res.ptr(own[0],v["asset"],want[k][1])
    need(set(targets)==set(want) and len(set(map(binary.objkey,targets.values())))==5+int(b))
    sig,k,seen,sh=material(res,targets[p["material"]["address"]],objects,p,arm,packet,ref,decoder)
    if b:need(binary.objkey(sh)==binary.objkey(targets[p["candidate"]["address"]]))
    for x in p["textures"]:need(seen[binary.objkey(targets[x["address"]])]==x["guid"] and sig[x["guid"]]==binary.texture_sig(targets[x["address"]]))
    return sig,k

def scene(p,q,z,arm,packet,ref,decoder,oracle):
    i=q["case_index"];need(i==z["case_index"] and z["phase"]=="complete" and z["world_exact"] and z["local_vectors_numeric_exact"]==len(q["chain"])*3 and z["slots_exact"]==9 and z["unexpected_dependencies"]==0)
    need(all(z[k] is True for k in ("scene_loaded","anchors_exact","mesh_exact","geometry_counts_exact","active_layer_exact","material_exact","built")))
    objects,res=baseline.open_bundle(ROOT/"arms"/arm["name"]/"scenes"/f"case{i}"/"wm01-fifth-scene",z)
    containers=[e[0] if isinstance(e,(list,tuple)) else e.get("first",e.get("m_First")) for x in objects if x.type.name=="AssetBundle" for e in x.read_typetree().get("m_Container",[])]
    need(any(isinstance(x,str) and x.casefold()==q["scene"].casefold() for x in containers))
    rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(rr)==len(ff)==1)
    mr,mf=rr[0],ff[0];rd,fd=mr.read_typetree(),mf.read_typetree()
    need(rd["m_Enabled"] in (True,1) and binary.objkey(res.ptr(mr,rd["m_GameObject"],"GameObject"))==binary.objkey(res.ptr(mf,fd["m_GameObject"],"GameObject")))
    chain,n=binary.hierarchy_check(res,mr,rd,q);need(n==len(q["chain"])*3)
    mesh=res.ptr(mf,fd["m_Mesh"],"Mesh");actual=binary.mesh_geometry(mesh);expected=geo.export_geometry(ROOT/"payload"/q["mesh"]["path"],q["mesh"]["file_id"]);diff,_=geo.compare_geometry(expected,actual);need(not diff)
    need(len(rd["m_Materials"])==1)
    obj=res.ptr(mr,rd["m_Materials"][0],"Material")
    sig,k,_,_=material(res,obj,objects,p,arm,packet,ref,decoder,control=oracle[0]);need((sig,k)==oracle)
    return dict(mesh=actual,chain=chain,texture_signatures=sig,shader=k,local_vectors=n)

def verify(a,o):
    history();s=load(a.prepare);need(s["status"]=="PREPARED_FIFTH_SHADER_TRANSACTION_ABA" and s["byte_exact_inverse"])
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    o.update(editor_status=r["status"],editor_phase=r["phase"],editor_failure_category=r.get("failure_category"),editor_arms=[dict(name=x.get("name"),tracked_exact=x.get("tracked_exact"),scene_count=len(x.get("scenes",[])),last_scene_phase=x["scenes"][-1]["phase"] if x.get("scenes") else None) for x in r.get("arms",[])])
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["private_guard"] and r["vulkan_only"] and r["tracked_exact"] and r["rollback_bytes_exact"] and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text())==0)
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    packet,ref=reference(a);need(p["candidate_lanes"]==packet["lanes"])
    specs,reverse=route.index_catalog(packet,ref)
    need([x["name"] for x in r["arms"]]==list(NAMES))
    controls=[];rows=[];o["verified_arms"]=[]
    for arm in r["arms"]:
        name=arm["name"];o["phase"]="verify_control_"+name
        need(arm["tracked_exact"] and len(arm["scenes"])==3)
        oracle=control(p,arm,packet,ref,a.decoder);controls.append(oracle)
        rr=[]
        for q,z in zip(p["scenes"],arm["scenes"],strict=True):
            o.update(phase="verify_scene_"+name,case_index=q["case_index"])
            rr.append(scene(p,q,z,arm,packet,ref,a.decoder,oracle))
        rows.append(rr);o["verified_arms"].append(dict(name=name,scenes=3,slots=27,candidate_catalog_exact_pairs=3*564 if name=="B" else 0))
    need(controls[0]==controls[2] and controls[0][0]==controls[1][0] and controls[0][1]!=controls[1][1])
    for i in range(3):
        a0,b,a1=(x[i] for x in rows);need(a0==a1 and all(a0[k]==b[k] for k in ("mesh","chain","texture_signatures","local_vectors")) and a0["shader"]!=b["shader"])
    o.update(status="OBSERVED_FIFTH_SHADER_TRANSACTION_ABA",phase="complete",actual_unity_scene_imports=9,android_scene_bundles=9,material_control_bundles=3,candidate_scene_bundles=3,candidate_scene_module_pairs_exact=3*564,candidate_control_module_pairs_exact=564,local_vectors_numeric_exact=207,mesh_geometry_fields_exact=90,material_slots_exact=81,texture_payload_matches=36,all_texture_signatures_invariant=True,mesh_hierarchy_invariant=True,exact_rollback=True,candidate_source_identity_exact=True,catalog_distinct_module_pairs=len(reverse),catalog_ambiguous_module_pairs=sum(len(v)>1 for v in reverse.values()),actual_draw_capture_observed=False,actual_engine_selected_route_verified=False,private_payload_unchanged=True)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_shader_only_inverse(self):
        raw,m,g,h,s,redirect,occupied=factor.Controls().fixture()
        fid,_=tx.selective.material_body(raw);changed=shader.patch(raw,fid,redirect,s,m)
        self.assertNotEqual(raw,changed);self.assertEqual(factor.exact_shader_reverse(changed,raw),raw)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--source",type=Path);p.add_argument("--prepare",type=Path);p.add_argument("--candidate-verify",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    # full.stage writes the original full-stage receipt to its own output.
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,preserved_consumer_admitted_for_repair=False)
    try:
        if a.mode=="stage":
            target=a.out;a.out=target.with_name("full-stage.json")
            try:stage(a,o)
            finally:a.out=target
        elif a.mode=="prepare":prepare(a,o)
        else:verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_SHADER_ABA_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
