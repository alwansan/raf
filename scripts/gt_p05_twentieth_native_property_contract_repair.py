#!/usr/bin/env python3
"""Rank20: repair only a source-authenticated supported property contract,
then exercise original-name versus explicit Unity routes. No production install."""
import argparse,contextlib,json,re
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twentieth_native_stage_diagnostic as diagnostic
from scripts import gt_p05_twentieth_weighted_residual_native_original_name as old
from scripts import t3_particle108_source_propstate as prop
from scripts import t3_particle108_shaderlab_property_parity as parity

need=old.need
PROOF=old.PROOF.parent/"p05-twentieth-native-stage-diagnostic-actual-49220098842.json"
def previous():
    diagnostic.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49220098842 and r["head"]=="0583090d98a9d1c2ca1c24d2bb0e81f69355a84f" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"diagnostic_receipt")
    need(not q["candidate_stage_ready"] and q["stage"] is None and len(q["route_body_observations"])==13 and all(x["completed"] for x in q["route_body_observations"]) and q["public_mask_observations"]==[],"diagnostic_scope")
    need(len(q["errors"])==1 and q["errors"][0]["type"]=="PrivateContractError" and q["errors"][0]["frames"][-1]==dict(module="gt_original_921_keyword_routes.py",line=81),"diagnostic_boundary")
    return q
def property_layout(parsed,passes,observations,fragments,original,**kwargs):
    try:
        original(parsed,passes,**kwargs)
    except prop.PrivateContractError as e:
        category=e.category
    else:
        raise ValueError("prior_property_failure_not_reproduced")
    need(category=="PROPERTY_FLAGS_OR_ATTRIBUTES","property_failure_"+category)
    ps=parsed["m_PropInfo"]["m_Props"];counts=Counter(p["m_Flags"] for p in ps)
    need(set(counts)<={0,1,2,4,16} and all(p["m_Flags"] not in (4,16) or p["m_Type"]==(4 if p["m_Flags"]==4 else 0) for p in ps),"unsupported_source_flags")
    opts=dict(allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=bool(set(counts)&{4,16}))
    # Use existing bounded serializer, which rejects unproved drawer syntax,
    # flag combinations and unknown defaults. No inferred flag or removed attribute.
    text,meta=original(parsed,passes,**dict(kwargs,**opts))
    props,_=prop.serialize_properties(parsed,allow_hidden_and_toggle=True,allow_out_of_range_defaults=kwargs.get("allow_out_of_range_defaults",False),**opts)
    need(props in text and text.count(props)==1,"property_fragment_identity")
    observations.append(dict(strict_failure_category=category,source_property_count=len(ps),flag_population={str(k):v for k,v in sorted(counts.items())},attribute_property_count=sum(bool(p["m_Attributes"]) for p in ps),exact_original_drawer_opt_in=True,texture_hdr_flag_opt_in=opts["allow_next23b_texture_hdr_flags"],property_fragment_identity=True,property_fragment_sha256=old.sha(props.encode())))
    fragments.append(props)
    return text,meta
def stage(a):
    previous();props=[];masks=[];fragments=[];blocked=[];original=old.kr.shaderlab_layout
    def layout(p,ps,**kw):
        try:return property_layout(p,ps,props,fragments,original,**kw)
        except prop.PrivateContractError as e:
            blocked.append("property_failure_"+e.category);raise
        except ValueError as e:
            blocked.append(str(e));raise
    try:
        with patch.object(old.kr,"shaderlab_layout",side_effect=layout),patch.object(old,"native_block",side_effect=lambda p,b,k:diagnostic.block(p,b,k,masks)):
            s=old.stage(a)
    except Exception:
        if blocked:raise ValueError(blocked[0]) from None
        raise
    need(len(props)==1 and len(masks)==2 and [x["route_count"] for x in masks]==[8,5],"stage_population")
    proof=props[0];need(s["source_properties"]==proof["source_property_count"],"property_population")
    # Confirm both arms preserve the exact original property declaration block,
    # including attributes; do not publish names/defaults/drawer strings.
    shaders=[(a.project/"Assets"/("GTNative%d.shader"%i)).read_text() for i in (0,1)]
    need(len(fragments)==1 and all(t.count(fragments[0])==1 for t in shaders),"property_arm_identity")
    need(old.sha(fragments[0].encode())==proof["property_fragment_sha256"],"property_fragment_identity")
    checks=[parity.compare(fragments[0],t) for t in shaders]
    need(all(q["original_authored_property_names_types_exact"] and q["original_authored_property_defaults_semantically_equal"] for q in checks),"property_arm_identity")
    return dict(s,forwardadd_fullshadows=masks[1]["fullshadows_required_by_original_masks"],property_contract_repair=proof,public_mask_observations=masks,prior_diagnostic_run=49220098842)
def verify(a):
    previous();s=json.loads(a.staged.read_text());r=s["property_contract_repair"]
    need(s["prior_diagnostic_run"]==49220098842 and r["strict_failure_category"]=="PROPERTY_FLAGS_OR_ATTRIBUTES" and r["source_property_count"]==s["source_properties"] and sum(r["flag_population"].values())==s["source_properties"] and r["property_fragment_identity"],"property_receipt")
    q=old.verify(a)
    return dict(q,status="OBSERVED_P05_TWENTIETH_NATIVE_PROPERTY_CONTRACT_REPAIR",original_property_contract_repair_verified=True,original_numeric_or_visual_equivalence=False)
def selftest():
    previous();old.selftest()
    # Negative controls of the original serializer remain active.
    for category in ("PROPERTY_FLAGS_OR_ATTRIBUTES","PROPERTY_TEXTURE_DEFAULT"):
        e=prop.PrivateContractError(category);need(e.category==category,"category_control")
    print("GT_P05_RANK20_PROPERTY_CONTRACT_REPAIR_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-rank20-property-contract-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            # Preserve the exact safe exception code from the private serializer
            # even if the old stage wrapper would classify it as unknown.
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK20_PROPERTY_CONTRACT_REPAIR_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"diagnostic_receipt","diagnostic_scope","diagnostic_boundary","prior_property_failure_not_reproduced","unsupported_source_flags","property_fragment_identity","property_arm_identity","property_population","property_receipt","stage_population","paths"}|{"property_failure_"+x for x in prop.CATEGORIES}
        print("GT_P05_RANK20_PROPERTY_CONTRACT_REPAIR_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
