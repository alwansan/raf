#!/usr/bin/env python3
"""Rank-four authenticated exact and candidate-only projected named Vulkan pairs.
No stage sharing admission, Unity, production install, game or device claim.
"""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_fourth_weighted_residual_translation_routes as fourth
from scripts import gt_p05_second_weighted_residual_named_pairs as named
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts.w1_recover_depth_passes import variant_key
from scripts.gt_keyword_candidate_plan import mode_of
from scripts.gt_p05_second_weighted_residual_named_pairs import choose,directory_map,route_test

need=fourth.need
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-fourth-weighted-residual-translation-routes-actual-49126081319.json")
PAIRS=[8,13,8,4]
ORPHANS=[8,0,0,0]
MODES=["ForwardBase","ForwardAdd","Deferred","ShadowCaster"]

def prior():
    r=json.loads(PROOF.read_text());q=r["observed"];a=q["route_audit"]
    need(r["run"]==49126081319 and r["head"]=="5dab0b786365a53cf76c19debf05c55d8ea18180" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["rank"]==4 and q["source_candidate"]==fourth.previous()["anonymous_priority"][3] and q["all_original_stages_roundtrip_valid"] and q["route_audit_completed"] and q["source_unique_programs"]==58 and q["source_stage_slots"]==74,"prior_translation")
    need(a["metadata_states"]=={"decoded":74} and a["distinct_decoded_parameter_blobs"]==46 and a["projection_population"]=={"unique_one_bit_orphan_superset":8} and [p["exact_pairs"] for p in a["passes"]]==PAIRS and [p["source_pass_mode"] for p in a["passes"]]==MODES and all(p["exact_signature"]["compatible"]==p["exact_pairs"] for p in a["passes"]) and all(o["signature"]=="compatible" for p in a["passes"] for o in p["anonymous_orphan_observations"]),"prior_routes")
    return q

def analyze(tree,private):
    pc=second.pc;parsed=tree["m_ParsedForm"]
    tables=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"table")
    table=tables[0]
    pairs,orphans,passes,distinct=av.enumerate_all(parsed,table,variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(4,33,8,58))
    need([p["matched_pairs"] for p in passes]==PAIRS and [p["unmatched_vertex"] for p in passes]==ORPHANS and all(p["unmatched_fragment"]==0 for p in passes) and [mode_of(p["original_state"]) for p in passes]==MODES,"source_pass_population")
    packet,stats=kr.keyword_routes(parsed,pairs,orphans,passes)
    need(stats["source_exact_keyword_routes_by_pass"]==PAIRS and stats["source_unmatched_vertex_keyword_sets_by_pass"]==ORPHANS,"keyword_routes")
    names=parsed["m_KeywordNames"];candidates=[];removed=[]
    for o in orphans:
        pair,bit=choose(o,pairs,names,distinct);candidates.append(pair);removed.append(bit)
    identities={(p["subshader"],p["pass"],p["fs"]["player_bucket"],p["fs"]["bucket_ordinal"]) for p in candidates}
    folders=directory_map(tree,private,distinct)
    tests=private/"pair-tests";tests.mkdir(mode=0o700)
    rows=[]
    for label,collection in (("exact",pairs),("projected",candidates)):
        for p in collection:
            r=route_test(p,passes,table,folders,tests)
            rows.append(dict(kind=label,pass_ordinal=p["pass"],**r))
    summaries={}
    for label in ("exact","projected"):
        items=[r for r in rows if r["kind"]==label]
        summaries[label]=dict(tested=len(items),named_pairs=sum(r["named_stages"]==2 for r in items),compiled_pairs=sum(r["combined_entrypoints"]==2 for r in items),named_stages=sum(r["named_stages"] for r in items),combined_entrypoints=sum(r["combined_entrypoints"] for r in items),blocked_phases=dict(Counter(r["blocked_phase"] for r in items if r["blocked_phase"] is not None)))
    return dict(source_stage_slots=74,source_unique_programs=58,exact_route_audit_replay=True,translation_prerequisite_replay=True,
        source_exact_pairs_by_pass=PAIRS,source_orphan_vertices_by_pass=ORPHANS,source_pass_modes=MODES,
        keyword_universe_sizes=stats["source_keyword_universe_size_by_pass"],
        common_removed_keyword=len(set(removed))==1,distinct_projected_fragment_routes=len(identities),
        distinct_projected_fragment_programs=len({p["fs"]["program_ref"] for p in candidates}),
        anonymous_pair_results=rows,summary=summaries,all_candidate_pairs_compiled=all(r["combined_entrypoints"]==2 for r in rows),
        original_stage_sharing_verified=False,original_missing_fragment_recovered=False,original_runtime_keyword_mapping_verified=False,
        numeric_or_visual_equivalence=False,production_admission_blocked=True)

def selftest():
    fourth.selftest();named.selftest();prior()
    print("GT_P05_FOURTH_NAMED_PAIRS_CONTROLS_PASS")

def actual(a):
    p=prior();captured=[];original=fourth.audit_tree
    def capture(tree,translated):
        need(all(p[k]==v for k,v in translated.items()),"translation_replay")
        routes=original(tree,translated)
        need(routes==p["route_audit"],"route_replay")
        captured.append(analyze(tree,a.work/"private-translation"))
        return routes
    with patch.object(fourth,"audit_tree",side_effect=capture):
        q=fourth.actual(a)
    need(q==p and len(captured)==1,"full_rank4_replay")
    # Preserve prior exact source evidence and add only the actual candidate results.
    q.update(captured[0]);q.update(status="OBSERVED_P05_FOURTH_WEIGHTED_RESIDUAL_NAMED_PAIRS",prior_route_run=49126081319,exact_rank4_translation_route_replay=True)
    return q

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-fourth-residual-named-pairs-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_FOURTH_NAMED_PAIRS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_translation","prior_routes","translation_replay","route_replay","full_rank4_replay","paths"}
        print("GT_P05_FOURTH_NAMED_PAIRS_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
