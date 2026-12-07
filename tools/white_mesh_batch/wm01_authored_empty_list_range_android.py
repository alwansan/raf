"""Source-free Unity integer Range and empty generic-list index control.

Run identical authored C# in the pinned editor and disposable Android
Vulkan/IL2CPP diagnostic. No original managed assemblies or game assets.
Only aggregate control outcomes are published; no production repair claim.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_active_keys_android as active
need=active.need

def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47921671861.json").read_text());q=r["observation"]
    need(r["run_id"]==47921671861 and r["job_id"]==146986059424 and r["conclusion"]=="success"
        and r["head_sha"]=="808cdcaa79c89362d4210a7c231f11949674cc46" and q["status"]=="OBSERVED_COLOR_RANGE_LOCAL_FLOW")
    p=q["range_local_provenance"]
    need(p["range_operands"]["count_operand_position"]=="maximum" and p["range_operands"]["other_operand_shape"]=="literal_zero"
        and p["exclusive_range_direct_index_stores"]==1 and p["reaching_definition_counts"]=={"exclusive_range":7})
    r=json.loads(Path("clients/WHITE_MESH/actual-47919523328.json").read_text())
    need(r["run_id"]==47919523328 and r["run_attempt"]==2 and r["conclusion"]=="success"
        and r["observation"]["curve_comparison"]["bit_equal_count"]==0)
    return q

CODE=r'''
    [Serializable] public sealed class RangeControl {
        public int trials,empty_zero,empty_index_argument_out_of_range,empty_index_other_exception,empty_index_success;
        public int singleton_zero,singleton_index_success,nonempty_in_bounds,nonempty_index_success,nonempty_distinct_indices;
        public bool repeat_exact,random_state_restored;
    }
    static RangeControl RangeOnce(){
        var q=new RangeControl{trials=64};
        var empty=new System.Collections.Generic.List<AnimationCurve>();
        var single=new System.Collections.Generic.List<AnimationCurve>{AnimationCurve.Linear(0f,0f,1f,1f)};
        var three=new System.Collections.Generic.List<AnimationCurve>{AnimationCurve.Linear(0f,0f,1f,1f),AnimationCurve.Linear(0f,1f,1f,2f),AnimationCurve.Linear(0f,2f,1f,3f)};
        var seen=new System.Collections.Generic.HashSet<int>();
        for(int i=0;i<q.trials;i++){
            int idx=UnityEngine.Random.Range(0,empty.Count);
            if(idx==0)q.empty_zero++;
            try{var unused=empty[idx];q.empty_index_success++;}catch(ArgumentOutOfRangeException){q.empty_index_argument_out_of_range++;}catch(Exception){q.empty_index_other_exception++;}
            idx=UnityEngine.Random.Range(0,single.Count);
            if(idx==0)q.singleton_zero++;
            if(idx>=0&&idx<single.Count&&Finite(single[idx].Evaluate(.5f)))q.singleton_index_success++;
            idx=UnityEngine.Random.Range(0,three.Count);
            if(idx>=0&&idx<three.Count){q.nonempty_in_bounds++;seen.Add(idx);if(Finite(three[idx].Evaluate(.5f)))q.nonempty_index_success++;}
        }
        q.nonempty_distinct_indices=seen.Count;return q;
    }
    public static RangeControl RunRangeControl(){
        var state=UnityEngine.Random.state;
        try{
            UnityEngine.Random.InitState(142857);var a=RangeOnce();
            UnityEngine.Random.InitState(142857);var b=RangeOnce();
            a.repeat_exact=JsonUtility.ToJson(a)==JsonUtility.ToJson(b);
            UnityEngine.Random.state=state;a.random_state_restored=JsonUtility.ToJson(UnityEngine.Random.state)==JsonUtility.ToJson(state);
            return a;
        }finally{UnityEngine.Random.state=state;}
    }
'''
def patch_guest(s):
    old="grid_a,grid_b,grid_repeat;"
    need(s.count(old)==1);s=s.replace(old,"grid_a,grid_b,grid_repeat; public RangeControl range_control;")
    i=s.index("    [Serializable] sealed class ColorKeyRow");j=s.index("    IEnumerator Start(){",i)
    s=s[:i]+CODE+"\n"+s[j:]
    i=s.index('            r.phase="active_resource";');j=s.index('r.status="OBSERVED";r.phase="complete";',i)
    s=s[:i]+'            r.phase="evaluate";r.range_control=RunRangeControl();r.independent_construction=r.range_control.repeat_exact;\n            '+s[j:]
    return s

def patch_builder(s):
    s=active.configure_graphics(s)
    marker='     r.phase="build";string apk=Path.Combine(output,"diagnostic.apk");'
    need(s.count(marker)==1)
    return s.replace(marker,'     File.WriteAllText(Path.Combine(output,"range-control-editor.json"),JsonUtility.ToJson(Wm01AndroidNativeRuntime.RunRangeControl()));\n'+marker)

def patch_transport(s):
    old='assert r["independent_construction"] is True and r["gradient_samples"]==r["curve_samples"]==51'
    need(s.count(old)==1)
    return s.replace(old,'assert r["independent_construction"] is True and isinstance(r["range_control"],dict) and r["range_control"]["trials"]==64')

def stage(a):
    history()
    p=a.project/"Assets/Wm01AndroidNativeRuntime.cs";p.write_text(patch_guest(p.read_text()))
    p=a.project/"Assets/Editor/Wm01RuntimePlayerBuild.cs";p.write_text(patch_builder(p.read_text()))
    a.transport.write_text(patch_transport(a.transport.read_text()))

def validate(v):
    counts=("trials","empty_zero","empty_index_argument_out_of_range","empty_index_other_exception","empty_index_success",
        "singleton_zero","singleton_index_success","nonempty_in_bounds","nonempty_index_success","nonempty_distinct_indices")
    need(set(v)==set(counts)|{"repeat_exact","random_state_restored"} and all(type(v[k]) is int for k in counts))
    need(v["trials"]==64 and all(0<=v[k]<=64 for k in counts[1:]) and 1<=v["nonempty_distinct_indices"]<=3)
    need(v["empty_index_argument_out_of_range"]+v["empty_index_other_exception"]+v["empty_index_success"]==64)
    need(v["singleton_zero"]==v["singleton_index_success"]==v["nonempty_in_bounds"]==v["nonempty_index_success"]==64)
    need(v["repeat_exact"] is True and v["random_state_restored"] is True)
    return v

def verify(a,o):
    history()
    o["phase"]="guest_receipt"
    f=active.read_tar(a.guest/"baseline.tar")
    need(set(f)=={"receipt.json"} and f["receipt.json"]==(a.guest/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"]);o["guest_diagnostics"]=active.guest_diagnostics(r,a.run_id)
    need(r["run_id"]==a.run_id and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan"
        and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe"
        and r["android_player"] is True and r["linear"] is True and r["graphics_multi_threaded"] is False
        and r["boot_resource_loaded"] is True and r["boot_identity_checked"] is True and r["independent_construction"] is True
        and r["explicit_draw_count"]==r["authored_gpu_resource_count"]==0 and a.outcome=="success")
    o["phase"]="compare_authored_control"
    e=validate(json.loads(a.editor_receipt.read_text()));g=validate(r["range_control"])
    o.update(status="OBSERVED_AUTHORED_EMPTY_LIST_RANGE_ANDROID",phase="complete",measurement_complete=True,
        authored_control_only=True,actual_android_vulkan_player=True,clean_exit=True,editor=e,android=g,
        empty_case_equal=all(e[k]==g[k] for k in ("empty_zero","empty_index_argument_out_of_range","empty_index_other_exception","empty_index_success")),
        actual_collection_empty_verified=False,actual_original_exception_verified=False,original_managed_execution_verified=False,
        original_runtime_numeric_value_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("project","transport","editor-receipt","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="stage":stage(a);return 0
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_AUTHORED_EMPTY_LIST_RANGE_ANDROID "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_AUTHORED_EMPTY_LIST_RANGE_ANDROID" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_patches(self):
        d=Path("tools/white_mesh_batch")
        g=patch_guest((d/"Wm01SkyboxActiveKeyAndroid.cs").read_text())
        self.assertNotIn("Wm01ActiveKeys",g);self.assertIn("r.range_control=RunRangeControl()",g)
        self.assertIn("range-control-editor.json",patch_builder((d/"Wm01RuntimePlayerBuild.cs").read_text()))
        self.assertIn('r["range_control"]["trials"]==64',patch_transport((d/"wm01_skybox_active_keys_transport.sh").read_text()))
    def test_validation(self):
        q=dict(trials=64,empty_zero=64,empty_index_argument_out_of_range=64,empty_index_other_exception=0,
            empty_index_success=0,singleton_zero=64,singleton_index_success=64,nonempty_in_bounds=64,
            nonempty_index_success=64,nonempty_distinct_indices=3,repeat_exact=True,random_state_restored=True)
        self.assertEqual(validate(q),q)
        with self.assertRaises(Exception):validate(dict(q,empty_index_success=1))
if __name__=="__main__":raise SystemExit(main())
