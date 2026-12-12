"""Compare original serialized and Unity-reimported selected pass state.
Only aggregate equality/readiness, never original identifiers/state values.
No runtime draw, source modification or production claim.
"""
import argparse
import contextlib
import copy
import io
import json
import math
import sys
from pathlib import Path
from scripts import gt_volumetric_extra_pass_integration as integration
from scripts import w1_depth_shaderlab as lab
from tools.gt_volumetric_unity.audit import need,read
from tools.gt_volumetric_unity.original_output_struct_return_census import clone

PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-linked-raster-ab-actual-48974551101.json")
INTEGRATION=Path("clients/GT/sessions/20261209-volumetric-extra-pass-integration-actual-48289326016.json")
BLEND=("srcBlend","destBlend","srcBlendAlpha","destBlendAlpha","blendOp","blendOpAlpha","colMask")
STENCIL=("comp","pass","fail","zFail")
GROUPS={
    "depth":("zTest","zWrite","zClip"),
    "raster":("culling","offsetFactor","offsetUnits"),
    "stencil_masks":("stencilRef","stencilReadMask","stencilWriteMask"),
    "alpha_to_mask":("alphaToMask",),
    "fog_ranges":("fogDensity","fogStart","fogEnd")}
KNOWN=set(("m_Name","m_LOD","m_Tags","rtSeparateBlend","conservative","fogMode","fogColor","lighting","stencilOp","stencilOpFront","stencilOpBack"))|{"rtBlend"+str(i) for i in range(8)}|{x for xs in GROUPS.values() for x in xs}
# Unity's pass program mask is metadata, not a fixed-function state.
META={"m_ProgramMask","gpuProgramID","m_GpuProgramID"}

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48974551101 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"passstate_prior")
    d=q["observed"]
    need(d["linked_pipeline_executed"] and d["reference_vertex_binding_operands_changed"]==2 and d["candidate_pair_unchanged"] and d["culling_disabled"] and d["depth_test_disabled"] and d["blend_disabled"] and not d["runtime_binding_verified"],"passstate_prior_scope")
    need(all(m["finite_exact_components"]==m["compared_components"]==11172 and m["write_coverage_mismatch_pixels"]==0 for m in d["reference_candidate"].values()),"passstate_prior_parity")
    return d

def scalar(v):
    need(type(v) in (bool,int,float) and math.isfinite(v),"passstate_scalar")
    return float(v)

def value(v):
    need(type(v) is dict and "val" in v,"passstate_value")
    return [lab.property_name(v),scalar(v["val"])]

def fields(d,names):
    need(type(d) is dict and all(k in d for k in names),"passstate_fields")
    return {k:value(d[k]) for k in names}

def boolean(v):
    need(type(v) in (int,bool) and v in (0,1),"passstate_boolean")
    return bool(v)

def norm(state):
    need(type(state) is dict and all(k in state for k in KNOWN-{"conservative"}),"passstate_required_fields")
    separate=boolean(state["rtSeparateBlend"])
    rt=[fields(state["rtBlend"+str(i)],BLEND) for i in range(8)]
    groups={k:fields(state,names) for k,names in GROUPS.items()}
    groups["active_blend"]={"separate":separate,"targets":rt if separate else rt[:1]}
    groups["inactive_blend"]=[] if separate else rt[1:]
    groups["stencil_operations"]={k:fields(state[k],STENCIL) for k in ("stencilOp","stencilOpFront","stencilOpBack")}
    color=state["fogColor"]
    groups["fog_color"]={"property":lab.property_name(color),"channels":fields(color,("x","y","z","w"))}
    groups["fog_mode"]=scalar(state["fogMode"])
    groups["lighting"]=boolean(state["lighting"])
    groups["conservative"]=value(state["conservative"]) if "conservative" in state else None
    tags=state["m_Tags"].get("tags",[])
    need(type(tags) is list and all(isinstance(row,(tuple,list)) and len(row)==2 and all(type(x) is str for x in row) for row in tags),"passstate_tags")
    need(len({row[0] for row in tags})==len(tags),"passstate_tag_duplicate")
    metadata={"name":state["m_Name"],"lod":scalar(state["m_LOD"]),"tags":sorted([list(row) for row in tags])}
    need(type(metadata["name"]) is str,"passstate_name")
    # Unrecognized top-level or nested fields cannot be assumed irrelevant.
    unknown=sorted(set(state)-KNOWN-META)
    for i in range(8):
        unknown.extend("blend_nested" for _ in set(state["rtBlend"+str(i)])-set(BLEND))
    for k in ("stencilOp","stencilOpFront","stencilOpBack"):
        unknown.extend("stencil_nested" for _ in set(state[k])-set(STENCIL))
    unknown.extend("fog_nested" for _ in set(color)-{"name","x","y","z","w"})
    return dict(groups=groups,metadata=metadata,unknown=unknown)

def records(node):
    if isinstance(node,dict):
        for v in node.values():yield from records(v)
    elif isinstance(node,list):
        if len(node)==2 and (node[0] is None or isinstance(node[0],str)) and type(node[1]) is float:
            yield node
        else:
            for v in node:yield from records(v)

def readiness(a):
    g=a["groups"];active=g["active_blend"]
    rec=list(records({k:v for k,v in g.items() if k!="inactive_blend"}))
    dynamic=sum(v[0] is not None for v in rec)+int(g["fog_color"]["property"] is not None)
    def literal(r,n):return r==[None,float(n)]
    d=g["depth"];r=g["raster"];s=g["stencil_masks"];st=g["stencil_operations"];t=active["targets"]
    # Classify whether the previous no-cull/no-depth/no-blend raster covers
    # the recorded state; do not assume an inherited engine default.
    identity_blend=all(all(literal(x[k],n) for k,n in (("srcBlend",1),("destBlend",0),("srcBlendAlpha",1),("destBlendAlpha",0),("blendOp",0),("blendOpAlpha",0))) for x in t)
    full_mask=all(literal(x["colMask"],15) for x in t)
    stencil_neutral=all(all(literal(x[k],n) for k,n in (("comp",8),("pass",0),("fail",0),("zFail",0))) for x in st.values()) and all(literal(s[k],n) for k,n in (("stencilRef",0),("stencilReadMask",255),("stencilWriteMask",255)))
    fog_neutral=(g["fog_mode"]==-1 or g["fog_mode"]==0) and g["fog_color"]["property"] is None and all(literal(x,0) for x in g["fog_color"]["channels"].values()) and all(literal(x,0) for x in g["fog_ranges"].values())
    return dict(active_render_targets=len(t),numeric_record_count=len(rec),property_driven_record_count=dynamic,
        unknown_state_field_count=len(a["unknown"]),separate_target_blend=active["separate"],
        identity_blend_factors_and_ops=identity_blend,full_color_mask=full_mask,
        explicit_depth_always=literal(d["zTest"],8),inherited_depth_compare=literal(d["zTest"],0),
        depth_write_off=literal(d["zWrite"],0),depth_clip_on=literal(d["zClip"],1),
        cull_off=literal(r["culling"],0),zero_depth_bias=literal(r["offsetFactor"],0) and literal(r["offsetUnits"],0),
        alpha_to_mask_off=literal(g["alpha_to_mask"]["alphaToMask"],0),stencil_neutral=stencil_neutral,
        fog_neutral=fog_neutral,lighting_off=not g["lighting"],
        conservative_absent_or_off=g["conservative"] is None or literal(g["conservative"],0),
        all_active_state_literal=dynamic==0)

def compare(a,b):
    ga=a["groups"];gb=b["groups"]
    need(set(ga)==set(gb),"passstate_group_population")
    equal={k:ga[k]==gb[k] for k in sorted(ga)}
    active={k:v for k,v in equal.items() if k!="inactive_blend"}
    ra=readiness(a);rb=readiness(b)
    return dict(group_count=len(equal),equal_groups=sum(equal.values()),group_equal=equal,
        active_group_count=len(active),equal_active_groups=sum(active.values()),all_active_state_groups_equal=all(active.values()),
        metadata_equal={k:a["metadata"][k]==b["metadata"][k] for k in ("name","lod","tags")},
        reference=ra,candidate=rb,
        literal_fixed_state_admitted=all(active.values()) and all(x["all_active_state_literal"] and x["unknown_state_field_count"]==0 for x in (ra,rb)),
        inactive_serialized_blend_equal=equal["inactive_blend"],unknown_state_not_inferred=True)

def fixture():
    def v(n,name=""):return {"name":name,"val":n}
    t={k:v(n) for k,n in zip(BLEND,(1,0,1,0,0,0,15),strict=True)}
    st={k:v(n) for k,n in zip(STENCIL,(8,0,0,0),strict=True)}
    s={"m_Name":"Authored","m_LOD":0,"m_Tags":{"tags":[["A","B"]]},"rtSeparateBlend":False,
       "conservative":v(0),"fogMode":-1,"fogColor":{"name":"","x":v(0),"y":v(0),"z":v(0),"w":v(0)},"lighting":False,
       "zTest":v(8),"zWrite":v(0),"zClip":v(1),"culling":v(0),"offsetFactor":v(0),"offsetUnits":v(0),
       "stencilRef":v(0),"stencilReadMask":v(255),"stencilWriteMask":v(255),"alphaToMask":v(0),
       "fogDensity":v(0),"fogStart":v(0),"fogEnd":v(0)}
    for i in range(8):s["rtBlend"+str(i)]=copy.deepcopy(t)
    for k in ("stencilOp","stencilOpFront","stencilOpBack"):s[k]=copy.deepcopy(st)
    return s

def calibrate(out):
    s=fixture();a=norm(s);base=compare(a,a)
    need(base["literal_fixed_state_admitted"] and base["all_active_state_groups_equal"] and base["reference"]["full_color_mask"],"passstate_positive")
    results={}
    for name,group,path,val in (
        ("depth","depth",("zTest","val"),4),
        ("cull","raster",("culling","val"),2),
        ("blend","active_blend",("rtBlend0","srcBlend","val"),5),
        ("selective_mask","active_blend",("rtBlend0","colMask","val"),8),
        ("stencil","stencil_operations",("stencilOpFront","pass","val"),2),
        ("alpha","alpha_to_mask",("alphaToMask","val"),1),
        ("fog","fog_ranges",("fogDensity","val"),.25),
        ("dynamic_property","depth",("zTest","name"),"_AuthoredCompare")):
        b=copy.deepcopy(s);x=b
        for k in path[:-1]:x=x[k]
        x[path[-1]]=val
        q=compare(a,norm(b))
        need(not q["group_equal"][group] and not q["literal_fixed_state_admitted"] and q["equal_active_groups"]==q["active_group_count"]-1,"passstate_negative")
        results[name]=True
    b=copy.deepcopy(s);b["rtBlend7"]["colMask"]["val"]=8
    q=compare(a,norm(b));need(q["literal_fixed_state_admitted"] and not q["inactive_serialized_blend_equal"],"passstate_inactive")
    results["inactive_rt"]=True
    b=copy.deepcopy(s);b["zTest"]["name"]={"name":"<noninit>"}
    need(compare(a,norm(b))==base,"passstate_sentinel");results["sentinel_normalization"]=True
    b=copy.deepcopy(s);b["unrecognizedAuthoredField"]=1
    q=compare(a,norm(b));need(q["all_active_state_groups_equal"] and not q["literal_fixed_state_admitted"] and q["candidate"]["unknown_state_field_count"]==1,"passstate_unknown")
    results["unknown_fail_closed"]=True
    # Same dynamic property identifier, different fallback remains distinct.
    b=copy.deepcopy(s);b["zTest"]["name"]="_AuthoredCompare";c=copy.deepcopy(b);c["zTest"]["val"]=4
    q=compare(norm(b),norm(c));need(not q["group_equal"]["depth"] and not q["literal_fixed_state_admitted"],"passstate_fallback");results["property_fallback"]=True
    need(lab.color_mask({"name":"","val":8})=="R" and lab.color_mask({"name":"","val":1})=="A","passstate_mask_encoding");results["mask_encoding"]=True
    out.write_text(json.dumps(dict(status="AUTHORED_PASS_RENDER_STATE_PASS",controls=14,positive=base,negative_controls=results,original_read=False),sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_PASS_RENDER_STATE_PASS",flush=True)

def capture(a):
    prior();old=json.loads(read(INTEGRATION,256*1024))
    need(old["run"]==48289326016 and old["conclusion"]=="success" and old["private_cleanup_pass"],"passstate_integration_receipt")
    seen=[]
    def observe(tree,p,folder,derived):
        q=integration.private_integration(tree,p,folder,derived)
        need(q["status"]=="private_integration_constructed" and q["original_state_serialized"],"passstate_integration")
        seen.append(norm(p["m_State"]))
        return q
    result=clone(integration.observe,{"private_integration":observe})(a)
    need(result==old["observed"] and len(seen)==1,"passstate_exact_original_integration")
    a.output.write_text(json.dumps(result,sort_keys=True)+"\n")
    (a.private/"pass-state-private.json").write_text(json.dumps({"run":a.run,"state":seen[0]},sort_keys=True)+"\n")
    print("GT_ORIGINAL_PASS_STATE_PRIVATE_CAPTURED",flush=True)

def actual(a):
    import UnityPy
    prior();cal=json.loads(read(a.calibration,256*1024))
    need(cal["status"]=="AUTHORED_PASS_RENDER_STATE_PASS" and cal["controls"]==14 and not cal["original_read"] and all(cal["negative_controls"].values()),"passstate_calibration")
    original=json.loads(read(a.private/"pass-state-private.json",256*1024))
    need(original["run"]==a.run,"passstate_run")
    # Same verified private shader-only bundle; only selected serialized pass.
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(a.private/"bundle/gtprobe")).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    sub,=t["m_ParsedForm"]["m_SubShaders"]
    need(list(t["platforms"])==[18] and len(sub["m_Passes"])==13,"passstate_bundle")
    selected=sub["m_Passes"][12]
    need(selected["m_Type"]==0,"passstate_pass_type")
    q=compare(original["state"],norm(selected["m_State"]))
    q.update(status="OBSERVED_COMPILED_PASS_RENDER_STATE",prior_linked_raster_run=48974551101,
        original_integration_run=48289326016,selected_ordinal=12,actual_unity_compiled_candidate=True,
        original_state_from_authenticated_owner=True,exact_integration_replay=True,
        private_state_values_or_names_exported=False,original_fixed_state_draw_executed=False,
        runtime_binding_verified=False,final_output_verified=False,production=False,game=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_COMPILED_PASS_RENDER_STATE_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--calibrate",action="store_true");g.add_argument("--capture",action="store_true");g.add_argument("--actual",action="store_true")
    for k in ("source","zip2","prior","layout","bindings","vendor","private","output","calibration"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        elif a.capture:capture(a)
        else:actual(a)
    except Exception as e:
        if a.calibrate:
            import traceback
            traceback.print_exc()
        else:print("GT_COMPILED_PASS_RENDER_STATE_FAILED "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
