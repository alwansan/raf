#!/usr/bin/env python3
"""Rank-two exact and candidate-only projected named stage pairs, isolated Vulkan.
Retain each original stage's parameter ordinal and metadata. Never install.
"""
import argparse,contextlib,json,shutil,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_route_audit as audit
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts.w1_recover_depth_passes import variant_key
from scripts.gt_original_921_semantics import verify_varyings
from scripts.gt_keyword_candidate_plan import mode_of
from tools.gt_top_resource_closure import selected_source_abi as abi

need=second.need
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-route-audit-actual-49097715389.json")
PAIRS=[8,13,8,4]
ORPHANS=[8,0,0,0]
MODES=["ForwardBase","ForwardAdd","Deferred","ShadowCaster"]

def prior():
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49097715389 and r["head"]=="af25dd4510e1ef13b01dbbd6dff4fcb9dabd09e6" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_route_receipt")
    need(q["metadata_states"]=={"decoded":74} and q["distinct_decoded_parameter_blobs"]==46 and q["projection_population"]=={"unique_one_bit_orphan_superset":8} and [p["exact_pairs"] for p in q["passes"]]==PAIRS and [p["source_pass_mode"] for p in q["passes"]]==MODES and all(p["exact_signature"]["compatible"]==p["exact_pairs"] for p in q["passes"]),"prior_route_scope")
    return q

def as_audit(v,distinct):
    return dict(bucket=v["player_bucket"],ordinal=v["bucket_ordinal"],meta=v["original_variant_metadata"],code=distinct[v["program_ref"]]["source_code"])

def choose(o,pairs,names,distinct):
    need(o["stage"]==1,"orphan_role")
    candidates=[p for p in pairs if (p["subshader"],p["pass"])==(o["subshader"],o["pass"])]
    x=as_audit(o["variant"],distinct)
    rows=[as_audit(p["fs"],distinct) for p in candidates]
    r,selected=audit.compare_orphan(x,rows,names)
    need(r["kind"]=="unique_one_bit_orphan_superset" and selected is not None,"projection_ambiguous")
    matches=[p for p,y in zip(candidates,rows,strict=True) if y is selected]
    need(len(matches)==1,"projection_identity")
    f=matches[0]["fs"]
    removed=audit.bits(x["meta"],names)-audit.bits(selected["meta"],names)
    need(len(removed)==1,"projection_bit")
    verify_varyings(x["code"],selected["code"])
    return {"subshader":o["subshader"],"pass":o["pass"],"vs":o["variant"],"fs":f},frozenset(removed)

def directory_map(tree,private,distinct):
    pc=second.pc;_,passes=pc.pass_slots(tree)
    table=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
    need(len(table)==1,"table")
    items=[(st,pc.linked_program(meta,table[0],st)[0]) for row in passes for _,st,_,_,meta in row]
    programs,_=second.dedup_programs(items)
    folders={}
    for i,((st,h),code) in enumerate(programs.items()):
        key=(st,h.hex());d=private/("program-%03d"%i)
        need(key in distinct and distinct[key]["source_code"]==code and (d/"source.dxbc").read_bytes()==code and (d/"private.hlsl").is_file() and (d/"roundtrip.spv").is_file(),"private_program_identity")
        folders[key]=d
    need(set(folders)==set(distinct) and len(folders)==58,"private_program_population")
    return folders

def route_test(pair,passes,table,folders,private):
    out=dict(named_stages=0,resource_rebound_stages=0,constant_buffer_stages=0,combined_entrypoints=0,named_offsets=0,
        original_metadata_retained=False,blocked_phase=None)
    phase="stage_preparation"
    try:
        with tempfile.TemporaryDirectory(prefix="route-",dir=private) as td:
            d=Path(td);dirs={}
            for role,st in (("vs",1),("fs",0)):
                ident=pair[role]["program_ref"]
                need(ident[0]==st,"source_stage_role")
                shutil.copytree(folders[ident],d/role);dirs[ident]=role
            phase="named_stage_binding"
            c=av.stage_parameter_records([pair],[],passes,table,d,dirs)
            need(c["original_variant_stages_with_parameter_records"]==2 and c["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==2 and c["named_constant_buffer_candidate_stages_vulkan11_valid"]==2,"named_stage_count")
            rows=json.loads((d/"original-private-parameter-records.json").read_text())["stage_records"]
            need(len(rows)==2,"stage_records")
            scope=[p for p in passes if (p["subshader"],p["pass"])==(pair["subshader"],pair["pass"])]
            need(len(scope)==1,"pass_identity")
            for row,role,st,field in zip(rows,("vs","fs"),(1,0),("original_vertex_program","original_fragment_program"),strict=True):
                original=pair[role];b=original["player_bucket"];i=original["bucket_ordinal"]
                need(row["stage"]==st and row["subshader"]==pair["subshader"] and row["pass"]==pair["pass"] and row["player_bucket"]==b and row["ordinal"]==i and row["original_parameter_blob_index"]==scope[0][field]["m_ParameterBlobIndices"][b][i],"stage_parameter_identity")
            out.update(named_stages=2,resource_rebound_stages=2,constant_buffer_stages=2,named_offsets=c["named_constant_buffer_reflected_offsets_verified"],original_metadata_retained=True)
            phase="combined_candidate_compile"
            r=abi.combined_candidate(d,rows,pair,dirs)
            need(r["combined_entrypoints_compiled_and_validated"]==2,"combined_count")
            out["combined_entrypoints"]=2
    except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError,AttributeError) as e:
        out.update(blocked_phase=phase,blocked_error_type=type(e).__name__)
    return out

def analyze(tree,private):
    admitted=prior();previous=audit.audit_tree(tree,private)
    need(all(admitted[k]==v for k,v in previous.items()),"exact_route_audit_replay")
    translated=second.translate_tree_original(tree,private)
    translation=audit.prior()
    need(all(translation[k]==v for k,v in translated.items()),"translation_prerequisite_replay")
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
    audit.selftest();prior()
    def variant(ids,b=0):
        return dict(player_bucket=b,bucket_ordinal=0,program_ref=(1,"x"),original_variant_metadata={"m_KeywordIndices":ids,"m_ShaderHardwareTier":0})
    v=variant([0,1]);f=variant([0]);f["program_ref"]=(0,"y")
    o={"subshader":0,"pass":0,"stage":1,"variant":v}
    p={"subshader":0,"pass":0,"vs":variant([0]),"fs":f}
    d={(1,"x"):{"source_code":b"v"},(0,"y"):{"source_code":b"f"}}
    with patch(__name__+".verify_varyings",return_value=1):
        q,removed=choose(o,[p],["A","B"],d)
        assert q["vs"] is v and q["fs"] is f and removed=={1}
        for bad in ([],[p,p],[{**p,"pass":1}],[dict(p,fs=dict(f,player_bucket=1))]):
            try:choose(o,bad,["A","B"],d)
            except ValueError:pass
            else:raise AssertionError("ambiguous or wrong-scope projection")
    print("GT_P05_SECOND_NAMED_PAIRS_CONTROLS_PASS")

def actual(a):
    p=prior()
    original=second.translate_tree
    with patch.object(second,"translate_tree_original",original,create=True),patch.object(second,"translate_tree",side_effect=analyze):
        q=second.actual(a)
    need(q["source_candidate"]==p["source_candidate"] and q["exact_priority_replay"] and q["original_source_unchanged"],"full_source_replay")
    q.update(status="OBSERVED_P05_SECOND_WEIGHTED_RESIDUAL_NAMED_PAIRS",prior_route_run=49097715389)
    return q

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-second-residual-named-pairs-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_NAMED_PAIRS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_route_receipt","prior_route_scope","exact_route_audit_replay","translation_prerequisite_replay","source_pass_population","keyword_routes","projection_ambiguous","projection_identity","projection_bit","private_program_identity","private_program_population","full_source_replay","paths"}
        print("GT_P05_SECOND_NAMED_PAIRS_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
