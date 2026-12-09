"""WM02 discriminate editor candidate import rejection without extra texture providers.

The actual 48328787680 transaction reached candidate_shader_import and rolled
back, but its compound assertion did not identify which condition failed.
Rebuild the same exact four-pass router; reproduce prior bundle construction
with an authored one-pass control, import the candidate at the same asset
path with the same meta format, and record separate editor checks. No
original active scene or texture provider acquisition in this discriminator.
"""
import argparse,contextlib,json,re,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba
from tools.white_mesh_batch import wm02_integrated_router as router
from tools.white_mesh_batch import wm02_route_capture_contract as routes
from tools.white_mesh_batch import wm01_scene_shader_transaction as patcher
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS

need=aba.need;load=aba.load;sha=aba.sha
ROOT=router.PRIVATE;PROJECT=router.PROJECT
STATUS="OBSERVED_WM02_CANDIDATE_EDITOR_IMPORT_DISCRIMINATOR"

def history():
    aba.history()
    p=load(Path("clients/WHITE_MESH/actual-48328787680.json"))
    s=p["stage_observation"];r=p["router_observation"];a=p["prepare_observation"];q=p["verify_observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48328787680,148391145623,"246ce0f3e51684a0ba541353ffb33d7b7180f2f7","success",24,15))
    need(p["cleanup_success"] and s["source_rehash_gate_passed"] and r["wm02_exact_integrated_shader_admitted"] and r["wm02_router_totals"]["decoded"]==31 and r["wm02_router_totals"]["metadata_exact"]==93)
    need(a["reference_catalog_pairs"]==31 and a["material_pointer_only_patch"])
    need(q["baseline_import"]["built"] and q["baseline_import"]["saved_slots_exact"] and q["editor_aba_original_files_restored"])
    need(q["editor_aba_arms_built"]==1 and q["editor_aba_phase"]=="candidate_shader_import" and q["editor_aba_failure_category"]=="InvalidOperationException" and not q["admitted"])
    b=load(Path("clients/WHITE_MESH/actual-48331031221.json"));v=b["observation"]
    need((b["run_id"],b["job_id"],b["head_sha"],b["conclusion"],b["successful_steps"],b["authored_controls"])==
        (48331031221,148399240599,"6e53f940e04f7b44933cd24b069a1d0e0507b852","success",7,5))
    need(b["cleanup_success"] and v["status"]=="AUTHORED_WM02_ACTIVE_GUEST_RASTER_CONTROLS" and v["controls"]==5 and v["errors"]==v["failures"]==0 and not v["actual_guest_draw"])
    return q

def editor_source():
    s=Path(__file__).with_name("Wm02IntegratedOriginalBuild.cs").read_text()
    helper=Path(__file__).with_name("Wm02CandidateImportProbe.cs.inc").read_text()
    def r(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    r('static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 integrated domain");}',helper+'\n static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 integrated domain");}')
    r('var r=new Receipt{run_id=run,unity_version=Application.unityVersion};Shader shader=null;int code=2;',
      'var r=new Receipt{run_id=run,unity_version=Application.unityVersion};Shader shader=null;int code=2;var probe=new ImportProbe{run_id=run,unity_version=Application.unityVersion};')
    r('r.requested=q.lanes.Sum(x=>x.variants.Length);r.phase="import";const string asset="Assets/IntegratedOriginal.shader";File.Copy(Path.Combine(root,"candidate.shader"),asset);Need(HashFile(asset)==q.sha256);',
      'r.requested=q.lanes.Sum(x=>x.variants.Length);r.phase="import";const string asset="Assets/Wm02Candidate.shader";ProbeBefore(root,run,probe,asset,q.sha256);')
    r('shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);Need(shader!=null&&shader.name==q.name&&shader.GetPropertyCount()==16);',
      'shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);ObserveImport(root,probe,shader,asset,q.name,q.sha256);Need(shader!=null&&shader.name==q.name&&shader.GetPropertyCount()==16);')
    r('r.bundle_sha256=HashFile(Path.Combine(dir,name));r.built=true;r.phase="controls";',
      'r.bundle_sha256=HashFile(Path.Combine(dir,name));r.built=true;r.phase="controls";probe.after_bundle_pass_count=shader.passCount;probe.after_bundle_supported=shader.isSupported;probe.reference_built=true;')
    r('try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(r)+"\\n");code=0;}catch{}',
      'try{probe.failure_category=r.failure_category;File.WriteAllText(Path.Combine(root,"import-probe.json"),JsonUtility.ToJson(probe)+"\\n");File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(r)+"\\n");code=0;}catch{}')
    return s

def prepare(a):
    history();s=load(a.stage);need(s["status"]==router.STAGED and s["source_rehash_gate_passed"] and s["wm02_router_stage_run"]==a.run_id)
    p=load(ROOT/"input.json");routes.specs(p);need(p["run_id"]==a.run_id and sha((ROOT/"candidate.shader").read_bytes())==p["sha256"])
    guid="a"+sha(("wm02-scene-router:"+p["sha256"]+":"+a.run_id).encode())[1:32]
    need(guid not in RESERVED_META_GUIDS)
    meta=patcher.meta(guid);(ROOT/"candidate.shader.meta").write_bytes(meta)
    plan=dict(run_id=a.run_id,guid=guid,meta_sha256=sha(meta),shader_sha256=p["sha256"])
    (ROOT/"import-probe-input.json").write_text(json.dumps(plan,sort_keys=True)+"\n")
    (PROJECT/"Assets/Editor/Wm02IntegratedOriginalBuild.cs").write_text(editor_source())

def classify(q):
    fields=("control_bundle_built","input_hash_exact","meta_hash_exact","shader_loaded","asset_path_guid_exact","local_id_exact","shader_name_exact","property_count_exact")
    need(all(type(q[k]) is bool for k in fields) and type(q["editor_pass_count"]) is int and -1<=q["editor_pass_count"]<=64)
    need(type(q["editor_supported"]) is bool and type(q["editor_shader_errors"]) is int and -1<=q["editor_shader_errors"]<=32768)
    failed=[k for k in fields if not q[k]]
    if q["editor_pass_count"]!=4:failed.append("editor_pass_count_four")
    return dict(prior_compound_gate_reproduced=not failed,failed_checks=failed,
        editor_pass_count=q["editor_pass_count"],editor_shader_supported=q["editor_supported"],editor_shader_errors=q["editor_shader_errors"],
        actual_scene_context_reproduced=False,additional_texture_providers_acquired=0)

def verify(a,o):
    history();s=load(a.stage);v=load(a.router_verify)
    need(s["status"]==router.STAGED and s["source_rehash_gate_passed"] and s["wm02_router_stage_run"]==a.run_id)
    need((ROOT/"editor-exit-code").read_text().strip()=="0" and (ROOT/"method-entered").read_text().strip()==a.run_id)
    plan=load(ROOT/"import-probe-input.json");p=load(ROOT/"input.json");q=load(ROOT/"import-probe.json")
    need(q["run_id"]==plan["run_id"]==p["run_id"]==a.run_id and q["unity_version"]=="2021.3.45f2")
    need(q["plan_sha256"]==sha((ROOT/"import-probe-input.json").read_bytes()) and plan["shader_sha256"]==p["sha256"]==sha((ROOT/"candidate.shader").read_bytes()))
    need(plan["meta_sha256"]==sha((ROOT/"candidate.shader.meta").read_bytes()))
    o.update(classify(q))
    admitted=v["status"]==router.OBSERVED and v["run_id"]==a.run_id and v.get("wm02_exact_integrated_shader_admitted") is True
    o.update(reference_router_admitted=admitted,actual_editor_entry=True,actual_candidate_import_observed=q["shader_loaded"],
        after_bundle_pass_count=q["after_bundle_pass_count"],after_bundle_supported=q["after_bundle_supported"])
    if admitted:
        need(q["reference_built"] and v["wm02_router_totals"]["decoded"]==31 and v["wm02_router_totals"]["metadata_exact"]==93)
        br=load(ROOT/"build.json");raw=(ROOT/"bundle/wm02-integrated-original").read_bytes();need(sha(raw)==br["bundle_sha256"])
        parsed,entries=router.load_shader(raw,p["name"]);cat=routes.actual_catalog(p,parsed,entries,a.decoder)
        need(len(cat)==31);o.update(serialized_candidate_passes=4,serialized_candidate_pairs=31)
    o.update(status=STATUS,phase="complete",actual_scene_context_reproduced=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        return dict(control_bundle_built=True,input_hash_exact=True,meta_hash_exact=True,shader_loaded=True,asset_path_guid_exact=True,
            local_id_exact=True,shader_name_exact=True,property_count_exact=True,editor_pass_count=4,editor_supported=True,editor_shader_errors=0)
    def test_pass_count_discriminator(self):
        q=self.fixture();self.assertTrue(classify(q)["prior_compound_gate_reproduced"])
        q["editor_pass_count"]=1;self.assertEqual(classify(q)["failed_checks"],["editor_pass_count_four"])
    def test_identity_not_waived(self):
        q=self.fixture();q["asset_path_guid_exact"]=False;q["local_id_exact"]=False
        self.assertEqual(classify(q)["failed_checks"],["asset_path_guid_exact","local_id_exact"])
    def test_generated_editor_contract(self):
        s=editor_source();self.assertIn("ProbeBefore(root,run,probe,asset,q.sha256);",s)
        self.assertIn("ObserveImport(root,probe,shader,asset,q.name,q.sha256);",s)
        self.assertIn('Wm02IntegratedOriginalFilter.Begin(shader,q.lanes)',s)
        self.assertIn('import-probe.json',s)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"));p.add_argument("--stage",type=Path,required=True);p.add_argument("--router-verify",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id",required=True);a=p.parse_args()
    if a.mode=="prepare":prepare(a);return 0
    o=dict(status="INCONCLUSIVE",phase="verify",run_id=a.run_id,game_runtime=False,white_mesh_repair_verified=False,actual_guest_draw=False,original_payload_exported=False,XAPK=False)
    try:
        with (ROOT/"probe-verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_CANDIDATE_EDITOR_IMPORT_DISCRIMINATOR "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

if __name__=="__main__":raise SystemExit(main())
