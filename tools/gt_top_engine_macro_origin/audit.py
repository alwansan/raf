"""Factorial compiler macro diagnostic on source-authenticated route universe.
No original programs translated, no resource export, no production install.
Measure CG/HLSL, target 4.5/5.0, and explicit UnityCG inclusion independently.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from tools.gt_top_engine_context import audit as base

STATUS="OBSERVED_SOURCE_MACRO_FACTOR_MATRIX"
CASES=("reference",)+tuple(f"{dialect}_{target}_{inc}" for dialect in ("cg","hlsl") for target in ("45","50") for inc in ("noinclude","include"))
SCENARIOS=base.SCENARIOS
PUBLIC_BUILTINS=frozenset(("DIRECTIONAL","DIRECTIONAL_COOKIE","POINT","SPOT","POINT_COOKIE",
    "LIGHTPROBE_SH","VERTEXLIGHT_ON","LIGHTMAP_ON","DYNAMICLIGHTMAP_ON","DIRLIGHTMAP_COMBINED",
    "SHADOWS_SCREEN","SHADOWS_DEPTH","SHADOWS_CUBE","SHADOWS_SHADOWMASK","SHADOWS_SOFT",
    "LIGHTMAP_SHADOW_MIXING","INSTANCING_ON","UNITY_PASS_FORWARDBASE",
    "UNITY_LIGHT_PROBE_PROXY_VOLUME","FOG_LINEAR","FOG_EXP","FOG_EXP2"))

def need(ok,reason):
    if not ok:raise ValueError(reason)

def mask_function(name,names):
    need(len(names)==len(set(names))==5 and all(re.fullmatch(r"[A-Za-z_]\w*",n) for n in names),"macro_names")
    lines=["float "+name+"() { float x=0.0;"]
    for i,n in enumerate(names):lines.extend(["#if defined("+n+")","x += "+str(1<<i)+".0;","#endif"])
    return "\n".join(lines+["return x; }"])+"\n"

def shader(case,names):
    need(case in CASES[1:],"factor_case")
    dialect,target,inc=case.split("_")
    # Identical authored clip-space position and four-channel measurement.
    # CG's automatic includes, if any, precede the user's first function.
    return ('Shader "Hidden/GTMacroFactor'+case+'" {\nSubShader { Pass {\n'
        'Tags { "LightMode" = "ForwardBase" }\nCull Off ZWrite On ZTest LEqual Blend Off\n'
        +("CGPROGRAM\n" if dialect=="cg" else "HLSLPROGRAM\n")
        +"#pragma target "+("4.5" if target=="45" else "5.0")+"\n#pragma vertex vert\n#pragma fragment frag\n"
        "#pragma multi_compile_fwdbase\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"
        +mask_function("GTMaskBefore",names)
        +('#include "UnityCG.cginc"\n' if inc=="include" else "")
        +mask_function("GTMaskAfter",names)
        +"struct Input {float4 vertex:POSITION;};\n"
        "struct Output {float4 pos:SV_POSITION; nointerpolation float2 masks:TEXCOORD0;};\n"
        "Output vert(Input v) {Output o; o.pos=float4(v.vertex.xy*1.8,0.5,1.0); "
        "o.masks=float2(GTMaskBefore(),GTMaskAfter());return o;}\n"
        "float4 frag(Output i):SV_Target {return float4(i.masks.x,GTMaskBefore(),i.masks.y,GTMaskAfter());}\n"
        +("ENDCG\n" if dialect=="cg" else "ENDHLSL\n")+"} } Fallback Off }\n")

def stage(a,out):
    captured=[]
    def factory(names):
        captured.extend(names)
        return base.marker(names)
    base.stage(a,marker_factory=factory)
    need(len(captured)==len(set(captured))==5,"source_names_capture")
    p=a.private;cfg=json.loads((p/"expected.json").read_text())
    items=[dict(name="reference",blob="marker.shader.bytes",sha=cfg["shader_sha"])]
    for case in CASES[1:]:
        raw=shader(case,captured).encode();blob=case+".shader.bytes"
        with (p/blob).open("xb") as f:f.write(raw)
        items.append(dict(name=case,blob=blob,sha=base.sha(raw)))
    cfg.update(names=captured,items=items)
    (p/"expected.json").write_text(json.dumps(cfg,sort_keys=True))
    (a.unity_project/"Assets/Editor/SelectedArrayUnity.cs").write_bytes((Path(__file__).parent/"SelectedArrayUnity.cs").read_bytes())
    out.update(status="PREPARED_ONLY",source_keyword_count=5,source_pairs=8,source_vertex_only=8,
               factor_cases=8,reference_cases=1,planned_captures=54,no_export_replay=True,no_retranslation=True)

def deltas(a,b,names):
    x=a^b;diff=[i for i in range(5) if x&(1<<i)]
    return dict(different_bits=len(diff),public_builtin_keywords=sorted(names[i] for i in diff if names[i] in PUBLIC_BUILTINS),
                other_source_bit_count=sum(names[i] not in PUBLIC_BUILTINS for i in diff),
                added_bits=(b&~a).bit_count(),removed_bits=(a&~b).bit_count())

def summarize(cfg,rows):
    names=cfg["names"];paired=cfg["paired"];orphan=cfg["orphan"]
    need(len(names)==len(set(names))==5 and len(paired)==len(set(paired))==len(orphan)==len(set(orphan))==8
         and not set(paired)&set(orphan) and all(type(m) is int and 0<=m<32 for m in paired+orphan),"source_route_table")
    need([(r["scenario"],r["name"]) for r in rows]==[(s,c) for s in SCENARIOS for c in CASES],"matrix_population")
    observations={};refrows=[]
    for r in rows:
        need(r["calibrated_pixels"]==16 and r["unchanged_material_keywords"] is True and r["finite_integer"] is True,"readback_calibration")
        v=r["values"];need(len(v)==4 and all(type(x) is int for x in v),"four_channel_receipt")
        if r["name"]=="reference":
            need(0<=v[0]<32 and v[0]==v[1] and 0<=v[2]<8 and v[3]==1,"reference_stage_mask")
            refrows.append(dict(name=r["scenario"],vertex=v[0],fragment=v[1],control=v[2],
                                calibrated_pixels=16,unchanged_material_keywords=True))
        else:need(all(0<=x<32 for x in v),"factor_stage_mask")
        observations[(r["scenario"],r["name"])]=v
    reference=base.summarize(cfg,refrows)
    factor_rows=[];relations=[];raw={}
    for s in SCENARIOS:
        ref=observations[(s,"reference")][0]
        for case in CASES[1:]:
            pre_v,pre_f,post_v,post_f=observations[(s,case)]
            raw[(s,case)]=post_v if post_v==post_f else None
            factor_rows.append(dict(scenario=s,case=case,before_stage_agree=pre_v==pre_f,after_stage_agree=post_v==post_f,
                include_effect_vs=deltas(pre_v,post_v,names),include_effect_fs=deltas(pre_f,post_f,names),
                after_vs_reference=deltas(ref,post_v,names),after_fs_reference=deltas(ref,post_f,names),
                classification=base.classify(post_v,paired,orphan) if post_v==post_f else "stage_disagreement"))
        # One-factor contrasts (held-fixed other two factors).
        for target in ("45","50"):
            for inc in ("noinclude","include"):
                a,b=f"cg_{target}_{inc}",f"hlsl_{target}_{inc}"
                relations.append((s,"dialect",a,b))
        for dialect in ("cg","hlsl"):
            for inc in ("noinclude","include"):
                relations.append((s,"target",f"{dialect}_45_{inc}",f"{dialect}_50_{inc}"))
            for target in ("45","50"):
                relations.append((s,"include",f"{dialect}_{target}_noinclude",f"{dialect}_{target}_include"))
    contrasts=[]
    for s,f,a,b in relations:
        x,y=raw[(s,a)],raw[(s,b)]
        contrasts.append(dict(scenario=s,factor=f,from_case=a,to_case=b,stage_agreement=x is not None and y is not None,
                              difference=deltas(x,y,names) if x is not None and y is not None else None))
    # Specifically check the prior experiment's 3 contexts; no claim that
    # a minimal authored shader reproduces the original-derived shader.
    contexts=("baseline","lightmap","restored")
    pattern=[]
    for s in contexts:
        ref=observations[(s,"reference")][0]
        x=raw[(s,"hlsl_50_noinclude")]
        cg=raw[(s,"cg_45_include")]
        pattern.append((s,ref,x,cg))
    comparable=all(x is not None and cg==ref for _,ref,x,cg in pattern)
    diff=[ref^x for _,ref,x,cg in pattern] if comparable else []
    reproducible=comparable and all(v.bit_count()==1 for v in diff) and len(set(diff))==1
    remedies=[]
    for case in CASES[1:]:
        if all(raw[(s,case)]==observations[(s,"reference")][0] for s in contexts):
            remedies.append(case)
    stable=all(raw[("baseline",c)] is not None and raw[("baseline",c)]==raw[("restored",c)]==raw[("final",c)] for c in CASES[1:])
    stages=all(r["before_stage_agree"] and r["after_stage_agree"] for r in factor_rows)
    ok=reference["status"]==base.STATUS and stable and stages
    return dict(status=STATUS if ok else "INCONCLUSIVE_SOURCE_MACRO_FACTOR_MATRIX",
                reference_context_verified=reference["status"]==base.STATUS,calibrated_factor_draws=48,
                stage_agreement_all_factors=stages,baseline_restored_all_factors=stable,
                minimal_one_bit_pattern_reproduced=bool(reproducible),
                minimal_pattern_delta=deltas(pattern[0][1],pattern[0][2],names) if reproducible else None,
                cases_matching_reference_in_three_contexts=remedies,observations=factor_rows,contrasts=contrasts,
                original_derived_macro_cause_verified=False,original_game_runtime_verified=False,
                white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.private;cfg=json.loads((p/"expected.json").read_text())
    need(cfg["run_id"]==a.run_id and [i["name"] for i in cfg["items"]]==list(CASES),"run_identity")
    for i in cfg["items"]:
        raw=(p/i["blob"]).read_bytes()
        need(base.sha(raw)==i["sha"],"shader_bytes")
        need(raw==(base.marker(cfg["names"]) if i["name"]=="reference" else shader(i["name"],cfg["names"])).encode(),"shader_reconstruction")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"receipt.json").read_text())
    out["editor_status"]=r.get("status");out["editor_phase"]=r.get("phase")
    out["draw_count"]=len(r.get("rows",[]));out["shader_errors"]=r.get("shader_errors")
    need(a.exit_code==0 and r["run_id"]==a.run_id and r["status"]=="OBSERVED" and r["private_log_guard"] and
         r["version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["shader_errors"]==0,"editor")
    out.update(summarize(cfg,r["rows"]))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for key in ("original","manifest","unity-project","private","out"):p.add_argument("--"+key,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",original_game_runtime_verified=False,
                              white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("source_names_capture","macro_names","factor_case","source_route_table","matrix_population",
                      "readback_calibration","four_channel_receipt","reference_stage_mask","factor_stage_mask",
                      "run_identity","shader_bytes","shader_reconstruction","private_guard","editor"):out["failure_reason"]=str(e)
    if a.out:a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_MACRO_ORIGIN "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
