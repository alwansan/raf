"""Actual reason-only diagnostic on one already measured reduced-scene case.
Reuse the strict layer-off/on, historical raster and independent catalog
verification verbatim. Never infer module identity from a rejection reason.
Only bounded arm/view/marker counts are published.
"""
import argparse,collections,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_fifth_route_transport as transport
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_route_unresolved_reason_stage as reason
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as receipts
need=transport.need

SPOT_PIN="d4dd6ccb6be5ad37787b4836834def01506fdabb"
NATIVE_PIN="299a106c03412bc56876739b7b7adf051b6e99b5"
TARGET=0
ARMS=("a0","b0","a1")

def history():
    selected=reason.history()
    p=receipts.read(48064133100,SPOT_PIN);q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48064133100,147469591342,"6f838096791c4bfdd8344b4c101d7fc58622817e","success",35))
    need(p["artifact"]["log_and_api_metadata_agree"] is p["per_case_log_matches_aggregate"] is True)
    need(q["status"]=="OBSERVED_FIFTH_SOURCE_SPOT_TOGGLE_CENSUS" and q["layer_off_on_frames_exact"]==192 and q["physical_frames"]==384 and q["marker_windows"]==96)
    need(q["source_spot_schedule_readback_exact"] is q["historical_trilight_off_partition_exact"] is True)
    need([x["case_index"] for x in q["case_results"]]==[0,2])
    need(all(x["rgb_changed_both_backgrounds"]==x["conservative_same_route_rgb_changes"]==0 and x["both_views_same_unique_diagnostic_pair"] and x["off_to_on"]["all_contribution_masks_exact"] for x in q["case_results"]))
    need(q["original_effective_cookie_verified"] is q["original_lighting_verified"] is q["full_aba_module_identity_verified"] is q["game_runtime"] is False)
    p=receipts.read(48069219706,NATIVE_PIN);q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["inherited_controls"],p["authored_controls"],p["native_fixture_cases"])==(48069219706,147487270230,"5344f8261c6ed324e73dde27aa988f256db95fd2","success",12,9,4,10))
    need(p["source_free"] is p["native_fixture_passed"] is p["host_compile_verified"] is p["android_compile_verified"] is p["required_symbols_verified"] is p["artifact"]["log_and_api_metadata_agree"] is True)
    need((p["ndk"],p["abi"],p["target_api"])==("27.2.12479018","x86_64",30) and p["real_vulkan"] is p["actual_guest"] is p["actual_unresolved_reason_observed"] is False)
    need(q["status"]=="AUTHORED_ROUTE_REASON_CONTROLS" and q["errors"]==q["failures"]==0 and q["actual_unresolved_reason_observed"] is False)
    return selected["cases"][TARGET]

def classify_reasons(files,views,validate=None):
    # The existing strict archive parser and route verifier are prerequisites.
    # Report reasons per known marker; do not conflate bit totals with draw counts.
    summary=reason.summarize(files,markers=contract.MARKERS,validate=validate)
    rows={m:[] for m in contract.MARKERS}
    for name,b in files.items():
        if name.endswith(".json"):
            d=json.loads(b);rows[d["marker"]].append(d)
    need([v["view"] for v in views]==[0,1])
    need(summary["draw_records"]==12)
    out=[]
    for v in views:
        i=v["view"]
        for a,k in zip(ARMS,("baseline","candidate","rollback"),strict=True):
            prefix=f"{a}v{i}"
            e0,d,r,e1=(rows[prefix+x] for x in ("e0","d","r","e1"))
            need(not e0 and not e1 and len(d)==len(r)==1)
            z,w=d[0],r[0]
            # Reason metadata is not part of the old signature: compare it separately.
            need(z["reason_mask"]==w["reason_mask"] and z["complete"] is w["complete"] and z["dynamic_vertex"] is w["dynamic_vertex"])
            names=reason.reasons(z)
            expected=v[k]["status"]
            need((expected=="WINDOW_CONTAINS_UNRESOLVED_COMMANDS" and not z["complete"] and bool(names)) or
                 (expected=="ISOLATED_INDEXED_DRAW_PAIR" and z["complete"] and not names))
            out.append(dict(view=i,arm=k,draw_records=2,complete_draw_records=2 if z["complete"] else 0,
                rejection_reasons=names,draw_repeat_reason_exact=True,empty_draws=0,route_status=expected))
    need(len(out)==6)
    return dict(draw_records=summary["draw_records"],incomplete_records=summary["incomplete_records"],
                reason_counts=summary["reason_counts"],marker_reason_counts=summary["marker_reason_counts"],
                arm_views=out,original_isolation_gate_unchanged=True,module_identity_from_reasons=False)

def verify(a,o):
    expected=history();need(a.case_index==TARGET)
    # No monkeypatch: preserve all old checks and independently re-read trace.
    q=dict(status="INCONCLUSIVE",phase="history",case_index=TARGET)
    transport.verify(a,q)
    o["phase"]="historical_route"
    need(q["status"]=="OBSERVED_FIFTH_ISOLATED_VULKAN_ROUTE_CENSUS" and q["phase"]=="complete")
    need(q["layer_off_on_frames_exact"]==48 and q["marker_windows"]==24 and q["catalog_keys"]==564 and q["historical_raster_metrics_exact"] and q["receipt_pair_exact"] and q["both_clean_exit"] and q["four_inputs_exact"])
    # Preserve measured route topology; an unexpected change is a different result,
    # not evidence that the added instrumentation repaired original identity.
    o["selected_route"]=q
    need(q["views"]==expected["views"] and q["full_aba_pair_evidence_views"]==0 and q["actual_engine_selected_module_pairs_verified"] is False)
    o["phase"]="reason_attribution"
    z=classify_reasons(transport.archive(a.observed/"trace.tar"),q["views"])
    need(z["incomplete_records"]==8 and all(v["complete_draw_records"]==0 for v in z["arm_views"] if v["arm"]!="candidate"))
    need(all(v["complete_draw_records"]==2 and not v["rejection_reasons"] for v in z["arm_views"] if v["arm"]=="candidate"))
    o.update(status="OBSERVED_FIFTH_ORIGINAL_ROUTE_REJECTION_REASONS",phase="complete",case_index=TARGET,run_id=a.run_id,
        actual_guest=True,actual_unresolved_reason_observed=True,original_module_identity_verified=False,full_aba_module_identity_verified=False,
        actual_engine_selected_module_pairs_verified=False,layer_off_on_frames_exact=48,physical_frames=96,marker_windows=24,catalog_keys=564,
        historical_raster_metrics_exact=True,historical_route_views_exact=True,both_clean_exit=True,**z)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        files={};views=[];serial=0
        for i in range(2):
            view=dict(view=i)
            for a,k in zip(ARMS,("baseline","candidate","rollback"),strict=True):
                ok=a=="b0";view[k]=dict(status="ISOLATED_INDEXED_DRAW_PAIR" if ok else "WINDOW_CONTAINS_UNRESOLVED_COMMANDS")
                for suffix in ("d","r"):
                    m=f"{a}v{i}{suffix}";stem=m+"-"+str(serial);serial+=1
                    files[stem+".json"]=json.dumps(dict(schema=1,marker=m,kind="draw_indexed",count=12,instances=1,complete=ok,dynamic_vertex=False,reason_mask=0 if ok else 32|256,vertex_entry="main",fragment_entry="main" if ok else "",bindings=[],attributes=[],bound=[])).encode()
                    if ok:
                        for stage,model in (("vert",0),("frag",4)):files[stem+"."+stage+".spv"]=contract.Controls.fake_module(model,"main")
            views.append(view)
        return files,views
    def test_reason_counts_and_role(self):
        f,v=self.fixture();q=classify_reasons(f,v,lambda *_:None)
        self.assertEqual((q["draw_records"],q["incomplete_records"]),(12,8))
        self.assertEqual(q["reason_counts"],{"specialization_present":8,"fragment_stage_not_admitted":8})
        self.assertEqual(len(q["arm_views"]),6);self.assertFalse(q["module_identity_from_reasons"])
    def test_changed_repeat_rejected(self):
        f,v=self.fixture();k=next(k for k in f if k.startswith("a0v0r-") and k.endswith(".json"));d=json.loads(f[k]);d["reason_mask"]=8|128;f[k]=json.dumps(d).encode()
        with self.assertRaises(ValueError):classify_reasons(f,v,lambda *_:None)
    def test_wrong_role_and_missing_reason_rejected(self):
        f,v=self.fixture();v[0]["baseline"]["status"]="ISOLATED_INDEXED_DRAW_PAIR"
        with self.assertRaises(ValueError):classify_reasons(f,v,lambda *_:None)
        f,v=self.fixture();k=next(k for k in f if k.startswith("a0v0d-") and k.endswith(".json"));d=json.loads(f[k]);d["reason_mask"]=0;f[k]=json.dumps(d).encode()
        with self.assertRaises(ValueError):classify_reasons(f,v,lambda *_:None)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","verify"))
    for k in ("out","baseline","observed","bundle-verify","build","thread","apk","layer","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--case-index",type=int);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=a.case_index,actual_guest=False,actual_unresolved_reason_observed=False,original_module_identity_verified=False,full_aba_module_identity_verified=False,game_runtime=False,white_mesh_repair_verified=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_FIFTH_ROUTE_REASON_ACTUAL_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:verify(a,o)
        except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_ROUTE_REASON_ACTUAL "+json.dumps(o,sort_keys=True))
    if a.mode=="controls":return 0 if o["status"]=="AUTHORED_FIFTH_ROUTE_REASON_ACTUAL_CONTROLS" else 2
    return 0 if o["status"]=="OBSERVED_FIFTH_ORIGINAL_ROUTE_REJECTION_REASONS" and o["phase"]=="complete" and o["case_index"]==TARGET else 2
if __name__=="__main__":raise SystemExit(main())
