"""Third bounded tranche after independent reconciliation of prior WM02 evidence.

Do not treat identical raster summaries as unique repaired objects. Inspect
the currently acquired private mesh/renderer partition for cases 5 and 6,
without exporting IDs or claiming cross-run identity equivalence.
"""
import argparse,contextlib,copy,json,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
from tools.white_mesh_batch import wm02_active_second_tranche as second
from tools.white_mesh_batch import wm02_active_batch_scope as scope
from tools.white_mesh_batch import wm02_active_bundle_aba_contract as contract

need=trial.need;load=trial.load
EXPECTED=(4,8,9);EXCLUDED=frozenset((1,2,3,5,6,7))
HISTORY="48364787318-1"
ROOT=Path("clients/WHITE_MESH")

def reconcile_second(p):
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48364787318,148527772394,"202e67bd82e76cec615aedbbed61bf393fb20577","success",42,40))
    need(p["cleanup_success"] and p["artifact"]["log_api_match"] and p["artifact"]["id"]==16317601366)
    need(p["artifact"]["sha256"]=="876824156f0ba45fe09a0769a6376c8def2887f87ebce626930369363d0e3fa0")
    s=p["stage_observation"];plan=p["plan_observation"];q=p["observation"];r=p["router_observation"]
    rows=ledger.scope_projection(s,HISTORY)
    need(plan["run_id"]==q["run_id"]==r["run_id"]==HISTORY and q["status"]=="OBSERVED_WM02_SECOND_TRANCHE")
    need(r["wm02_exact_integrated_shader_admitted"] and r["wm02_router_totals"]["decoded"]==r["wm02_router_totals"]["calibrated_graph"]==31 and r["wm02_router_totals"]["metadata_exact"]==93)
    need(plan["selected_ordinals"]==q["selected_ordinals"]==[3,6,7])
    need(plan["prior_attempted_ordinals"]==q["previously_attempted_ordinals"]==[1,2,5])
    cases=p["case_observations"];need([x["ordinal"] for x in cases]==[3,6,7])
    results=[]
    for c in cases:
        i=c["ordinal"];pr,v,g=(c[k] for k in ("prepare","verify","guest"))
        ev=second.detailed_evidence(HISTORY,i,pr,v,g)
        ev.update(represented_renderers=rows[i]["represented_renderers"],prepared=pr.get("status")=="PREPARED_WM02_ACTIVE_BUNDLE_ABA",bundle_admitted=v.get("admitted") is True)
        results.append(ev)
    need(results==q["cases"])
    need(q["all_attempted_ordinals"]==sorted(EXCLUDED) and q["frames_verified"]==sum(x["frames"] for x in results)==96)
    need(q["admitted_pairs"]==sum(x["bundle_admitted"] for x in results)==2)
    need(q["outcome_counts"]==dict(Counter(x["state"] for x in results))=={"not_visible_both_views":2,"bundle_unproved":1})
    need(q["untouched_ready_pairs"]==sum(x["status"]=="packet_ready" and x["ordinal"] not in EXCLUDED for x in rows)==5)
    need(q["next_unattempted_ordinals"]==ledger.next_selection(rows,EXCLUDED)==list(EXPECTED))
    need(not q["game_runtime"] and not q["white_mesh_repair_verified"])
    return s

def retained_receipt(p,case):
    expected={5:(48372797085,148549292795,"003830a9911fa42dd4e965df512c746f5b5f8477",31,39,16322357082),
              6:(48376497648,148565195736,"ad69ada46ab7afbaa3723ac4830a40d6e4c7381f",31,45,16322314407)}
    need(case in expected and (p["run_id"],p["job_id"],p["head_sha"],p["successful_steps"],p["authored_controls"],p["artifact"]["id"])==expected[case])
    need(p["conclusion"]=="success" and p["cleanup_success"] and p["artifact"]["log_api_match"])
    run=f'{p["run_id"]}-1';v=p["retention_observation"];g=p["guest_observation"];q=p["observation"]
    need(v["run_id"]==g["run_id"]==q["run_id"]==run and v["case_index"]==g["case_index"]==q["case_index"]==case)
    need(v["admitted"] and v["instancing_axis_causal_discriminator"] and v["retention_keep_all_catalog_exact"] and v["graphics_file_bytes_restored"])
    need(v["keep_all_kept"]==[8,13,8,2] and v["recovered_keys_by_pass"]==[4,0,4,0])
    # Case6's pinned plain-guest wrapper omitted two non-claim flags.
    # Do not rewrite the authenticated receipt; normalize only for this
    # specific legacy schema, rejecting any affirmative flag.
    projected=dict(g)
    for k in ("original_lighting_verified","actual_route_capture"):
        if case==6 and k not in projected:
            projected[k]=False
        else:
            need(projected[k] is False)
    need(g["actual_guest_draw"] is False and g["original_payload_exported"] is False)
    e=second.detailed_evidence(run,case,p["prepare_observation"],v,projected)
    need(e["state"]=="stable_white_to_chromatic" and e["frames"]==48 and e["stable_views"]==2 and e["white_to_chromatic_positions"]==e["baseline_white_positions"]==732)
    need(q["views"]==g["views"] and q["stable_white_to_chromatic_views"]==2 and not q["game_runtime"] and not q["white_mesh_repair_verified"])
    return q["views"]

def history():
    second.actual_history()
    p=load(ROOT/"actual-48364787318.json");s=reconcile_second(p)
    old,_=second.history();ledger.compare_scope(old,s,second.HISTORY,HISTORY)
    a=load(ROOT/"actual-48372797085.json");b=load(ROOT/"actual-48376497648.json")
    need(retained_receipt(a,5)==retained_receipt(b,6))
    for p in (a,b):ledger.compare_scope(s,p["stage_observation"],HISTORY,f'{p["run_id"]}-1')
    return s

def choose(s,rows):
    old=history();safe=ledger.compare_scope(old,s,HISTORY,s["wm02_active_batch_run_id"])
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need(all(x["status"]==y["status"] and x["represented_renderers"]==y["represented_renderers"] for x,y in zip(rows,safe,strict=True)))
    ids=ledger.next_selection(safe,EXCLUDED)
    need(tuple(ids)==EXPECTED and not EXCLUDED.intersection(ids) and 0 not in ids)
    return ids

def private_partition(rows,safe):
    # No private path IDs, GUIDs, names, digests or coordinates leave this function.
    need(len(rows)==len(safe)==12 and [x["ordinal"] for x in rows]==list(range(12)))
    need([x["ordinal"] for x in safe]==list(range(12)))
    def key(x):
        need(type(x) in (list,tuple,int,str) and x not in ("",[],()))
        return json.dumps(x,sort_keys=True,separators=(",",":"))
    meshes=[key(x["mesh"]) for x in rows];renderers=[key(x["renderer"]) for x in rows];materials=[key(x["material"]) for x in rows]
    need(len(set(meshes))==len(set(renderers))==12 and len(set(materials))==7)
    need(sum(x["represented_renderers"] for x in rows)==56)
    ranks=[x["material_rank"] for x in safe]
    need(all((materials[i]==materials[j])==(ranks[i]==ranks[j]) for i in range(12) for j in range(12)))
    need(materials[5]==materials[6] and meshes[5]!=meshes[6] and renderers[5]!=renderers[6])
    return dict(private_source_partition_verified=True,distinct_source_mesh_keys=12,distinct_source_renderer_keys=12,distinct_source_material_keys=7,case5_case6_distinct_mesh_keys=True,case5_case6_distinct_renderer_keys=True,case5_case6_same_material_key=True,independent_cross_run_renderer_id_verified=False)

def private_case_compare(rows,run):
    a,b=[contract.packet_oracle(scope.ROOT/f"case-{i:02d}",rows[i]["input_sha256"]) for i in (5,6)]
    p,q=a["packet"],b["packet"]
    need(p["run_id"]==q["run_id"]==run)
    need((p["material_guid"],p["material_id"])==(q["material_guid"],q["material_id"]))
    need(a["numeric"]==b["numeric"] and a["keywords"]==b["keywords"] and p["slots"]==q["slots"])
    diff,zeros=contract.geo.compare_geometry(a["mesh"],b["mesh"])
    return dict(case5_case6_same_export_material_identity=True,case5_case6_numeric_keywords_slots_exact=True,
        case5_case6_export_geometry_equal_except_signed_zero=not diff,
        case5_case6_geometry_differing_fields_count=len(diff),case5_case6_geometry_signed_zero_differences=zeros,
        case5_case6_world_matrices_exact=p["world"]==q["world"],case5_case6_local_chains_exact=a["chain"]==b["chain"],
        case5_case6_vertex_counts_equal=p["vertex_count"]==q["vertex_count"],case5_case6_index_counts_equal=p["index_count"]==q["index_count"],
        historical_identical_raster_counts_not_unique_pixel_proof=True)

def select(a,o):
    s,rows=trial.stage_gate(a)
    audit=private_partition(rows,s["wm02_active_batch_cases"])
    audit.update(private_case_compare(rows,a.run_id))
    trial.select(a,o,selection=choose)
    need(o["selected_ordinals"]==list(EXPECTED))
    o.update(prior_attempted_ordinals=sorted(EXCLUDED),untouched_ready_pairs_before=5,untouched_ready_pairs_after_selection=2,
        previous_run_id=HISTORY,same_acquisition_identity_audit=audit)

def aggregate(a,o):
    s,rows=trial.stage_gate(a);ids=choose(s,rows);plan=load(a.plan)
    need(plan["run_id"]==a.run_id and plan["selected_ordinals"]==ids and plan["previous_run_id"]==HISTORY)
    need(plan["prior_attempted_ordinals"]==sorted(EXCLUDED))
    audit=private_partition(rows,s["wm02_active_batch_cases"]);audit.update(private_case_compare(rows,a.run_id))
    need(plan["same_acquisition_identity_audit"]==audit)
    results=[]
    for n,i in enumerate(ids,1):
        def read(k):
            p=a.out.parent/f"wm02-batch-{n}-{k}.json"
            return load(p) if p.is_file() else {}
        p,v,g=(read(k) for k in ("prepare","verify","guest-verify"))
        q=second.detailed_evidence(a.run_id,i,p,v,g,allow_mixed=True)
        q.update(represented_renderers=s["wm02_active_batch_cases"][i]["represented_renderers"],
            prepared=p.get("status")=="PREPARED_WM02_ACTIVE_BUNDLE_ABA",bundle_admitted=v.get("admitted") is True)
        results.append(q)
    o.update(status="OBSERVED_WM02_THIRD_TRANCHE",phase="complete",selected_ordinals=ids,
        previously_attempted_ordinals=sorted(EXCLUDED),all_attempted_ordinals=sorted(EXCLUDED|set(ids)),
        selected_pairs=len(ids),admitted_pairs=sum(x["bundle_admitted"] for x in results),
        drawn_pairs=sum(x.get("visible_candidate_views",0)>0 for x in results),
        visible_both_views_pairs=sum(x.get("visible_both_views",False) for x in results),
        frames_verified=sum(x["frames"] for x in results),stable_white_to_chromatic_pairs=sum(x["state"]=="stable_white_to_chromatic" for x in results),
        outcome_counts=dict(Counter(x["state"] for x in results)),cases=results,
        next_unattempted_ordinals=ledger.next_selection(s["wm02_active_batch_cases"],EXCLUDED|set(ids)),
        untouched_ready_pairs=2,same_acquisition_identity_audit=audit,independent_cross_run_renderer_id_verified=False)

class Controls(unittest.TestCase):
    def test_terminal_history_and_next_selection(self):
        s=history();self.assertEqual(choose(s,s["wm02_active_batch_cases"]),[4,8,9])
        self.assertEqual(ledger.next_selection(s["wm02_active_batch_cases"],EXCLUDED|set(EXPECTED)),[10,11])
    def test_scope_change_rejected(self):
        s=copy.deepcopy(history());s["wm02_active_batch_cases"][4]["depth"]+=1
        with self.assertRaises(ValueError):choose(s,s["wm02_active_batch_cases"])
    def test_historical_outcome_relabel_rejected(self):
        p=load(ROOT/"actual-48364787318.json");p["observation"]["cases"][1]["state"]="stable_white_to_chromatic"
        with self.assertRaises(ValueError):reconcile_second(p)
    def test_retention_without_causal_evidence_rejected(self):
        p=load(ROOT/"actual-48376497648.json");p["retention_observation"]["instancing_axis_causal_discriminator"]=False
        with self.assertRaises(ValueError):retained_receipt(p,6)
    def test_legacy_case6_nonclaim_projection(self):
        p=load(ROOT/"actual-48376497648.json")
        before=copy.deepcopy(p)
        retained_receipt(p,6)
        self.assertEqual(p,before)
        for k in ("original_lighting_verified","actual_route_capture"):
            q=copy.deepcopy(p);q["guest_observation"][k]=True
            with self.assertRaises(ValueError):retained_receipt(q,6)
    def test_private_partition_and_alias_rejected(self):
        s=history()["wm02_active_batch_cases"]
        r=[dict(x,mesh=["mesh",i],renderer=["renderer",i],material=["material",x["material_rank"]]) for i,x in enumerate(s)]
        q=private_partition(r,s);self.assertTrue(q["case5_case6_distinct_mesh_keys"])
        self.assertFalse(q["independent_cross_run_renderer_id_verified"])
        self.assertNotIn("mesh",q)
        r[6]["mesh"]=r[5]["mesh"]
        with self.assertRaises(ValueError):private_partition(r,s)
    def test_missing_or_black_is_not_repaired(self):
        q=second.detailed_evidence("1-1",4,{},{},{})
        self.assertEqual(q["state"],"prepare_unproved")
        self.assertEqual(q["frames"],0)
        second.Controls().test_historical_black_classification()

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","select","prepare-case","verify-case","prepare-guest","verify-guest","aggregate"))
    for k in ("out","stage","router-verify","plan","prepare","decoder","bundle-verify","aba-prepare","guest","build","thread","apk"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--trial",type=int);p.add_argument("--run-id");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,white_mesh_repair_verified=False,actual_guest_draw=False,android_runtime_draw_verified=False,production_modified=False,original_payload_exported=False,physical_phone=False,original_lighting_verified=False,actual_route_capture=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_WM02_THIRD_TRANCHE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_THIRD_TRANCHE_"+a.mode.upper().replace("-","_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_WM02_THIRD_TRANCHE_CONTROLS","PREPARED_WM02_ACTIVE_BATCH_TRIAL_PLAN","PREPARED_WM02_ACTIVE_BUNDLE_ABA",trial.aba.OBSERVED,"PREPARED_WM02_BATCH_GUEST",trial.guest.STATUS,"OBSERVED_WM02_THIRD_TRANCHE") else 2
if __name__=="__main__":raise SystemExit(main())
