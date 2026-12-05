"""Guard four independent single-slot Android guests; publish aggregates only.
Never grant runtime admission from a historical receipt alone: each guest also
requires the exact same-run verified twelve-bundle binary receipt."""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_sample_scene_runtime as runtime
need=runtime.need;load=runtime.load

def authorize():
    runtime.history()
    c=load(Path("clients/WHITE_MESH/actual-47547172436.json"))
    need(c["run_id"]==47547172436 and c["job_id"]==145758299739 and c["head_sha"]=="1051f9fa8345f0ca9b6c7515e85acd054c434356" and c["conclusion"]=="success" and c["authored_controls"]==5 and c["source_free_runtime_stage"] is True)
    a=load(Path("clients/WHITE_MESH/actual-47546219935.json"))
    need(a["run_id"]==47546219935 and a["job_id"]==145755327506 and a["head_sha"]=="5a11f4259b1d838616b293530f532ea16006790d" and a["conclusion"]=="success")
    for i in range(4):runtime.case_gate(a["observation"],i)

def classify(i,r,transport,verification):
    need(type(i) is int and 0<=i<4 and type(transport) is int and 0<=transport<=255 and type(verification) is int and 0<=verification<=255)
    result=dict(case_index=i,transport_exit=transport,verification_exit=verification,raster_observed=False,visible_candidate_views=0,white_to_chromatic_views=0,baseline_exact_white_pixels=0,candidate_exact_white_pixels=0,baseline_chromatic_pixels=0,candidate_chromatic_pixels=0,case_white_repair_evidence=False)
    if transport!=0 or verification!=0 or r.get("status")!="OBSERVED_SINGLE_NEW_SAMPLE_ANDROID_RASTER_ABA":return result
    need(r["case_index"]==i and r["actual_backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["graphics_multi_threaded"] is False and r["private_raster_frames_exact"]==24 and r["repeat_rollback_exact"] is True and r["clean_exit"] is True and r["four_input_byte_comparisons"] is True and r["layer_disabled_exact"] is True)
    views=r["views"];need([v["view"] for v in views]==[0,1])
    rows=[]
    for v in views:
        a,b=v["baseline"],v["candidate"]
        for z in (a,b):
            need(all(type(z[k]) is int and 0<=z[k]<=128*128 for k in ("contribution","chromatic","exact_white","near_white","magenta_like")))
        need(v["repeat_and_rollback_exact"] is True and type(v["visibility_mask_equal"]) is bool)
        need(v["exact_white_pixel_delta"]==b["exact_white"]-a["exact_white"] and v["chromatic_pixel_delta"]==b["chromatic"]-a["chromatic"])
        repair=(a["contribution"]>0 and a["exact_white"]>0 and b["contribution"]>0 and v["visibility_mask_equal"] and b["exact_white"]<a["exact_white"] and b["chromatic"]>a["chromatic"] and b["magenta_like"]==0 and r["actual_candidate_exposed_material_bindings_exact"] is True)
        rows.append(dict(view=v["view"],baseline_exact_white=a["exact_white"],candidate_exact_white=b["exact_white"],baseline_chromatic=a["chromatic"],candidate_chromatic=b["chromatic"],baseline_visible=a["contribution"],candidate_visible=b["contribution"],candidate_magenta=b["magenta_like"],visibility_mask_equal=v["visibility_mask_equal"],white_to_chromatic_evidence=repair))
    result.update(raster_observed=True,visible_candidate_views=sum(x["candidate_visible"]>0 for x in rows),white_to_chromatic_views=sum(x["white_to_chromatic_evidence"] for x in rows),baseline_exact_white_pixels=sum(x["baseline_exact_white"] for x in rows),candidate_exact_white_pixels=sum(x["candidate_exact_white"] for x in rows),baseline_chromatic_pixels=sum(x["baseline_chromatic"] for x in rows),candidate_chromatic_pixels=sum(x["candidate_chromatic"] for x in rows),case_white_repair_evidence=all(x["white_to_chromatic_evidence"] for x in rows),views=rows)
    return result

def aggregate(folder,out):
    o=dict(status="INCONCLUSIVE",cases=[],white_mesh_repair_verified=False,game_runtime=False,physical_phone=False,full_original_scene_import_verified=False,original_lighting_verified=False,actual_engine_selected_module_pairs_verified=False,XAPK=False,original_payload_exported=False)
    try:
        authorize()
        for i in range(4):
            p=folder/f"case{i}"
            e=load(p/"exit-safe.json")
            need(e["case_index"]==i)
            r=load(p/"runtime-verify.json") if (p/"runtime-verify.json").is_file() else {}
            o["cases"].append(classify(i,r,e["transport_exit"],e["verification_exit"]))
        rows=o["cases"]
        o.update(observed_cases=sum(c["raster_observed"] for c in rows),private_raster_frames_exact=24*sum(c["raster_observed"] for c in rows),visible_candidate_views=sum(c["visible_candidate_views"] for c in rows),cases_with_white_to_chromatic_evidence=sum(c["case_white_repair_evidence"] for c in rows),views_with_white_to_chromatic_evidence=sum(c["white_to_chromatic_views"] for c in rows))
        need(o["observed_cases"]==4)
        o["status"]="OBSERVED_FOUR_NEW_SAMPLE_ANDROID_RASTER_ABA"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAMPLE_RUNTIME_BATCH "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_FOUR_NEW_SAMPLE_ANDROID_RASTER_ABA" else 2

class Controls(unittest.TestCase):
    def fixture(self):
        a=dict(contribution=1,chromatic=0,exact_white=1,near_white=1,magenta_like=0)
        b=dict(contribution=1,chromatic=1,exact_white=0,near_white=0,magenta_like=0)
        return dict(status="OBSERVED_SINGLE_NEW_SAMPLE_ANDROID_RASTER_ABA",case_index=0,actual_backend="Vulkan",device_family="lavapipe",guest_api=30,graphics_multi_threaded=False,private_raster_frames_exact=24,repeat_rollback_exact=True,clean_exit=True,four_input_byte_comparisons=True,layer_disabled_exact=True,actual_candidate_exposed_material_bindings_exact=True,views=[dict(view=i,baseline=dict(a),candidate=dict(b),repeat_and_rollback_exact=True,visibility_mask_equal=True,exact_white_pixel_delta=-1,chromatic_pixel_delta=1) for i in range(2)])
    def test_white_repair_only_on_mask_and_binding(self):
        r=self.fixture();self.assertTrue(classify(0,r,0,0)["case_white_repair_evidence"])
        r["views"][0]["visibility_mask_equal"]=False
        self.assertFalse(classify(0,r,0,0)["case_white_repair_evidence"])
        self.assertTrue(classify(0,r,0,0)["raster_observed"])
    def test_no_false_admission_on_failure(self):
        self.assertFalse(classify(0,self.fixture(),1,0)["raster_observed"])
        self.assertFalse(classify(0,self.fixture(),0,2)["raster_observed"])
    def test_no_white_baseline(self):
        r=self.fixture()
        r["views"][0]["baseline"]["exact_white"]=0;r["views"][0]["exact_white_pixel_delta"]=0
        self.assertFalse(classify(0,r,0,0)["case_white_repair_evidence"])
    def test_mismatched_case(self):
        with self.assertRaises(ValueError):classify(1,self.fixture(),0,0)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("authorize","aggregate"));p.add_argument("--folder",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.mode=="authorize":
        authorize();print("WM01_SAMPLE_RUNTIME_HISTORICAL_GATE=PASS");return 0
    return aggregate(a.folder,a.out)
if __name__=="__main__":raise SystemExit(main())
