"""Authenticate native source keys, then verify private Unity editor replay.

Unity native JSON overwrite is a candidate, never silently translate fields
or use guessed defaults. Compare source members (including inactive slots)
with both reserialized engine objects before admitting evaluation counts.
No original values, identifiers, raw editor logs or source hashes published.
"""
import argparse,contextlib,json,math,os,struct,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_skybox_color_native_keys as keys

need=keys.need
targets=keys.targets
source=keys.source
ROOT=Path("wm01-skybox-private")

def history():
    keys.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47682438520.json").read_text());q=r["observation"]
    need(r["run_id"]==47682438520 and r["job_id"]==146186383568 and r["head_sha"]=="50b9b61c674836c274377f39f446be6c02d3130e"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_COLOR_NATIVE_KEYS"
        and q["semantic_key_schema_verified"] and q["literal_return_indices_all_in_bounds"])
    need([[x["color_keys"] for x in q["native_arrays"][0]["element_census"]],
          [x["alpha_keys"] for x in q["native_arrays"][0]["element_census"]],
          [x["curve_keys"] for x in q["native_arrays"][1]["element_census"]]]==[[6,3,2],[2,2,2],[6,2,2]])
    return q

def private_write(path,s):
    need(path.parent==ROOT and not path.exists())
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:f.write(s)

def stage(a,o):
    expected=history();box={};old=source.terminal
    def terminal(node,values,list_path):
        q=old(node,values,list_path)
        if q["state"]=="exact_prefix_native_value_candidate" and not list_path:
            kind=q["terminal_category"];need(kind in keys.KINDS and len(values)==1)
            if kind in box:need(box[kind]==values[0])
            else:box[kind]=values[0]
        return q
    source.terminal=terminal
    try:q=targets.report_seed();keys.verify(a,q)
    finally:source.terminal=old
    need(q==expected and set(box)==set(keys.KINDS))
    need(ROOT.is_dir() and len(box["gradient"])==len(box["animation_curve"])==3)
    packet=dict(gradients=box["gradient"],curves=box["animation_curve"])
    private_write(ROOT/"native-keys-input.json",json.dumps(packet,allow_nan=False,separators=(",",":")))
    private_write(ROOT/"native-keys-run-id",a.run_id+"\n")
    box.clear()
    o.update(status="PREPARED_COLOR_NATIVE_REPLAY",phase="prepared",source_semantics_verified=True,
        original_source_owners_rehashed=True,original_managed_files_rehashed=True,original_engine_evaluation_verified=False)

def same_members(source_value,engine_value,c,depth=0):
    need(depth<=40)
    if isinstance(source_value,dict):
        if not isinstance(engine_value,dict):c["structural_mismatches"]+=1;return
        for k,v in source_value.items():
            if k not in engine_value:c["missing_members"]+=1
            else:same_members(v,engine_value[k],c,depth+1)
    elif isinstance(source_value,list):
        if not isinstance(engine_value,list) or len(source_value)!=len(engine_value):c["array_extent_mismatches"]+=1;return
        for a,b in zip(source_value,engine_value):same_members(a,b,c,depth+1)
    elif type(source_value) is float:
        c["float_members"]+=1
        try:
            exact=type(engine_value) in (int,float) and math.isfinite(engine_value) and struct.pack("<f",source_value)==struct.pack("<f",engine_value)
        except (ValueError,OverflowError,struct.error):exact=False
        c["float_mismatches"]+=not exact
    elif type(source_value) in (int,bool):
        c["integer_members"]+=1
        c["integer_mismatches"]+=type(engine_value) is not type(source_value) or engine_value!=source_value
    else:
        c["other_members"]+=1;c["other_mismatches"]+=type(engine_value) is not type(source_value) or engine_value!=source_value
    need(sum(c.values())<=100000)

def matched(c):
    return not any(v for k,v in c.items() if k.endswith(("_mismatches","_members")) and (k.endswith("_mismatches") or k=="missing_members"))

def verify(a,o):
    history();need(json.loads(a.out.read_text())["status"]=="PREPARED_COLOR_NATIVE_REPLAY")
    need((ROOT/"native-keys-run-id").read_text().strip()==a.run_id)
    need((ROOT/"editor-output-private").read_text().strip()==a.run_id and (ROOT/"editor-exit-code").read_text().strip()=="0")
    r=json.loads((ROOT/"native-keys-engine-receipt.json").read_text())
    need(r["run_id"]==a.run_id and r["unity_version"]=="2021.3.45f2")
    need(all(r[k] is True for k in ("private_guard","authored_roundtrip","authored_evaluation","original_objects_loaded","complete")))
    need(r["gradients"]==r["curves"]==3 and all(r[k]==51 for k in ("gradient_samples","curve_samples","finite_gradient_samples","finite_curve_samples","identical_gradient_samples","identical_curve_samples")))
    original=json.loads((ROOT/"native-keys-input.json").read_text())
    a1=json.loads((ROOT/"native-keys-roundtrip-a.json").read_text());b1=json.loads((ROOT/"native-keys-roundtrip-b.json").read_text())
    rows={}
    for k in ("gradients","curves"):
        c=Counter();d=Counter()
        same_members(original[k],a1.get(k),c);same_members(original[k],b1.get(k),d)
        need(c==d);rows[k]=dict(c,all_source_members_exact=matched(c))
    exact=all(x["all_source_members_exact"] for x in rows.values())
    o.update(status="OBSERVED_COLOR_NATIVE_REPLAY",phase="complete",measurement_complete=True,
        engine_authored_control_passed=True,engine_version="2021.3.45f2",android_target_editor=True,
        original_source_owners_rehashed=True,original_managed_files_rehashed=True,
        source_native_roundtrip=rows,engine_native_roundtrip_exact=exact,
        finite_gradient_samples=r["finite_gradient_samples"],finite_curve_samples=r["finite_curve_samples"],
        identical_gradient_samples=r["identical_gradient_samples"],identical_curve_samples=r["identical_curve_samples"],
        changed_gradient_intervals=r["changed_gradient_intervals"],changed_curve_intervals=r["changed_curve_intervals"],
        original_engine_evaluation_verified=exact,actual_branch_selection_verified=False,
        original_scene_selected=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--phase",choices=("stage","verify"),required=True)
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed();o["phase"]=a.phase
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.phase=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_NATIVE_REPLAY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==("PREPARED_COLOR_NATIVE_REPLAY" if a.phase=="stage" else "OBSERVED_COLOR_NATIVE_REPLAY") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_f32_exact_and_extra_native_members(self):
        c=Counter();same_members({"x":.5,"keys":[1,2]},{"x":.5,"keys":[1,2],"serializedVersion":2},c)
        self.assertTrue(matched(c));self.assertEqual(c["float_members"],1)
    def test_negative_zero_and_missing(self):
        c=Counter();same_members({"x":-0.,"y":1},{"x":0.},c)
        self.assertEqual(c["float_mismatches"],1);self.assertEqual(c["missing_members"],1);self.assertFalse(matched(c))
    def test_array_count(self):
        c=Counter();same_members([1,2],[1],c);self.assertFalse(matched(c))
    def test_float32_roundtrip(self):
        c=Counter();same_members(0.10000000149011612,.1,c);self.assertTrue(matched(c))

if __name__=="__main__":raise SystemExit(main())
