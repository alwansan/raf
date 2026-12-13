#!/usr/bin/env python3
"""Source-only orphan inventory and explicit candidate projection. Never activate."""
import argparse,contextlib,json,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_translation as base
from scripts import gt_p05_top_weighted_residual_named_routes as named
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_keyword_candidate_plan as plan
from scripts.gt_original_921_semantics import verify_varyings
from scripts.w1_recover_depth_passes import variant_key
from tools.gt_top_engine_orphan_routes import audit as orphan
need=base.need
UNITY=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-unity-actual-49083101570.json")
MODES=["ForwardBase","ForwardAdd","Deferred"]
def previous():
    r=json.loads(UNITY.read_text());q=r["observed"]
    need(r["run"]==49083101570 and r["head"]=="c4848c7e34877fc3d913d1f6ccd018a6c4250140" and r["conclusion"]=="success" and r["independent_bundle_decode_pass"] and r["cleanup_pass"],"unity_receipt")
    need(q["vertex_routes_by_pass"]==q["fragment_routes_by_pass"]==[8,5,8] and q["source_pass_modes"]==MODES and q["unity_errors"]==0 and not q["original_runtime_keyword_mapping_verified"],"unity_scope")
    return q
def project_pairs(pairs,orphans,names):
    rows=[];candidates=[]
    for o in orphans:
        q=orphan.projection(o,pairs,names)
        row=dict(projection=q["kind"],same_scope_fragments=q["same_scope"],nearest_count=q["nearest"],removed_keyword_count=len(q["removed"]),signature_compatible=False,explicit_candidate_compiled=False)
        rows.append(row);candidates.append(q)
    return rows,candidates
def selftest():
    previous()
    def v(indices,bucket=0):
        return dict(player_bucket=bucket,bucket_ordinal=0,original_variant_metadata={"m_KeywordIndices":indices,"m_ShaderHardwareTier":0})
    def pair(indices,bucket=0):
        return {"subshader":0,"pass":0,"vs":v(indices,bucket),"fs":v(indices,bucket)}
    def lone(indices,bucket=0):
        return {"subshader":0,"pass":0,"stage":1,"variant":v(indices,bucket)}
    names=["A","B","C"]
    rows,c=project_pairs([pair([0]),pair([0],1),pair([2])],[lone([0,1])],names)
    assert rows[0]["projection"]=="unique_one_bit_subset" and c[0]["removed"]==frozenset({"B"})
    assert project_pairs([pair([0]),pair([1])],[lone([0,1])],names)[0][0]["projection"]=="ambiguous_subset"
    assert project_pairs([pair([0],1)],[lone([0,1])],names)[0][0]["projection"]=="no_subset"
    assert project_pairs([pair([0,1])],[lone([1,0])],names)[0][0]["projection"]=="exact_set_metadata_difference"
    print("GT_P05_TOP_ORPHAN_CONTROLS_PASS")
def analyze(tree,private):
    parsed=tree["m_ParsedForm"];pc=base.pc
    tables=[(p,pc.records(parts)) for p,parts in pc.decoded_platforms(tree)]
    dx=[t for p,t in tables if p==4];need(len(dx)==1,"source_table");table=dx[0]
    pairs,orphans,passes,distinct=av.enumerate_all(parsed,table,variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(3,21,8,36))
    need(list(named.source_modes(passes))==MODES and all((o["subshader"],o["pass"],o["stage"])==(0,0,1) for o in orphans),"source_topology")
    packet,stats=kr.keyword_routes(parsed,pairs,orphans,passes)
    need(stats["source_exact_keyword_routes_by_pass"]==[8,5,8] and stats["source_unmatched_vertex_keyword_sets_by_pass"]==[8,0,0] and stats["source_keyword_universe_size_by_pass"]==[5,5,3],"source_keyword_topology")
    # Inventory all raw D3D11 records independently of the referenced variants.
    allprograms,unlinked,entries,unlinkedentries,mixed=orphan.inventory(table,orphan.references(pairs,orphans))
    need(set(distinct)<=allprograms,"raw_table_coverage")
    # Compare all existing 21 exact pairs as a positive control for signature parsing.
    exact_varyings=sum(verify_varyings(distinct[p["vs"]["program_ref"]]["source_code"],distinct[p["fs"]["program_ref"]]["source_code"]) for p in pairs)
    # Reconcile the original pass tables against the existing fail-closed runtime plan.
    refs={ident:"program-%03d"%i for i,ident in enumerate(distinct)}
    manifest={"schema":1,"original_passes":passes,"original_shader_ParsedForm_full_private":parsed,
        "paired":[{"subshader":p["subshader"],"pass":p["pass"],"vs":named.stage_row(p["vs"],refs),"fs":named.stage_row(p["fs"],refs)} for p in pairs],
        "unpaired":[{"subshader":o["subshader"],"pass":o["pass"],"stage":o["stage"],"variant":named.stage_row(o["variant"],refs)} for o in orphans]}
    for p in packet:
        for route in p["routes"]:
            for s in ("vs","fs"):route[s]=refs[route[s]]
    runtime=plan.safe_summary(plan.plan(manifest,packet))
    need(runtime["status"]=="BLOCKED_PRIVATE_CANDIDATE" and runtime["route_counts"]==[8,5,8] and runtime["orphan_vertex_counts"]==[8,0,0],"runtime_admission")
    names=parsed["m_KeywordNames"]
    rows,c=project_pairs(pairs,orphans,names)
    chosen=[];removed=[];programs=set();sig=0;compiled=0
    private.mkdir(mode=0o700)
    for o,row,q in zip(orphans,rows,c,strict=True):
        p=q["candidate"]
        if p is None:continue
        chosen.append((p["fs"]["player_bucket"],p["fs"]["bucket_ordinal"]))
        removed.append(q["removed"]);programs.add(p["fs"]["program_ref"])
        try:
            row["compatible_varying_records"]=verify_varyings(distinct[o["variant"]["program_ref"]]["source_code"],distinct[p["fs"]["program_ref"]]["source_code"])
            row["signature_compatible"]=True;sig+=1
        except ValueError:continue
        try:
            with tempfile.TemporaryDirectory(prefix="candidate-",dir=private) as td:
                counts=orphan.compile_candidate(Path(td),o,p,passes,table,distinct)
            need(counts["original_variant_stages_with_parameter_records"]==2,"candidate_parameters")
            row["explicit_candidate_compiled"]=True
            row["candidate_named_offsets"]=counts["named_constant_buffer_reflected_offsets_verified"]
            compiled+=1
        except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:
            row["candidate_compile_failure_type"]=type(exc).__name__
    one_rule=len(removed)==8 and len(set(removed))==1
    flags=Counter(str(x) for x in parsed["m_KeywordFlags"])
    return dict(source_exact_pairs_by_pass=[8,5,8],source_orphans_by_pass=[8,0,0],source_pass_modes=MODES,source_stage_slots=50,source_unique_programs=36,
        raw_d3d11_record_count=len(table),raw_d3d11_distinct_programs=len(allprograms),raw_d3d11_program_entries_by_stage=entries,raw_unlinked_entries_by_stage=unlinkedentries,
        raw_distinct_unlinked_fragment_programs=sum(s==0 for s,h in unlinked-set(distinct)),raw_distinct_unlinked_vertex_programs=sum(s==1 for s,h in unlinked-set(distinct)),raw_multi_program_records=mixed,
        all_source_programs_in_raw_inventory=True,exact_paired_signature_controls=21,exact_paired_varying_records=exact_varyings,declared_keyword_count=len(names),keyword_flag_population=dict(flags),
        projection_population=dict(Counter(x["projection"] for x in rows)),anonymous_orphan_observations=sorted(rows,key=lambda x:json.dumps(x,sort_keys=True)),unique_one_bit_projected_candidates=len(chosen),one_common_removed_keyword=one_rule,
        one_to_one_eight_fragment_projection=one_rule and len(set(chosen))==8,distinct_projected_fragment_programs=len(programs),original_signature_compatible_candidates=sig,explicit_candidate_pairs_compiled=compiled,explicit_candidate_entrypoints_compiled=compiled*2,
        runtime_plan_blocked_reasons=runtime["blocked_reasons"],runtime_plan_status=runtime["status"],original_stage_sharing_verified=False,original_missing_fragment_recovered=False,
        original_runtime_keyword_mapping_verified=False,original_keyword_scope_verified=False,numeric_or_visual_equivalence=False)
def actual(a):
    previous()
    with patch.object(base,"translate_tree",side_effect=analyze):
        q=base.actual(a)
    need(q["exact_priority_replay"] and q["private_source_candidate_unique"] and q["source_candidate"]["scene_slots"]==10721 and q["original_source_unchanged"],"source_replay")
    q["status"]="OBSERVED_P05_TOP_WEIGHTED_RESIDUAL_ORPHAN_PROJECTION"
    q["prior_unity_run"]=49083101570
    q["prior_named_route_run"]=49082132310
    q["repeated_full_stage_translation"]=False
    q["production_admission_blocked"]=True
    return q
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-top-orphan-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        named.write_json(a.out,q)
        print("GT_P05_TOP_ORPHAN_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"unity_receipt","unity_scope","source_table","source_topology","source_keyword_topology","raw_table_coverage","runtime_admission","source_replay","paths"}
        print("GT_P05_TOP_ORPHAN_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
