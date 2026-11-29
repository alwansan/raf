"""Single-source sample endpoint witness and reversible first-lane intervention.
Natural pipeline parity is a gate; raw output capture is separately diagnostic.
No original game or runtime soft keyword selection claim.
"""
import re
import numpy as np
from scripts.gt_resource_register_contract import mask_noncode
from tools.gt_top_resource_closure import selected_array_causal as matching
from tools.gt_top_resource_closure import selected_stage_provider as provider
from scripts.gt_original_921_shaderlab import verify_entrypoints

MODE="_GTParticleDepthTapMode"
CASES=("tap_normal_near","tap_normal_far","tap_restore","tap_sample_near","tap_sample_far",
       "tap_inject_witness_low","tap_inject_witness_high","tap_natural_low","tap_natural_high",
       "tap_raw_near","tap_raw_far","tap_raw_low","tap_raw_high","tap_raw_restore")
class Reject(ValueError):pass
def need(ok,code):
    if not ok:raise Reject(code)
def once(text,old,new):
    need(text.count(old)==1,"tap_unique_anchor")
    return text.replace(old,new,1)
def insert(body,edits):
    need(len({i for i,_ in edits})==len(edits),"tap_edit_overlap")
    out=body
    for i,v in sorted(edits,reverse=True):out=out[:i]+v+out[i:]
    inverse=out
    for i,v in sorted(edits):
        need(inverse[i:i+len(v)]==v,"tap_edit_inverse")
        inverse=inverse[:i]+inverse[i+len(v):]
    need(inverse==body,"tap_edit_inverse")
    return out
def instrument(body,projection=False,zparam=False):
    need(MODE not in body and "gt_depth_tap_" not in body and "GTDepthTapCapture" not in body,"tap_name_collision")
    code=mask_noncode(body)
    decl=re.findall(r"(?m)^Texture2D(?:\s*<\s*(float(?:[1-4])?)\s*>)?\s+_CameraDepthTexture\s*;",code)
    need(len(decl)==1,"tap_depth_type")
    kind=decl[0] or "float4"
    lane="v" if kind in ("float","float1") else "v.x"
    calls=list(re.finditer(r"\b_CameraDepthTexture\s*\.\s*(Sample|SampleLevel|SampleBias|SampleGrad|Load)\s*\(",code))
    need(len(calls)==1 and len(re.findall(r"\b_CameraDepthTexture\s*\.\s*\w+\s*\(",code))==1,"tap_unique_sample")
    call=calls[0];end=matching.matching(code,call.end()-1,"(",")")+1
    typ,_,ret,pos=provider.entry(body,"fs")
    entries=list(re.finditer(r"\b[A-Za-z_]\w*\s+gt_fs_main\s*\([^;{}]*\)\s*(?::\s*SV_Target0?)?\s*\{",code))
    need(len(entries)==1,"tap_fragment_entry")
    lhs=ret
    if typ!="float4":
        struct=provider.struct_anchor(body,typ)[2]
        fs=re.findall(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0?\s*;",struct,re.I)
        need(len(fs)==1 and len(re.findall(r":\s*SV_Target\d*",struct,re.I))==1,"tap_output_target")
        lhs+="."+fs[0]
    decltext=("float "+MODE+";\nstatic float gt_depth_tap_sample;\nstatic float gt_depth_tap_hit;\n"
              +kind+" GTDepthTapCapture("+kind+" v) {\n"
              +"if ("+MODE+">=2.0 && "+MODE+"<=5.0) "+lane+"=("+MODE+"==2.0 || "+MODE+"==4.0)?0.0:1.0;\n"
              +"gt_depth_tap_sample="+lane+";gt_depth_tap_hit=1.0;return v;}\n")
    finish=("\nif ("+MODE+"==1.0 || "+MODE+"==4.0 || "+MODE+"==5.0) "+lhs+
            "=gt_depth_tap_hit>0.5?float4(gt_depth_tap_sample,0.375,0.625,1.0):float4(0.25,0.5,0.75,1.0);\n")
    if projection:
        decltext=decltext.replace("static float gt_depth_tap_sample;","float _GTParticleDepthTapValue;\nstatic float gt_depth_tap_sample;",1)
        decltext=once(decltext,"gt_depth_tap_sample="+lane+";","if ("+MODE+"==6.0 || "+MODE+"==7.0) "+lane+"=_GTParticleDepthTapValue;\ngt_depth_tap_sample="+lane+";")
        finish=once(finish,MODE+"==5.0)",MODE+"==5.0 || "+MODE+"==7.0)")
        if zparam:finish+="if ("+MODE+"==8.0) "+lhs+"=_ZBufferParams;\n"
    # Preserve original Unity pragma placement; glslang strips pragmas.
    pragma=list(re.finditer(r"(?m)^#pragma [^\n]*\n",code))
    declpos=pragma[-1].end() if pragma else 0
    need(declpos<entries[0].start() and declpos<=call.start(),"tap_declaration_placement")
    result=insert(body,[(declpos,decltext),(entries[0].end(),"\ngt_depth_tap_sample=0.0;gt_depth_tap_hit=0.0;\n"),
                         (pos,finish),(call.start(),"GTDepthTapCapture("),(end,")")])
    return result,dict(sample_sites=1,typed_sample_width=1 if kind in ("float","float1") else int(kind[-1]),first_lane_intervention=True,reversible_body_edits=True)

def shaders(source,projection=False,zparam=False):
    prefix,body=source.split("HLSLPROGRAM\n",1)
    program,suffix=body.split("\nENDHLSL",1)
    new,meta=instrument(program,projection,zparam)
    name=re.match(r'^Shader "[^"\n]+"',prefix)
    need(name is not None,"tap_shader_name")
    prop="Properties {"
    # Change only shader identity, added diagnostic control, and instrumentation.
    prefix=once(prefix,prop,prop+"\n"+MODE+' ("GT depth tap mode", Float) = 0\n')
    if projection:prefix=once(prefix,prop,prop+'\n_GTParticleDepthTapValue ("GT depth numeric value", Float) = 0\n')
    native=once(prefix,name[0],'Shader "Hidden/GTParticleDepthTapNative"')
    raw=once(native,'Shader "Hidden/GTParticleDepthTapNative"','Shader "Hidden/GTParticleDepthTapRaw"')
    # Only unblended diagnostic shader changes fixed function blend and mask.
    for pat,replacement in ((r"(?m)^Blend [^\n]+$","Blend Off"),(r"(?m)^BlendOp [^\n]+$","BlendOp Add"),(r"(?m)^ColorMask RGB$","ColorMask RGBA")):
        raw,n=re.subn(pat,replacement,raw);need(n==1,"tap_raw_state")
    def envelope(pre):return pre+"HLSLPROGRAM\n"+new+"\nENDHLSL"+suffix
    return envelope(native),envelope(raw),meta

def stage(private,project,rows,switches,sources):
    si=switches.index("SOFTPARTICLES_ON");ii=switches.index("INSTANCING_ON")
    selected=[(r,s) for r,s in zip(rows,sources,strict=True) if r["bits"][si]==1 and r["bits"][ii]==0]
    need(len(selected)==1,"tap_soft_route")
    row,source=selected[0]
    projection=__import__("os").environ.get("GT_PARTICLE_DEPTH_PROJECTION")=="1"
    zparam=False
    if projection:
        import json
        fs=[x for x in json.loads((private/str(row["index"])/"original-private-parameter-records.json").read_text())["stage_records"] if x["stage"]==0]
        need(len(fs)==1,"projection_source_stage")
        members=[m for cb in fs[0]["source_constant_buffer_layouts"] for m in cb["members"] if m["name"]=="_ZBufferParams"]
        declarations=re.findall(r"(?m)^float4\s+_ZBufferParams\s*(?::\s*packoffset\([^)]*\))?\s*;",mask_noncode(source))
        zparam=(len(members)==1 and len(declarations)==1 and members[0]["type"]==0 and members[0]["columns"]==4 and not members[0]["matrix"] and not members[0]["array_size"])
    native,raw,meta=shaders(source,projection,zparam)
    verify_entrypoints(native,private,routes=[[[]]])
    verify_entrypoints(raw,private,routes=[[[]]])
    folder=project/"Assets/GTKeywordDiagnostic"
    (folder/"depth-tap-native.shader").write_text(native)
    (folder/"depth-tap-raw.shader").write_text(raw)
    import json
    result=dict(index=row["index"],**meta,compiled_entries=4,projection=projection,source_zparams_float4_join=zparam)
    (project/"GTDepthTapSource.json").write_text(json.dumps(result,sort_keys=True)+"\n")
    print("GT_PARTICLE108_DEPTH_TAP_SOURCE "+json.dumps(result,sort_keys=True))

def classify(base,p,soft,near,far):
    need(set(p)==set(CASES) and all(x.shape==(64,64,4) and np.isfinite(x).all() for x in p.values()),"tap_pixel_population")
    def diff(a,b,tol=1/255):return np.max(np.abs(a-b),axis=-1)>tol
    mask=np.max(np.abs(base["marker"]-np.array([(soft+1)/8,.375,.625,1])),axis=-1)<=1e-5
    need(int(mask.sum())>=4,"tap_marker")
    def sample(key,z):
        x=p[key]
        return mask & (np.abs(x[...,0]-z)<=.01) & (np.max(np.abs(x[...,1:]-np.array([.375,.625,1])),axis=-1)<=1e-5)
    def hit(key):
        return mask & (np.max(np.abs(p[key][...,1:]-np.array([.375,.625,1])),axis=-1)<=1e-5)
    actual_hits=hit("tap_sample_near")&hit("tap_sample_far")
    matched=sample("tap_sample_near",near)&sample("tap_sample_far",far)
    positive=sample("tap_inject_witness_low",0)&sample("tap_inject_witness_high",1)
    natural_parity=all(not diff(p["tap_normal_"+v],base["on_"+v]).any() for v in ("near","far"))
    restore=not diff(p["tap_restore"],p["tap_normal_near"]).any() and not diff(p["tap_raw_restore"],p["tap_raw_near"]).any()
    natural=diff(p["tap_natural_low"],p["tap_natural_high"])
    raw=diff(p["tap_raw_low"],p["tap_raw_high"])
    raw_scene=diff(p["tap_raw_near"],p["tap_raw_far"])
    raw_alpha=diff(p["tap_raw_low"][...,3:],p["tap_raw_high"][...,3:])
    raw_rgb=diff(p["tap_raw_low"][...,:3],p["tap_raw_high"][...,:3])
    clean=not ((natural|raw|raw_scene)&~positive).any()
    calibrated=bool(natural_parity and restore and positive.sum()==mask.sum() and clean)
    return dict(marker_pixels=int(mask.sum()),sample_hit_pixels=int(actual_hits.sum()),sample_matches_camera_depth_pixels=int(matched.sum()),
                injected_positive_pixels=int(positive.sum()),normal_mode_parity=bool(natural_parity),repeat_restore=bool(restore),
                natural_injected_changed_pixels=int(natural.sum()),raw_injected_changed_pixels=int(raw.sum()),
                raw_injected_alpha_changed_pixels=int(raw_alpha.sum()),raw_injected_rgb_changed_pixels=int(raw_rgb.sum()),
                raw_camera_depth_changed_pixels=int(raw_scene.sum()),outside_calibrated_change_pixels=int(((natural|raw|raw_scene)&~positive).sum()),
                fully_calibrated=calibrated)
