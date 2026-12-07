"""Authenticate native source keys, then verify private Unity editor replay.

Unity native JSON overwrite is a candidate, never silently translate fields
or use guessed defaults. Compare source members (including inactive slots)
with both reserialized engine objects before admitting evaluation counts.
No original values, identifiers, raw editor logs or source hashes published.
"""
import argparse,contextlib,hashlib,json,math,os,struct,tempfile,unittest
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

def adapt_native(value,template,c,depth=0):
    """Transport-only projection using the engine's own authored template.
    Never substitute authored key data, invent native members or rename fields.
    Only version metadata and explicit array wrappers may be introduced."""
    need(depth<=40 and sum(c.values())<=100000)
    if isinstance(value,list):
        if isinstance(template,list):
            need(len(value)==len(template))
            c["arrays"]+=1
            return [adapt_native(v,t,c,depth+1) for v,t in zip(value,template)]
        if isinstance(template,dict) and set(template)=={"Array"}:
            c["array_wrappers"]+=1
            return {"Array":adapt_native(value,template["Array"],c,depth+1)}
        if isinstance(template,dict) and set(template)=={"size","data"}:
            need(type(template["size"]) is int and template["size"]==len(value))
            c["sized_array_wrappers"]+=1
            return {"size":len(value),"data":adapt_native(value,template["data"],c,depth+1)}
        c["unmatched_array_shapes"]+=1
        raise ValueError("native array transport shape")
    if isinstance(value,dict):
        if not isinstance(template,dict):
            c["unmatched_object_shapes"]+=1
            raise ValueError("native object transport shape")
        absent=set(value)-set(template);extra=set(template)-set(value)
        c["source_members_absent"]+=len(absent)
        c["unproved_template_members"]+=len(extra-{"serializedVersion"})
        need(not absent and extra<={"serializedVersion"})
        out={k:adapt_native(v,template[k],c,depth+1) for k,v in value.items()}
        if "serializedVersion" in extra:
            version=template["serializedVersion"]
            need(type(version) is int and 0<=version<=100 or type(version) is str and version.isascii() and version.isdigit() and len(version)<=3 and int(version)<=100)
            out["serializedVersion"]=version;c["authored_version_markers"]+=1
        return out
    if type(value) in (int,float):
        need(type(template) in (int,float) and math.isfinite(value) and math.isfinite(template))
    else:need(type(value) is type(template) and type(value) in (bool,str))
    c["source_leaves_preserved"]+=1
    return value

def adapt_packet(packet,template,c):
    need(set(packet)=={"gradients","curves"} and set(packet)<=set(template))
    return {k:adapt_native(packet[k],template[k],c) for k in packet}

def native_values(node,name,depth=0):
    need(depth<=40)
    if isinstance(node,dict):
        if name in node:yield node[name]
        for k,v in node.items():
            if k!=name:yield from native_values(v,name,depth+1)
    elif isinstance(node,list):
        for v in node:yield from native_values(v,name,depth+1)

def mode_map(rows,name):
    # Derive public enum values only from the pinned editor's authored native
    # serialization and getter. No assumed WrapMode/native enum correspondence.
    m={};ambiguous=set()
    for row in rows:
        p=row["public_mode"];need(type(p) is int and -1<=p<=255)
        d=json.loads(row["native_json"]);v=list(native_values(d,name))
        if len(v)!=1 or type(v[0]) is not int:continue
        n=v[0]
        if n in m and m[n]!=p:ambiguous.add(n)
        m[n]=p
    for n in ambiguous:m.pop(n,None)
    return m

def project_active(original,calibration,c):
    gm=mode_map(calibration["gradient"],"m_Mode")
    pre=mode_map(calibration["curve_pre"],"m_PreInfinity")
    post=mode_map(calibration["curve_post"],"m_PostInfinity")
    c.update(gradient_mode_mappings=len(gm),pre_wrap_mappings=len(pre),post_wrap_mappings=len(post))
    gradients=[];curves=[]
    for d in original["gradients"]:
        keys.semantic_gradient(d)
        need(d["m_Mode"] in gm)
        colors=[dict(time=d["ctime"+str(i)],**{k:d["key"+str(i)][k] for k in "rgb"}) for i in range(d["m_NumColorKeys"])]
        alphas=[dict(time=d["atime"+str(i)],alpha=d["key"+str(i)]["a"]) for i in range(d["m_NumAlphaKeys"])]
        gradients.append(dict(mode=gm[d["m_Mode"]],colors=colors,alphas=alphas))
        c["gradient_color_keys"]+=len(colors);c["gradient_alpha_keys"]+=len(alphas)
    for d in original["curves"]:
        keys.semantic_curve(d)
        need(d["m_PreInfinity"] in pre and d["m_PostInfinity"] in post)
        required=("time","value","inSlope","outSlope","inWeight","outWeight","weightedMode")
        vals=[{k:x[k] for k in required} for x in d["m_Curve"]]
        need(all(type(x["weightedMode"]) is int and 0<=x["weightedMode"]<=3 for x in vals))
        curves.append(dict(pre=pre[d["m_PreInfinity"]],post=post[d["m_PostInfinity"]],keys=vals))
        c["curve_keys"]+=len(vals)
    need((c["gradient_color_keys"],c["gradient_alpha_keys"],c["curve_keys"])==(11,6,10))
    return dict(gradients=gradients,curves=curves)

def authored_shape(template):
    # Fixed authored holder field names only, never arbitrary JSON keys.
    q={}
    for k in ("gradients","curves"):
        x=template.get(k) if isinstance(template,dict) else None
        q[k]={"kind":"array" if isinstance(x,list) else "object" if isinstance(x,dict) else "absent_or_scalar",
              "length":len(x) if isinstance(x,(list,dict)) else 0}
    return q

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
    private_write(ROOT/"native-keys-input.sha256",hashlib.sha256((ROOT/"native-keys-input.json").read_bytes()).hexdigest()+"\n")
    o["phase"]="adapt_authored_native_json_structure"
    need((ROOT/"native-keys-template-run-id").read_text().strip()==a.run_id)
    template_path=ROOT/"native-keys-authored-template.json"
    need(0<template_path.stat().st_size<=1024**2)
    template=json.loads(template_path.read_text());c=Counter()
    o["authored_template_shape"]=authored_shape(template)
    try:adapt_packet(packet,template,c);o["strict_native_transport_projected"]=True
    except (ValueError,KeyError,TypeError,AssertionError):o["strict_native_transport_projected"]=False
    finally:o["transport_census"]=dict(c)
    # Independent public API route: exact active keys only, no admission of
    # inactive slots, internal rotation-order state or full raw roundtrip.
    o["phase"]="project_active_keys_with_calibrated_modes"
    cal=json.loads((ROOT/"native-keys-authored-modes.json").read_text());need(cal["run_id"]==a.run_id)
    c=Counter()
    try:projected=project_active(packet,cal,c)
    finally:o["active_projection_census"]=dict(c)
    private_write(ROOT/"native-keys-adapted.json",json.dumps(projected,allow_nan=False,separators=(",",":")))
    private_write(ROOT/"native-keys-adapted.sha256",hashlib.sha256((ROOT/"native-keys-adapted.json").read_bytes()).hexdigest()+"\n")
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
    return not any(v for k,v in c.items() if k.endswith("_mismatches") or k=="missing_members")

def compare_objects(original,a1,b1):
    rows={}
    for k in ("gradients","curves"):
        c=Counter();d=Counter();independent=Counter()
        same_members(original[k],a1.get(k),c);same_members(original[k],b1.get(k),d)
        same_members(a1.get(k),b1.get(k),independent)
        rows[k]=dict(first=dict(c),second=dict(d),independent=dict(independent),
            same_mismatch_census=c==d,
            all_source_members_exact=matched(c) and matched(d) and matched(independent))
    return rows

def check(o,phase,condition):
    o["phase"]=phase
    need(condition)

ENGINE_PHASES=("entry","private_guard","authored_control","authored_create","authored_native_overwrite",
    "authored_array_counts","authored_key_modes","authored_wrap_modes","authored_repeat",
    "authored_midpoint","native_json_overwrite","native_input_digest","native_first_load",
    "native_second_load","native_array_counts","native_reserialize","evaluate_grid","complete")
ENGINE_FLAGS=("private_guard","authored_roundtrip","authored_evaluation","original_objects_loaded","complete")
ENGINE_COUNTS=("gradients","curves","gradient_samples","curve_samples","finite_gradient_samples",
    "finite_curve_samples","identical_gradient_samples","identical_curve_samples","changed_gradient_intervals","changed_curve_intervals")
ENGINE_ERRORS=("InvalidOperationException","ArgumentException","ArgumentNullException","NullReferenceException",
    "IOException","FileNotFoundException","UnauthorizedAccessException","UnityException","IndexOutOfRangeException",
    "FormatException","NotSupportedException","InvalidCastException","TypeLoadException")
def engine_diagnostics(r):
    # Only allowlisted phase/error enums, exact booleans and bounded counters.
    # Even on editor failure, never forward arbitrary private text or hashes.
    q=dict(engine_control_flags={k:r.get(k) is True for k in ENGINE_FLAGS},
        engine_phase=r.get("phase") if r.get("phase") in ENGINE_PHASES else "unproved")
    e=r.get("failure_category")
    q["engine_failure_category"]=e if e in ENGINE_ERRORS else ("none" if not e else "other")
    q["engine_sample_counts"]={k:r[k] for k in ENGINE_COUNTS
        if type(r.get(k)) is int and 0<=r[k]<=102}
    return q

def verify(a,o):
    o["phase"]="immutable_history";history()
    o["phase"]="prepared_stage_receipt"
    prepared=json.loads(a.out.read_text())
    check(o,"prepared_stage_gate",prepared["status"]=="PREPARED_COLOR_NATIVE_REPLAY"
        and prepared["source_semantics_verified"] is True
        and prepared["original_payload_exported"] is False
        and prepared["original_source_owners_rehashed"] is True
        and prepared["original_managed_files_rehashed"] is True)
    o["phase"]="private_run_guard"
    need((ROOT/"native-keys-run-id").read_text().strip()==a.run_id)
    o["phase"]="private_editor_guard"
    o["editor_guard_run_matches"]=(ROOT/"editor-output-private").read_text().strip()==a.run_id
    o["editor_guard_exit_zero"]=(ROOT/"editor-exit-code").read_text().strip()=="0"
    need(o["editor_guard_run_matches"])
    o["phase"]="private_engine_receipt"
    p=ROOT/"native-keys-engine-receipt.json"
    o["engine_receipt_present"]=p.is_file()
    need(o["engine_receipt_present"] and 0<p.stat().st_size<=16384)
    r=json.loads(p.read_text())
    check(o,"engine_receipt_identity",r["run_id"]==a.run_id and r["unity_version"]=="2021.3.45f2")
    o.update(engine_diagnostics(r))
    # Do not discard the safe C# receipt merely because the actual editor
    # exited nonzero. Capture its phase first, then retain the strict exit gate.
    check(o,"actual_editor_exit_gate",o["editor_guard_exit_zero"])
    check(o,"engine_receipt_controls",all(o["engine_control_flags"].values()))
    o["phase"]="engine_sample_counts"
    need(len(o["engine_sample_counts"])==len(ENGINE_COUNTS))
    need(r["gradients"]==r["curves"]==3 and all(r[k]==51 for k in ENGINE_COUNTS[2:8]))
    o["phase"]="private_input_integrity"
    raw=(ROOT/"native-keys-input.json").read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    need(digest==(ROOT/"native-keys-input.sha256").read_text().strip())
    adapted_raw=(ROOT/"native-keys-adapted.json").read_bytes()
    need(hashlib.sha256(adapted_raw).hexdigest()==(ROOT/"native-keys-adapted.sha256").read_text().strip()==r["input_sha256"])
    need((ROOT/"native-keys-template-run-id").read_text().strip()==a.run_id)
    c=Counter();original=json.loads(raw)
    cal=json.loads((ROOT/"native-keys-authored-modes.json").read_text());need(cal["run_id"]==a.run_id)
    adapted=project_active(original,cal,c)
    need(adapted==json.loads(adapted_raw) and dict(c)==prepared["active_projection_census"])
    o["input_integrity_verified"]=True;o["active_projection_census"]=dict(c)
    o["strict_native_transport_projected"]=prepared["strict_native_transport_projected"]
    o["authored_template_shape"]=prepared["authored_template_shape"]
    o["phase"]="parse_private_roundtrips"
    a1=json.loads((ROOT/"native-keys-roundtrip-a.json").read_text());b1=json.loads((ROOT/"native-keys-roundtrip-b.json").read_text())
    o["phase"]="compare_independent_source_members"
    rows=compare_objects(adapted,a1,b1)
    o["source_active_key_roundtrip"]=rows
    exact=all(x["all_source_members_exact"] for x in rows.values())
    o.update(status="OBSERVED_COLOR_NATIVE_REPLAY",phase="complete",measurement_complete=True,
        engine_authored_control_passed=True,engine_version="2021.3.45f2",android_target_editor=True,
        original_source_owners_rehashed=True,original_managed_files_rehashed=True,
        engine_native_roundtrip_exact=False,active_public_api_values_exact=exact,
        active_public_api_grid_verified=exact,full_native_state_not_admitted=True,
        finite_gradient_samples=r["finite_gradient_samples"],finite_curve_samples=r["finite_curve_samples"],
        identical_gradient_samples=r["identical_gradient_samples"],identical_curve_samples=r["identical_curve_samples"],
        changed_gradient_intervals=r["changed_gradient_intervals"],changed_curve_intervals=r["changed_curve_intervals"],
        original_engine_evaluation_verified=False,actual_branch_selection_verified=False,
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
    def test_independent_roundtrip_disagreement(self):
        original={"gradients":[{"v":.5}],"curves":[{"v":1}]}
        a={"gradients":[{"v":.5}],"curves":[{"v":1}]}
        b={"gradients":[{"v":.6}],"curves":[{"v":1}]}
        q=compare_objects(original,a,b)
        self.assertFalse(q["gradients"]["all_source_members_exact"])
        self.assertTrue(q["curves"]["all_source_members_exact"])
        self.assertFalse(q["gradients"]["same_mismatch_census"])
    def test_failed_engine_receipt_redaction(self):
        q=engine_diagnostics(dict(phase="authored_wrap_modes",failure_category="InvalidOperationException",
            private_guard=True,authored_roundtrip=False,gradient_samples=0,curves=-2,input_sha256="private"))
        self.assertEqual(q["engine_phase"],"authored_wrap_modes")
        self.assertEqual(q["engine_failure_category"],"InvalidOperationException")
        self.assertEqual(q["engine_sample_counts"],{"gradient_samples":0})
        self.assertFalse(q["engine_control_flags"]["complete"])
        self.assertNotIn("private",json.dumps(q).replace("private_guard",""))
        q=engine_diagnostics(dict(phase="/private/path",failure_category="secret",gradient_samples=1000))
        self.assertEqual(q["engine_phase"],"unproved")
        self.assertEqual(q["engine_failure_category"],"other")
        self.assertEqual(q["engine_sample_counts"],{})
    def test_checkpoint_preserved(self):
        q={}
        with self.assertRaises(Exception):check(q,"engine_receipt_identity",False)
        self.assertEqual(q["phase"],"engine_receipt_identity")
    def test_authored_transport_wrappers_and_versions(self):
        c=Counter();source=[{"key":.25,"m_Curve":[{"time":.5}]}]
        template={"Array":[{"serializedVersion":"2","key":.75,"m_Curve":{"Array":{"size":1,"data":[{"serializedVersion":3,"time":0.}]}}}]}
        q=adapt_native(source,template,c)
        self.assertEqual(q,{"Array":[{"serializedVersion":"2","key":.25,"m_Curve":{"Array":{"size":1,"data":[{"serializedVersion":3,"time":.5}]}}}]})
        self.assertEqual(c["source_leaves_preserved"],2);self.assertEqual(c["authored_version_markers"],2)
        self.assertEqual(c["array_wrappers"],2);self.assertEqual(c["sized_array_wrappers"],1)
    def test_authored_transport_rejects_defaults_and_loss(self):
        for template in ({"x":0.,"new_native_field":1},{"y":0.},{"x":False}):
            with self.assertRaises(Exception):adapt_native({"x":.5},template,Counter())
        with self.assertRaises(Exception):adapt_native([1,2],[0],Counter())
    def test_calibrated_native_modes(self):
        def row(p,n):return dict(public_mode=p,native_json=json.dumps({"x":[{"m_PreInfinity":n}]}))
        self.assertEqual(mode_map([row(1,9),row(2,10)],"m_PreInfinity"),{9:1,10:2})
        self.assertEqual(mode_map([row(1,9),row(2,9)],"m_PreInfinity"),{})
        self.assertEqual(mode_map([row(1,9)],"m_PostInfinity"),{})
    def test_float32_roundtrip(self):
        c=Counter();same_members(0.10000000149011612,.1,c);self.assertTrue(matched(c))

if __name__=="__main__":raise SystemExit(main())
