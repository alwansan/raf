#!/usr/bin/env python3
"""Rank21 source mask boundary and guarded ShadowCaster fixed-bit specialization.
Run Unity only when exact source preparation is supported. No player."""
import argparse,contextlib,json,re
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twenty_first_weighted_residual_native_original_name as old
need=old.need
PROOF=old.PROOF.parent/"p05-twenty-first-native-original-name-blocked-49240401713.json"
def previous():
    old.previous();r=json.loads(PROOF.read_text())
    need(r["run"]==49240401713 and r["head"]=="e589bb81643825685579138b4191e3d360c1aec7" and r["conclusion"]=="failure" and r["failed_step"]==5 and r["stage_error"]=="classified_stage_block:public_native_scope" and r["cleanup_pass"] and not r["unity_executed"] and r["artifact"] is None,"blocked_receipt")
def census(p,keys,flags):
    sets=[set(k) for k in keys]
    need(0<=p<3 and len(sets)==old.COUNTS[p] and len({frozenset(k) for k in sets})==len(sets),"route_population")
    universe=set.union(*sets);common=set.intersection(*sets);unknown=universe-old.public.PUBLIC
    need(len(universe)==[4,5,3][p] and universe<=set(flags),"mask_population")
    projected=[sorted(k-unknown) for k in sets]
    bijective=len({tuple(k) for k in projected})==len(sets) and all(set(k)|unknown==s for k,s in zip(projected,sets,strict=True))
    eligible=p==2 and len(unknown)==1 and unknown<=common and bijective and universe-unknown=={"SHADOWS_DEPTH","SHADOWS_CUBE"} and {frozenset(k) for k in projected}=={frozenset(["SHADOWS_DEPTH"]),frozenset(["SHADOWS_CUBE"])}
    info=dict(pass_ordinal=p,route_count=len(sets),keyword_count=len(universe),public_keyword_count=len(universe&old.public.PUBLIC),unknown_keyword_count=len(unknown),always_enabled_count=len(common),unknown_always_enabled_count=len(unknown&common),unknown_route_populations=sorted(sum(k in s for s in sets) for k in unknown),unknown_serialized_flags=sorted(flags[k] for k in unknown),public_projection_bijective=bijective,shadow_depth_cube_singleton_projection=eligible,projected_keyword_count=len(universe-unknown),projected_route_count=len({tuple(k) for k in projected}))
    return info,projected if eligible else [sorted(k) for k in sets]
def shadow_block(bodies,keys):
    need(len(bodies)==len(keys)==2 and {frozenset(k) for k in keys}=={frozenset(["SHADOWS_DEPTH"]),frozenset(["SHADOWS_CUBE"])},"shadow_projection")
    text=old.kr.routed_stage([dict(enabled=k,program=i) for i,k in enumerate(keys)],["SHADOWS_CUBE","SHADOWS_DEPTH"],{i:b for i,b in enumerate(bodies)})
    need(text.count("#error Unmapped_original_keyword_set")==1,"route_guard")
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan","#pragma multi_compile_shadowcaster",text,"ENDHLSL"])
def wrap(layout,parsed,exact,orphans,bodies,private,observations):
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    need(len(names)==len(flags)==len(set(names)) and all(type(v) is int and 0<=v<=255 for v in flags),"keyword_flags")
    name=parsed["m_Name"]
    need(type(name) is str and bool(name) and name!=old.CONTROL and old.exported_shader_identity(layout)==name and re.fullmatch(r'[^"\\\x00-\x1f\x7f]+',name) is not None,"source_name")
    keys=[[] for _ in old.MODES]
    for pair in exact:
        v=old.keywords(pair["vs"],names);f=old.keywords(pair["fs"],names)
        need(v==f,"exact_keyword_pair");keys[pair["pass"]].append(sorted(v))
    need(list(map(len,keys))==old.EXACT,"exact_population")
    for o in orphans:
        need(o["pass"]==0,"projected_pass")
        keys[0].append(sorted(old.keywords(o["variant"],names)))
    need(list(map(len,keys))==old.COUNTS and list(map(len,bodies))==old.COUNTS,"projected_population")
    observed=[census(p,k,dict(zip(names,flags,strict=True))) for p,k in enumerate(keys)]
    observations.extend(x[0] for x in observed)
    need(any(x["unknown_keyword_count"] for x in observations),"prior_scope_not_reproduced")
    need(all(x["unknown_keyword_count"]==0 for x in observations[:2]) and observations[2]["shadow_depth_cube_singleton_projection"],"unsupported_source_mask")
    routes=[x[1] for x in observed]
    parts=layout.split("// Original stage programs attach here")
    need(len(parts)==4,"layout")
    native=parts[0];control=parts[0]
    for p,rows in enumerate(bodies):
        native+=(old.native_block(p,rows,routes[p]) if p<2 else shadow_block(rows,routes[p]))+parts[p+1]
        control+=old.helper.block(p,[dict(keywords=old.prior.selector(p,i),body=v) for i,v in enumerate(rows)],False)+parts[p+1]
    for m in old.MODES:
        native=native.replace('"LIGHTMODE" = "'+m.upper()+'"','"LightMode" = "'+m+'"')
        control=control.replace('"LIGHTMODE" = "'+m.upper()+'"','"LightMode" = "'+m+'"')
    control,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',lambda _:'Shader "'+old.CONTROL+'" {',control)
    need(n==1 and old.exported_shader_identity(native)==name and old.exported_shader_identity(control)==old.CONTROL and all(t.count("#error Unmapped_original_keyword_set")==3 and len(t.encode())<=64*1024*1024 for t in (native,control)),"wrapper")
    old.sl.verify_entrypoints(native,private,routes=routes)
    old.sl.verify_entrypoints(control,private,routes=[[old.prior.selector(p,i) for i in range(c)] for p,c in enumerate(old.COUNTS)])
    return [native.encode(),control.encode()],routes
def actual(a):
    previous();observations=[];body_calls=[];errors=[]
    original_body=old.helper.route_body
    def body(*args,**kw):
        body_calls.append(False)
        v=original_body(*args,**kw);body_calls[-1]=True
        return v
    s=None
    try:
        with patch.object(old.helper,"route_body",side_effect=body),patch.object(old,"wrappers",side_effect=lambda l,p,e,o,b,d:wrap(l,p,e,o,b,d,observations)):
            s=old.stage(a)
    except Exception as e:
        safe={"classified_stage_block:unclassified","classified_stage_block:public_native_scope","classified_stage_block:wrapper","classified_stage_block:route_guard","classified_stage_block:layout","classified_stage_block:source_replay"}
        errors.append(dict(type=type(e).__name__,code=str(e) if str(e) in safe else "unclassified"))
    need(len(body_calls)==13 and all(body_calls) and len(observations)==3,"diagnostic_scope")
    eligible=all(x["unknown_keyword_count"]==0 for x in observations[:2]) and observations[2]["shadow_depth_cube_singleton_projection"]
    if s is not None:
        need(eligible and not errors and s["expected_routes"]==[6,5,2] and s["host_entrypoints"]==26 and [m["keyword_count"] for m in s["public_mask_observations"]]==[4,5,2],"stage_population")
        s.update(prior_blocked_run=49240401713,source_full_mask_observations=observations,fixed_shadow_bit_projection=True,source_body_unchanged_by_projection=True,original_runtime_keyword_mapping_verified=False)
        with a.staged.open("x") as f:json.dump(s,f,sort_keys=True,indent=2);f.write("\n")
    else:
        need(bool(errors),"stage_result")
        if not eligible:errors=[dict(type="ValueError",code="unsupported_source_mask")]
    return dict(status="OBSERVED_P05_RANK21_NATIVE_MASK_REPAIR_STAGE",prior_blocked_run=49240401713,source_route_body_count=len(body_calls),all_route_bodies_completed=True,source_mask_observations=observations,eligible_fixed_shadow_projection=eligible,candidate_stage_ready=s is not None,stage=s,errors=errors,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["prior_blocked_run"]==49240401713 and s["fixed_shadow_bit_projection"] and s["source_body_unchanged_by_projection"] and s["source_full_mask_observations"][2]["shadow_depth_cube_singleton_projection"],"stage_receipt")
    q=old.verify(a)
    return dict(q,status="OBSERVED_P05_RANK21_NATIVE_MASK_REPAIR",fixed_shadow_bit_projection_verified=True,original_runtime_keyword_mapping_verified=False)
def selftest():
    previous();old.selftest()
    flags={"PRIVATE_FIXTURE":0,"SHADOWS_DEPTH":0,"SHADOWS_CUBE":0}
    obs,keys=census(2,[["PRIVATE_FIXTURE","SHADOWS_DEPTH"],["PRIVATE_FIXTURE","SHADOWS_CUBE"]],flags)
    need(obs["shadow_depth_cube_singleton_projection"] and keys==[["SHADOWS_DEPTH"],["SHADOWS_CUBE"]],"fixed_fixture")
    for bad in ([["PRIVATE_FIXTURE","SHADOWS_DEPTH"],["SHADOWS_CUBE"]],[["PRIVATE_FIXTURE","SHADOWS_DEPTH","SHADOWS_CUBE"],["PRIVATE_FIXTURE","SHADOWS_DEPTH"]]):
        need(not census(2,bad,flags)[0]["shadow_depth_cube_singleton_projection"],"negative_fixture")
    need(shadow_block(["fixture_a","fixture_b"],keys).count("#pragma multi_compile_shadowcaster")==1,"shadow_fixture")
    print("GT_P05_RANK21_NATIVE_MASK_REPAIR_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-rank21-mask-repair-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK21_NATIVE_MASK_REPAIR_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"blocked_receipt","diagnostic_scope","stage_population","stage_result","stage_receipt","paths"}
        print("GT_P05_RANK21_NATIVE_MASK_REPAIR_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
