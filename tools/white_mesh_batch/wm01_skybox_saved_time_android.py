"""Same-run exact source-saved time evaluation in an Android Vulkan player.

Carry only the independently verified editor packet into disposable player
resources. Compare exact candidate inputs, active key readback, all ten
float32 sample lanes and clean process exit; publish aggregate results only.
No original class execution or GPU raster admission.
"""
import argparse,base64,contextlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_time_editor as editor
from tools.white_mesh_batch import wm01_skybox_active_keys_android as active

need=editor.need
ROOT=editor.ROOT
native=editor.native
sha=editor.digest
N=2
def history():
    editor.history();active.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47903799923.json").read_text());q=r["observation"]
    need(r["run_id"]==47903799923 and r["job_id"]==146923251816
        and r["head_sha"]=="609a1cf0ba997b68e4ed4b7d469c8e52df9a1111" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SAVED_TIME_EDITOR_EVALUATION" and q["source_candidate_rows"]==2
        and q["gradient_samples"]==q["curve_samples"]==2 and q["finite_float_lanes"]==10
        and q["exact_candidate_input_readback"] and q["active_source_keys_exact"]
        and q["independent_repeat_exact"] and q["gradient_results_equal"] and q["curve_results_equal"]
        and not q["actual_time_inputs_verified"] and not q["actual_android_player"])
    return q

def samples(raw):
    need(type(raw) is bytes and len(raw)==N*20)
    v=[struct.unpack_from("<5f",raw,i*20) for i in range(N)]
    need(all(math.isfinite(x) for r in v for x in r))
    return v

def compare(a,b):
    x,y=samples(a),samples(b)
    return dict(gradient_samples=N,curve_samples=N,finite_float_lanes=N*5,
        gradient_bit_exact=sum(a[i*20:i*20+16]==b[i*20:i*20+16] for i in range(N)),
        curve_bit_exact=sum(a[i*20+16:i*20+20]==b[i*20+16:i*20+20] for i in range(N)),
        gradient_numeric_equal=sum(u[:4]==v[:4] for u,v in zip(x,y)),
        curve_numeric_equal=sum(u[4]==v[4] for u,v in zip(x,y)),all_sample_bits_exact=a==b)

def validate_time(p,run,active_sha):
    need(set(p)=={"run_id","active_sha256","rows"} and p["run_id"]==run and p["active_sha256"]==active_sha and len(p["rows"])==N)
    for r in p["rows"]:
        need(set(r)=={"gradient_index","curve_index","gradient_time","curve_time"})
        for k in ("gradient_index","curve_index"):need(type(r[k]) is int and 0<=r[k]<3)
        for k in ("gradient_time","curve_time"):need(type(r[k]) in (float,int) and 0<=r[k]<=1 and math.isfinite(r[k]))
    need(p["rows"][0]["gradient_index"]==p["rows"][1]["gradient_index"]
        and p["rows"][0]["curve_index"]==p["rows"][1]["curve_index"])

GUEST_CODE=r'''
    [Serializable] sealed class SavedRow { public int gradient_index,curve_index; public float gradient_time,curve_time; }
    [Serializable] sealed class SavedPacket { public string run_id,active_sha256; public SavedRow[] rows; }
    static byte[] SavedSamples(Wm01NativeKeyHolder h,SavedPacket p){
        Need(p.rows!=null&&p.rows.Length==2);
        var values=new float[10];int j=0;
        foreach(var r in p.rows){
            Need(r.gradient_index>=0&&r.gradient_index<3&&r.curve_index>=0&&r.curve_index<3&&
                Finite(r.gradient_time)&&r.gradient_time>=0f&&r.gradient_time<=1f&&
                Finite(r.curve_time)&&r.curve_time>=0f&&r.curve_time<=1f);
            Color c=h.gradients[r.gradient_index].Evaluate(r.gradient_time);
            float f=h.curves[r.curve_index].Evaluate(r.curve_time);
            Need(Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a)&&Finite(f));
            values[j++]=c.r;values[j++]=c.g;values[j++]=c.b;values[j++]=c.a;values[j++]=f;
        }
        Need(j==values.Length&&BitConverter.IsLittleEndian);
        var raw=new byte[values.Length*4];Buffer.BlockCopy(values,0,raw,0,raw.Length);return raw;
    }
'''
def patch_guest(s):
    def one(old,new):
        nonlocal s
        need(s.count(old)==1);s=s.replace(old,new)
    one("grid_a,grid_b,grid_repeat;", "grid_a,grid_b,grid_repeat,time_sha256,time_readback;")
    start="    static byte[] Grid(Wm01NativeKeyHolder h){"
    end="    IEnumerator Start(){"
    need(s.count(start)==1 and s.count(end)==1)
    i=s.index(start);j=s.index(end,i)
    s=s[:i]+GUEST_CODE+"\n"+s[j:]
    one('r.phase="evaluate";var g=Grid(a);var w=Grid(c);var repeat=Grid(a);',
        'r.phase="evaluate";var time=Resources.Load<TextAsset>("Wm01SavedTimes");Need(time!=null&&time.bytes.Length>0&&time.bytes.Length<=16384);\n'
        '            r.time_sha256=Hash(time.bytes);var t=JsonUtility.FromJson<SavedPacket>(time.text);\n'
        '            Need(t!=null&&t.run_id==r.run_id&&t.active_sha256==r.input_sha256);r.time_readback=JsonUtility.ToJson(t);\n'
        '            var g=SavedSamples(a,t);var w=SavedSamples(c,t);var repeat=SavedSamples(a,t);')
    one("r.gradient_samples=51;r.curve_samples=51;", "r.gradient_samples=2;r.curve_samples=2;")
    return s

def patch_transport(s):
    old='r["gradient_samples"]==r["curve_samples"]==51'
    need(s.count(old)==1)
    return s.replace(old,'r["gradient_samples"]==r["curve_samples"]==2')

def stage(a,o):
    expected=history()
    e=json.loads(a.editor_receipt.read_text())
    need(e==expected)
    need((ROOT/"native-keys-run-id").read_text().strip()==a.run_id)
    active_raw=(ROOT/"native-keys-adapted.json").read_bytes()
    time_raw=(ROOT/"saved-time-input-private.json").read_bytes()
    ref=(ROOT/"saved-time-samples-private.bytes").read_bytes();samples(ref)
    active_sha=sha(active_raw);time_sha=sha(time_raw)
    need(active_sha==(ROOT/"native-keys-adapted.sha256").read_text().strip()
         and time_sha==(ROOT/"saved-time-input-private.sha256").read_text().strip())
    p=json.loads(time_raw);validate_time(p,a.run_id,active_sha)
    r=json.loads((ROOT/"saved-time-result-private.json").read_text())
    need(r["run_id"]==a.run_id and r["active_sha256"]==active_sha and r["time_sha256"]==time_sha
         and r["rows"]==N and r["repeated_exact"] is True)
    editor.check_equal(p,json.loads(r["packet_readback"]))
    res=a.project/"Assets/Resources";need(res.is_dir())
    for name,raw in (("Wm01ActiveKeys.json",active_raw),("Wm01SavedTimes.json",time_raw)):
        d=res/name;need(not d.exists());d.write_bytes(raw);d.chmod(0o600)
    builder=a.project/"Assets/Editor/Wm01RuntimePlayerBuild.cs"
    builder.write_text(active.configure_graphics(builder.read_text()))
    src=a.project/"Assets/Wm01AndroidNativeRuntime.cs"
    src.write_text(patch_guest(src.read_text()))
    a.transport.write_text(patch_transport(a.transport.read_text()))
    need(not a.packet.exists())
    a.packet.write_text(json.dumps(dict(run_id=a.run_id,active_sha256=active_sha,time_sha256=time_sha,
        active_packet=json.loads(active_raw),time_packet=p,editor_samples=base64.b64encode(ref).decode()))+"\n")
    a.packet.chmod(0o600)
    o.update(status="PREPARED_SAVED_TIME_ANDROID",phase="complete",same_run_editor_receipt_exact=True,
        source_candidate_rows=N,source_active_keys_exact=True,single_threaded_mobile_rendering_requested=True,
        graphics_jobs_disabled_requested=True)

def verify(a,o):
    history();o["phase"]="guest_receipt"
    p=json.loads(a.packet.read_text());need(p["run_id"]==a.run_id)
    f=active.read_tar(a.guest/"baseline.tar")
    need(set(f)=={"receipt.json"} and f["receipt.json"]==(a.guest/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"])
    o["guest_diagnostics"]=active.guest_diagnostics(r,a.run_id)
    o["phase"]="guest_environment_gate"
    need(r["run_id"]==a.run_id and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan"
        and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe"
        and r["android_player"] is True and r["linear"] is True and r["graphics_multi_threaded"] is False
        and r["boot_resource_loaded"] is True and r["boot_identity_checked"] is True
        and r["independent_construction"] is True and r["input_sha256"]==p["active_sha256"]
        and r["time_sha256"]==p["time_sha256"] and r["gradient_samples"]==r["curve_samples"]==N
        and r["explicit_draw_count"]==r["authored_gpu_resource_count"]==0)
    o["phase"]="guest_active_and_time_readback"
    q=native.compare_objects(p["active_packet"],json.loads(r["active_readback_a"]),json.loads(r["active_readback_b"]))
    o["active_key_readback"]=q;need(all(x["all_source_members_exact"] for x in q.values()))
    times=json.loads(r["time_readback"]);validate_time(times,a.run_id,p["active_sha256"])
    editor.check_equal(p["time_packet"],times)
    o["phase"]="compare_same_run_samples"
    a1,b1,c1=[base64.b64decode(r[k],validate=True) for k in ("grid_a","grid_b","grid_repeat")]
    need(a1==b1==c1)
    ref=base64.b64decode(p["editor_samples"],validate=True)
    result=compare(ref,a1);o["editor_android_samples"]=result
    need(result["all_sample_bits_exact"] and a.outcome=="success")
    o.update(status="OBSERVED_SAVED_TIME_ANDROID",phase="complete",measurement_complete=True,
        source_candidate_rows=N,actual_android_vulkan_player=True,source_active_keys_exact=True,
        exact_candidate_input_readback=True,independent_android_evaluation_repeat_exact=True,
        editor_android_saved_time_evaluation_exact=True,gradient_results_equal=a1[:16]==a1[20:36],
        curve_results_equal=a1[16:20]==a1[36:40],clean_exit=True,full_native_state_verified=False,
        actual_time_inputs_verified=False,actual_branch_selection_verified=False,original_scene_selected=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,
        original_scene_repair_verified=False,source_shader_raster_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("editor-receipt","project","packet","guest","out","transport"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    o=editor.dep.targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_TIME_ANDROID "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SAVED_TIME_ANDROID","OBSERVED_SAVED_TIME_ANDROID") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_samples_signed_zero_and_extent(self):
        a=struct.pack("<5f",1.,2.,3.,4.,0.)*2;b=a[:16]+struct.pack("<f",-0.)+a[20:]
        self.assertTrue(compare(a,a)["all_sample_bits_exact"])
        q=compare(a,b);self.assertEqual(q["gradient_bit_exact"],2);self.assertEqual(q["curve_bit_exact"],1)
        self.assertEqual(q["curve_numeric_equal"],2)
        with self.assertRaises(Exception):samples(a+b)
        with self.assertRaises(Exception):samples(struct.pack("<5f",1.,2.,3.,4.,float("nan"))*2)
    def test_real_guest_and_transport_patches(self):
        d=Path("tools/white_mesh_batch")
        q=patch_guest((d/"Wm01SkyboxActiveKeyAndroid.cs").read_text())
        self.assertNotIn("Grid(a)",q);self.assertIn("SavedSamples(a,t)",q)
        self.assertIn("r.gradient_samples=2;r.curve_samples=2;",q)
        with self.assertRaises(Exception):patch_guest(q)
        s=patch_transport((d/"wm01_skybox_active_keys_transport.sh").read_text())
        self.assertIn('r["gradient_samples"]==r["curve_samples"]==2',s)
        with self.assertRaises(Exception):patch_transport(s)
    def test_private_packet_binding(self):
        r=dict(gradient_index=1,curve_index=0,gradient_time=.2,curve_time=.3)
        p=dict(run_id="run",active_sha256="sha",rows=[r,dict(r)])
        validate_time(p,"run","sha")
        with self.assertRaises(Exception):validate_time(p,"run","wrong")
        p["rows"][1]["curve_index"]=2
        with self.assertRaises(Exception):validate_time(p,"run","sha")

if __name__=="__main__":raise SystemExit(main())
