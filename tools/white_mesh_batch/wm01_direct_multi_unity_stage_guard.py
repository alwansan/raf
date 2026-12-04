"""Test compiler-stage isolation after confirmed unexpected image coordinate error.
Use the existing composer boundaries, never invent a replacement shader.
Keep exact offline SPIR-V identity before any original sample reaches Unity.
"""
import json,re
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_coordinate_probe as prior

BAD=(2,6)
VERTEX_GUARD="#if defined(SHADER_STAGE_VERTEX)"
FRAGMENT_GUARD="#if defined(SHADER_STAGE_FRAGMENT)"
RESOURCE=re.compile(r"^(?:Texture\w*(?:<[^;{}>]+>)?|SamplerState|SamplerComparisonState)\s+[A-Za-z_]\w*\s*;\s*$")

def history():
    prior.scanner_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47437061216.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47437061216 and a["job"]==145404821059 and a["head"]=="33d56068c0bf320230dbe7856b634590f5727bb4" and a["conclusion"]=="success" and a["authored_controls"]==114 and a["artifact"]["id"]==15893938800
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_coordinate_probe_staged"] is True
        and s["multi_unity_coordinate_probe_applied_passes"]==[] and s["multi_unity_coordinate_unchanged_diagnostic"] is True and s["multi_unity_repair_noopt_passes"]==[]
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["full_sample_bundle_built"] is False and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2 and q["isolation_interstage_compatible"]==5
        and q["multi_unity_coordinate_unchanged_diagnostic"] is True and q["multi_unity_coordinate_probe_applied_passes"]==[] and q["multi_unity_coordinate_probe_production_authorized"] is False
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered")),"multi_unity_stage_guard_history")
    for i in BAD:
        r=s["multi_unity_coordinate_probe_rows"][i]
        d=q["isolation_per_pass"][i]["compiler_detail"]["detail_records"]
        direct.need(r["ordinal"]==i and r["vertex_body_recognized"] is True and r["vertex_function_count"]==2 and r["recognized_calls"]==r["unknown_texture_calls"]==0 and r["failure_phase"]=="no_recognized_coordinate_cast"
            and q["isolation_per_pass"][i]["compiler_failure_observed"] is True and len(d)==1 and d[0]["validator_diagnostic_class"]=="image_coordinate_not_float","multi_unity_stage_guard_history")

def guard_source(parts,hide_resources=False):
    shared,vertex,fragment=parts
    direct.need(type(shared) is list and all(type(x) is str for x in shared) and type(vertex) is str and type(fragment) is str and "gt_vs_main(" in vertex and "gt_fs_main(" in fragment,"multi_unity_stage_guard_schema")
    direct.need(not any(VERTEX_GUARD in x or FRAGMENT_GUARD in x for x in [*shared,vertex,fragment]),"multi_unity_stage_guard_schema")
    # No arbitrary text removal. Only the whole stage sections and recognized
    # whole texture/sampler declarations may be conditionalized.
    decls=[];hidden=0
    for item in shared:
        if hide_resources and RESOURCE.fullmatch(item):
            decls.extend((FRAGMENT_GUARD,item,"#endif"));hidden+=1
        else:decls.append(item)
    return "\n".join([*decls,VERTEX_GUARD,vertex,"#endif",FRAGMENT_GUARD,fragment,"#endif"]),hidden

def binary_identity(candidate,folder,label):
    from scripts.w1_recover_graphics_programs import command
    p=folder/(label+".hlsl");p.write_text(candidate);out={}
    for suffix,entry,macro in (("vert","vs","VERTEX"),("frag","fs","FRAGMENT")):
        b=folder/(label+"-"+suffix+".spv")
        if not command(["glslangValidator","-V","-D","--target-env","vulkan1.1","--auto-map-bindings","--auto-map-locations","-S",suffix,"-e",f"gt_{entry}_main",f"-DSHADER_STAGE_{macro}=1","-o",str(b),str(p)]):
            return dict(accepted=False,failure_phase=suffix+"_compile",**out)
        if not command(["spirv-val","--target-env","vulkan1.1",str(b)]):
            return dict(accepted=False,failure_phase=suffix+"_validate",**out)
        normalized=[]
        for name,src in (("baseline",folder/(suffix+".spv")),("guard",b)):
            dst=folder/(label+"-"+suffix+"-"+name+"-normalized.spv")
            if not command(["spirv-opt","--strip-debug","--compact-ids",str(src),"-o",str(dst)]):
                return dict(accepted=False,failure_phase=suffix+"_normalize",**out)
            normalized.append(dst.read_bytes())
        out[suffix+"_normalized_binary_exact"]=normalized[0]==normalized[1]
    return dict(accepted=all(out.values()),**out)

def probe(source,folder,pi):
    from scripts.t3_spirv_interface_name_drift import read_reflection
    from scripts.w1_recover_graphics_programs import command
    row=dict(ordinal=pi,applied=False,offline_binary_identity=False)
    if pi not in BAD:return source,row
    try:
        parts=json.loads((folder/"stage-sections.json").read_text())
        direct.need(source=="\n".join([*parts[0],*parts[1:]]),"multi_unity_stage_guard_schema")
        v=read_reflection(folder/"vert.spv")
        image_count=sum(len(v.get(k,[])) for k in ("separate_images","separate_samplers","textures","images"))
        dis=folder/"vertex-stage-audit.spvasm"
        direct.need(command(["spirv-dis",str(folder/"vert.spv"),"-o",str(dis)]),"multi_unity_stage_guard_schema")
        # Fixed opcode names only; never publish disassembly, names or IDs.
        ops=Counter(re.findall(r"\bOp(?:Image[A-Za-z0-9]+|SampledImage)\b",dis.read_text()))
        row.update(vertex_reflected_image_sampler_count=image_count,vertex_image_instruction_count=sum(ops.values()),vertex_image_opcodes=dict(ops))
        attempts=[]
        # Prefer removing fragment-only textures from vertex compilation too,
        # but only if no original active image/sampler or image instruction.
        for hide in ([True,False] if image_count==0 and not ops else [False]):
            text,n=guard_source(parts,hide)
            if hide and not n:continue
            q=binary_identity(text,folder,"guard-resources" if hide else "guard-bodies")
            attempts.append(dict(mode="bodies_and_fragment_resources" if hide else "bodies_only",conditional_resource_declarations=n,**q))
            if q["accepted"]:
                row.update(applied=True,offline_binary_identity=True,mode=attempts[-1]["mode"],attempts=attempts)
                return text,row
        row.update(attempts=attempts,failure_phase="no_exact_stage_guard")
    except Exception as e:
        row.update(failure_phase="private_guard_failure",failure_type=type(e).__name__ if type(e).__name__ in {"ValueError","OSError","KeyError","TypeError","IndexError"} else "other")
    return source,row
