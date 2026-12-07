"""Replay selected Gradient/AnimationCurve at exact source-saved time candidates.
Private source values and engine samples never enter the aggregate receipt.
Both possible lifecycle writer operands are retained; runtime choice is unknown.
"""
import argparse,contextlib,hashlib,json,math,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_return_time_dependency as dep
from tools.white_mesh_batch import wm01_skybox_color_native_replay as native

inputs=dep.inputs
saved=dep.saved
keys=native.keys
source=keys.source
need=dep.need
ROOT=native.ROOT

def history():
    dep.history();n=native.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47900158406.json").read_text())
    q=r["observation"]
    need(r["run_id"]==47900158406 and r["job_id"]==146912643007
        and r["head_sha"]=="7e4ea2ec507e0fd8919e1f103bc904cd5fffaaf5" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SAVED_RETURN_TIME_DEPENDENCY"
        and q["exact_saved_return_time_dependencies"]==4 and q["transform_dependent_rows"]==0
        and q["rows_with_nested_candidates"]==2)
    return q,n

def digest(b):return hashlib.sha256(b).hexdigest()
def check_equal(a,b):
    c=Counter();native.same_members(a,b,c);need(native.matched(c))
def dump(p,obj):
    native.private_write(p,json.dumps(obj,allow_nan=False,separators=(",",":")))

def choose(plan,selectors,paths,raw,run):
    indices={}
    for label in ("C_gradient_array","B_curve_array"):
        v=selectors[label];need(len(v)==2 and v[0]==v[1] and type(v[0]) is int and 0<=v[0]<3)
        kind,i=plan[label][1][v[0]]
        need(kind=="array" and type(i) is int and 0<=i<3)
        indices[label]=i
    need(len(paths)==2 and len(raw)==2)
    rows=[]
    for path,divisor in paths:
        matches=[v for p,v in raw if p==path];need(len(matches)==1)
        t=matches[0];n,q=inputs.arithmetic(t,divisor)
        need(q["normalized_finite"] and q["normalized_unit_interval"] and q["raw_unit_interval"])
        rows.append(dict(gradient_index=indices["C_gradient_array"],curve_index=indices["B_curve_array"],
                         gradient_time=n,curve_time=t))
    return dict(run_id=run,rows=rows)

def stage(a,o):
    expected,expected_keys=history()
    box={};selectors={};raw=[];arrays={};counts=Counter()
    old_plan=saved.private_plan;old_scalar=saved.scalar_path;old_time=inputs.private_time_plan
    old_read=inputs.read_saved_float;old_terminal=source.terminal
    def plan(*args):
        p=old_plan(*args)
        if "plan" in box:need(box["plan"]==p)
        else:box["plan"]=p
        return p
    def scalar(node,x,y,fields):
        v,state=old_scalar(node,x,y,fields)
        label=[k for k,(p,_) in box["plan"].items() if p[1:]==fields]
        need(len(label)==1 and state=="exact_saved_int32")
        selectors.setdefault(label[0],[]).append(v)
        return v,state
    def paths(*args):
        p=old_time(*args);need("paths" not in box);box["paths"]=p;return p
    def read(resolver,obj,node,x,y,identity,path):
        v,q=old_read(resolver,obj,node,x,y,identity,path)
        if v is not None:
            need(obj.byte_size==6604 and q["state"]=="exact_saved_finite_float32")
            raw.append((path,v))
        return v,q
    def terminal(node,values,list_path):
        q=old_terminal(node,values,list_path)
        if q["state"]!="exact_prefix_native_value_candidate" or list_path:return q
        kind=q["terminal_category"];need(kind in keys.KINDS and len(values)==1)
        if "catalog" not in box:
            box["catalog"],summary=keys.schema.templates(keys.VERSION)
            need(summary["template_shapes"]=={"AnimationCurve":3,"Gradient":1,"Keyframe":3})
        label="C_gradient_array" if kind=="gradient" else "B_curve_array"
        inds=[i for k,i in box["plan"][label][1] if k=="array"]
        row=keys.classify(kind,source.array_element(node),values[0],box["catalog"],inds)
        expected_row=next(x for x in expected_keys["native_arrays"] if x["native_category"]==kind)
        need(row=={k:v for k,v in expected_row.items() if k!="matching_references"})
        if kind in arrays:check_equal(arrays[kind],values[0])
        else:arrays[kind]=values[0]
        counts[kind]+=1
        return q
    saved.private_plan=plan;saved.scalar_path=scalar;inputs.private_time_plan=paths
    inputs.read_saved_float=read;source.terminal=terminal
    try:q=dep.targets.report_seed();dep.verify(a,q)
    finally:
        saved.private_plan=old_plan;saved.scalar_path=old_scalar;inputs.private_time_plan=old_time
        inputs.read_saved_float=old_read;source.terminal=old_terminal
    o["phase"]="source_receipt_and_schema"
    need(q==expected and counts==Counter(gradient=2,animation_curve=2) and set(arrays)==set(keys.KINDS))
    packet=choose(box["plan"],selectors,box["paths"],raw,a.run_id)
    original=dict(gradients=arrays["gradient"],curves=arrays["animation_curve"])
    cal=json.loads((ROOT/"native-keys-authored-modes.json").read_text())
    need(cal["run_id"]==a.run_id and (ROOT/"native-keys-template-run-id").read_text().strip()==a.run_id)
    census=Counter();projected=native.project_active(original,cal,census)
    dump(ROOT/"native-keys-input.json",original)
    dump(ROOT/"native-keys-adapted.json",projected)
    native.private_write(ROOT/"native-keys-run-id",a.run_id+"\n")
    native.private_write(ROOT/"native-keys-adapted.sha256",digest((ROOT/"native-keys-adapted.json").read_bytes())+"\n")
    packet["active_sha256"]=digest((ROOT/"native-keys-adapted.json").read_bytes())
    dump(ROOT/"saved-time-input-private.json",packet)
    native.private_write(ROOT/"saved-time-input-private.sha256",digest((ROOT/"saved-time-input-private.json").read_bytes())+"\n")
    box.clear();selectors.clear();raw.clear();arrays.clear()
    o.update(status="PREPARED_SAVED_TIME_EVALUATION",phase="prepared",source_receipt_reproduced=True,
        source_key_schema_reproduced=True,source_candidate_rows=2,unavailable_root_rows=2,
        active_projection_census=dict(census),actual_time_inputs_verified=False)

EDITOR_CODE=r'''
    [Serializable] sealed class SavedRow { public int gradient_index,curve_index; public float gradient_time,curve_time; }
    [Serializable] sealed class SavedPacket { public string run_id,active_sha256; public SavedRow[] rows; }
    [Serializable] sealed class SavedResult { public string run_id,active_sha256,time_sha256,packet_readback; public int rows; public bool repeated_exact; }
    static void SavedEvaluate(string root,string run,string activeSha,Wm01NativeKeyHolder a,Wm01NativeKeyHolder b){
        var bytes=File.ReadAllBytes(Path.Combine(root,"saved-time-input-private.json"));
        Need(bytes.Length>0&&bytes.Length<=16384);
        string hash;using(var sha=SHA256.Create())hash=BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
        Need(hash==File.ReadAllText(Path.Combine(root,"saved-time-input-private.sha256")).Trim());
        var p=JsonUtility.FromJson<SavedPacket>(Encoding.UTF8.GetString(bytes));
        Need(p!=null&&p.run_id==run&&p.active_sha256==activeSha&&p.rows!=null&&p.rows.Length==2);
        var samples=new float[10];int k=0;
        foreach(var row in p.rows){
            Need(row.gradient_index>=0&&row.gradient_index<3&&row.curve_index>=0&&row.curve_index<3&&
                Finite(row.gradient_time)&&row.gradient_time>=0f&&row.gradient_time<=1f&&
                Finite(row.curve_time)&&row.curve_time>=0f&&row.curve_time<=1f);
            var g=a.gradients[row.gradient_index];var h=b.gradients[row.gradient_index];
            var c=a.curves[row.curve_index];var d=b.curves[row.curve_index];
            Color x=g.Evaluate(row.gradient_time);float y=c.Evaluate(row.curve_time);
            Need(Finite(x)&&Finite(y)&&Same(x,h.Evaluate(row.gradient_time))&&Same(x,g.Evaluate(row.gradient_time))&&
                Same(y,d.Evaluate(row.curve_time))&&Same(y,c.Evaluate(row.curve_time)));
            samples[k++]=x.r;samples[k++]=x.g;samples[k++]=x.b;samples[k++]=x.a;samples[k++]=y;
        }
        Need(k==10&&BitConverter.IsLittleEndian);
        var raw=new byte[40];Buffer.BlockCopy(samples,0,raw,0,raw.Length);
        File.WriteAllBytes(Path.Combine(root,"saved-time-samples-private.bytes"),raw);
        File.WriteAllText(Path.Combine(root,"saved-time-result-private.json"),JsonUtility.ToJson(new SavedResult{
            run_id=run,active_sha256=activeSha,time_sha256=hash,packet_readback=JsonUtility.ToJson(p),rows=2,repeated_exact=true}));
    }
'''
def patch_editor(s):
    start='            r.phase="evaluate_grid";'
    end='            UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);'
    need(s.count(start)==1)
    i=s.index(start);j=s.index(end,i)
    s=s[:i]+'            r.phase="saved_time_evaluate";SavedEvaluate(root,run,r.input_sha256,a,b);\n'+s[j:]
    marker='    public static void Run(){'
    need(s.count(marker)==1 and "static void SavedEvaluate(" not in s)
    return s.replace(marker,EDITOR_CODE+"\n"+marker)

def verify(a,o):
    history()
    p=json.loads(a.out.read_text());need(p["status"]=="PREPARED_SAVED_TIME_EVALUATION" and p["source_receipt_reproduced"] and p["source_key_schema_reproduced"])
    o["phase"]="editor_guard"
    need((ROOT/"editor-output-private").read_text().strip()==a.run_id and (ROOT/"editor-exit-code").read_text().strip()=="0")
    r=json.loads((ROOT/"native-keys-engine-receipt.json").read_text())
    need(r["run_id"]==a.run_id and r["unity_version"]=="2021.3.45f2" and all(r[k] for k in native.ENGINE_FLAGS))
    original=json.loads((ROOT/"native-keys-input.json").read_text())
    cal=json.loads((ROOT/"native-keys-authored-modes.json").read_text());need(cal["run_id"]==a.run_id)
    census=Counter();active=native.project_active(original,cal,census)
    raw=(ROOT/"native-keys-adapted.json").read_bytes();active_sha=digest(raw)
    need(active_sha==r["input_sha256"]==(ROOT/"native-keys-adapted.sha256").read_text().strip())
    check_equal(active,json.loads(raw));need(dict(census)==p["active_projection_census"])
    readback=native.compare_objects(active,*[json.loads((ROOT/("native-keys-roundtrip-"+k+".json")).read_text()) for k in ("a","b")])
    need(all(v["all_source_members_exact"] for v in readback.values()))
    o["phase"]="saved_time_readback"
    raw=(ROOT/"saved-time-input-private.json").read_bytes();packet=json.loads(raw)
    res=json.loads((ROOT/"saved-time-result-private.json").read_text())
    need(res["run_id"]==packet["run_id"]==a.run_id and res["active_sha256"]==packet["active_sha256"]==active_sha
        and res["time_sha256"]==digest(raw)==(ROOT/"saved-time-input-private.sha256").read_text().strip()
        and res["rows"]==2 and res["repeated_exact"] is True)
    check_equal(packet,json.loads(res["packet_readback"]))
    samples=(ROOT/"saved-time-samples-private.bytes").read_bytes();need(len(samples)==40)
    a1,b1=struct.unpack("<5f",samples[:20]),struct.unpack("<5f",samples[20:])
    need(all(math.isfinite(v) for v in a1+b1))
    o.update(status="OBSERVED_SAVED_TIME_EDITOR_EVALUATION",phase="complete",measurement_complete=True,
        source_candidate_rows=2,gradient_samples=2,curve_samples=2,finite_float_lanes=10,
        exact_candidate_input_readback=True,active_source_keys_exact=True,independent_repeat_exact=True,
        gradient_results_equal=samples[:16]==samples[20:36],curve_results_equal=samples[16:20]==samples[36:40],
        actual_time_inputs_verified=False,actual_branch_selection_verified=False,original_scene_selected=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,
        original_scene_repair_verified=False,actual_android_player=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","stage","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","editor"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.editor.write_text(patch_editor(a.editor.read_text()));return 0
    o=dep.targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_TIME_EDITOR "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SAVED_TIME_EVALUATION","OBSERVED_SAVED_TIME_EDITOR_EVALUATION") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_case_and_writer_pair(self):
        p={"C_gradient_array":([], (("array",2),("array",0),("array",1),("fallback",None))),
           "B_curve_array":([], (("array",1),("array",2),("array",0),("fallback",None)))}
        v={k:[1,1] for k in p}
        q=choose(p,v,[("a",2.),("b",4.)],[("b",.5),("a",.25)],"run")
        self.assertEqual(q["rows"],[dict(gradient_index=0,curve_index=2,gradient_time=.125,curve_time=.25),
                                    dict(gradient_index=0,curve_index=2,gradient_time=.125,curve_time=.5)])
        v["C_gradient_array"]=[1,2]
        with self.assertRaises(Exception):choose(p,v,[("a",2.),("b",4.)],[("a",.25),("b",.5)],"run")
    def test_patch_guard(self):
        s='    public static void Run(){\n            r.phase="evaluate_grid";old();\n            UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);\n}'
        q=patch_editor(s);self.assertNotIn("old();",q);self.assertIn("SavedEvaluate(root,run,r.input_sha256,a,b);",q)
        with self.assertRaises(Exception):patch_editor(q)
    def test_f32_readback(self):
        check_equal({"v":.5},{"v":.5})
        with self.assertRaises(Exception):check_equal({"v":-0.},{"v":0.})

if __name__=="__main__":raise SystemExit(main())
