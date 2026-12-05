"""Second-cohort same-run Android dual-background raster observer.
No original payload, raw frames or source identifiers are published.
The RGB contribution union is not proof of actual depth/fragment coverage.
"""
import argparse,json,unittest,tempfile,subprocess
from pathlib import Path
from tools.white_mesh_batch import wm01_sample_coverage_runtime as coverage
from tools.white_mesh_batch import wm01_sample_scene_runtime as previous
from tools.white_mesh_batch import wm01_second_sample_cohort_import as importer
need=coverage.need;load=coverage.load;sha=coverage.sha
build_gate=coverage.build_gate;safe_arm=coverage.safe_arm;measure=coverage.measure
NAMES=coverage.NAMES;SIZE=coverage.SIZE;ARM_FLAGS=coverage.ARM_FLAGS

def case_gate(v,i):
    need(v["cohort_index"]==2)
    c=coverage.case_gate(v,i)
    need(all(x["hierarchy_depth"]==[7,9,9,9][i] and x["uv_exact"]==9 and x["nonnull_exact"]==3 and x["null_exact"]==6 for x in c["arms"]))
    return c

def history():
    coverage.history()
    importer.history()
    a=load(Path("clients/WHITE_MESH/actual-47552034130.json"));v=a["observation"];s=a["stage"];r=a["import_verify"]
    need(a["run_id"]==47552034130 and a["job_id"]==145773695338 and a["head_sha"]=="43e4afaf13f575254d371f255b42d559e96f52ea" and a["conclusion"]=="success" and a["authored_controls"]==33)
    need(s["cohort_index"]==2 and s["batch_texture_targets"]==12 and s["batch_payload_files"]==50 and s["second_material_overlap_with_first"]==s["second_mesh_overlap_with_first"]==s["second_texture_overlap_with_first"]==0 and [x["scene_documents"] for x in s["batch_retained_scene_counts"]]==[16,20,20,20] and s["source_owners_rehashed"] is True)
    need(r["cohort_index"]==2 and r["verified_cases"]==4 and r["actual_editor_arms"]==12 and r["rollback_bytes_exact"] is True and r["private_payload_unchanged"] is True)
    for i in range(4):case_gate(v,i)
    return a

def stage_runtime(out):
    history();coverage.stage_runtime(out)

def prepare(a):
    history();case_gate(load(a.bundle_verify),a.case_index)
    previous.prepare(a)
    q=load(a.guest/"input.json")
    need(q["case_index"]==a.case_index and q["depth"]==[7,9,9,9][a.case_index] and len(q["textures"])==3 and len(q["materials"])==1)
    need(len(q["materials"][0]["slots"])==9 and sum(x["texture"]>=0 for x in q["materials"][0]["slots"])==3)
    print("WM01_SECOND_COHORT_GUEST_ADMITTED case="+str(a.case_index))

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",cohort_index=2,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,full_original_scene_import_verified=False,original_payload_exported=False,original_lighting_verified=False,XAPK=False,android_runtime_draw_verified=False)
    try:
        history();build=build_gate(a.build,a.thread,a.run_id,a.apk)
        v=load(a.bundle_verify);case_gate(v,a.case_index);o["case_index"]=a.case_index
        q=load(a.guest/"input.json");need(q["case_index"]==a.case_index)
        r=load(a.guest/"receipt.json");o["phase"]="actual_guest_receipt";need(r["case_index"]==a.case_index)
        o.update(actual_receipt_status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",
            actual_backend=r.get("backend") if r.get("backend") in ("Vulkan","OpenGLES3","Null") else "unknown",device_family=r.get("device_family") if r.get("device_family") in ("lavapipe","other_or_unknown") else "unknown",
            guest_api=r.get("guest_api") if r.get("guest_api") in (30,35) else None,graphics_multi_threaded=r.get("graphics_multi_threaded"),
            guest_phase=r.get("phase") if r.get("phase") in ("start","environment","input","complete",*["load_"+n for n in NAMES],*["draw_"+n for n in NAMES],*["unload_"+n for n in NAMES]) else "unknown",
            guest_failure_category=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException") else None,
            arms=[safe_arm(x) for x in r.get("arms",[])[:3]])
        g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
        o.update(clean_exit=g["clean_exit"] is True,four_input_byte_comparisons=g["four_input_byte_comparisons"] is True,layer_disabled_exact=g["layer_disabled_exact"] is True)
        need(g["run_id"]==q["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["requested_gpu"]=="lavapipe" and g["android_api"]==30 and g["process_exit_observed"] is True and g["clean_exit"] is True and g["four_input_byte_comparisons"] is True and g["layer_disabled_exact"] is True)
        need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
        need(r["width"]==r["height"]==SIZE and [x["name"] for x in r["arms"]]==list(NAMES))
        for x in r["arms"]:need(all(x[k] is True for k in ARM_FLAGS) and x["shader_names_exact"]==1 and x["hierarchy_depth"]==q["depth"])
        need(g["raster_pulled"] is True)
        o["phase"]="private_raster"
        rows=measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes());o["views"]=rows
        # This is the first raster observation for these distinct assets.
        o["black_background_historical_counters_exact"]=None
        slots=q["materials"][0]["slots"];non=sum(s["texture"]>=0 for s in slots);null=len(slots)-non
        runtime_bindings=[x["exposed_slot_rows"]==x["uv_exact"]==len(slots) and x["nonnull_exact"]==non and x["null_exact"]==null and x["texture_partition"]==x["texture_shapes_exact"]==len(q["textures"]) and x["keyword_rows_exact"]==1 for x in r["arms"]]
        o.update(status="OBSERVED_SINGLE_SAMPLE_DUAL_BACKGROUND_ABA",phase="complete",actual_scene_subset_loaded=True,private_raster_frames_exact=48,repeat_rollback_exact=True,
                 actual_exposed_material_bindings_exact=all(runtime_bindings),actual_candidate_exposed_material_bindings_exact=runtime_bindings[1],shader_supported_rows_all_arms=all(x["shader_supported_rows"]==1 for x in r["arms"]),
                 baseline_visible_views=sum(x["baseline"]["contribution"]>0 for x in rows),candidate_visible_views=sum(x["candidate"]["contribution"]>0 for x in rows),
                 candidate_chromatic_views=sum(x["candidate"]["chromatic"]>0 for x in rows),dual_background_union_equal_views=sum(x["coverage"]["dual_background_union_mask_equal"] for x in rows),
                 candidate_no_magenta=all(x["candidate"]["magenta_like"]==0 for x in rows),android_runtime_draw_verified=all(x["candidate"]["contribution"]>0 for x in rows),actual_engine_selected_module_pairs_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SECOND_COHORT_COVERAGE_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SINGLE_SAMPLE_DUAL_BACKGROUND_ABA" else 2
def aggregate(folder,out):
    o=dict(status="INCONCLUSIVE",cases=[],cohort_index=2,white_mesh_repair_verified=False,actual_fragment_coverage_verified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    try:
        history()
        for i in range(4):
            p=folder/f"case{i}";e=load(p/"exit-safe.json");need(e["case_index"]==i)
            r=load(p/"runtime-verify.json") if (p/"runtime-verify.json").is_file() else {}
            c=dict(case_index=i,transport_exit=e["transport_exit"],verification_exit=e["verification_exit"],observed=False)
            o["cases"].append(c)
            if e["transport_exit"]!=0 or e["verification_exit"]!=0:continue
            need(r["status"]=="OBSERVED_SINGLE_SAMPLE_DUAL_BACKGROUND_ABA" and r["case_index"]==i and r["cohort_index"]==2 and r["private_raster_frames_exact"]==48 and r["repeat_rollback_exact"] is True and r["clean_exit"] is True)
            need(r["actual_backend"]=="Vulkan" and r["actual_candidate_exposed_material_bindings_exact"] is True)
            need([v["view"] for v in r["views"]]==[0,1])
            c.update(observed=True,views=r["views"])
        rows=[v for c in o["cases"] if c["observed"] for v in c["views"]]
        o.update(observed_cases=sum(c["observed"] for c in o["cases"]),private_raster_frames_exact=24*len(rows),dual_background_union_equal_views=sum(v["coverage"]["dual_background_union_mask_equal"] for v in rows),black_background_mask_equal_views=sum(v["visibility_mask_equal"] for v in rows),baseline_only_union_pixels=sum(v["coverage"]["baseline_only_union"] for v in rows),candidate_only_union_pixels=sum(v["coverage"]["candidate_only_union"] for v in rows),candidate_black_on_black_recovered=sum(v["coverage"]["candidate_black_on_black_recovered"] for v in rows),baseline_white_to_candidate_chromatic_same_pixel=sum(v["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for v in rows),baseline_white_to_candidate_black_same_pixel=sum(v["coverage"]["baseline_white_to_candidate_black_same_pixel"] for v in rows),baseline_white_to_candidate_unobserved=sum(v["coverage"]["baseline_white_to_candidate_unobserved"] for v in rows),baseline_exact_white_pixels=sum(v["baseline"]["exact_white"] for v in rows),candidate_exact_white_pixels=sum(v["candidate"]["exact_white"] for v in rows),baseline_chromatic_pixels=sum(v["baseline"]["chromatic"] for v in rows),candidate_chromatic_pixels=sum(v["candidate"]["chromatic"] for v in rows),candidate_magenta_pixels=sum(v["candidate"]["magenta_like"] for v in rows))
        need(o["observed_cases"]==4)
        o["status"]="OBSERVED_FOUR_SECOND_COHORT_DUAL_BACKGROUND_ABA"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SECOND_COHORT_COVERAGE_BATCH "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_reject_wrong_cohort(self):
        a=history()["observation"];a["cohort_index"]=1
        with self.assertRaises(ValueError):case_gate(a,0)
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out";stage_runtime(p)
            self.assertEqual(subprocess.run(["bash","-n",str(p/coverage.prior.TRANSPORT)]).returncode,0)
            self.assertIn("3145728",(p/coverage.prior.TRANSPORT).read_text())

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-runtime","prepare","verify","aggregate","authorize"))
    for n in ("out","guest","bundle-verify","build","thread","apk","folder"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    if a.mode=="authorize":history();print("WM01_SECOND_COHORT_COVERAGE_HISTORY=PASS");return 0
    if a.mode=="aggregate":return aggregate(a.folder,a.out)
    if a.mode=="stage-runtime":stage_runtime(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
