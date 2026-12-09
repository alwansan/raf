"""Validate WM02 batch evidence and select a non-repeating next tranche.

An ordinal refers to a deterministic pair partition under the pinned source
and selection algorithm, not to a proven equivalent in-game renderer.
Missing evidence and nonwhite/no-change observations are not repairs.
No original assets are needed for the receipt-level controls.
"""
import argparse,json,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba

need=trial.need
SOURCE_FLAGS=("source_rehash_gate_passed","wm02_both_export_inventories_unchanged",
    "wm02_same_export_signed_zero_hierarchy_exact_matrices","wm02_full_texture_closure_verified",
    "wm02_active_batch_staged")
STATES={"historical_representative","packet_ready","packet_unproved","budget_deferred","texture_unproved"}

def scope_projection(s,run):
    need(s["status"]==trial.STATUS and all(s[k] is True for k in SOURCE_FLAGS))
    need(s["wm02_router_stage_run"]==s["wm02_active_batch_run_id"]==run)
    need((s["wm02_active_batch_pairs"],s["wm02_active_batch_active_renderers"],s["wm02_active_batch_materials"],s["wm02_active_batch_prior_representatives"])==(12,56,7,1))
    rows=s["wm02_active_batch_cases"]
    need([x["ordinal"] for x in rows]==list(range(12)) and rows[0]["status"]=="historical_representative")
    need(sum(x["represented_renderers"] for x in rows)==56 and {x["material_rank"] for x in rows}==set(range(7)))
    for i,r in enumerate(rows):
        need(type(r["represented_renderers"]) is int and r["represented_renderers"]>0 and type(r["depth"]) is int and 1<=r["depth"]<=256)
        need(r["status"] in STATES and (r["status"]=="historical_representative")== (i==0))
        need(type(r["source_top_pixels_exact"]) is bool)
        if r["status"]=="packet_ready":
            need(r["source_top_pixels_exact"] and r["slots"]==5 and 1<=r["textures"]<=5 and r["documents"]==2*r["depth"]+2)
    need(sum(r["status"]=="packet_ready" for r in rows)==s["wm02_active_batch_new_packets"])
    return rows

def next_selection(rows,excluded,limit=3):
    need(type(excluded) in (set,frozenset) and all(type(i) is int and 1<=i<=11 for i in excluded))
    # Never re-attempt a selected ordinal automatically, even if it failed.
    allowed=[dict(r,status="packet_unproved") if r["ordinal"] in excluded else r for r in rows]
    return trial.choose(allowed,allowed,limit)

def case_evidence(run,index,prepared,verified,observed,*,allow_mixed=False):
    need(type(allow_mixed) is bool)
    for r in (prepared,verified,observed):
        if r:need(r["run_id"]==run and r["case_index"]==index)
    p=prepared.get("status")=="PREPARED_WM02_ACTIVE_BUNDLE_ABA" and prepared.get("phase")=="complete"
    v=verified.get("admitted") is True
    if v:
        need(p);guest.admission(verified,run)
    observed_ok=observed.get("status")==guest.STATUS
    if not observed_ok:
        need(not observed.get("android_runtime_draw_verified"))
        return dict(ordinal=index,state="bundle_admitted_guest_unproved" if v else ("bundle_unproved" if p else "prepare_unproved"),frames=0,white_to_chromatic_positions=0,baseline_white_positions=0)
    need(v and observed["phase"]=="complete" and observed["backend"]=="Vulkan" and observed["guest_api"]==30 and observed["device_family"]=="lavapipe")
    need(observed["private_frames"]==48 and observed["actual_scene_loads"]==3 and observed["actual_exposed_slots_exact"]==15)
    need(all(observed[k] is True for k in ("all_bindings_stable","exact_repeat_rollback","transport_clean_exit","transport_four_input_byte_comparisons")))
    need(all(observed[k] is False for k in ("game_runtime","white_mesh_repair_verified","physical_phone","original_lighting_verified","actual_route_capture","XAPK")))
    rows=observed["views"];need([r["view"] for r in rows]==[0,1])
    changed=white=0;stable=reported_stable=black=0
    for r in rows:
        a,b,c=r["baseline"],r["candidate"],r["coverage"]
        count=c["baseline_white_to_candidate_chromatic_same_pixel"]
        total=a["exact_white"]
        fields=("baseline_white_to_candidate_chromatic_same_pixel","baseline_white_to_candidate_black_same_pixel","baseline_white_to_candidate_other","baseline_white_to_candidate_unobserved")
        need(all(type(c[k]) is int and c[k]>=0 for k in fields) and sum(c[k] for k in fields)==total)
        need(type(total) is int and 0<=count<=total<=16384)
        need(type(c["baseline_union"]) is int and type(c["candidate_union"]) is int and 0<=c["baseline_union"]<=16384 and 0<=c["candidate_union"]<=16384)
        need(r["repeat_and_rollback_exact"] is True)
        if r["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION":
            need(count>0 and c["dual_background_union_mask_equal"] is True and c["baseline_union"]==c["candidate_union"] and not c["baseline_white_to_candidate_unobserved"])
            reported_stable+=1
            if c["baseline_white_to_candidate_black_same_pixel"]:
                # Legacy label uses the black-background raster and does not
                # exclude exact-black contribution recovered on white.
                # Preserve the reported label; never count it as strict color.
                need(allow_mixed)
            else:stable+=1
        white+=total;changed+=count;black+=c["baseline_white_to_candidate_black_same_pixel"]
    need(observed["stable_white_to_chromatic_views"]==reported_stable)
    need(observed["candidate_no_magenta"]==all(r["candidate"]["magenta_like"]==0 for r in rows))
    visible=all(r["coverage"]["candidate_union"]>0 for r in rows)
    need(observed["android_runtime_draw_verified"] is visible)
    state=("stable_white_to_chromatic" if visible and stable>0 and observed["candidate_no_magenta"] else
           "draw_observed_other" if visible else "not_visible_both_views")
    if allow_mixed and black:
        state="mixed_chromatic_and_black" if changed else "white_to_black_observed"
    result=dict(ordinal=index,state=state,frames=48,white_to_chromatic_positions=changed,baseline_white_positions=white,stable_views=stable,visible_both_views=visible)
    if allow_mixed:result.update(reported_color_label_views=reported_stable,strict_no_black_color_views=stable)
    return result

def reconcile(s,plan,summary,receipts,run):
    rows=scope_projection(s,run)
    need(plan["run_id"]==summary["run_id"]==run and plan["status"]=="PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN" and summary["status"]=="OBSERVED_WM02_ACTIVE_BATCH_TRIAL")
    ids=trial.choose(rows,rows);need(plan["selected_ordinals"]==ids and list(receipts)==ids)
    need(plan["selected_new_pairs"]==len(ids)==summary["selected_pairs"])
    need(plan["deferred_ready_new_pairs"]==summary["deferred_ready_pairs"]==s["wm02_active_batch_new_packets"]-len(ids))
    need([r["ordinal"] for r in summary["cases"]]==ids)
    results=[]
    for ordinal,row in zip(ids,summary["cases"],strict=True):
        p,v,g=receipts[ordinal];e=case_evidence(run,ordinal,p,v,g)
        need(row["represented_renderers"]==rows[ordinal]["represented_renderers"])
        need(row["bundle_admitted"]==(v.get("admitted") is True) and row["guest_draw_verified"]==bool(e.get("visible_both_views")))
        # The original summary deliberately counts only visible drawn cases.
        need(row["frames_verified"]==(48 if e.get("visible_both_views") else 0))
        results.append(e)
    need(summary["admitted_pairs"]==sum(r["bundle_admitted"] for r in summary["cases"]))
    need(summary["drawn_pairs"]==sum(r["guest_draw_verified"] for r in summary["cases"]))
    need(summary["frames_verified"]==sum(r["frames_verified"] for r in summary["cases"]))
    counts=Counter(r["state"] for r in results)
    return dict(status="RECONCILED_WM02_BATCH_TRIAL_LEDGER",run_id=run,attempted_ordinals=ids,
        outcomes=results,outcome_counts=dict(counts),observed_frames=sum(r["frames"] for r in results),
        next_unattempted_ordinals=next_selection(rows,set(ids)),
        untouched_ready_pairs=sum(r["status"]=="packet_ready" and r["ordinal"] not in ids for r in rows),
        independent_cross_run_renderer_id_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)

def control_history():
    trial.trial_history()
    p=trial.load(Path("clients/WHITE_MESH/actual-48354189081.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
        (48354189081,148482707678,"18f041595e95277f829bbc06125c318345042242","success",7,5))
    need(p["cleanup_success"] and q["status"]=="AUTHORED_WM02_BATCH_LEDGER_CONTROLS" and q["controls"]==5 and q["errors"]==q["failures"]==0 and not q["actual_batch_reconciled"])

def reconcile_first_actual(p):
    """Consume a terminal, bounded log/API receipt; never infer from step success."""
    control_history()
    need((p["run_id"],p["job_id"],p["attempt"],p["head_sha"])==
        (48352227530,148475623324,1,"bac8299a3200d3c24c895ed7e216238797055c4e"))
    need(p["conclusion"] in ("success","failure") and p["cleanup_success"])
    art=p["artifact"];need(art["log_api_match"] is True and art["zip_opened"] is False)
    run="48352227530-1";s=p["stage_observation"];r=p["router_observation"];plan=p["plan_observation"]
    need(r["run_id"]==run and r["status"]==aba.router.OBSERVED and r["wm02_exact_integrated_shader_admitted"])
    need(r["wm02_router_totals"]["decoded"]==r["wm02_router_totals"]["calibrated_graph"]==31 and r["wm02_router_totals"]["metadata_exact"]==93)
    receipts={}
    cases=p["case_observations"];need([x["ordinal"] for x in cases]==plan["selected_ordinals"])
    for x in cases:
        need(set(x)=={"ordinal","prepare","verify","guest"})
        receipts[x["ordinal"]]=(x["prepare"],x["verify"],x["guest"])
    return reconcile(s,plan,p["observation"],receipts,run)

def compare_scope(previous,current,previous_run,current_run):
    a=scope_projection(previous,previous_run);b=scope_projection(current,current_run)
    # A changed readiness/shape is a new discriminator, not permission to
    # silently reuse ordinal-level historical proof.
    need(a==b)
    for k in ("wm02_active_ancestry_census","wm02_active_pixel_selection","wm02_active_batch_texture_results","wm02_active_batch_material_results","wm02_active_batch_top_coordinates"):
        need(previous[k]==current[k])
    return b

class Controls(unittest.TestCase):
    def test_history(self):trial.trial_history()
    def fixture(self):
        rows=[dict(ordinal=i,status="packet_ready",material_rank=i%7,represented_renderers=4+(i<8),depth=9,documents=20,slots=5,textures=3,source_top_pixels_exact=True) for i in range(12)]
        rows[0]["status"]="historical_representative"
        s=dict(status=trial.STATUS,wm02_router_stage_run="1-1",wm02_active_batch_run_id="1-1",wm02_active_batch_pairs=12,
            wm02_active_batch_active_renderers=56,wm02_active_batch_materials=7,wm02_active_batch_prior_representatives=1,
            wm02_active_batch_cases=rows,wm02_active_batch_new_packets=11,**{k:True for k in SOURCE_FLAGS})
        return s
    def test_next_never_repeats(self):
        s=self.fixture();r=scope_projection(s,"1-1")
        self.assertEqual(next_selection(r,{1,2,3}),[4,5,6])
        self.assertEqual(next_selection(r,set(range(1,12))),[])
    def test_scope_count_drift(self):
        s=self.fixture();s["wm02_active_batch_cases"][1]["represented_renderers"]+=1
        with self.assertRaises(ValueError):scope_projection(s,"1-1")
    def test_case_missing_and_identity(self):
        q=case_evidence("1-1",2,{}, {}, {})
        self.assertEqual(q["state"],"prepare_unproved")
        with self.assertRaises(ValueError):case_evidence("1-1",2,{"run_id":"1-1","case_index":3},{},{})
        with self.assertRaises(ValueError):case_evidence("1-1",2,{},{"run_id":"1-1","case_index":2,"admitted":True},{})
    def test_nonwhite_is_not_repair(self):
        p=dict(run_id="1-1",case_index=2,status="PREPARED_WM02_ACTIVE_BUNDLE_ABA",phase="complete")
        v=dict(run_id="1-1",case_index=2,status=aba.OBSERVED,phase="complete",admitted=True,editor_aba_arms_built=3,
            editor_aba_original_files_restored=True,editor_aba_phase="complete",actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False,**{k:True for k in guest.ADMISSION_FLAGS})
        row=dict(view=0,baseline=dict(exact_white=0),candidate=dict(magenta_like=0),coverage=dict(baseline_white_to_candidate_chromatic_same_pixel=0,baseline_white_to_candidate_black_same_pixel=0,baseline_white_to_candidate_other=0,baseline_white_to_candidate_unobserved=0,baseline_union=10,candidate_union=10,dual_background_union_mask_equal=True),repeat_and_rollback_exact=True,classification="OTHER")
        g=dict(run_id="1-1",case_index=2,status=guest.STATUS,phase="complete",backend="Vulkan",guest_api=30,device_family="lavapipe",private_frames=48,actual_scene_loads=3,actual_exposed_slots_exact=15,all_bindings_stable=True,exact_repeat_rollback=True,transport_clean_exit=True,transport_four_input_byte_comparisons=True,game_runtime=False,white_mesh_repair_verified=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False,XAPK=False,views=[row,dict(row,view=1)],stable_white_to_chromatic_views=0,candidate_no_magenta=True,android_runtime_draw_verified=True)
        self.assertEqual(case_evidence("1-1",2,p,v,g)["state"],"draw_observed_other")
        g["views"][0]["classification"]="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"
        with self.assertRaises(ValueError):case_evidence("1-1",2,p,v,g)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--receipt",type=Path);a=p.parse_args()
    if a.receipt is not None:
        q=dict(status="INCONCLUSIVE",actual_batch_reconciled=False,actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
        try:q.update(reconcile_first_actual(trial.load(a.receipt)),actual_batch_reconciled=True)
        except Exception as ex:q.update(failure_type=type(ex).__name__,failure_reason="receipt_gate")
        a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_BATCH_LEDGER_RECONCILE "+json.dumps(q,sort_keys=True))
        return 0 if q["actual_batch_reconciled"] else 2
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_BATCH_LEDGER_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_batch_reconciled=False,actual_guest_draw=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_BATCH_LEDGER_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
