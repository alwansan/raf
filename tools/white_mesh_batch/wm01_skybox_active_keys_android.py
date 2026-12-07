"""Compare same-run source active keys and fixed evaluation grid on Android.
Only aggregates leave the runner; no source keys, samples or private hashes.
Native full state and original game execution are explicitly not admitted.
"""
import argparse,base64,contextlib,hashlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_native_replay as prior
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar

need=prior.need
ROOT=prior.ROOT
N=51
def history():
    prior.history()
    e=json.loads(Path("clients/WHITE_MESH/actual-47877664229.json").read_text());q=e["observation"]
    need(e["run_id"]==47877664229 and e["job_id"]==146833614046 and e["conclusion"]=="success"
        and q["active_public_api_values_exact"] and q["active_public_api_grid_verified"] and not q["engine_native_roundtrip_exact"])
    s=json.loads(Path("clients/WHITE_MESH/actual-47879412313.json").read_text());r=s["observation"]
    need(s["run_id"]==47879412313 and s["job_id"]==146839794255 and s["conclusion"]=="success" and r["exact_saved_selectors"]==4
        and r["source_saved_array_returns"]==4 and r["same_saved_selectors_across_roots"])
    return q
def sha(b):return hashlib.sha256(b).hexdigest()
def grid(raw):
    need(type(raw) is bytes and len(raw)==N*5*4)
    rows=[struct.unpack_from("<5f",raw,i*20) for i in range(N)]
    need(all(math.isfinite(x) for r in rows for x in r))
    return rows
def contrast(a,b):
    x,y=grid(a),grid(b)
    c=sum(a[i*20:i*20+16]==b[i*20:i*20+16] for i in range(N))
    f=sum(a[i*20+16:i*20+20]==b[i*20+16:i*20+20] for i in range(N))
    return dict(gradient_samples=N,curve_samples=N,gradient_bit_exact=c,curve_bit_exact=f,
        gradient_numeric_equal=sum(u[:4]==v[:4] for u,v in zip(x,y)),
        curve_numeric_equal=sum(u[4]==v[4] for u,v in zip(x,y)),all_sample_bits_exact=a==b)
def configure_graphics(s):
    # Reuse the previously proven reflection-stage settings only in the
    # disposable builder, not in the shared player or production settings.
    old="PlayerSettings.colorSpace=ColorSpace.Linear;"
    need(s.count(old)==1 and "SetMobileMTRendering" not in s)
    return s.replace(old,"PlayerSettings.SetMobileMTRendering(BuildTargetGroup.Android,false);PlayerSettings.graphicsJobs=false;\n     Need(!PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android)&&!PlayerSettings.graphicsJobs);\n     "+old)

PHASES=("start","storage","boot_resource","boot_identity","android_api","device_family","android_platform",
    "linear_space","vulkan_backend","api_level","lavapipe_device","unity_version","single_threaded",
    "setup","active_resource","first_construct","second_construct","readback","evaluate","complete")
ERRORS=("InvalidOperationException","ArgumentException","ArgumentNullException","NullReferenceException",
    "IOException","FileNotFoundException","UnauthorizedAccessException","UnityException","IndexOutOfRangeException",
    "FormatException","AndroidJavaException","NotSupportedException","InvalidCastException","TypeLoadException")
def guest_diagnostics(r,run):
    e=r.get("failure_category")
    q=dict(guest_status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",
        guest_phase=r.get("phase") if r.get("phase") in PHASES else "unknown",
        guest_error=e if e in ERRORS else ("none" if not e else "other"),
        run_identity_matches=r.get("run_id")==run,
        vulkan_backend=r.get("backend")=="Vulkan",exact_unity_version=r.get("unity_version")=="2021.3.45f2",
        api30=r.get("guest_api")==30,lavapipe_device=r.get("device_family")=="lavapipe")
    for k in ("android_player","linear","graphics_multi_threaded","independent_construction","boot_resource_loaded","boot_identity_checked"):
        q[k]=r.get(k) if type(r.get(k)) is bool else None
    for k in ("gradient_samples","curve_samples"):
        v=r.get(k);q[k]=v if type(v) is int and 0<=v<=51 else None
    return q

def stage(a,o):
    history()
    e=json.loads(a.editor_receipt.read_text());need(e["status"]=="OBSERVED_COLOR_NATIVE_REPLAY" and e["active_public_api_grid_verified"]
        and e["active_public_api_values_exact"] and e["editor_guard_run_matches"])
    need((ROOT/"native-keys-run-id").read_text().strip()==a.run_id)
    raw=(ROOT/"native-keys-adapted.json").read_bytes();need(sha(raw)==(ROOT/"native-keys-adapted.sha256").read_text().strip())
    ref=(ROOT/"native-keys-editor-grid.bytes").read_bytes();grid(ref)
    builder=a.project/"Assets/Editor/Wm01RuntimePlayerBuild.cs"
    builder.write_text(configure_graphics(builder.read_text()))
    dst=a.project/"Assets/Resources/Wm01ActiveKeys.json";need(not dst.exists());dst.write_bytes(raw);dst.chmod(0o600)
    p=a.packet;need(not p.exists())
    p.write_text(json.dumps(dict(run_id=a.run_id,input_sha256=sha(raw),active_packet=json.loads(raw),
        editor_grid=base64.b64encode(ref).decode()))+"\n");p.chmod(0o600)
    o.update(status="PREPARED_ACTIVE_KEYS_ANDROID",phase="complete",source_active_keys_exact=True,same_run_editor_reference=True,
        single_threaded_mobile_rendering_requested=True,graphics_jobs_disabled_requested=True)
def verify(a,o):
    history();o["phase"]="guest_receipt"
    p=json.loads(a.packet.read_text());need(p["run_id"]==a.run_id)
    f=read_tar(a.guest/"baseline.tar");need(set(f)=={"receipt.json"} and f["receipt.json"]==(a.guest/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"])
    o["guest_diagnostics"]=guest_diagnostics(r,a.run_id)
    o["phase"]="guest_environment_gate"
    need(r["run_id"]==a.run_id and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan"
        and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe"
        and r["android_player"] is True and r["linear"] is True and r["graphics_multi_threaded"] is False
        and r["boot_resource_loaded"] is True and r["boot_identity_checked"] is True
        and r["independent_construction"] is True and r["input_sha256"]==p["input_sha256"] and r["gradient_samples"]==r["curve_samples"]==N
        and r["explicit_draw_count"]==r["authored_gpu_resource_count"]==0)
    o["phase"]="guest_active_key_readback"
    q=prior.compare_objects(p["active_packet"],json.loads(r["active_readback_a"]),json.loads(r["active_readback_b"]))
    o["active_key_readback"]=q
    exact=all(x["all_source_members_exact"] for x in q.values())
    o["phase"]="compare_editor_android_grid"
    a1,b1,c1=[base64.b64decode(r[k],validate=True) for k in ("grid_a","grid_b","grid_repeat")]
    ref=base64.b64decode(p["editor_grid"],validate=True)
    need(a1==b1==c1)
    result=contrast(ref,a1)
    o.update(status="OBSERVED_ACTIVE_KEYS_ANDROID",phase="complete",measurement_complete=True,
        actual_android_vulkan_player=True,source_active_keys_exact=exact,independent_android_evaluation_repeat_exact=True,
        editor_android_grid=result,editor_android_active_evaluation_exact=exact and result["all_sample_bits_exact"],
        clean_exit=a.outcome=="success",full_native_state_verified=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False,source_shader_raster_verified=False)
    need(a.outcome=="success")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("editor-receipt","project","packet","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    o=prior.targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ACTIVE_KEYS_ANDROID "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_ACTIVE_KEYS_ANDROID","OBSERVED_ACTIVE_KEYS_ANDROID") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_grid_exact_and_signed_zero(self):
        a=struct.pack("<5f",1.,2.,3.,4.,0.)*N
        b=a[:16]+struct.pack("<f",-0.)+a[20:]
        self.assertTrue(contrast(a,a)["all_sample_bits_exact"])
        q=contrast(a,b);self.assertEqual(q["gradient_bit_exact"],N);self.assertEqual(q["curve_bit_exact"],N-1);self.assertEqual(q["curve_numeric_equal"],N)
    def test_exact_graphics_config(self):
        s=configure_graphics("PlayerSettings.colorSpace=ColorSpace.Linear;")
        self.assertIn("SetMobileMTRendering(BuildTargetGroup.Android,false)",s)
        self.assertIn("PlayerSettings.graphicsJobs=false",s)
        with self.assertRaises(Exception):configure_graphics(s)
    def test_guest_failure_redaction(self):
        q=guest_diagnostics(dict(run_id="run",status="INCONCLUSIVE",phase="single_threaded",
            failure_category="InvalidOperationException",graphics_multi_threaded=True,gradient_samples=0,grid_a="private"),"run")
        self.assertTrue(q["run_identity_matches"])
        self.assertEqual(q["guest_phase"],"single_threaded")
        self.assertTrue(q["graphics_multi_threaded"])
        self.assertNotIn("private",json.dumps(q))
        q=guest_diagnostics(dict(phase="/private/path",failure_category="secret",curve_samples=100),"run")
        self.assertEqual(q["guest_phase"],"unknown");self.assertEqual(q["guest_error"],"other")
        self.assertIsNone(q["curve_samples"])
    def test_reject_nonfinite_and_extent(self):
        for b in (b"",struct.pack("<5f",1.,2.,3.,4.,float("nan"))*N):
            with self.assertRaises(Exception):grid(b)
if __name__=="__main__":raise SystemExit(main())
