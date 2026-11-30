"""Fire34 source-bound one-Pass candidate, strict macro-route compilation only.
Original shader text/programs/names/bytes remain in disposable scratch.
No original runtime keyword, Unity, Android, or production admission.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import (select_shader,pair_stage_routes,classify_samples,need)
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.gt_particle108_unity_bindings import (variant_parameter_layout,original_names_and_registers,
    verify_sample_bindings,bind_stage_parameters)
from scripts.gt_particle108_source_sampling_pairs import sample_operand_pairs
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.t3_particle108_private_shaderlab_variants import source_models
from scripts.t3_particle108_source_propstate import serialize_properties
from scripts.t3_particle108_shaderlab_property_parity import compare
from scripts.w1_depth_shaderlab import quoted,tags,render_state,stage_body
from scripts.b49_shaderlab_pass_contract import pass_coverage

STATUS="OBSERVED_FIRE34_PRIVATE_KEYWORD_ROUTE_CANDIDATE"
MAX_HLSL=1024*1024
MAX_SPV=4*1024*1024
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}\Z")

def switch_contract(parsed,groups,common):
    need(len(groups)==2 and len(common)==2 and all(len(g)==2 for g in groups),"route_population")
    switches={};tiers=set()
    for key in common:
        a,b=(g[key][2] for g in groups)
        for meta in (a,b):
            need(not meta.get("m_GlobalKeywordIndices") and not meta.get("m_LocalKeywordIndices"),
                 "additional_keyword_index_scope")
            need(type(meta.get("m_KeywordIndices")) is list and len(meta["m_KeywordIndices"])<=1,
                 "keyword_shape")
            tier=meta.get("m_ShaderHardwareTier")
            need(tier is None or type(tier) is int,"hardware_tier")
            tiers.add(tier)
        ks=tuple(a["m_KeywordIndices"])
        need(ks==tuple(b["m_KeywordIndices"]) and ks not in switches,"keyword_route_identity")
        switches[ks]=key
    need(len(tiers)==1 and () in switches and len(switches)==2,"keyword_route_identity")
    active=next(k for k in switches if k)
    index,=active
    names,flags=parsed.get("m_KeywordNames"),parsed.get("m_KeywordFlags")
    need(type(names) is list and type(flags) is list and len(names)==len(flags)
         and type(index) is int and 0<=index<len(names) and type(flags[index]) is int,"keyword_registry")
    name=names[index]
    need(type(name) is str and IDENT.fullmatch(name) is not None and names.count(name)==1
         and not name.startswith(("SHADER_STAGE_","GL_")),"keyword_registry")
    return name,{False:switches[()],True:switches[active]}

def routed_body(keyword,bodies):
    need(type(keyword) is str and IDENT.fullmatch(keyword) is not None
         and not keyword.startswith(("SHADER_STAGE_","GL_")) and set(bodies)=={False,True},"keyword_registry")
    need(all(type(s) is str and 0<len(s.encode("utf-8"))<=2*MAX_HLSL+1024
             and "\0" not in s and "HLSLPROGRAM" not in s and "ENDHLSL" not in s for s in bodies.values()),
         "stage_body_bounds")
    return f"#if defined({keyword})\n{bodies[True]}\n#else\n{bodies[False]}\n#endif\n"

def candidate(parsed,material_slot,keyword,bodies):
    sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    need(p["m_Type"]==0 and type(sub["m_LOD"]) is int and 0<=sub["m_LOD"]<=10000,"source_pass_identity")
    props,shape=serialize_properties(parsed,allow_hidden_and_toggle=True)
    typed=[row for row in parsed["m_PropInfo"]["m_Props"]
           if row["m_Name"]==material_slot and row["m_Type"]==4]
    need(len(typed)==1,"original_material_texture_property")
    state=render_state(p["m_State"],allow_selective_color_mask=True)
    need("ColorMask RGB" in state.splitlines(),"source_pass_identity")
    body=routed_body(keyword,bodies)
    lines=["Shader "+quoted(parsed["m_Name"])+" {",props,"SubShader {",
           "LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"]),"Pass {",state,
           "HLSLPROGRAM","#pragma target 5.0","#pragma vertex main","#pragma fragment main",
           "#pragma multi_compile __ "+keyword,body,"ENDHLSL","}","}"]
    for field,word in (("m_FallbackName","Fallback"),("m_CustomEditorName","CustomEditor")):
        if parsed.get(field):lines.append(word+" "+quoted(parsed[field]))
    lines.append("}")
    text="\n".join(lines)+"\n"
    need(len(text.encode("utf-8"))<=8*MAX_HLSL,"candidate_bounds")
    cov=pass_coverage(text)
    need(cov["subshader_pass_counts"]==[1] and cov["passes_with_complete_program"]==1
         and cov["pass_braces_balanced"] is True,"candidate_pass_structure")
    parity=compare(props,text)
    need(parity["original_authored_property_names_types_exact"] is True and
         parity["original_authored_property_defaults_semantically_equal"] is True,"candidate_properties")
    return text,body,shape

def compile_stage(body,stage,keyword,enabled,root):
    suffix,macro={1:("vert","SHADER_STAGE_VERTEX"),0:("frag","SHADER_STAGE_FRAGMENT")}[stage]
    with TemporaryDirectory(prefix="fire34-compile-",dir=root) as folder:
        d=Path(folder);src=d/"stage.hlsl";spv=d/"out.spv"
        src.write_text(body,encoding="utf-8")
        cmd=["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e","main","-D"+macro+"=1"]
        if enabled:cmd.append("-D"+keyword+"=1")
        cp=subprocess.run(cmd+["-o",str(spv),str(src)],capture_output=True,timeout=90,check=False)
        need(cp.returncode==0 and spv.is_file() and not spv.is_symlink()
             and 20<=spv.stat().st_size<=MAX_SPV,"candidate_stage_compile")
        cp=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(spv)],capture_output=True,timeout=45,check=False)
        need(cp.returncode==0,"candidate_stage_validate")
        return spv.read_bytes()

def compare_routes(bodies,body,keyword,root,*,compiler=compile_stage):
    equal=0
    for enabled in (False,True):
        for stage in (1,0):
            baseline=compiler(bodies[enabled],stage,keyword,enabled,root)
            selected=compiler(body,stage,keyword,enabled,root)
            equal+=baseline==selected
    return equal

def run(a,out,*,admit_candidate=None):
    shader,material_slot=select_shader(a.original,a.manifest)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"prior_program_table")
    table=tables[0]
    groups,common,uv,uf=pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==0 and uf==0,"route_population")
    out.update(phase="keyword_registry",source_material_links=1,source_texture_links=1,paired_permutations=2)
    keyword,routes=switch_contract(parsed,groups,common)
    names=original_name_registry(p["m_NameIndices"])
    out.update(phase="source_recovery",original_keyword_index_name_verified=True)
    counts=Counter();bodies={}
    with TemporaryDirectory(prefix="gt-fire34-private-keyword-",dir=a.out.parent) as scratch:
        root=Path(scratch)
        for enabled,key in routes.items():
            codes={};hlsls={}
            for stage,field,group in ((1,"progVertex",groups[0]),(0,"progFragment",groups[1])):
                bucket,ordinal,meta=group[key]
                code,_=linked_program(meta,table,stage)
                prog=p[field];layout=variant_parameter_layout(prog,table,bucket,ordinal)
                tx,sm=original_names_and_registers(prog,p["m_NameIndices"],layout["resources"])
                samples=sample_operand_pairs(code)
                matches=classify_samples(samples,tx,sm,material_slot)
                need(verify_sample_bindings(code,tx,sm)==len(samples),"sample_binding")
                counts["source_samples"]+=len(samples)
                counts["material_texture_samples"]+=matches
                folder=root/f"route-{int(enabled)}-stage-{stage}";folder.mkdir(mode=0o700)
                tr=translate(code,stage,folder)
                need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),
                     "original_translation")
                hlsl,offsets,buffers,stats=bind_stage_parameters((folder/"private.hlsl").read_text(encoding="utf-8"),
                    code,stage,prog,p["m_NameIndices"],names,layout,folder/"named")
                need(stats["original_DXBC_sample_operand_pairs_verified"]==len(samples) and
                     0<len(hlsl.encode("utf-8"))<=MAX_HLSL,"sample_binding")
                counts["cb_offsets"]+=offsets;counts["named_buffers"]+=buffers
                codes[stage]=code;hlsls[stage]=hlsl
            source_models(codes[1],codes[0])
            bodies[enabled]=stage_body(hlsls[1],hlsls[0])
        need(dict(counts)==dict(source_samples=3,material_texture_samples=2,cb_offsets=12,named_buffers=10),
             "prior_program_binding_drift")
        out.update(phase="candidate_envelope",counts=dict(counts))
        text,body,shape=candidate(parsed,material_slot,keyword,bodies)
        (root/"private.shader").write_text(text,encoding="utf-8")
        out.update(phase="route_compile",original_shaderlab_property_count=shape["original_authored_property_count"],
                   original_shaderlab_texture_property_count=shape["original_authored_texture_property_count"],
                   candidate_one_pass_property_default_parity=True,
                   original_fixed_function_state_translated=True)
        equal=compare_routes(bodies,body,keyword,root)
        out.update(independent_vs_routed_spirv_exact_stages=equal,validated_compiles=8)
        need(equal==4,"route_stage_binary_drift")
        if admit_candidate is not None:
            admit_candidate(text,parsed,material_slot,keyword)
    out.update(status=STATUS,phase="complete",private_provisional_single_keyword_candidate=True)

def main():
    parser=argparse.ArgumentParser()
    for k in ("original","manifest","out"):parser.add_argument("--"+k,type=Path,required=True)
    a=parser.parse_args()
    need(not a.out.exists() and not a.out.is_symlink() and not a.out.resolve().is_relative_to(a.original.resolve()),
         "unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source_join",original_identifiers_exported=False,
             original_payload_exported=False,original_runtime_keyword_selection_verified=False,
             original_fragment_alpha_dependency_verified=False,unity_keyword_scope_verified=False,
             same_export_verified=False,unity_gpu_verified=False,original_game_runtime_verified=False,
             black_fire_restored=False,production=False,android_device=False,XAPK=False)
    try:run(a,out)
    except Exception as exc:
        safe={"route_population","additional_keyword_index_scope","keyword_shape","hardware_tier",
              "keyword_route_identity","keyword_registry","stage_body_bounds","source_pass_identity",
              "original_material_texture_property","candidate_bounds","candidate_pass_structure","candidate_properties",
              "candidate_stage_compile","candidate_stage_validate","prior_program_table","sample_binding",
              "original_translation","prior_program_binding_drift","route_stage_binary_drift",
              "PROPERTY_FLAGS_OR_ATTRIBUTES","PROPERTY_RANGE","PROPERTY_FIELD_SCHEMA","SOURCE_STATE"}
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in safe else "unclassified_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
