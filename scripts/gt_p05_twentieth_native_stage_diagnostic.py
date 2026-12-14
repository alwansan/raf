#!/usr/bin/env python3
"""Classify the original rank20 preparation failure without Unity or private output.
Only adapt the ForwardAdd pragma if its exact original public masks require it.
Other failures stay blocked; preserve the original exception location and code.
"""
import argparse,contextlib,json,traceback
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twentieth_weighted_residual_native_original_name as old

need=old.need
PROOF=old.PROOF.parent/"p05-twentieth-weighted-residual-native-stage-blocked-49218779557.json"
SAFE_CODES=frozenset("""
translation_replay route_replay table source_topology named_population stage_rows exact_rows
projection_identity projection_population range_contract layout_states source_name exact_keyword_pair
exact_population projected_population public_native_scope wrapper layout route_population route_guard
forwardadd_pragma original_921_property_count_drift record_stage record_metadata entry_identity
original_921_varying_semantic_location_mismatch original_921_unmapped_vulkan_location
original_921_incompatible_shared_uniform_block original_921_conflicting_shared_uniform_member
original_921_duplicate_uniform_offset original_921_shared_HLSL_declaration_drift
original_921_uniform_in_multiple_buffers original_921_uniform_incompatible_type
original_921_shaderlab_entrypoint_compile_failed original_921_shaderlab_entrypoint_spirv_invalid
original_921_shaderlab_entrypoint_missing original_921_entrypoint_pass_count_mismatch
original_921_routed_stage_compile_failed original_921_routed_stage_validation_failed
original_921_route_binary_differs_from_selected_stage
""".split())
SAFE_FILES=frozenset("""
gt_p05_twentieth_weighted_residual_native_original_name.py
gt_p05_twentieth_weighted_residual_translation_routes.py
gt_p05_top_weighted_residual_native_routes.py
gt_original_921_shaderlab.py gt_original_921_keyword_routes.py
gt_original_921_all_variants.py gt_original_921_semantics.py
gt_p05_twentieth_weighted_residual_named_pairs.py
gt_p05_second_weighted_residual_named_pairs.py
gt_p05_second_weighted_residual_translation.py
gt_translate_next_remaining_23_shader48.py
gt_p05_twentieth_native_stage_diagnostic.py
""".split())
def previous():
    old.previous();r=json.loads(PROOF.read_text())
    need(r["run"]==49218779557 and r["head"]=="0392a2cac355193721b76c1a65e8db0f85bf88fc" and r["conclusion"]=="failure" and r["failed_step"]==5 and r["stage_error"]=="classified_stage_block:unclassified" and not r["unity_executed"] and r["cleanup_pass"] and r["artifact"] is None,"blocked_receipt")
def safe_error(e):
    code=str(e);frames=[]
    for f in traceback.extract_tb(e.__traceback__):
        name=Path(f.filename).name
        if name in SAFE_FILES:frames.append(dict(module=name,line=f.lineno))
    return dict(type=type(e).__name__,code=code if code in SAFE_CODES else "unclassified",frames=frames[-12:])
def block(p,bodies,keys,obs):
    universe=set().union(*(set(k) for k in keys))
    masks=dict(pass_ordinal=p,route_count=len(keys),keyword_count=len(universe),public_keyword_count=len(universe&old.public.PUBLIC),shadow_keyword_count=sum(k.startswith("SHADOWS_") for k in universe))
    obs.append(masks)
    try:
        out=old_block(p,bodies,keys)
    except ValueError as e:
        if str(e)!="forwardadd_pragma":raise
        need(p==1 and masks["shadow_keyword_count"]>0 and universe<=old.public.PUBLIC,"unexpected_pragma_guard")
        out=old.helper.block(p,[dict(keywords=k,body=b) for k,b in zip(keys,bodies,strict=True)],True)
        need(out.count("#pragma multi_compile_fwdadd\n")==1,"forwardadd_pragma")
        out=out.replace("#pragma multi_compile_fwdadd\n","#pragma multi_compile_fwdadd_fullshadows\n",1)
        excluded=sorted(old.public.PUBLIC-universe)
        if excluded:out=out.replace("#pragma use_dxc vulkan\n","#pragma use_dxc vulkan\n#pragma skip_variants "+" ".join(excluded)+"\n",1)
        need(out.count("#error Unmapped_original_keyword_set")==1,"route_guard")
        masks["fullshadows_required_by_original_masks"]=True
    else:masks["fullshadows_required_by_original_masks"]=False
    return out
old_block=old.native_block
def selftest():
    previous();old.selftest()
    keys=[["POINT","SHADOWS_CUBE"],["POINT"],["SPOT"],["DIRECTIONAL"],["POINT_COOKIE"]]
    obs=[];s=block(1,["fixture"]*5,keys,obs)
    need(obs[0]["fullshadows_required_by_original_masks"] and "#pragma multi_compile_fwdadd_fullshadows\n" in s and s.count("#error Unmapped_original_keyword_set")==1,"fixture")
    obs=[];s=block(1,["fixture"]*5,[["POINT"],["SPOT"],["DIRECTIONAL"],["POINT_COOKIE"],["DIRECTIONAL_COOKIE"]],obs)
    need(not obs[0]["fullshadows_required_by_original_masks"] and "#pragma multi_compile_fwdadd\n" in s,"fixture")
    try:raise ValueError("private fixture identifier")
    except ValueError as e:need(safe_error(e)["code"]=="unclassified","fixture")
    print("GT_P05_RANK20_STAGE_DIAGNOSTIC_CONTROLS_PASS")
def actual(a):
    previous();phase=[];errors=[];masks=[];body_calls=[];original_actual=old.twentieth.actual;original_body=old.helper.route_body
    def track_body(*args,**kwargs):
        i=len(body_calls);body_calls.append(dict(route_body_ordinal=i,completed=False))
        try:result=original_body(*args,**kwargs)
        except Exception as e:
            errors.append(dict(boundary="route_body",route_body_ordinal=i,**safe_error(e)));raise
        body_calls[-1]["completed"]=True
        return result
    def track_actual(args):
        callback=old.twentieth.audit_tree
        def track_audit(*args,**kwargs):
            phase.append("audit_callback_entered")
            try:q=callback(*args,**kwargs)
            except Exception as e:
                if not errors:errors.append(dict(boundary="audit_capture",**safe_error(e)))
                raise
            phase.append("audit_callback_completed");return q
        with patch.object(old.twentieth,"audit_tree",side_effect=track_audit):
            return original_actual(args)
    s=None
    with patch.object(old.twentieth,"actual",side_effect=track_actual),patch.object(old.helper,"route_body",side_effect=track_body),patch.object(old,"native_block",side_effect=lambda p,b,k:block(p,b,k,masks)):
        try:s=old.stage(a)
        except Exception as e:
            if not errors:errors.append(dict(boundary="stage_outer",**safe_error(e)))
    ready=s is not None
    need(ready!=(bool(errors)),"stage_result")
    if ready:
        need(len(body_calls)==13 and all(r["completed"] for r in body_calls) and len(masks)==2 and phase==["audit_callback_entered","audit_callback_completed"],"stage_population")
        s["forwardadd_fullshadows"]=masks[1]["fullshadows_required_by_original_masks"]
        need(s["expected_routes"]==[8,5] and s["host_entrypoints"]==26,"stage_population")
    return dict(status="OBSERVED_P05_RANK20_NATIVE_STAGE_DIAGNOSTIC",prior_blocked_run=49218779557,candidate_stage_ready=ready,stage=s,errors=errors,callback_phases=phase,route_body_observations=body_calls,public_mask_observations=masks,source_only=True,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank20-stage-diagnostic-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK20_STAGE_DIAGNOSTIC_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        print("GT_P05_RANK20_STAGE_DIAGNOSTIC_BLOCKED type="+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
