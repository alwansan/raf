"""Four actual Unity diagnostic lanes for the two original failures.
Retain one exact source stage, substitute only the opposite stage with an
authored diagnostic stub. No lane can be a production recovered shader.
"""
import json,re
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_stage_guard as guard
from scripts.gt_resource_register_contract import mask_noncode

BAD=(2,6)
LANES=((7,2,"0"),(8,2,"4"),(9,6,"0"),(10,6,"4"))
FRAGMENT_STUB="float4 gt_fs_main():SV_Target { return float4(0.25,0.5,0.75,1.0); }"
OUTPUT=re.compile(r"\bstruct\s+gt_vs_SPIRV_Cross_Output\s*\{([^{}]*)\}\s*;")
POSITION=re.compile(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_POSITION\s*;",re.I)

def history():
    guard.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47438694200.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47438694200 and a["job"]==145410446405 and a["head"]=="5fd60a73b58fb3186f483936cd67b4ad4c60c075" and a["conclusion"]=="success" and a["authored_controls"]==118 and a["artifact"]["id"]==15896880920
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_stage_guard_staged"] is True
        and s["multi_unity_stage_guard_applied_passes"]==[2,6] and s["multi_unity_stage_guard_measurement_complete"] is True
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["full_sample_bundle_built"] is False and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2 and q["isolation_interstage_compatible"]==5
        and q["multi_unity_stage_guard_applied_passes"]==[2,6] and q["multi_unity_stage_guard_production_authorized"] is False
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered")),"multi_unity_one_stage_history")
    for i in BAD:
        r=s["multi_unity_stage_guard_rows"][i];d=q["isolation_per_pass"][i]["compiler_detail"]["detail_records"]
        direct.need(r["ordinal"]==i and r["applied"] is True and r["offline_binary_identity"] is True and r["mode"]=="bodies_and_fragment_resources" and r["vertex_image_instruction_count"]==r["vertex_reflected_image_sampler_count"]==0
            and r["attempts"][0]["vert_normalized_binary_exact"] is True and r["attempts"][0]["frag_normalized_binary_exact"] is True
            and q["isolation_per_pass"][i]["compiler_failure_observed"] is True and len(d)==1 and d[0]["validator_diagnostic_class"]=="image_coordinate_not_float","multi_unity_one_stage_history")

def vertex_stub(vertex):
    # Preserve the exact output struct declaration from the original vertex
    # section, including explicit locations, interpolation and semantics.
    masked=mask_noncode(vertex);matches=list(OUTPUT.finditer(masked))
    direct.need(len(matches)==1,"multi_unity_one_stage_prepare")
    m=matches[0];pos=list(POSITION.finditer(m[1]))
    direct.need(len(pos)==1,"multi_unity_one_stage_prepare")
    struct=vertex[m.start():m.end()]
    return struct+"\ngt_vs_SPIRV_Cross_Output gt_vs_main(){ gt_vs_SPIRV_Cross_Output result=(gt_vs_SPIRV_Cross_Output)0; result."+pos[0][1]+"=float4(0.0,0.0,0.5,1.0); return result; }"

def variants(parts,model):
    shared,vertex,fragment=parts
    if model=="0":
        return guard.guard_source([shared,vertex,FRAGMENT_STUB],True)[0]
    direct.need(model=="4","multi_unity_one_stage_prepare")
    return guard.guard_source([shared,vertex_stub(vertex),fragment],True)[0]

def offline(text,folder,lane,model):
    from scripts.w1_recover_graphics_programs import command
    p=folder/f"one-stage-{lane}.hlsl";p.write_text(text)
    q=dict(vertex_compiled=False,fragment_compiled=False,vertex_valid=False,fragment_valid=False,retained_stage_binary_exact=False)
    for suffix,entry,macro,stage,which in (("vert","vs","VERTEX","vertex","0"),("frag","fs","FRAGMENT","fragment","4")):
        b=folder/f"one-stage-{lane}-{suffix}.spv"
        if not command(["glslangValidator","-V","-D","--target-env","vulkan1.1","--auto-map-bindings","--auto-map-locations","-S",suffix,"-e",f"gt_{entry}_main",f"-DSHADER_STAGE_{macro}=1","-o",str(b),str(p)]):
            q["failure_phase"]=stage+"_compile";return q
        q[stage+"_compiled"]=True
        if not command(["spirv-val","--target-env","vulkan1.1",str(b)]):
            q["failure_phase"]=stage+"_validate";return q
        q[stage+"_valid"]=True
        if which==model:
            norm=[]
            for name,path in (("original",folder/(suffix+".spv")),("probe",b)):
                dst=folder/f"one-stage-{lane}-{name}.spv"
                if not command(["spirv-opt","--strip-debug","--compact-ids",str(path),"-o",str(dst)]):
                    q["failure_phase"]="normalize";return q
                norm.append(dst.read_bytes())
            q["retained_stage_binary_exact"]=norm[0]==norm[1]
    return q

def prepare_probes(folder,pi):
    parts=json.loads((folder/"stage-sections.json").read_text())
    ready=[];rows=[]
    for lane,ordinal,model in LANES:
        if ordinal!=pi:continue
        q=dict(lane=lane,pass_ordinal=pi,retained_stage="vertex" if model=="0" else "fragment",admitted=False)
        try:
            text=variants(parts,model);q.update(offline(text,folder,lane,model))
            if all(q.get(k) is True for k in ("vertex_compiled","fragment_compiled","vertex_valid","fragment_valid","retained_stage_binary_exact")):
                q["admitted"]=True;ready.append((lane,pi,model,text))
        except Exception as e:q.update(failure_phase="private_stub_preparation",failure_type=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","OSError","TypeError","IndexError"} else "other")
        rows.append(q)
    return ready,rows

def stage_probes(private,programs,prepared):
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    result=[]
    for lane,pi,model,text in prepared:
        raw=layout.read(private/f"lane-{pi}.shader",32*1024**2)
        old=programs[pi].encode();new=sample.program(text).encode()
        source=f"Hidden/WM01/OriginalPairIsolation{pi}".encode();name=f"Hidden/WM01/OneStageIsolation{lane}"
        direct.need(raw.count(old)==1 and raw.count(source)==1,"multi_unity_one_stage_prepare")
        candidate=raw.replace(old,new,1).replace(source,name.encode(),1)
        direct.need(candidate.replace(new,old,1).replace(name.encode(),source,1)==raw,"multi_unity_one_stage_prepare")
        (private/f"one-stage-{lane}.shader").write_bytes(candidate)
        result.append(dict(lane=lane,pass_ordinal=pi,model=model,name=name,sha=layout.digest(candidate)))
    return result

def compare_retained(expected,actual,model):
    from tools.white_mesh_batch.wm01_direct_multi_unity_detail import compare_resources
    direct.need(bool(actual[model]),"multi_unity_one_stage_prepare")
    e=expected[model]
    return dict(retained_module_count=len(actual[model]),retained_inputs_exact=all(x["inputs"]==e["inputs"] for x in actual[model]),
        retained_outputs_exact=all(x["outputs"]==e["outputs"] for x in actual[model]),
        retained_resource_detail=[compare_resources(e["resources"],x["resources"]) for x in actual[model]],
        retained_runtime_equivalence_verified=False)

def observe_probes(a,out,packet,r,stage):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    from tools.white_mesh_batch import wm01_direct_multi_unity_diagnostics as diagnostics
    from tools.white_mesh_batch.wm01_direct_multi_unity_detail import compiler_details
    history()
    expected=packet["one_stage_lanes"];actual=r["oneStageLanes"];offline_rows=stage["multi_unity_one_stage_offline_rows"]
    direct.need(stage["multi_unity_one_stage_staged"] is True and len(offline_rows)==4 and len(actual)==len(expected)==stage["multi_unity_one_stage_offline_admitted"] and len(actual)>0
        and [x["lane"] for x in expected]==[x["lane"] for x in offline_rows if x["admitted"] is True],"multi_unity_one_stage_prepare")
    results=[]
    for p,l in zip(expected,actual,strict=True):
        lane=p["lane"];pi=p["pass_ordinal"];model=p["model"]
        direct.need((lane,pi,model) in LANES and l["ordinal"]==lane,"multi_unity_one_stage_prepare")
        raw=layout.read(sample.PRIVATE/f"one-stage-{lane}.shader",32*1024**2)
        direct.need(layout.digest(raw)==p["sha"]==l["sourceSha"]==l["assetSha"] and p["name"]==f"Hidden/WM01/OneStageIsolation{lane}","multi_unity_one_stage_prepare")
        q=dict(lane=lane,pass_ordinal=pi,retained_stage="vertex" if model=="0" else "fragment",bundle_built=l["bundleBuilt"],imported=l["imported"],shader_error=l["shaderError"],compiler_detail=compiler_details(sample.PRIVATE,lane,l,raw))
        q.update(diagnostics.errors(l,raw))
        if l["bundleBuilt"]:
            direct.need(l["imported"] is True and l["shaderError"] is False and l["errors"]==0 and l["propertyCount"]==27,"multi_unity_one_stage_prepare")
            b=layout.read(sample.PROJECT/f"ProbeResults/OneStage/{lane}/wm01-one-stage-{lane}",128*1024**2)
            direct.need(layout.digest(b)==l["bundleSha"],"multi_unity_one_stage_prepare")
            trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
            matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==p["name"]]
            direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"multi_unity_one_stage_prepare")
            tree=matches[0];(platform,segments),=list(decoded_platforms(tree));passes=[x for s in tree["m_ParsedForm"]["m_SubShaders"] for x in s["m_Passes"]]
            direct.need(platform==18 and len(passes)==1,"multi_unity_one_stage_prepare")
            tmp=sample.PRIVATE/f"one-stage-spv-{lane}";tmp.mkdir(mode=0o700)
            try:
                modules=sample.pass_modules(passes[0],records(segments),a.decoder,tmp)
                q.update(compare_retained(packet["modules"][pi],modules,model))
            except Exception as e:q["module_measurement_failure"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"
        else:q["compiler_failure_observed"]=l["shaderError"] is True and l["errors"]>0
        results.append(q)
    out.update(multi_unity_one_stage_measurement_complete=True,multi_unity_one_stage_results=results,
        multi_unity_one_stage_bundles_built=sum(x["bundle_built"] is True for x in results),multi_unity_one_stage_compiler_failures=sum(x.get("compiler_failure_observed") is True for x in results),multi_unity_one_stage_production_authorized=False)
