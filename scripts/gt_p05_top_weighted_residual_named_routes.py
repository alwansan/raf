#!/usr/bin/env python3
"""Exact source-derived named route recovery; isolated diagnostic, never install."""
import argparse,contextlib,hashlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_translation as base
from scripts import gt_original_921_all_variants as variants
from scripts import gt_original_921_keyword_routes as routes
from scripts import gt_original_921_shaderlab as shaderlab
from scripts import gt_keyword_candidate_plan as candidate
from scripts.gt_translate_next_remaining_23_shader48 import original_range_contract_safe_census
from scripts.t3_particle108_source_propstate import PrivateContractError
from scripts.w1_recover_depth_passes import variant_key
need=base.need
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-private-translation-actual-49080619662.json")
PAIRS=(8,5,8)
ORPHANS=(8,0,0)
PHASES=("source_pairs","keyword_routes","routed_stage_replay","source_property_state","named_stage_binding","diagnostic_shaderlab","diagnostic_entrypoints")

def previous():
    r=json.loads(PROOF.read_text())
    q=r["observed"]
    need(r["run"]==49080619662 and r["head"]=="174dfd067b2bb02328decd339b8bd4105220ad0d" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["artifact_api_and_upload_log_digest_agree"],"translation_receipt")
    need(q["all_original_stages_roundtrip_valid"] and q["source_unique_programs"]==36 and q["source_stage_slots"]==50 and q["source_variant_pair_states"]=={"unique_linked_vertex_fragment":21,"unpaired_permutation":8} and not q["same_export_residual_guid_identity_verified"],"translation_scope")
    return q

def source_modes(passes):
    need(len(passes)==3 and tuple(p["matched_pairs"] for p in passes)==PAIRS and tuple(p["unmatched_vertex"] for p in passes)==ORPHANS and all(p["unmatched_fragment"]==0 for p in passes),"source_pass_population")
    out=[]
    for i,p in enumerate(passes):
        need(p["subshader"]==0 and p["pass"]==i,"source_pass_coordinates")
        mode=candidate.mode_of(p["original_state"])
        need(mode in candidate.PASS_MODES,"unproved_source_pass_mode")
        out.append(mode)
    return tuple(out)

def locate_programs(tree,private,distinct):
    pc=base.pc
    _,passes=pc.pass_slots(tree)
    table=[pc.records(parts) for platform,parts in pc.decoded_platforms(tree) if platform==4]
    need(len(table)==1,"source_table")
    items=[(st,pc.linked_program(meta,table[0],st)[0]) for row in passes for _,st,_,_,meta in row]
    programs,_=base.dedup_programs(items)
    folders={}
    for i,((st,h),code) in enumerate(programs.items()):
        key=(st,h.hex());d=private/("program-%03d"%i)
        need(key in distinct and distinct[key]["stage"]==st and distinct[key]["source_code"]==code and (d/"source.dxbc").read_bytes()==code,"private_program_identity")
        folders[key]=d.name
    need(set(folders)==set(distinct) and len(folders)==36,"private_program_population")
    return table[0],folders

def stage_row(row,folders):
    return {k:folders[v] if k=="program_ref" else v for k,v in row.items()}

def write_json(path,value):
    with path.open("x") as f:json.dump(value,f,sort_keys=True,indent=2);f.write("\n")

def extend(tree,private,report):
    """Only this disposable runner directory contains original identifiers."""
    phase=PHASES[0]
    out=dict(completed_phases=[],blocked_phase=None,diagnostic_shaderlab_composed=False,diagnostic_entrypoints_validated=0,
        runtime_keyword_mapping_verified=False,orphan_fragment_synthesized=False)
    def complete(p):out["completed_phases"].append(p)
    try:
        pc=base.pc
        parsed=tree["m_ParsedForm"]
        tables=[pc.records(parts) for platform,parts in pc.decoded_platforms(tree) if platform==4]
        need(len(tables)==1,"source_table")
        paired,orphans,passes,distinct=variants.enumerate_all(parsed,tables[0],variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(3,21,8,36))
        modes=source_modes(passes)
        table,folders=locate_programs(tree,private,distinct)
        out.update(exact_pairs_by_pass=list(PAIRS),unmatched_vertex_by_pass=list(ORPHANS),exact_source_pass_tags_verified=True,source_pass_modes=list(modes),distinct_programs_rejoined=36)
        complete(phase);phase=PHASES[1]
        packet,routing=routes.keyword_routes(parsed,paired,orphans,passes)
        need(tuple(routing["source_exact_keyword_routes_by_pass"])==PAIRS and tuple(routing["source_unmatched_vertex_keyword_sets_by_pass"])==ORPHANS,"source_route_population")
        for row in packet:
            for route in row["routes"]:
                for st in ("vs","fs"):route[st]=folders[route[st]]
        manifest={"schema":1,"original_passes":passes,"original_shader_ParsedForm_full_private":parsed,
            "paired":[{"subshader":p["subshader"],"pass":p["pass"],"vs":stage_row(p["vs"],folders),"fs":stage_row(p["fs"],folders)} for p in paired],
            "unpaired":[{"subshader":p["subshader"],"pass":p["pass"],"stage":p["stage"],"variant":stage_row(p["variant"],folders)} for p in orphans]}
        write_json(private/"original-private-variant-manifest.json",manifest)
        write_json(private/"original-private-keyword-routes.json",packet)
        out.update(keyword_route_counts=routing["source_exact_keyword_routes_by_pass"],keyword_universe_sizes=routing["source_keyword_universe_size_by_pass"],unmatched_keyword_counts=routing["source_unmatched_vertex_keyword_sets_by_pass"])
        complete(phase);phase=PHASES[2]
        n=routes.compile_routed_stages(packet,private);need(n==42,"routed_stage_count")
        out["routed_stage_binary_exact"]=n
        complete(phase);phase=PHASES[3]
        props=parsed["m_PropInfo"]["m_Props"]
        need(type(props) is list and len(props)<=128,"source_property_population")
        ranges=original_range_contract_safe_census(parsed)
        need(ranges["source_original_Range_nonzero_unused_fourth_lane_count"]==0 and ranges["source_original_Range_inverted_lower_upper_count"]==0,"source_range_contract")
        layout,details=routes.shaderlab_layout(parsed,passes,expected_property_count=len(props),allow_out_of_range_defaults=ranges["source_original_Range_default_outside_lower_upper_count"]>0)
        (private/"original-private-layout.txt").write_text(layout,encoding="utf-8")
        out.update(source_property_count=len(props),source_render_states_serialized=details["original_render_states_serialized"],source_range_census=ranges)
        need(out["source_render_states_serialized"]==3,"source_render_state_population")
        complete(phase);phase=PHASES[4]
        named=variants.stage_parameter_records(paired,orphans,passes,table,private,folders)
        need(named["original_variant_stages_with_parameter_records"]==50 and named["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==50 and named["named_constant_buffer_candidate_stages_vulkan11_valid"]==50,"named_stage_population")
        out["named_binding_counts"]=named
        complete(phase);phase=PHASES[5]
        # The legacy composer recognizes fixed historical route-count profiles.
        # For this private diagnostic only, bind its mode lookup to the exact
        # three original serialized tag values above. No shared helper change,
        # engine-keyword routing, invented mode, or production activation.
        def private_modes(counts):
            need(tuple(counts)==PAIRS,"diagnostic_route_population")
            return modes
        with patch.object(shaderlab,"pass_modes_for_routes",side_effect=private_modes):
            code=shaderlab.compose(private,engine_keywords=False)
        (private/"top-weighted-private.shader").write_text(code,encoding="utf-8")
        out["diagnostic_shaderlab_composed"]=True
        complete(phase);phase=PHASES[6]
        selected=[[[] if i==0 else ["GT_ORIGINAL_921_P%d_V%d"%(p,i)] for i in range(n)] for p,n in enumerate(PAIRS)]
        shaderlab.verify_entrypoints(code,private,routes=selected)
        out["diagnostic_entrypoints_validated"]=42
        complete(phase)
    except Exception as exc:
        out["blocked_phase"]=phase
        out["blocked_error_type"]=type(exc).__name__
        if isinstance(exc,PrivateContractError):out["blocked_property_category"]=exc.category
    return out

def selftest():
    base.selftest();previous()
    def row(i,mode):
        tags=[] if mode is None else [("LIGHTMODE",mode)]
        return {"subshader":0,"pass":i,"matched_pairs":PAIRS[i],"unmatched_vertex":ORPHANS[i],"unmatched_fragment":0,"original_state":{"m_Tags":{"tags":tags}}}
    p=[row(0,"FORWARDBASE"),row(1,"ForwardAdd"),row(2,"ShadowCaster")]
    assert source_modes(p)==("ForwardBase","ForwardAdd","ShadowCaster")
    assert source_modes([row(0,None),p[1],p[2]])[0]=="Untagged"
    for bad in ([row(0,"unknown"),p[1],p[2]],[p[1],p[0],p[2]],[dict(p[0],unmatched_vertex=0),p[1],p[2]],[dict(p[0],unmatched_fragment=1),p[1],p[2]],[dict(p[0],original_state={"m_Tags":{"tags":[("LIGHTMODE","Always"),("LightMode","Always")]}}),p[1],p[2]]):
        try:source_modes(bad)
        except ValueError:pass
        else:raise AssertionError("invalid mode/coverage accepted")
    assert stage_row({"program_ref":(1,"a"),"bucket_ordinal":2},{(1,"a"):"program-000"})=={"program_ref":"program-000","bucket_ordinal":2}
    print("GT_P05_NAMED_ROUTES_CONTROLS_PASS")

def actual(a):
    admitted=previous();extra={}
    original=base.translate_tree
    def wrapped(tree,private):
        report=original(tree,private)
        need(all(report[k]==admitted[k] for k in report),"translation_replay")
        extra.update(extend(tree,private,report))
        return report
    with patch.object(base,"translate_tree",side_effect=wrapped):
        replay=base.actual(a)
    need(replay==admitted and bool(extra),"full_translation_replay")
    return dict(status="OBSERVED_P05_TOP_WEIGHTED_RESIDUAL_NAMED_ROUTES",prior_run=49080619662,exact_translation_replay=True,source_unique_programs=36,source_stage_slots=50,source_candidate=admitted["source_candidate"],**extra,
        original_source_unchanged=True,source_only=True,same_export_residual_guid_identity_verified=False,current_postrestorer_recount_verified=False,numeric_or_visual_equivalence=False,unity_executed=False,production=False,game=False,device=False,XAPK=False,original_identifiers_published=False,original_payloads_published=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-top-residual-named-routes-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        write_json(a.out,q)
        print("GT_P05_NAMED_ROUTES_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        print("GT_P05_NAMED_ROUTES_BLOCKED type="+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
