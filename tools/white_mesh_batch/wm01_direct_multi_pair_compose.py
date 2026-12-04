"""Compose each exact original pair with existing Unity-compatible transforms.
Offline compile/reflect only. No orphan assignment, no engine keyword selection,
no original shader installation, no claim of fog runtime equivalence.
"""
import json,re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_fog_probe as fog
from tools.white_mesh_batch import wm01_direct_multi_parameters as parameters

SAFE=set("""original_921_incompatible_shared_uniform_block original_921_conflicting_shared_uniform_member original_921_varying_semantic_location_mismatch original_921_unmapped_vulkan_location original_921_shared_HLSL_declaration_drift original_921_uniform_in_multiple_buffers original_921_uniform_incompatible_type original_921_duplicate_uniform_offset original_921_translated_entrypoint_missing_or_ambiguous multi_pair_compose_compile multi_pair_compose_validate multi_pair_compose_entrypoint multi_pair_compose_schema""".split())
FOG_SYMBOLS=("unity_FogColor","unity_FogParams","unity_FogStart","unity_FogEnd","unity_FogDensity")

def history():
    fog.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47422616971.json").read_text());q=a["verify"];s=a["stage"]
    direct.need(a["run"]==47422616971 and a["job"]==145354808762 and a["head"]=="15e482d9036b7416def9901b0e2157aa14b996b4" and a["conclusion"]=="success" and a["authored_controls"]==71 and a["artifact"]["id"]==15890341205
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_LAYOUT_IMPORT_PROBE" and s["source_owners_rehashed"] is True and s["multi_layout_import_program_mode"]=="CGPROGRAM"
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_LAYOUT_IMPORT_PROBE" and q["actual_vulkan_serialization_observed"] is True and q["exact_property_rows"]==27 and q["exact_pass_lod_rows"]==7
        and q["multi_fog_probe_measurement_complete"] is True and q["multi_fog_probe_binding_names_exact"]==q["multi_fog_probe_raw_color_exact"]==q["multi_fog_probe_pass_states_except_gpu_id_exact"]==5
        and q["multi_fog_probe_source_binding_classes"]=={"inactive":2,"unity_builtin_fog_color":5} and q["multi_fog_probe_imported_binding_classes"]=={"unity_builtin_fog_color":7}
        and q["multi_state_diff_root_totals"]=={"fogColor":2,"gpuProgramID":7}
        and [i for i,r in enumerate(q["multi_fog_probe_per_pass"]) if not r["binding_name_exact"]]==[1,5]
        and all(q[k] is False for k in ("serialized_layout_exact","multi_fog_probe_production_authorized","multi_fog_probe_runtime_equivalence_verified","game_runtime","XAPK")),"multi_pair_compose_history")

def safe_reason(e):
    return str(e) if str(e) in SAFE else parameters.reason(e)

def fog_tokens(source):
    # Lexical mentions are not runtime reads. Count only fixed known symbols.
    # Keep declaration-only vs repeated mentions separate.
    return {name:("repeated" if n>1 else "single" if n else "absent")
            for name in FOG_SYMBOLS for n in [len(re.findall(r"\b"+name+r"\b",source))]}

def fog_stage(result,temp):
    file=temp/f'bound-{result["number"]:04d}'/"named-constant-buffers.hlsl"
    direct.need(result["accepted"] is True and file.is_file() and 0<file.stat().st_size<=16*1024**2,"multi_pair_compose_schema")
    source=file.read_text()
    return fog_tokens(source)

def shape(reflection,side):
    items=reflection.get(side,[])
    direct.need(type(items) is list and all(type(x.get("location")) is int and type(x.get("type")) is str for x in items),"multi_pair_compose_schema")
    out={x["location"]:x["type"] for x in items}
    direct.need(len(out)==len(items),"multi_pair_compose_schema")
    return out

def resource_shape(reflection):
    # Binding ordinals may change in Unity-compatible HLSL; compare names and
    # resource types separately. This does NOT prove actual Unity binding.
    c=Counter()
    for kind in ("separate_images","separate_samplers","textures","images","ssbos"):
        for row in reflection.get(kind,[]):
            c[(kind,row.get("name"),row.get("type"),tuple(row.get("array",[])))]+=1
    return c

def combined_pair(task,dirs,temp,root,*,pinned_varyings=False,stage_guard_probe=False):
    from scripts.gt_original_921_shaderlab import paired_uniform_layouts,unity_varying_semantics,unity_resource_bindings,combine_stages
    from scripts.gt_original_921_cb_hlsl import rebind_constant_buffers
    from scripts.gt_original_921_semantics import restore_vertex_inputs,pin_varying_locations
    from scripts.w1_recover_graphics_programs import command
    from scripts.t3_spirv_interface_name_drift import read_reflection
    ordinal,entry=task;pi,v,f,vr,fr=entry
    q=dict(pass_ordinal=pi,merged_layouts=False,combined_hlsl=False,vertex_compiled=False,fragment_compiled=False,
        vertex_valid=False,fragment_valid=False,vertex_resource_names_types_exact=False,fragment_resource_names_types_exact=False,
        vertex_io_locations_exact=False,fragment_io_locations_exact=False,combined_pair_varying_locations_compatible=False,accepted=False)
    phase="paired_uniform_layout"
    try:
        layouts=paired_uniform_layouts([vr,fr]);q["merged_layouts"]=True
        src=[];baselines=[]
        phase="stage_transform"
        for i,(record,result,label) in enumerate(((v,vr,"vs"),(f,fr,"fs"))):
            folder=temp/f'bound-{result["number"]:04d}'
            text=rebind_constant_buffers((folder/"resource-bound.hlsl").read_text(),layouts[i])
            if i==0:text,_=restore_vertex_inputs(text,(dirs[record["ident"]]/"source.dxbc").read_bytes())
            text=pin_varying_locations(text,1-i)
            if not pinned_varyings:text=unity_varying_semantics(text)
            text,n=re.subn(r"\bmain(?=\s*\()",f"gt_{label}_main",text)
            direct.need(n==1,"original_921_translated_entrypoint_missing_or_ambiguous")
            src.append(unity_resource_bindings(text,label))
            baselines.append(read_reflection(folder/"varying-bound.spv"))
        phase="combine_stages"
        merged=combine_stages(*src)
        if stage_guard_probe:
            sections=combine_stages(*src,stage_sections=True)
            direct.need(merged=="\n".join([*sections[0],*sections[1:]]),"multi_pair_compose_schema")
        if pinned_varyings:
            from tools.white_mesh_batch.wm01_direct_multi_pinned_varyings import location_population
            direct.need(location_population(merged)==location_population(src[0])+location_population(src[1]),"multi_pair_compose_schema")
            q["pinned_attribute_population_preserved"]=True
        direct.need(0<len(merged.encode())<=32*1024**2,"multi_pair_compose_schema")
        folder=root/f"pair-{ordinal:04d}";folder.mkdir(mode=0o700)
        path=folder/"combined.hlsl";path.write_text(merged);q["combined_hlsl"]=True
        if stage_guard_probe:
            import json
            (folder/"stage-sections.json").write_text(json.dumps(sections))
        actual=[]
        for i,(stage,suffix,label,macro) in enumerate((("vertex","vert","vs","VERTEX"),("fragment","frag","fs","FRAGMENT"))):
            phase=stage+"_compile"
            spv=folder/(suffix+".spv")
            # Diagnostic auto-map only; actual Unity and original engine route
            # admission are separate later gates.
            direct.need(command(["glslangValidator","-V","-D","--target-env","vulkan1.1","--auto-map-bindings","--auto-map-locations","-S",suffix,"-e",f"gt_{label}_main",f"-DSHADER_STAGE_{macro}=1","-o",str(spv),str(path)]),"multi_pair_compose_compile")
            q[stage+"_compiled"]=True
            phase=stage+"_validate"
            direct.need(command(["spirv-val","--target-env","vulkan1.1",str(spv)]),"multi_pair_compose_validate")
            q[stage+"_valid"]=True
            phase=stage+"_reflect"
            r=read_reflection(spv);actual.append(r)
            direct.need([x["name"] for x in r["entryPoints"]]==[f"gt_{label}_main"],"multi_pair_compose_entrypoint")
            q[stage+"_resource_names_types_exact"]=resource_shape(r)==resource_shape(baselines[i])
            for side in ("inputs","outputs"):
                q[stage+"_"+side+"_locations_exact"]=shape(r,side)==shape(baselines[i],side)
            q[stage+"_io_locations_exact"]=all(q[stage+"_"+side+"_locations_exact"] for side in ("inputs","outputs"))
        o=shape(actual[0],"outputs");inputs=shape(actual[1],"inputs")
        q["combined_pair_varying_locations_compatible"]=all(o.get(loc)==typ for loc,typ in inputs.items())
        # Entry point compile admission only; resource/interface drift and full
        # numeric/CB parity remain explicit separate predicates.
        q["accepted"]=True
    except Exception as e:q.update(failure_phase=phase,failure_reason=safe_reason(e))
    return q

def summarize(rows):
    fields=("merged_layouts","combined_hlsl","vertex_compiled","fragment_compiled","vertex_valid","fragment_valid",
            "vertex_resource_names_types_exact","fragment_resource_names_types_exact","vertex_io_locations_exact","fragment_io_locations_exact",
            "combined_pair_varying_locations_compatible","accepted")
    return parameters.tally(rows,fields)

def observe(parsed,route_rows,pair_tasks,stage_results,pair_results,dirs,temp,out,*,pinned_varyings=False):
    direct.need(out["multi_parameter_bindings_all_exact"] is True and len(pair_tasks)==len(pair_results)==524
        and len(stage_results)==1435 and len(route_rows)==7,"multi_pair_compose_population")
    direct.need(all(x["accepted"] for x in pair_results) and all(x["accepted"] for x in stage_results),"multi_pair_compose_population")
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    direct.need(len(passes)==7 and [i for i,p in enumerate(passes) if fog.name_value(p["m_State"]["fogColor"]) is None]==[1,5],"multi_pair_compose_schema")
    if not pinned_varyings:
        out["phase"]="multi_pair_source_fog_symbol_census"
        fog_rows=[{str(stage):{name:dict(Counter(fog_stage(r,temp)[name] for r in stage_results if r["pass_ordinal"]==i and r["stage"]==stage)) for name in FOG_SYMBOLS} for stage in (0,1)} for i in range(7)]
        out.update(multi_pair_source_fog_tokens_by_pass=fog_rows,multi_pair_source_fog_token_measurement_only=True)
    out["phase"]="multi_pair_exact_combined_entrypoints"
    root=temp/"composed-pairs";root.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda x:combined_pair(x,dirs,temp,root,pinned_varyings=pinned_varyings),enumerate(pair_tasks)))
    direct.need(len(results)==524 and [sum(r["pass_ordinal"]==i for r in results) for i in range(7)]==[80,156,32,80,40,120,16],"multi_pair_compose_population")
    out.update(multi_pair_compose_measurement_complete=True,multi_pair_compose_summary=summarize(results),
        multi_pair_compose_by_pass=[summarize([r for r in results if r["pass_ordinal"]==i]) for i in range(7)],
        multi_pair_compose_all_entrypoints_valid=all(r["accepted"] for r in results),
        multi_pair_compose_orphans_paired=False,multi_pair_compose_actual_unity_verified=False,multi_pair_compose_full_numeric_parity_verified=False,
        multi_pair_compose_runtime_route_verified=False,multi_pair_compose_fog_equivalence_verified=False,multi_pair_compose_production_authorized=False)
    if pinned_varyings:
        from tools.white_mesh_batch.wm01_direct_multi_pinned_varyings import census
        out.update(census(results))
