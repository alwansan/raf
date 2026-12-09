"""Final untouched WM02 representative tranche; never replay previous ordinals.

Source-free history reconciles terminal third-tranche receipts without
changing its failed job conclusion. Actual workflow must additionally
authenticate the independent terminal reconciliation control receipt.
"""
import argparse,contextlib,copy,json,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
from tools.white_mesh_batch import wm02_active_second_tranche as second
from tools.white_mesh_batch import wm02_third_tranche_reconcile as prior

need=trial.need;load=trial.load
EXPECTED=(10,11);EXCLUDED=frozenset(range(1,10))
HISTORY=prior.RUN

def history():
    p=prior.receipt();q=prior.reconcile(p)
    need(q["status"]=="RECONCILED_WM02_THIRD_TRANCHE_TERMINAL_RECEIPTS")
    need(q["source_run_id"]==HISTORY and q["source_conclusion"]=="failure" and q["source_failed_step"]==35)
    need(q["all_attempted_ordinals"]==sorted(EXCLUDED) and q["next_unattempted_ordinals"]==list(EXPECTED))
    need(q["frames_verified"]==144 and q["admitted_pairs"]==3)
    need(q["source_free_reconciliation"] and not q["game_runtime"] and not q["white_mesh_repair_verified"])
    auth=load(Path("clients/WHITE_MESH/actual-48396360120.json"));a=auth["observation"]
    need((auth["run_id"],auth["job_id"],auth["head_sha"],auth["conclusion"],auth["successful_steps"],auth["authored_controls"])==
        (48396360120,148633719156,"00bf15663b30e3450bc9ed390f033de3e59c21be","success",7,6))
    need(auth["cleanup_success"] and auth["artifact"]["log_api_match"] and auth["artifact"]["id"]==16331061356 and auth["artifact"]["sha256"]=="0222685afd721981107c66fcb2d5020a7fea5b6e77a55b2374f9cb2d05df2106")
    need(a==dict(q,controls=6,errors=0,failures=0))
    return p["stage_observation"],q

def choose(s,rows):
    old,q=history();safe=ledger.compare_scope(old,s,HISTORY,s["wm02_active_batch_run_id"])
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need(all(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"] for x,y in zip(rows,safe,strict=True)))
    ids=ledger.next_selection(safe,EXCLUDED)
    need(tuple(ids)==EXPECTED and not EXCLUDED.intersection(ids) and 0 not in ids)
    for i,depth,docs,rank in ((10,10,22,5),(11,5,12,6)):
        r=safe[i]
        need((r["depth"],r["documents"],r["material_rank"],r["files"],r["textures"],r["slots"],r["represented_renderers"])==(depth,docs,rank,14,3,5,1))
        need(r["status"]=="packet_ready")
    need(q["next_unattempted_ordinals"]==ids)
    return ids

def select(a,o):
    trial.select(a,o,selection=choose)
    need(o["selected_ordinals"]==list(EXPECTED))
    o.update(prior_attempted_ordinals=sorted(EXCLUDED),untouched_ready_pairs_before=2,
        untouched_ready_pairs_after_selection=0,previous_run_id=HISTORY,
        prior_terminal_failure_preserved=True,independent_cross_run_renderer_id_verified=False)

def evidence(run,i,p,v,g):
    q=second.detailed_evidence(run,i,p,v,g,allow_mixed=True)
    q.update(prepared=p.get("status")=="PREPARED_WM02_ACTIVE_BUNDLE_ABA",bundle_admitted=v.get("admitted") is True)
    if q["frames"]==0:
        q.update(residual_exact_white_positions=None,all_baseline_white_removed_observed=False,
            candidate_all_white_positions_chromatic_observed=False)
        return q
    rows=g["views"];white=sum(x["candidate"]["exact_white"] for x in rows)
    need(type(white) is int and 0<=white<=32768)
    q.update(residual_exact_white_positions=white,
        all_baseline_white_removed_observed=q["baseline_white_positions"]>0 and white==0 and q["white_to_unobserved_positions"]==0 and q["visible_both_views"],
        candidate_all_white_positions_chromatic_observed=q["baseline_white_positions"]>0 and q["white_to_chromatic_positions"]==q["baseline_white_positions"] and q["visible_both_views"] and q["strict_no_black_color_views"]==2)
    return q

def aggregate(a,o):
    s,rows=trial.stage_gate(a);ids=choose(s,rows);plan=load(a.plan)
    need(plan["run_id"]==a.run_id and plan["selected_ordinals"]==ids and plan["previous_run_id"]==HISTORY)
    need(plan["prior_attempted_ordinals"]==sorted(EXCLUDED) and plan["prior_terminal_failure_preserved"])
    results=[]
    for n,i in enumerate(ids,1):
        def read(k):
            p=a.out.parent/f"wm02-batch-{n}-{k}.json"
            return load(p) if p.is_file() else {}
        p,v,g=(read(k) for k in ("prepare","verify","guest-verify"))
        q=evidence(a.run_id,i,p,v,g);q["represented_renderers"]=s["wm02_active_batch_cases"][i]["represented_renderers"]
        results.append(q)
    all_attempted=EXCLUDED|set(ids)
    need(all_attempted==frozenset(range(1,12)))
    next_ids=ledger.next_selection(s["wm02_active_batch_cases"],all_attempted);need(next_ids==[])
    o.update(status="OBSERVED_WM02_FINAL_TRANCHE",phase="complete",selected_ordinals=ids,
        previously_attempted_ordinals=sorted(EXCLUDED),all_attempted_ordinals=sorted(all_attempted),
        selected_pairs=len(ids),admitted_pairs=sum(x["bundle_admitted"] for x in results),
        frames_verified=sum(x["frames"] for x in results),visible_both_views_pairs=sum(x.get("visible_both_views",False) for x in results),
        outcome_counts=dict(Counter(x["state"] for x in results)),cases=results,next_unattempted_ordinals=next_ids,
        untouched_ready_pairs=0,all_original_new_ordinals_attempted=True,all_original_renderers_repaired=False,
        independent_cross_run_renderer_id_verified=False)

class Controls(unittest.TestCase):
    def test_terminal_history_and_last_selection(self):
        s,q=history();self.assertEqual(choose(s,s["wm02_active_batch_cases"]),[10,11])
        self.assertEqual(ledger.next_selection(s["wm02_active_batch_cases"],EXCLUDED|set(EXPECTED)),[])
    def test_scope_change_rejected(self):
        s=copy.deepcopy(history()[0]);s["wm02_active_batch_cases"][11]["depth"]+=1
        with self.assertRaises(ValueError):choose(s,s["wm02_active_batch_cases"])
    def test_replay_ordinal_rejected(self):
        s=history()[0];rows=copy.deepcopy(s["wm02_active_batch_cases"]);rows[10]["ordinal"]=9
        with self.assertRaises(ValueError):choose(s,rows)
    def test_mixed_and_residual_white_not_full_repair(self):
        cases=prior.receipt()["case_observations"]
        a,b=[evidence(HISTORY,c["ordinal"],c["prepare"],c["verify"],c["guest"]) for c in (cases[0],cases[2])]
        self.assertEqual(a["state"],"mixed_chromatic_and_black")
        self.assertFalse(a["candidate_all_white_positions_chromatic_observed"])
        self.assertEqual(b["residual_exact_white_positions"],1266)
        self.assertFalse(b["all_baseline_white_removed_observed"])
    def test_missing_evidence_not_removed(self):
        q=evidence("1-1",10,{},{},{})
        self.assertEqual(q["state"],"prepare_unproved")
        self.assertIsNone(q["residual_exact_white_positions"])
        self.assertFalse(q["all_baseline_white_removed_observed"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","select","prepare-case","verify-case","prepare-guest","verify-guest","aggregate"))
    for k in ("out","stage","router-verify","plan","prepare","decoder","bundle-verify","aba-prepare","guest","build","thread","apk"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--trial",type=int);p.add_argument("--run-id");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,white_mesh_repair_verified=False,actual_guest_draw=False,android_runtime_draw_verified=False,production_modified=False,original_payload_exported=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_FINAL_TRANCHE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            with a.out.with_suffix(".private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                history()
                if a.mode=="select":select(a,o)
                elif a.mode=="prepare-case":trial.prepare_case(a,o,selection=choose)
                elif a.mode=="verify-case":trial.verify_case(a,o,selection=choose)
                elif a.mode=="aggregate":aggregate(a,o)
                else:trial.guest_case(a,o,a.mode=="prepare-guest",selection=choose)
        except Exception as ex:o.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_FINAL_TRANCHE_"+a.mode.upper().replace("-","_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_FINAL_TRANCHE_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",trial.aba.OBSERVED,"PREPARED_WM02_BATCH_GUEST",trial.guest.STATUS,"OBSERVED_WM02_FINAL_TRANCHE") else 2
if __name__=="__main__":raise SystemExit(main())
