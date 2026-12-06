"""Bounded diagnostics for the source skybox Android bundle failure.
Retain all previous acceptance gates; verify saved binary material independently
even when the Android bundle cannot be built. Publish no original material rows,
shader names/source, raw compiler messages or private log paths.
"""
import argparse,contextlib,json,re,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_source_skybox_native_import as prior
need=prior.need;ROOT=prior.ROOT
CLASSES={"overlapping_registers","packoffset","register_conflict","duplicate_declaration","undeclared_identifier","semantic_or_location","spirv","dxc","shader_compilation","asset_bundle","dependency","generic_failure","other","diagnostic_unavailable"}
PHASES={"entry","directory","build_call","manifest_check","compiler_check","size_check","complete","control_import_or_material"}
LABELS={"control-bundle","shader-only-bundle","bundle"}
ERRORS={"InvalidOperationException","ArgumentException","UnityException","IOException","NullReferenceException","InvalidDataException"}
def history():
    prior.history();r=prior.load(Path("clients/WHITE_MESH/actual-47614224693.json"))
    need(r["run_id"]==47614224693 and r["job_id"]==145970572535 and r["head_sha"]=="02e1c60b22aa561ad86be2b2a91cc5b9b5801be0" and r["conclusion"]=="failure")
    q=r["observation"];need(q["status"]=="INCONCLUSIVE" and q["editor_phase"]=="bundle" and q["editor_failure_category"]=="InvalidOperationException")
def classify(row,label):
    if row is None:return {"observed":False}
    need(row["label"]==label and label in LABELS and row["phase"] in PHASES)
    q=dict(observed=True,phase=row["phase"],failure_category=row.get("failure_category") if row.get("failure_category") in ERRORS else "other" if row.get("failure_category") else None)
    for k in ("manifest_nonnull","exact_bundle_names","no_dependencies","file_exists","shader_has_error","completed"):
        need(type(row[k]) is bool);q[k]=row[k]
    for k in ("shader_errors","log_errors","bundle_bytes"):
        need(type(row[k]) is int and 0<=row[k]<=2**31);q[k]=row[k]
    for k,n in (("compiler_error_classes",64),("build_log_classes",128)):
        v=row.get(k)
        need(v is None or type(v) is list and len(v)<=n and set(v)<=CLASSES)
        q[k]={s:v.count(s) for s in sorted(set(v))} if v else {}
    if q["completed"]:need(q["phase"]=="complete" and all(q[k] is True for k in ("manifest_nonnull","exact_bundle_names","no_dependencies","file_exists")) and not q["shader_has_error"] and q["shader_errors"]==0 and q["bundle_bytes"]>0)
    return q
def verify(a,o):
    import UnityPy
    history();s=prior.load(a.stage_receipt);need(s["status"]=="PREPARED_SOURCE_SKYBOX_NATIVE_IMPORT" and s["source_owners_rehashed"] is True)
    p=prior.load(ROOT/"input.json");r=prior.load(ROOT/"receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==prior.sha((ROOT/"input.json").read_bytes()) and p["shader_sha256"]==prior.sha((ROOT/"candidate.shader").read_bytes()))
    need(r["private_guard"] is r["android_target"] is r["vulkan_only"] is True and r["unity_version"]=="2021.3.45f2")
    need((ROOT/"editor-output-private").read_text().strip()==a.run_id)
    rc=(ROOT/"editor-exit-code").read_text().strip();need(rc in ("0","2"))
    o.update(editor_child_exit=int(rc),editor_phase=r["phase"] if r["phase"] in {"entry","authored_control","shader_import","material_write","material_reload","shader_only_bundle","shader_material_bundle","cleanup","complete"} else "other",
        editor_failure_category=r.get("failure_category") if r.get("failure_category") in ERRORS else "other" if r.get("failure_category") else None,
        editor_material_reload_exact=r["material_reload_exact"],editor_shader_imported=r["shader_imported"],editor_shader_zero_properties=r["shader_zero_properties"])
    o["phase"]="bundle_discriminator"
    for k,label in (("control","control-bundle"),("shader_only","shader-only-bundle"),("shader_material","bundle")):
        o[k]=classify(r.get(k),label)
    if r["material_reload_exact"]:
        o["phase"]="independent_saved_asset"
        need(r["independent_saved_asset_written"] is True and r["material_shader_exact"] is True and r["colors_written"]==r["reloaded_colors"]==6 and r["floats_written"]==r["reloaded_floats"]==20)
        data=(ROOT/"saved.mat").read_bytes();need(0<len(data)<=4*1024**2)
        mats=[x for x in UnityPy.load(data).objects if x.type.name=="Material"];need(len(mats)==1)
        o["saved_asset"]=prior.values(mats[0].read_typetree(),p)
        o["independent_saved_asset_exact"]=True
    o["phase"]="original_import_gate"
    need(rc=="0" and all(o[k].get("completed") for k in ("control","shader_only","shader_material")))
    prior.verify(a,o)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","out","stage-receipt","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            history()
            (prior.stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_BUNDLE_DIAGNOSTIC "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_classifier(self):
        r=dict(label="bundle",phase="manifest_check",failure_category="InvalidOperationException",manifest_nonnull=False,exact_bundle_names=False,no_dependencies=False,file_exists=False,shader_has_error=True,completed=False,shader_errors=2,log_errors=3,bundle_bytes=0,compiler_error_classes=["overlapping_registers","overlapping_registers"],build_log_classes=["other","asset_bundle","generic_failure"])
        q=classify(r,"bundle");self.assertEqual(q["compiler_error_classes"],{"overlapping_registers":2})
        r["compiler_error_classes"]=["private text"]
        with self.assertRaises(ValueError):classify(r,"bundle")
    def test_missing(self):self.assertEqual(classify(None,"bundle"),{"observed":False})
if __name__=="__main__":raise SystemExit(main())
