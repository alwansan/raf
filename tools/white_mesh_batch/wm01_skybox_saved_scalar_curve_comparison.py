"""Compare exact saved B with the selected same-run native curve evaluations.

Capture the direct B bits during the inherited source proof, then bind to
the exact saved-time packet and active-key input of the same editor run.
No private values, source identities, hashes or native samples exported.
Neither agreement nor disagreement establishes live writer selection.
"""
import argparse,contextlib,json,math,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_time_editor as editor
from tools.white_mesh_batch import wm01_skybox_color_primary_saved_fields as primary

need=editor.need
ROOT=editor.ROOT
dep=editor.dep
targets=dep.targets
def history():
    editor.history();primary.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47913934564.json").read_text());p=r["observation"]
    need(r["run_id"]==47913934564 and r["job_id"]==146958558208
        and r["head_sha"]=="497fe52237f80ba21cfc00f7f68658866f2f9968" and r["conclusion"]=="success"
        and p["status"]=="OBSERVED_COLOR_PRIMARY_SAVED_FIELDS" and p["exact_saved_primary_field_candidates"]==2
        and p["cross_root_comparison"]==[dict(field="C_color",both_exact=False,exact_bits_equal=None),
            dict(field="A_curve_multiplier",both_exact=False,exact_bits_equal=None),
            dict(field="B_scalar",both_exact=True,exact_bits_equal=True)])
    r=json.loads(Path("clients/WHITE_MESH/actual-47903799923.json").read_text());e=r["observation"]
    need(r["run_id"]==47903799923 and r["conclusion"]=="success" and e["status"]=="OBSERVED_SAVED_TIME_EDITOR_EVALUATION"
        and e["gradient_results_equal"] and e["curve_results_equal"] and e["finite_float_lanes"]==10)
    r=json.loads(Path("clients/WHITE_MESH/actual-47908481242.json").read_text());a=r["observation"]
    need(r["run_id"]==47908481242 and r["job_id"]==146939249695 and r["conclusion"]=="success"
        and a["status"]=="OBSERVED_SAVED_TIME_ANDROID" and a["editor_android_saved_time_evaluation_exact"]
        and a["editor_android_samples"]["all_sample_bits_exact"] and a["clean_exit"])
    return p,e

def stage(a,o):
    expected,_=history();saved=[]
    old_dep=dep.verify;old_inspect=primary.inspect
    def inspect(node,x,y,identity,f,metadata):
        q,v=old_inspect(node,x,y,identity,f,metadata)
        if v is not None:
            need(f["typ"]=="System.Single" and metadata["metadata_serialization_candidate"]
                 and metadata["store_sites"]==4 and q["finite_float_lanes"]==1 and len(v)==4)
            saved.append(v)
        return q,v
    def wrapped(args,result):
        # Reuse the same private acquisition and editor hooks, rather than
        # acquiring original source twice or reading a previous run's values.
        dep.verify=old_dep
        try:
            q=targets.report_seed();primary.verify(args,q)
        finally:dep.verify=wrapped
        need(q==expected and len(saved)==2 and saved[0]==saved[1])
        p,_=primary.history();result.update(p)
    dep.verify=wrapped;primary.inspect=inspect
    try:editor.stage(a,o)
    finally:dep.verify=old_dep;primary.inspect=old_inspect
    need(o["status"]=="PREPARED_SAVED_TIME_EVALUATION" and len(saved)==2 and saved[0]==saved[1])
    packet=(ROOT/"saved-time-input-private.json").read_bytes()
    active=(ROOT/"native-keys-adapted.json").read_bytes()
    need(json.loads(packet)["run_id"]==a.run_id)
    v=dict(run_id=a.run_id,time_sha256=editor.digest(packet),active_sha256=editor.digest(active),
           saved_scalar_f32_le=saved[0].hex(),same_both_roots=True)
    editor.dump(ROOT/"primary-saved-curve-comparison-private.json",v)
    editor.native.private_write(ROOT/"primary-saved-curve-comparison-private.sha256",
        editor.digest((ROOT/"primary-saved-curve-comparison-private.json").read_bytes())+"\n")
    saved.clear()
    # Keep stage report identical to inherited editor contract.

def compare(b,samples):
    need(type(b) is bytes and len(b)==4 and type(samples) is bytes and len(samples)==40)
    vals=struct.unpack("<10f",samples);v=struct.unpack("<f",b)[0]
    need(math.isfinite(v) and all(math.isfinite(x) for x in vals))
    rows=[]
    for i in range(2):
        off=20*i+16;c=samples[off:off+4];cv=vals[5*i+4]
        rows.append(dict(candidate_ordinal=i,saved_scalar_bit_equal=c==b,saved_scalar_numeric_equal=cv==v))
    return dict(candidate_rows=rows,bit_equal_count=sum(x["saved_scalar_bit_equal"] for x in rows),
        numeric_equal_count=sum(x["saved_scalar_numeric_equal"] for x in rows),
        selected_curve_candidates_bit_equal=samples[16:20]==samples[36:40])

def verify(a,o):
    _,expected=history();q=targets.report_seed();editor.verify(a,q)
    need(q==expected)
    o["phase"]="compare_exact_saved_scalar_and_selected_curve"
    p=(ROOT/"primary-saved-curve-comparison-private.json").read_bytes();v=json.loads(p)
    need(editor.digest(p)==(ROOT/"primary-saved-curve-comparison-private.sha256").read_text().strip()
        and set(v)=={"run_id","time_sha256","active_sha256","saved_scalar_f32_le","same_both_roots"}
        and v["run_id"]==a.run_id and v["same_both_roots"] is True)
    need(v["time_sha256"]==editor.digest((ROOT/"saved-time-input-private.json").read_bytes())
        and v["active_sha256"]==editor.digest((ROOT/"native-keys-adapted.json").read_bytes()))
    b=bytes.fromhex(v["saved_scalar_f32_le"]);samples=(ROOT/"saved-time-samples-private.bytes").read_bytes()
    report=compare(b,samples);need(report["selected_curve_candidates_bit_equal"])
    o.update(status="OBSERVED_SAVED_SCALAR_CURVE_COMPARISON",phase="complete",measurement_complete=True,
        original_primary_saved_field_receipt_reproduced=True,original_saved_time_editor_receipt_reproduced=True,
        original_android_saved_time_receipt_checked=True,saved_scalar_exact_both_roots=True,
        curve_comparison=report,actual_time_inputs_verified=False,actual_branch_selection_verified=False,
        actual_android_player=False,actual_curve_writer_value_verified=False,
        original_scene_selected=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","stage","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","editor"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.editor.write_text(editor.patch_editor(a.editor.read_text()));return 0
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAVED_SCALAR_CURVE_COMPARISON "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SAVED_TIME_EVALUATION","OBSERVED_SAVED_SCALAR_CURVE_COMPARISON") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_comparison(self):
        raw=struct.pack("<10f",1.,2.,3.,4.,.5,1.,2.,3.,4.,.5)
        self.assertEqual(compare(struct.pack("<f",.5),raw)["bit_equal_count"],2)
        self.assertEqual(compare(struct.pack("<f",.25),raw)["numeric_equal_count"],0)
    def test_signed_zero(self):
        raw=struct.pack("<10f",1.,2.,3.,4.,0.,1.,2.,3.,4.,0.)
        q=compare(struct.pack("<f",-0.),raw)
        self.assertEqual((q["numeric_equal_count"],q["bit_equal_count"]),(2,0))
    def test_reject_nonfinite_or_bad_extent(self):
        for b,s in [(b"",b""),(struct.pack("<f",float("nan")),bytes(40)),(bytes(4),bytes(39))]:
            with self.assertRaises(Exception):compare(b,s)
if __name__=="__main__":raise SystemExit(main())
