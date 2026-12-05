"""Independent per-occurrence source parameter and pair interface census.
Reuse strict existing resource/CB/mesh contracts, never infer missing names,
sampler mappings, global flags or pairings. Failures are counted, not admitted.
"""
import copy,json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_programs as programs

def history():
    programs.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47405454454.json").read_text());q=a["observation"]
    direct.need(a["run"]==47405454454 and a["job"]==145294687457 and a["head"]=="dc5ef1804070c0cee563565cb887cdf647265935" and a["conclusion"]=="success" and a["authored_controls"]==41 and a["artifact"]["id"]==15877463937
        and q["status"]==direct.MULTI_PROGRAM_PASS and q["source_owners_rehashed"] is True and q["multi_program_shader_owner_rehashed"] is True and q["multi_additional_shader_translated"] is True
        and q["multi_programs_distinct"]==661 and q["multi_program_source_bytes"]==2546680 and q["multi_program_distinct_vertex"]==68 and q["multi_program_distinct_fragment"]==593
        and q["multi_program_parameter_indices_observed"]==1435 and q["multi_program_distinct_parameter_indices"]==381
        and q["multi_program_translation_counts"]==dict(attempted=661,vulkan11_valid=661,hlsl_recovered=661,roundtrip_vulkan11_valid=661)
        and q["multi_program_paired_stages_roundtrip_valid"]==524 and q["multi_program_orphan_vs_roundtrip_valid"]==184 and q["multi_program_orphan_fs_roundtrip_valid"]==203
        and all(q[k] is False for k in ("multi_program_parameter_bindings_verified","multi_program_shaderlab_composed","multi_program_orphans_paired","multi_program_runtime_routes_verified","multi_renderer_draw_verified","same_export_identity_verified","game_runtime","XAPK")),"multi_parameter_history")

# Fixed safe error codes from the existing strict validators. Never print raw
# exception text, shader names, registers, private paths or parameter contents.
SAFE=set("""ambiguous_original_constant_buffer_metadata duplicate_original_constant_buffer_slot conflicting_original_constant_buffer_binding unresolved_original_constant_buffer_slot original_constant_buffer_layout_or_span_unresolved shared_original_struct_layout_not_decoded original_constant_buffer_member_offset_outside_layout original_constant_buffer_struct_outside_layout unsupported_translated_constant_buffer_declaration unsupported_original_constant_buffer_member_shape misaligned_original_constant_buffer_member original_constant_buffer_vector_crosses_register original_constant_buffer_lane_conflict invalid_original_uniform_identifier invalid_original_buffer_identifier unsupported_original_constant_buffer_access unused_original_constant_buffer_layout named_constant_buffer_candidate_compile_failed named_constant_buffer_candidate_spirv_invalid named_constant_buffer_reflection_failed named_constant_buffer_descriptor_collision named_constant_buffer_offset_mismatch named_constant_buffer_array_count_mismatch named_constant_buffer_matrix_stride_mismatch named_constant_buffer_struct_stride_mismatch named_constant_buffer_array_stride_mismatch named_constant_buffer_source_name_at_wrong_descriptor named_constant_buffer_source_block_not_reflected named_constant_buffer_source_block_name_changed duplicate_original_resource_slot unresolved_original_resource_name original_resource_symbol_collision original_resource_rebound_compile_failed original_resource_rebound_spirv_invalid original_resource_spirv_normalization_failed original_resource_rebound_changed_spirv original_921_missing_translated_vertex_input original_921_ambiguous_vertex_input_register original_921_unmapped_vertex_input_register original_921_vertex_fragment_varying_mismatch original_921_mesh_input_candidate_compile_failed original_921_mesh_input_candidate_spirv_invalid original_921_missing_translated_varying_interface original_921_ambiguous_varying_register original_921_duplicate_varying_location original_921_unmapped_varying_location original_921_varying_candidate_compile_failed original_921_varying_candidate_spirv_invalid original_921_duplicate_reflected_varying original_921_vulkan_varying_type_or_location_mismatch resource_source_not_text duplicate_translated_resource_symbol unsupported_texture_sampler_declaration_or_register_space resource_register_class_mismatch duplicate_translated_resource_symbol_or_slot invalid_or_duplicate_original_texture_slot original_texture_name_index_missing original_texture_or_sampler_slot_missing original_texture_or_sampler_binding_ambiguous""".split())
def reason(e):
    return str(e) if str(e) in SAFE else type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","RuntimeError","TimeoutExpired"} else "other_failure"

def stage_result(task,layouts,dirs,temp):
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.gt_original_921_cb_layout import bind_constant_buffers,constant_buffer_lanes
    from scripts.gt_original_921_resource_rebind import verify_rebound_resources
    from scripts.gt_original_921_cb_hlsl import verify_named_constant_buffers
    from scripts.gt_original_921_semantics import verify_vertex_inputs
    from scripts.gt_resource_register_contract import texture_sampler_bindings
    number,pi,stage,k,record,p=task
    q=dict(number=number,pass_ordinal=pi,stage=stage,parameter_decoded=False,resource_binding_exact=False,
        named_cb_offsets_exact=False,vertex_semantics_exact=False,accepted=False)
    folder=temp/f"bound-{number:04d}";program=dirs[record["ident"]]
    phase="parameter_decode"
    try:
        idx=record["parameter_index"]
        if idx not in layouts:
            q.update(failure_phase=phase,failure_reason="parameter_blob_unproved");return q
        q["parameter_decoded"]=True;layout=copy.deepcopy(layouts[idx])
        phase="source_names"
        names=original_name_registry(p["m_NameIndices"])
        common=p["progVertex" if stage==1 else "progFragment"]["m_CommonParameters"]
        source=(program/"private.hlsl").read_text()
        phase="resource_bind"
        bindings=texture_sampler_bindings(source,common,names,layout["resources"])
        verify_rebound_resources(program,stage,bindings,folder)
        q.update(resource_binding_exact=True,texture_bindings=sum(x["kind"]=="t" for x in bindings),sampler_bindings=sum(x["kind"]=="s" for x in bindings))
        phase="constant_buffer_bind"
        buffers=bind_constant_buffers(source,common,names,layout)
        for b in buffers:b["original_named_lanes"]=constant_buffer_lanes(b)
        phase="constant_buffer_compile_reflect"
        q["reflected_offsets"]=verify_named_constant_buffers(folder,stage,buffers)
        q["named_cb_offsets_exact"]=True
        if stage==1:
            phase="vertex_semantics"
            q["vertex_semantics_restored"]=verify_vertex_inputs(folder,program)
            q["vertex_semantics_exact"]=True
        q["accepted"]=True
        # Private in-memory only; tally never emits these names/layouts.
        q["source_constant_buffer_layouts"]=buffers
    except Exception as e:q.update(failure_phase=phase,failure_reason=reason(e))
    return q

def pair_result(v,f,vr,fr,dirs,temp):
    from scripts.gt_original_921_semantics import verify_varyings,verify_vulkan_varying_pair
    q=dict(original_signature_exact=False,bound_stages_admitted=vr["accepted"] and fr["accepted"],vulkan_locations_exact=False,accepted=False)
    phase="original_signature"
    try:
        q["original_varyings"]=verify_varyings((dirs[v["ident"]]/"source.dxbc").read_bytes(),(dirs[f["ident"]]/"source.dxbc").read_bytes())
        q["original_signature_exact"]=True
        if not q["bound_stages_admitted"]:
            q.update(failure_phase="stage_prerequisite",failure_reason="bound_stage_unproved");return q
        phase="vulkan_interface"
        q["vulkan_varyings"]=verify_vulkan_varying_pair(temp/f'bound-{vr["number"]:04d}',temp/f'bound-{fr["number"]:04d}')
        q.update(vulkan_locations_exact=True,accepted=True)
    except Exception as e:q.update(failure_phase=phase,failure_reason=reason(e))
    return q

def tally(rows,fields):
    c=Counter();fail=Counter()
    for x in rows:
        c["observed"]+=1
        for k in fields:c[k]+=x.get(k) is True
        if not x["accepted"]:fail[x["failure_phase"]+":"+x["failure_reason"]]+=1
    return dict(counts=dict(c),failures=dict(sorted(fail.items())))

def observe_parameters(parsed,table,route_rows,dirs,root,out,*,route_layout=False,pair_compose=False,pinned_varyings=False,unity_sample_run_id=None,material_keywords=None):
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    import shutil
    direct.need(shutil.disk_usage(root).free>=4*1024**3,"multi_parameter_bound_extent")
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    direct.need(len(passes)==len(route_rows)==7 and len(dirs)==661,"multi_parameter_population")
    tasks=[];lookup={};indices=set()
    for pi,(p,(v,f,paired,ov,of)) in enumerate(zip(passes,route_rows,strict=True)):
        for stage,mapping in ((1,v),(0,f)):
            for k,record in mapping.items():
                number=len(tasks);lookup[pi,stage,k]=number;indices.add(record["parameter_index"])
                tasks.append((number,pi,stage,k,record,p))
    direct.need(len(tasks)==len(lookup)==1435 and len(indices)==381,"multi_parameter_population")
    out["phase"]="multi_parameter_blob_decode"
    layouts={};decode_fail=Counter()
    for i in sorted(indices):
        try:
            x={};parse_parameter_blob(table[i][1],private_layout=x);layouts[i]=x
        except Exception as e:decode_fail[reason(e)]+=1
    out.update(multi_parameter_blobs_observed=381,multi_parameter_blobs_decoded=len(layouts),multi_parameter_blob_failures=dict(decode_fail))
    out["phase"]="multi_parameter_named_stage_bindings"
    temp=root/"parameter-bindings";temp.mkdir(mode=0o700)
    results=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for q in pool.map(lambda x:stage_result(x,layouts,dirs,temp),tasks):results.append(q)
    direct.need(len(results)==1435 and [x["number"] for x in results]==list(range(1435)),"multi_parameter_population")
    fields=("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted")
    out["multi_parameter_stage_census"]=tally(results,fields)
    out["multi_parameter_stage_by_pass"]=[{str(s):tally([q for q in results if q["pass_ordinal"]==i and q["stage"]==s],fields) for s in (0,1)} for i in range(7)]
    out["multi_parameter_stage_totals"]={k:sum(x.get(k,0) for x in results) for k in ("texture_bindings","sampler_bindings","reflected_offsets","vertex_semantics_restored")}
    out["phase"]="multi_parameter_exact_paired_interfaces"
    pair_tasks=[];orphan_vs=[];orphan_fs=[]
    for i,(v,f,p,ov,of) in enumerate(route_rows):
        for k in sorted(p,key=repr):pair_tasks.append((i,v[k],f[k],results[lookup[i,1,k]],results[lookup[i,0,k]]))
        orphan_vs.extend(results[lookup[i,1,k]] for k in ov)
        orphan_fs.extend(results[lookup[i,0,k]] for k in of)
    direct.need(len(pair_tasks)==524 and len(orphan_vs)==184 and len(orphan_fs)==203,"multi_parameter_population")
    def pair_worker(x):
        i,v,f,vr,fr=x;return pair_result(v,f,vr,fr,dirs,temp)|{"pass_ordinal":i}
    with ThreadPoolExecutor(max_workers=4) as pool:pairs=list(pool.map(pair_worker,pair_tasks))
    pf=("original_signature_exact","bound_stages_admitted","vulkan_locations_exact","accepted")
    out.update(multi_parameter_pair_census=tally(pairs,pf),multi_parameter_pair_by_pass=[tally([q for q in pairs if q["pass_ordinal"]==i],pf) for i in range(7)],
        multi_parameter_orphan_vs_census=tally(orphan_vs,fields),multi_parameter_orphan_fs_census=tally(orphan_fs,fields),
        multi_parameter_original_varyings=sum(x.get("original_varyings",0) for x in pairs),
        multi_parameter_vulkan_varyings=sum(x.get("vulkan_varyings",0) for x in pairs),
        multi_parameter_measurement_complete=True,multi_parameter_bindings_all_exact=len(layouts)==381 and all(x["accepted"] for x in results) and all(x["accepted"] for x in pairs),
        multi_parameter_runtime_upload_verified=False,multi_program_orphans_paired=False,multi_program_shaderlab_composed=False,multi_renderer_draw_verified=False)
    # A complete census can report partial or zero admission. The older strict
    # translation gate remains unchanged; no stage with any failed predicate
    # may be used as a named binding candidate.

    if route_layout:
        from tools.white_mesh_batch.wm01_direct_multi_route_layout import observe_routes
        observe_routes(parsed,route_rows,results,lookup,temp,out)
    if unity_sample_run_id:
        from tools.white_mesh_batch.wm01_direct_multi_unity_sample import stage
        stage(parsed,pair_tasks,results,pairs,dirs,temp,out,unity_sample_run_id,route_rows=route_rows,material_keywords=material_keywords)
    if pair_compose:
        from tools.white_mesh_batch.wm01_direct_multi_pair_compose import observe
        observe(parsed,route_rows,pair_tasks,results,pairs,dirs,temp,out,pinned_varyings=pinned_varyings)
