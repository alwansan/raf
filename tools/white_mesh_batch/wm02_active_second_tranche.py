"""Continue the untouched active WM02 representatives without replay.
The first tranche's two blocked cases have separate targeted investigations.
Only deterministic scope equality and independently reconciled terminal
evidence authorize selection. No independent cross-run renderer ID claim.
"""
import argparse,contextlib,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger

need=trial.need;load=trial.load
EXPECTED=(3,6,7)
EXCLUDED=frozenset((1,2,5))
HISTORY="48352227530-1"

def history():
    p=load(Path("clients/WHITE_MESH/actual-48352227530.json"))
    r=ledger.reconcile_first_actual(p)
    h=load(Path("clients/WHITE_MESH/actual-48358319096.json"));q=h["observation"]
    need((h["run_id"],h["job_id"],h["head_sha"],h["conclusion"],h["successful_steps"],h["authored_controls"])==
         (48358319096,148497587132,"5793f4c1f992cabf525373146e93e1566702c9b3","success",7,5))
    need(h["cleanup_success"] and h["artifact"]["log_api_match"] and q["actual_batch_reconciled"])
    need(all(q[k]==v for k,v in r.items()))
    need(set(r["attempted_ordinals"])==EXCLUDED and tuple(r["next_unattempted_ordinals"])==EXPECTED and r["untouched_ready_pairs"]==8)
    need(r["outcome_counts"]=={"stable_white_to_chromatic":1,"bundle_unproved":1,"not_visible_both_views":1})
    return p["stage_observation"],r

def actual_history():
    history()
    p=load(Path("clients/WHITE_MESH/actual-48362558676.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48362558676,148512770440,"c6880bf069bf7f99881a1e61124c1eb49a1173bc","success",7,5))
    need(p["cleanup_success"] and q["status"]=="AUTHORED_WM02_SECOND_TRANCHE_CONTROLS" and q["controls"]==5 and q["errors"]==q["failures"]==0 and not q["actual_guest_draw"])
    p=load(Path("clients/WHITE_MESH/actual-48359109523.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48359109523,148500408284,"f5ddd273b535fc28df847920c3af7bd3d27369e0","success",33,39))
    need(p["cleanup_success"] and q["case_index"]==2 and q["marked_view"]==1 and q["actual_route_capture"] and q["historical_white_to_black_reproduced"])
    need(q["layer_off_on_frames_exact"] and q["candidate_route"]["unique_projected_key"] and q["baseline_white_positions"]==q["candidate_black_positions"]==440)
    need(not q["original_engine_selection_verified"] and not q["game_runtime"])

def choose(s,rows):
    old,r=history()
    safe=ledger.compare_scope(old,s,HISTORY,s["wm02_active_batch_run_id"])
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need(all(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"] for x,y in zip(rows,safe,strict=True)))
    ids=ledger.next_selection(safe,set(r["attempted_ordinals"]))
    need(tuple(ids)==EXPECTED and not EXCLUDED.intersection(ids) and 0 not in ids)
    return ids

def select(a,o):
    trial.select(a,o,selection=choose)
    need(tuple(o["selected_ordinals"])==EXPECTED)
    o.update(prior_attempted_ordinals=sorted(EXCLUDED),untouched_ready_pairs_before=8,
        untouched_ready_pairs_after_selection=5,previous_run_id=HISTORY,
        independently_verified_cross_run_renderer_id=False)

def detailed_evidence(run,index,p,v,g,*,allow_mixed=False):
    q=ledger.case_evidence(run,index,p,v,g,allow_mixed=allow_mixed)
    if q["frames"]==0:return q
    rows=g["views"]
    q.update(white_to_black_positions=sum(x["coverage"]["baseline_white_to_candidate_black_same_pixel"] for x in rows),
        white_to_unobserved_positions=sum(x["coverage"]["baseline_white_to_candidate_unobserved"] for x in rows),
        visible_baseline_views=sum(x["coverage"]["baseline_union"]>0 for x in rows),
        visible_candidate_views=sum(x["coverage"]["candidate_union"]>0 for x in rows),
        empty_both_views=sum(x["coverage"]["baseline_union"]==x["coverage"]["candidate_union"]==0 for x in rows))
    # Black contributions on black background must not be called missing geometry.
    if q["white_to_black_positions"] and not q["white_to_chromatic_positions"]:
        q["color_disposition"]="white_to_black_observed"
    elif q["white_to_chromatic_positions"] and q["white_to_black_positions"]:
        q["color_disposition"]="mixed_chromatic_and_black"
    elif q["state"]=="stable_white_to_chromatic":
        q["color_disposition"]="stable_white_to_chromatic"
    else:q["color_disposition"]="no_confirmed_white_to_chromatic"
    return q

def aggregate(a,o):
    s,rows=trial.stage_gate(a);ids=choose(s,rows);plan=load(a.plan)
    need(plan["run_id"]==a.run_id and plan["selected_ordinals"]==ids and plan["previous_run_id"]==HISTORY)
    need(plan["prior_attempted_ordinals"]==sorted(EXCLUDED))
    results=[]
    for n,i in enumerate(ids,1):
        def read(suffix):
            p=a.out.parent/f"wm02-batch-{n}-{suffix}.json"
            return load(p) if p.is_file() else {}
        p,v,g=(read(k) for k in ("prepare","verify","guest-verify"))
        q=detailed_evidence(a.run_id,i,p,v,g)
        q.update(represented_renderers=s["wm02_active_batch_cases"][i]["represented_renderers"],
            prepared=p.get("status")=="PREPARED_WM02_ACTIVE_BUNDLE_ABA",bundle_admitted=v.get("admitted") is True)
        results.append(q)
    from collections import Counter
    o.update(status="OBSERVED_WM02_SECOND_TRANCHE",phase="complete",selected_ordinals=ids,
        previously_attempted_ordinals=sorted(EXCLUDED),all_attempted_ordinals=sorted(EXCLUDED|set(ids)),
        selected_pairs=len(ids),admitted_pairs=sum(x["bundle_admitted"] for x in results),
        drawn_pairs=sum(x.get("visible_candidate_views",0)>0 for x in results),
        visible_both_views_pairs=sum(x.get("visible_both_views",False) for x in results),
        frames_verified=sum(x["frames"] for x in results),
        stable_white_to_chromatic_pairs=sum(x["state"]=="stable_white_to_chromatic" for x in results),
        outcome_counts=dict(Counter(x["state"] for x in results)),cases=results,
        next_unattempted_ordinals=ledger.next_selection(s["wm02_active_batch_cases"],EXCLUDED|set(ids)),
        untouched_ready_pairs=5,independent_cross_run_renderer_id_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_untouched_selection(self):
        s,_=history();self.assertEqual(choose(s,s["wm02_active_batch_cases"]),[3,6,7])
    def test_scope_drift_rejected(self):
        import copy
        s,_=history();s=copy.deepcopy(s);s["wm02_active_batch_cases"][3]["depth"]+=1
        with self.assertRaises(ValueError):choose(s,s["wm02_active_batch_cases"])
    def test_missing_evidence_not_success(self):
        q=detailed_evidence("1-1",3,{},{},{})
        self.assertEqual(q["frames"],0);self.assertEqual(q["state"],"prepare_unproved")
    def test_historical_black_classification(self):
        p=load(Path("clients/WHITE_MESH/actual-48352227530.json"))
        c=p["case_observations"][1]
        q=detailed_evidence(HISTORY,2,c["prepare"],c["verify"],c["guest"])
        self.assertEqual(q["white_to_black_positions"],440);self.assertEqual(q["visible_candidate_views"],1)
        self.assertEqual(q["color_disposition"],"white_to_black_observed");self.assertEqual(q["frames"],48)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","select","prepare-case","verify-case","prepare-guest","verify-guest","aggregate"))
    for k in ("out","stage","router-verify","plan","prepare","decoder","bundle-verify","aba-prepare","guest","build","thread","apk"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--trial",type=int);p.add_argument("--run-id");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,white_mesh_repair_verified=False,actual_guest_draw=False,android_runtime_draw_verified=False,production_modified=False,original_payload_exported=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_SECOND_TRANCHE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                actual_history()
                if a.mode=="select":select(a,o)
                elif a.mode=="prepare-case":trial.prepare_case(a,o,selection=choose)
                elif a.mode=="verify-case":trial.verify_case(a,o,selection=choose)
                elif a.mode=="aggregate":aggregate(a,o)
                else:trial.guest_case(a,o,a.mode=="prepare-guest",selection=choose)
        except Exception as ex:o.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_SECOND_TRANCHE_"+a.mode.upper().replace("-","_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_SECOND_TRANCHE_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",trial.aba.OBSERVED,"PREPARED_WM02_BATCH_GUEST",trial.guest.STATUS,"OBSERVED_WM02_SECOND_TRANCHE") else 2
if __name__=="__main__":raise SystemExit(main())
