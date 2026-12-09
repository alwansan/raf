"""Stage original WM02 router and active scene from one pinned acquisition.
Then build and independently verify private Android Vulkan A/B/A bundles.
No guest draw, production installation or game repair claim.
"""
import argparse,contextlib,json,re,shutil,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm02_active_source_import as active
from tools.white_mesh_batch import wm02_integrated_router as router
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract
from tools.white_mesh_batch import wm02_route_capture_contract as routes
from tools.white_mesh_batch import wm01_scene_shader_transaction as patcher
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS

need=active.need;load=active.load;sha=active.sha
SCENE_PRIVATE=Path("wm02-scene-private");SCENE_PROJECT=Path("wm02-scene-project")
ROUTER_PRIVATE=Path("wm02-router-private");ROUTER_PROJECT=Path("wm02-router-project")
STAGED="PREPARED_WM02_ACTIVE_SCENE_AND_ROUTER"
OBSERVED="OBSERVED_WM02_ACTIVE_SCENE_BUNDLE_ABA"

def history():
    contract.history()
    a=load(Path("clients/WHITE_MESH/actual-48322781427.json"));s=a["stage_observation"];v=a["verify_observation"]
    need((a["run_id"],a["job_id"],a["head_sha"],a["conclusion"],a["successful_steps"],a["authored_controls"])==
         (48322781427,148369557222,"8e25eeb6ee6062ff5a13a162869e678fd60c8aad","success",20,19))
    need(a["cleanup_success"] and s["source_rehash_gate_passed"] and s["wm02_same_export_signed_zero_hierarchy_exact_matrices"] and v["wm02_active_baseline_bundle_admitted"])
    need((s["wm02_active_packet_depth"],s["wm02_active_packet_files"],s["wm02_active_packet_texture_count"],s["wm02_active_packet_retained_documents"])==(9,14,3,20))
    q=v["wm02_active_unity_import"];need(q["saved_slot_matches"]==q["saved_slot_count"]==5 and q["shader_errors"]==0 and q["shader_pass_count"]==1)
    b=load(Path("clients/WHITE_MESH/actual-48325003475.json"));r=b["observation"]
    need((b["run_id"],b["job_id"],b["head_sha"],b["conclusion"],b["successful_steps"],b["authored_controls"])==
         (48325003475,148377571775,"3cf268e25e38a751f1b568cff3edb8df986ccc6a","success",7,7))
    need(b["cleanup_success"] and r["status"]=="AUTHORED_WM02_ACTIVE_BUNDLE_ABA_CONTROLS" and r["controls"]==7 and r["failures"]==r["errors"]==0 and not r["actual_bundle_decoded"])
    return s,v

def editor_pass_history():
    p=load(Path("clients/WHITE_MESH/actual-48333336423.json"))
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48333336423,148407509335,"720bbea63271f5bc50df240636114af40494e0df","success",23,8))
    s=p["stage_observation"];r=p["router_observation"];q=p["observation"]
    need(p["cleanup_success"] and s["source_rehash_gate_passed"] and r["wm02_exact_integrated_shader_admitted"] and r["wm02_router_totals"]["metadata_exact"]==93)
    need(q["status"]=="OBSERVED_WM02_CANDIDATE_EDITOR_IMPORT_DISCRIMINATOR" and q["actual_editor_entry"] and q["actual_candidate_import_observed"])
    need(q["failed_checks"]==["editor_pass_count_four"] and q["editor_pass_count"]==q["after_bundle_pass_count"]==6 and q["editor_shader_supported"] and q["after_bundle_supported"] and q["editor_shader_errors"]==0)
    need(q["reference_router_admitted"] and q["serialized_candidate_passes"]==4 and q["serialized_candidate_pairs"]==31 and not q["actual_scene_context_reproduced"])
    return q

def stage():
    import sys
    history();editor_pass_history();run=sys.argv[sys.argv.index("--run-id")+1]
    def baseline(a,o,*xs):
        # Exact same baseline Shader48 used by the texture contrast, rather
        # than a second acquisition or choosing a shader by its display name.
        def compose(*ys):
            router.sample4.prior.observe_composition(*ys);router.prepare(*ys,run)
        router.sample4.prior.prior.observe(a,*xs,o,composition_hook=compose)
        need(o["wm02_router_stage_ready"])
    def packet(*xs):
        old=(active.PRIVATE,active.PROJECT)
        try:
            active.PRIVATE,active.PROJECT=SCENE_PRIVATE,SCENE_PROJECT
            active.seal_packet(*xs,run)
        finally:active.PRIVATE,active.PROJECT=old
    return active.joint.resources.main(baseline_hook=baseline,
        integrated_hook=lambda *xs:active.joint.observe(*xs,packet_hook=packet),
        status=STAGED,marker="WM02_ACTIVE_SCENE_AND_ROUTER_STAGE")

def stage_gate(a):
    s=load(a.stage);prior,_=history();editor_pass_history()
    need(s["status"]==STAGED and s["source_rehash_gate_passed"] and s["wm02_both_export_inventories_unchanged"])
    need(s["wm02_router_stage_ready"] and s["wm02_router_stage_run"]==a.run_id and s["wm02_active_scene_packet_staged"])
    need(s["wm02_same_export_signed_zero_hierarchy_exact_matrices"] and s["wm02_full_texture_closure_verified"])
    for k in ("wm02_active_packet_depth","wm02_active_packet_files","wm02_active_packet_texture_count","wm02_active_packet_retained_documents","wm02_active_pixel_selection","wm02_active_ancestry_census"):
        need(s[k]==prior[k])
    return s

def project_receipt(s,status,path):
    path.write_text(json.dumps(dict(s,status=status),sort_keys=True)+"\n")

def exact_shader_pointer(pointer,owner,fid,guid):
    # typed_material uses SafeLoader integers; fanout.compare_pointer
    # deliberately consumes BaseLoader scalar strings. Authenticate the
    # exact typed shape before projecting only the two integer fields.
    need(type(pointer) is dict and set(pointer)=={"fileID","guid","type"})
    need(type(fid) is int and fid==4800000 and type(guid) is str and re.fullmatch(r"[0-9a-f]{32}",guid))
    need(type(pointer["fileID"]) is int and type(pointer["type"]) is int and type(pointer["guid"]) is str)
    need(pointer==dict(fileID=fid,guid=guid,type=3) and guid not in RESERVED_META_GUIDS)
    raw=dict(fileID=str(pointer["fileID"]),guid=pointer["guid"],type=str(pointer["type"]))
    need(active.tx.join.compare_pointer(raw,owner,(fid,guid,"3"))=="exact_physical_reference")
    return True

def patch_material(raw,p,guid):
    need(re.fullmatch(r"[0-9a-f]{32}",guid) and guid!=p["shader_guid"])
    fid,before=active.tx.selective.material_body(raw);need(fid==p["material_id"])
    exact_shader_pointer(before["m_Shader"],p["material_guid"],p["shader_id"],p["shader_guid"])
    matches=list(re.finditer(rb"(?m)^  m_Shader:[ \t]*\{[^\r\n]*\}[ \t]*(?=\r?$)",raw));need(len(matches)==1)
    m=matches[0];line=("  m_Shader: {fileID: 4800000, guid: "+guid+", type: 3}").encode()
    result=raw[:m.start()]+line+raw[m.end():]
    fid2,after=active.tx.selective.material_body(result);need(fid2==fid)
    exact_shader_pointer(after["m_Shader"],p["material_guid"],4800000,guid)
    need({k:v for k,v in before.items() if k!="m_Shader"}=={k:v for k,v in after.items() if k!="m_Shader"})
    return result

def editor_source():
    s=Path(__file__).with_name("Wm02ActiveSourceImport.cs").read_text()
    def replace(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    replace("public static class Wm02ActiveSourceImport {","public static class Wm02ActiveBundleAba {")
    replace('r.built=true;r.phase="complete";','r.built=true;r.phase="complete";\n     RunAba(root,project,p,run);')
    helper=Path(__file__).with_name("Wm02ActiveBundleAbaMethods.cs.inc").read_text()
    need(s.rstrip().endswith("}") and helper.count("RunAba(")==1)
    return s.rstrip()[:-1]+helper+"\n}\n"

def prepare(a,o):
    s=stage_gate(a)
    prepare_case(a,o,s,SCENE_PRIVATE,SCENE_PROJECT,router.PRIVATE)
    need(not ROUTER_PRIVATE.exists() and not ROUTER_PROJECT.exists())
    router.PRIVATE.rename(ROUTER_PRIVATE);router.PROJECT.rename(ROUTER_PROJECT)
    SCENE_PRIVATE.rename(active.PRIVATE);SCENE_PROJECT.rename(active.PROJECT)

def prepare_case(a,o,s,scene_private,scene_project,reference_private):
    r=load(a.router_verify);need(r["status"]==router.OBSERVED and r["run_id"]==a.run_id and r["wm02_exact_integrated_shader_admitted"])
    need(r["wm02_router_totals"]["decoded"]==r["wm02_router_totals"]["calibrated_graph"]==31)
    rp=load(reference_private/"input.json");routes.specs(rp)
    candidate=(reference_private/"candidate.shader").read_bytes();need(sha(candidate)==rp["sha256"])
    o["phase"]="actual_reference_catalog"
    br=load(reference_private/"build.json");raw=(reference_private/"bundle"/"wm02-integrated-original").read_bytes()
    need(sha(raw)==br["bundle_sha256"])
    z,entries=router.load_shader(raw,rp["name"]);reference=routes.actual_catalog(rp,z,entries,a.decoder)
    need(len(reference)==31)
    oracle=contract.packet_oracle(scene_private,s["wm02_active_packet_input_sha256"]);p=oracle["packet"]
    need(p["run_id"]==a.run_id and len(p["slots"])==5)
    o["phase"]="exact_shader_pointer_patch"
    guid="a"+sha(("wm02-scene-router:"+rp["sha256"]+":"+a.run_id).encode())[1:32]
    metas=[(scene_private/"payload"/f["path"]).read_text(encoding="utf-8-sig") for f in p["files"] if f["path"].endswith(".meta")]
    need(guid not in RESERVED_META_GUIDS and not any(guid in m for m in metas))
    original=(scene_private/"payload"/p["material"]).read_bytes();b=patch_material(original,p,guid)
    need(original!=b)
    rawmeta=patcher.meta(guid);rel="Assets/Wm02Candidate.shader"
    need(all(f["path"].casefold() not in (rel.casefold(),(rel+".meta").casefold()) for f in p["files"]))
    for n,data in (("candidate.shader",candidate),("candidate.shader.meta",rawmeta),("arm-b.mat",b)):
        dest=scene_private/n;need(not dest.exists());dest.write_bytes(data)
    plan=dict(run_id=a.run_id,input_sha256=s["wm02_active_packet_input_sha256"],candidate_name=rp["name"],
        candidate_path=rel,candidate_guid=guid,candidate_sha256=sha(candidate),meta_sha256=sha(rawmeta),
        a_sha256=sha(original),b_sha256=sha(b),lanes=rp["lanes"])
    (scene_private/"aba-input.json").write_text(json.dumps(plan,sort_keys=True)+"\n")
    editor=scene_project/"Assets/Editor";need((editor/"Wm02ActiveSourceImport.cs").is_file())
    (editor/"Wm02ActiveSourceImport.cs").unlink()
    (editor/"Wm02ActiveBundleAba.cs").write_text(editor_source())
    shutil.copyfile(Path(__file__).with_name("Wm02IntegratedOriginalBuild.cs"),editor/"Wm02IntegratedOriginalBuild.cs")
    o.update(status="PREPARED_WM02_ACTIVE_BUNDLE_ABA",phase="complete",reference_catalog_pairs=31,
        material_pointer_only_patch=True,aba_input_sha256=sha((scene_private/"aba-input.json").read_bytes()))

IMPORT_CHECKS=("input_hash_exact","meta_hash_exact","import_returned","shader_loaded","asset_guid_exact","local_id_exact","shader_name_exact","property_count_exact","editor_supported")
SCENE_CHECKS=("scene_loaded","renderer_filter_exact","material_shader_exact","material_id_exact","mesh_id_exact","geometry_counts_exact","hierarchy_layer_exact","world_within_tolerance","saved_slots_exact")
SCENE_PHASES=("scene_open","material_mesh_identity","geometry_counts","hierarchy_world","saved_material_slots","complete")

def editor_checks(q):
    # Copy only bounded counters and booleans; no private asset names,
    # GUIDs, shader error text or actual material values enter receipts.
    ic=q["import_checks"];need(all(type(ic[k]) is bool for k in IMPORT_CHECKS))
    need(type(ic["editor_pass_count"]) is int and -1<=ic["editor_pass_count"]<=64)
    need(type(ic["editor_shader_errors"]) is int and -1<=ic["editor_shader_errors"]<=32768)
    rows=q["scene_checks"];need(type(rows) is list and [r["arm"] for r in rows] in ([],["B"],["B","A_rollback"]))
    result=[]
    for r in rows:
        need(r["check"] in SCENE_PHASES and all(type(r[k]) is bool for k in SCENE_CHECKS))
        need(r["expected_slots"]==5 and type(r["saved_slot_count"]) is int and -1<=r["saved_slot_count"]<=4096)
        need(all(type(r[k]) is int and 0<=r[k]<=5 for k in ("saved_slot_matches","exposed_slot_count")))
        need(r["saved_slots_exact"]==(r["saved_slot_matches"]==r["saved_slot_count"]==5))
        result.append({k:r[k] for k in ("arm","check",*SCENE_CHECKS,"expected_slots","saved_slot_count","saved_slot_matches","exposed_slot_count")})
    return dict(candidate_import_checks={k:ic[k] for k in (*IMPORT_CHECKS,"editor_pass_count","editor_shader_errors")},candidate_scene_checks=result)

def verify(a,o):
    return verify_case(a,o,stage_gate(a))

def verify_case(a,o,s):
    prep=load(a.prepare);need(prep["status"]=="PREPARED_WM02_ACTIVE_BUNDLE_ABA" and prep["run_id"]==a.run_id)
    plan_path=active.PRIVATE/"aba-input.json";need(sha(plan_path.read_bytes())==prep["aba_input_sha256"])
    plan=load(plan_path);need(plan["run_id"]==a.run_id)
    project_receipt(s,active.STAGED,a.out.with_name("wm02-aba-active-stage-projection.json"))
    base=active.verify(SimpleNamespace(stage=a.out.with_name("wm02-aba-active-stage-projection.json"),run_id=a.run_id))
    o["baseline_import"]=base["wm02_active_unity_import"]
    need(base["wm02_active_baseline_bundle_admitted"])
    q=load(active.PRIVATE/"aba-build.json");need(q["run_id"]==a.run_id and q["input_sha256"]==prep["aba_input_sha256"])
    o.update(editor_aba_phase=q["phase"],editor_aba_failure_category=q.get("failure_category",""),editor_aba_arms_built=len(q.get("arms") or []),editor_aba_original_files_restored=q["restored"])
    o.update(editor_checks(q))
    o["editor_pass_count_is_target_topology"]=False
    if not q["complete"]:
        o.update(status=OBSERVED,phase="editor_aba_not_complete",admitted=False);return
    need(q["restored"] and tuple(z["name"] for z in q["arms"])==contract.NAMES)
    ic=q["import_checks"];need(all(ic[k] is True for k in IMPORT_CHECKS) and ic["editor_pass_count"] in (4,6) and ic["editor_shader_errors"]==0)
    need([r["arm"] for r in q["scene_checks"]]==["B","A_rollback"] and all(r["check"]=="complete" and all(r[k] is True for k in SCENE_CHECKS) for r in q["scene_checks"]))
    o["phase"]="private_packet_oracle";oracle=contract.packet_oracle(active.PRIVATE,plan["input_sha256"])
    p=oracle["packet"];original=(active.PRIVATE/"payload"/p["material"]).read_bytes()
    need(sha(original)==plan["a_sha256"] and patch_material(original,p,plan["candidate_guid"])==(active.PRIVATE/"arm-b.mat").read_bytes())
    need(sha((active.PRIVATE/"arm-b.mat").read_bytes())==plan["b_sha256"])
    rp=load(ROUTER_PRIVATE/"input.json");br=load(ROUTER_PRIVATE/"build.json");raw=(ROUTER_PRIVATE/"bundle"/"wm02-integrated-original").read_bytes()
    need(sha(raw)==br["bundle_sha256"] and sha((ROUTER_PRIVATE/"candidate.shader").read_bytes())==rp["sha256"]==plan["candidate_sha256"])
    z,e=router.load_shader(raw,rp["name"]);ref=routes.actual_catalog(rp,z,e,a.decoder)
    callbacks=q.get("compiler_rows") or [];need(all(type(x["ordinal"]) is int and 0<=x["ordinal"]<4 for x in callbacks))
    o["candidate_scene_compiler_callbacks"]=[dict(pass_ordinal=i,rows=router.strip.census(l,[x for x in callbacks if x["ordinal"]==i])) for i,l in enumerate(rp["lanes"])]
    rows=[];progress=[];o["binary_checks"]=progress
    for arm in q["arms"]:
        n=arm["name"];folder="bundle" if n=="A" else ("bundle-b" if n=="B" else "bundle-rollback")
        phase={"name":n};progress.append(phase);o["phase"]="binary_arm_"+n
        try:
            row=contract.inspect_arm(active.PRIVATE/folder/"wm02-active",arm["sha256"],oracle,n,
                route_packet=rp,reference_catalog=ref,decoder=a.decoder,progress=phase)
            rows.append(row)
        except Exception as ex:phase["failure_type"]=type(ex).__name__;rows.append(None)
    if any(r is None for r in rows):
        o.update(status=OBSERVED,phase="serialized_arm_discrepancy",admitted=False);return
    o["phase"]="compare_all_arms"
    try:result=contract.compare_arms(rows)
    except ValueError:
        o.update(status=OBSERVED,phase="serialized_cross_arm_discrepancy",admitted=False);return
    o.update(result,status=OBSERVED,phase="complete",admitted=True)

class Controls(unittest.TestCase):
    def test_history(self):history();editor_pass_history()
    def test_editor_source(self):
        s=editor_source();self.assertEqual(s.count("public static class Wm02ActiveBundleAba"),1)
        self.assertIn("RunAba(root,project,p,run);",s);self.assertIn("Wm02IntegratedOriginalFilter.Begin",s)
    def test_typed_pointer_adapter(self):
        g="a1"*16;owner="c3"*16
        p=dict(fileID=4800000,guid=g,type=3)
        self.assertEqual(active.tx.join.compare_pointer(p,owner,(4800000,g,"3")),"invalid_actual_reference")
        self.assertTrue(exact_shader_pointer(p,owner,4800000,g))
        for bad in (dict(p,fileID="4800000"),dict(p,type="3"),dict(p,type=2),dict(p,fileID=True),dict(p,guid=1),dict(p,extra=1),dict(p,guid="b2"*16)):
            with self.assertRaises(ValueError):exact_shader_pointer(bad,owner,4800000,g)
    def test_bounded_editor_checks(self):
        ic={k:True for k in IMPORT_CHECKS}|dict(editor_pass_count=4,editor_shader_errors=0)
        row={k:True for k in SCENE_CHECKS}|dict(arm="B",check="complete",expected_slots=5,saved_slot_count=5,saved_slot_matches=5,exposed_slot_count=5)
        q=dict(import_checks=ic,scene_checks=[row])
        self.assertEqual(editor_checks(q)["candidate_scene_checks"][0]["saved_slot_matches"],5)
        q["scene_checks"][0]["saved_slot_count"]=6
        with self.assertRaises(ValueError):editor_checks(q)
    def test_pointer_patch(self):
        g="a1"*16;ng="b2"*16;p=dict(material_id=2100000,material_guid="c3"*16,shader_id=4800000,shader_guid=g)
        raw=("%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_Shader: {fileID: 4800000, guid: "+g+", type: 3}\n  m_Name: test\n").encode()
        self.assertEqual(patch_material(raw,p,ng),raw.replace(g.encode(),ng.encode()))
        with self.assertRaises(ValueError):patch_material(raw,p,g)
        with self.assertRaises(ValueError):patch_material(raw.replace(g.encode(),b"d4"*16),p,ng)
        with self.assertRaises(ValueError):patch_material(raw.replace(b"type: 3",b"type: 2"),p,ng)
        with self.assertRaises(ValueError):patch_material(raw.replace(g.encode(),b"1"*32),p,ng)

def main():
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="stage":
        del sys.argv[1];return stage()
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("router-stage-projection","prepare","verify"))
    for k in ("stage","router-verify","prepare","decoder","out"):p.add_argument("--"+k,type=Path,required=k in ("stage","out"))
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,white_mesh_repair_verified=False,actual_guest_draw=False,production_modified=False,original_payload_exported=False,XAPK=False)
    try:
        if a.mode=="router-stage-projection":project_receipt(stage_gate(a),router.STAGED,a.out);return 0
        with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            if a.mode=="prepare":prepare(a,o)
            else:verify(a,o)
    except Exception as ex:o.update(failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_ACTIVE_BUNDLE_ABA_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_WM02_ACTIVE_BUNDLE_ABA",OBSERVED) else 2

if __name__=="__main__":raise SystemExit(main())
