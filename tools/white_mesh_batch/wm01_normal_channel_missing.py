"""Preserve already admitted A/G results, execute only missing R/B.

The old runner's private files were removed. Cross-run comparisons are
aggregate historical counter checks, not byte-equality claims. All new
channels must independently pass the unchanged full actual verifier.
"""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_normal_channel_actual as actual

need=actual.need;load=actual.load
PRIOR=Path("clients/WHITE_MESH/actual-47581837630.json")

def admitted(q,ch):
    need(q["status"]=="OBSERVED_CASE2_ISOLATED_NORMAL_CHANNEL" and q["phase"]=="complete" and q["channel"]==ch and q["case_index"]==2)
    need(q["layer_off_on_frames_exact"]==64 and q["exact_route_markers"]==8 and q["lane_ordinal"]==0 and q["key_ordinal"]==20)
    need(all(q[k] is True for k in ("all_same_module_pair","both_clean_exit","four_inputs_exact","receipt_pair_exact","same_native_object_verified","historical_baselines_exact","static_named_sample_sites_exact")))
    p=q["payload_audit"];need(p["channel"]==ch and p["exact_single_channel_inversion"] is True and p["bytes"]==5592404 and p["levels"]==11 and p["changed_target_texels"]==1398101 and p["unchanged_other_channel_bytes"]==4194303)
    r=q["raster"];need(r["private_frames"]==64 and r["native_rollback_exact"] is r["frame_digests_exact"] is r["repeat_exact"] is True and [v["view"] for v in r["views"]]==[0,1])
    need([v["etc_observable_positions"] for v in r["views"]]==[365,254])
    for v in r["views"]:
        for k in ("isolated_channel_effect","native_context"):
            x=v[k];need(x["exact_rollback"] is x["repeat_exact"] is True and x["baseline_union"]==v["etc_observable_positions"])
            need(x["baseline_union"]==x["intersection"]+x["lost"] and x["variant_union"]==x["intersection"]+x["gained"])
    return q

def history():
    actual.history()
    a=load(PRIOR)
    need(a["run_id"]==47581837630 and a["run_attempt"]==1 and a["job_id"]==145867821851 and a["head_sha"]=="c26b579dfad3a2204f7275d11abfce8ae06f7e7a" and a["conclusion"]=="failure" and a["authored_controls"]==79)
    need(a["bundle_observation"]["total_exact_candidate_pairs_across_cases"]==2096 and a["integrated_observation"]["source_named_graph_exact_pairs"]==524)
    need([q["channel"] for q in a["observation"]]==["A","G","R"] and a["unexecuted_channels"]==["B"])
    p,g,r=a["observation"];admitted(p,"A");admitted(g,"G")
    need(r["status"]=="INCONCLUSIVE" and r["phase"]=="paired_guest" and r["failure_type"]=="FileNotFoundError" and not r["guest_checkpoints"]["baseline"]["receipt_present"] and not r["guest_checkpoints"]["observed"]["receipt_present"])
    b=a["boot"][-1];need(b["exit"]==1 and b["phase"]=="app_ready" and b["process_alive"] is True and b["ready_pulled"] is b["receipt_pulled"] is b["input_published"] is b["original_assets_loaded"] is False)
    need(len(a["transport"])==4 and len(a["boot"])==5 and all(x["clean_exit"] is True for x in a["transport"]))
    need([v["isolated_channel_effect"]["changed_rgb_black"] for v in p["raster"]["views"]]==[225,226])
    need([v["isolated_channel_effect"]["changed_rgb_black"] for v in g["raster"]["views"]]==[218,235])
    need([sum(v["isolated_channel_effect"]["max_rgb_error_sum_black"] for v in q["raster"]["views"]) for q in (p,g)]==[933,2706])
    need(all(v["isolated_channel_effect"]["dual_background_rgb_union_mask_equal"] is True for q in (p,g) for v in q["raster"]["views"]))
    need([v["native_context"] for v in p["raster"]["views"]]==[v["native_context"] for v in g["raster"]["views"]])
    return p,g

def aggregate(folder,run_id,out):
    o=dict(status="INCONCLUSIVE",phase="history",channels=[],prior_run_id="47581837630-1",current_run_id=run_id,
        cross_run_baseline_bytes_exact=False,cross_run_module_bytes_exact=False,game_runtime=False,physical_phone=False,
        original_encoding_verified=False,shader_channel_consumption_proven=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        p,g=history();o["phase"]="new_channels"
        for ch,q in (("A",p),("G",g),("R",None),("B",None)):
            if q is None:q=admitted(load(folder/("normal-channel-"+ch+".json")),ch)
            need([v["native_context"] for v in q["raster"]["views"]]==[v["native_context"] for v in p["raster"]["views"]])
            rows=[v["isolated_channel_effect"] for v in q["raster"]["views"]]
            o["channels"].append(dict(channel=ch,evidence_run_id="47581837630-1" if ch in ("A","G") else run_id,
                private_frames_per_arm=64,exact_route_markers=8,
                changed_rgb_black=sum(x["changed_rgb_black"] for x in rows),changed_rgb_white=sum(x["changed_rgb_white"] for x in rows),
                max_rgb_error_sum_black=sum(x["max_rgb_error_sum_black"] for x in rows),max_rgb_error_gt32_black=sum(x["max_rgb_error_gt32_black"] for x in rows),
                lost=sum(x["lost"] for x in rows),gained=sum(x["gained"] for x in rows),
                equal_union_views=sum(x["dual_background_rgb_union_mask_equal"] for x in rows),views=rows))
        o.update(status="OBSERVED_FOUR_NORMAL_CHANNEL_CONTRASTS_ACROSS_TWO_RUNS",phase="complete",historical_native_context_counters_exact=True,prior_admitted_channels=2,current_admitted_channels=2,paired_frame_comparisons=256)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NORMAL_CHANNEL_COMBINED "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_reject_unadmitted(self):
        a,g=history()
        for bad in (dict(a,status="INCONCLUSIVE"),dict(a,exact_route_markers=7),dict(a,same_native_object_verified=False)):
            with self.assertRaises(ValueError):admitted(bad,"A")
        with self.assertRaises(ValueError):admitted(g,"A")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("authorize","aggregate"));p.add_argument("--folder",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="authorize":
        history();print("WM01_MISSING_CHANNELS_AUTHORIZED=R,B prior_A_G_retained=true");return 0
    return aggregate(a.folder,a.run_id,a.out)
if __name__=="__main__":raise SystemExit(main())
