"""Join the exact saved selector to the time-field writer used by its IL return.

No original selector, literal, array index, field identity or value is exported.
The prior source-saved time proof and Android active-key grid are independent:
this audit determines which dependency is needed for a source-saved candidate,
not which branch or time was actually executed.
"""
import argparse,contextlib,json,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_saved_time_inputs as inputs

saved=inputs.saved
time=inputs.time
targets=inputs.targets
need=inputs.need

def history():
    inputs.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47883522977.json").read_text())
    q=r["observation"]
    need(r["run_id"]==47883522977 and r["job_id"]==146854323900
        and r["head_sha"]=="c950b1dc0e2f2f719a482880186b33e3cca37e34" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_SAVED_TIME_INPUTS" and q["exact_saved_time_inputs"]==2)
    a=json.loads(Path("clients/WHITE_MESH/actual-47885854026.json").read_text())
    v=a["observation"]
    need(a["run_id"]==47885854026 and a["job_id"]==146862606233
        and a["head_sha"]=="3e5336fd3b76bb7985e2bec41a32e2ab1e47429c" and a["conclusion"]=="success"
        and v["status"]=="OBSERVED_ACTIVE_KEYS_ANDROID" and v["editor_android_active_evaluation_exact"]
        and v["clean_exit"] and v["editor_android_grid"]["gradient_bit_exact"]==51
        and v["editor_android_grid"]["curve_bit_exact"]==51 and not v["game_runtime"])
    return q

def exact_time_plan(chosen,ids,types,calls,returns,selectors,offsets):
    plan=saved.private_plan(chosen,ids,types,returns,selectors,offsets)
    frontier=time.time_fields(chosen,returns,dict(ids),dict(types),dict(calls))
    out={}
    for primary,key,_ in chosen:
        label="C_gradient_array" if primary==0 else "B_curve_array"
        path,cases=plan[label]
        fields=[]
        for off,(kind,_) in zip(selectors[key]["offsets"],cases):
            e=returns[key][offsets[key].index(off)]
            if kind=="fallback":
                fields.append(None);continue
            need(e[0]=="call" and len(e[7])==2)
            t=e[7][1]
            need(t[0]=="field" and t[2]=="System.Single" and t[3]==("this",) and t[1] in frontier)
            fields.append(frontier[t[1]])
        need(sorted(f for f in fields if f is not None)==([14,15,16] if primary==0 else [17,18,19]))
        out[label]=(path,tuple(fields))
    need(len(out)==2 and out["C_gradient_array"][0][1:]!=out["B_curve_array"][0][1:])
    return out

def dependency(value,fields):
    need(type(value) is int and len(fields)==4)
    ordinal=fields[value if 0<=value<3 else 3]
    if ordinal is None:return "fallback"
    need(ordinal in range(14,20))
    if ordinal==14:return "normalized_nested_saved_candidate"
    if ordinal==17:return "raw_nested_saved_candidate"
    if ordinal in (15,16):return "transform_derived_inverse_lerp"
    return "transform_derived_raw"

def report(plan,values,time_rows):
    need(set(plan)==set(values)=={"C_gradient_array","B_curve_array"})
    counts={n:sum(x["body_bytes"]==n and x["state"]=="exact_saved_finite_float32" for x in time_rows)
            for n in (6552,6604)}
    need(counts=={6552:0,6604:2})
    rows=[]
    for label in sorted(plan):
        v=values[label];need(len(v)==2 and type(v[0]) is int and v[0]==v[1])
        kind=dependency(v[0],plan[label][1]);need(kind!="fallback")
        nested=kind in ("normalized_nested_saved_candidate","raw_nested_saved_candidate")
        for n in (6552,6604):
            rows.append(dict(body_bytes=n,provider=label,dependency=kind,
                saved_nested_candidates_available=counts[n] if nested else 0,
                requires_scene_transform_inputs=not nested,
                actual_time_input_verified=False))
    return rows

def verify(a,o):
    expected=history();box={};values={}
    old_sum=time.summarize;old_scalar=saved.scalar_path
    def summary(chosen,ids,types,calls,returns,field_map,writers,dependencies,selectors,offsets,old):
        need("plan" not in box)
        box["plan"]=exact_time_plan(chosen,ids,types,calls,returns,selectors,offsets)
        return old_sum(chosen,ids,types,calls,returns,field_map,writers,dependencies,selectors,offsets,old)
    def scalar(node,x,y,fields):
        v,state=old_scalar(node,x,y,fields)
        matches=[k for k,(p,_) in box["plan"].items() if p[1:]==fields]
        need(len(matches)==1 and state=="exact_saved_int32" and type(v) is int)
        values.setdefault(matches[0],[]).append(v)
        return v,state
    time.summarize=summary;saved.scalar_path=scalar
    try:q=targets.report_seed();inputs.verify(a,q)
    finally:time.summarize=old_sum;saved.scalar_path=old_scalar
    o["phase"]="join_saved_return_time_dependency"
    need(q==expected)
    rows=report(box["plan"],values,q["time_input_rows"])
    box.clear();values.clear()
    o.update(status="OBSERVED_SAVED_RETURN_TIME_DEPENDENCY",phase="complete",measurement_complete=True,
        original_saved_time_receipt_reproduced=True,original_android_active_key_grid_receipt_checked=True,
        selected_return_time_rows=rows,exact_saved_return_time_dependencies=len(rows),
        transform_dependent_rows=sum(x["requires_scene_transform_inputs"] for x in rows),
        rows_with_nested_candidates=sum(x["saved_nested_candidates_available"]>0 for x in rows),
        original_scene_selected=False,actual_branch_selection_verified=False,actual_time_inputs_verified=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,
        original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_RETURN_TIME_DEPENDENCY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SAVED_RETURN_TIME_DEPENDENCY" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_switch_time_dependency(self):
        self.assertEqual(dependency(1,(16,14,15,None)),"normalized_nested_saved_candidate")
        self.assertEqual(dependency(0,(16,14,15,None)),"transform_derived_inverse_lerp")
        self.assertEqual(dependency(2,(19,18,17,None)),"raw_nested_saved_candidate")
        self.assertEqual(dependency(0,(19,18,17,None)),"transform_derived_raw")
        self.assertEqual(dependency(3,(19,18,17,None)),"fallback")
        with self.assertRaises(Exception):dependency(True,(19,18,17,None))
    def test_report_distinguishes_missing_and_transform(self):
        p={"B_curve_array":([], (17,18,19,None)),"C_gradient_array":([], (15,14,16,None))}
        v={"B_curve_array":[0,0],"C_gradient_array":[0,0]}
        t=[dict(body_bytes=6604,state="exact_saved_finite_float32") for _ in range(2)]
        rows=report(p,v,t)
        self.assertEqual(len(rows),4)
        self.assertEqual(sum(x["saved_nested_candidates_available"]>0 for x in rows),1)
        self.assertEqual(sum(x["requires_scene_transform_inputs"] for x in rows),2)
        self.assertFalse(any(x["actual_time_input_verified"] for x in rows))
        v["B_curve_array"]=[0,1]
        with self.assertRaises(Exception):report(p,v,t)

if __name__=="__main__":raise SystemExit(main())
