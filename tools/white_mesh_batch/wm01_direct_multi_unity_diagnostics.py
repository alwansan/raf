"""Private compiler diagnostics and independent per-pass build isolation.
Preserve the exact sample programs; never publish private errors/names/bytes.
No compile failure or projected parity constitutes production admission.
"""
import copy,json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
from tools.white_mesh_batch import wm01_direct_multi_layout_repair as repair
from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
CATEGORIES=set("""undeclared_identifier redefinition already_defined no_matching cannot_convert cannot_map invalid_semantic duplicate unsupported unexpected_token syntax_error unrecognized out_of_bounds overlapping failed_to_compile packoffset constant_buffer cbuffer overlap not_supported not_allowed invalid expected missing unimplemented conflict sampler resource register binding spirv vk_location internal_error other""".split())

def history():
    sample.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47429240605.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47429240605 and a["job"]==145377860629 and a["head"]=="af5a7edf60582dbf0b6a7226056f13698bb411d5" and a["conclusion"]=="failure" and a["authored_controls"]==90 and a["artifact"]["id"]==15891858253
        and s["status"]==sample.STAGED and s["source_owners_rehashed"] is True and s["multi_program_shader_owner_rehashed"] is True and s["multi_parameter_bindings_all_exact"] is True
        and s["multi_unity_sample_original_pairs"]==s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_sample_stage_ready"] is True
        and q["status"]=="INCONCLUSIVE" and q["failure_reason"]=="multi_unity_sample_editor" and q["editor_phase"]=="bundle"
        and q["editor_imported"] is True and q["editor_property_count"]==27 and q["editor_vulkan_only"] is True and q["editor_shader_has_error"] is True and q["editor_exit_zero"] is False
        and all(q[k] is False for k in ("engine_routes_verified","full_original_shader_recovered","game_runtime","XAPK","original_payload_exported")),"multi_unity_diagnostic_history")

def prepare(parsed,programs,private):
    from scripts.w1_depth_shaderlab import tags,render_state
    before=layout.packed(layout.layout_snapshot(parsed))
    props=parsed["m_PropInfo"]["m_Props"];direct.need(len(props)==27 and len(programs)==7,"multi_unity_diagnostic_stage")
    prop_lines=[repair.serialize_row(parsed,p) for p in props];lanes=[];i=0
    for sub in parsed["m_SubShaders"]:
        for p in sub["m_Passes"]:
            state=copy.deepcopy(p["m_State"])
            direct.need(p["m_Type"]==0 and repair.lod_relation(sub["m_LOD"],state["m_LOD"])=="equal_parent","multi_unity_diagnostic_stage")
            state["m_LOD"]=0
            name=f"Hidden/WM01/OriginalPairIsolation{i}"
            raw=("\n".join(["// private source pair isolation only",f'Shader "{name}" {{',"Properties {",*prop_lines,"}","SubShader {","LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"]),"Pass {",render_state(state,allow_selective_color_mask=True),programs[i],"}","}","}"])+"\n").encode()
            direct.need(raw.count(programs[i].encode())==1 and 0<len(raw)<=32*1024**2,"multi_unity_diagnostic_stage")
            (private/f"lane-{i}.shader").write_bytes(raw)
            lanes.append(dict(ordinal=i,sha=layout.digest(raw),name=name,program_sha=layout.digest(programs[i].encode())))
            i+=1
    direct.need(i==7 and layout.packed(layout.layout_snapshot(parsed))==before,"multi_unity_diagnostic_stage")
    return lanes

def line_ranges(raw):
    rows=[];start=None
    for n,line in enumerate(raw.decode().splitlines(),1):
        if line.strip()=="HLSLPROGRAM":
            direct.need(start is None,"multi_unity_diagnostic_receipt");start=n
        elif line.strip()=="ENDHLSL":
            direct.need(start is not None,"multi_unity_diagnostic_receipt");rows.append((start,n));start=None
    direct.need(start is None,"multi_unity_diagnostic_receipt")
    return rows

def errors(r,raw):
    rows=r["errorRows"];count=r["errors"];ranges=line_ranges(raw)
    direct.need(type(count) is int and 0<=count<=100000 and type(rows) is list and len(rows)<=256 and type(r["errorsTruncated"]) is bool,"multi_unity_diagnostic_receipt")
    c=Counter();p=Counter();total=0
    for x in rows:
        cats=x["categories"].split(",");line=x["line"];n=x["count"]
        direct.need(bool(cats) and len(cats)==len(set(cats)) and set(cats)<=CATEGORIES and type(line) is int and -1<=line<=10000000 and type(n) is int and 0<n<=count,"multi_unity_diagnostic_receipt")
        c.update({k:n for k in cats});total+=n
        hit=next((i for i,(lo,hi) in enumerate(ranges) if lo<=line<=hi),None)
        p[str(hit) if hit is not None else "unmapped"]+=n
    direct.need(total<=count and (r["errorsTruncated"] or total==count),"multi_unity_diagnostic_receipt")
    # Source file lines are only a correspondence, not proof of actual pass.
    return dict(compiler_errors=count,error_category_counts=dict(c),candidate_file_line_pass_counts=dict(p),error_rows_truncated=r["errorsTruncated"])

def q_detail_stage(path):
    return json.loads(layout.read(path,1024**2)).get("multi_unity_detail_staged") is True

def observe(a,out,packet,r,child,raw):
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    import UnityPy
    history()
    direct.need(child in ("0","2") and r["fullAssetSha"]==layout.digest(raw) and r["vulkanOnly"] is True and r["imported"] is True and r["propertyCount"]==27 and r["success"]==(child=="0"),"multi_unity_diagnostic_receipt")
    direct.need(len(packet["lanes"])==7 and len(line_ranges(raw))==7,"multi_unity_diagnostic_receipt")
    from tools.white_mesh_batch.wm01_direct_multi_unity_detail import history as detail_history,compiler_details,resource_details
    detail_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_repair_probe import metadata_census
    from tools.white_mesh_batch.wm01_direct_multi_unity_stage_guard import history as guard_history,VERTEX_GUARD
    guard_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_fragment_coordinate import history as fragment_history
    fragment_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_compiler_switch import history as switch_history,check_program_modes
    switch_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_semantic_default import history as semantic_history,check_semantic_modes
    semantic_history()
    direct.need(q_detail_stage(a.stage_receipt),"multi_unity_detail_receipt")
    stage=json.loads(layout.read(a.stage_receipt,1024**2))
    applied=stage["multi_unity_stage_guard_applied_passes"]
    direct.need(stage.get("multi_unity_stage_guard_staged") is True and bool(applied) and set(applied)<={2,6} and raw.count(VERTEX_GUARD.encode())==len(applied) and raw.count(b"#pragma skip_optimizations vulkan\n")==0,"multi_unity_diagnostic_receipt")
    fragment_applied=stage["multi_unity_fragment_coordinate_applied_passes"]
    direct.need(stage.get("multi_unity_fragment_coordinate_staged") is True and bool(fragment_applied) and set(fragment_applied)<={2,6},"multi_unity_diagnostic_receipt")
    direct.need(stage.get("multi_unity_compiler_switch_staged") is True and stage["multi_unity_compiler_switch_default_passes"]==[2,6] and stage["multi_unity_compiler_switch_explicit_dxc_passes"]==[0,1,3,4,5],"multi_unity_diagnostic_receipt")
    check_program_modes(raw)
    semantic_applied=stage["multi_unity_semantic_default_applied_passes"]
    direct.need(stage.get("multi_unity_semantic_default_staged") is True and bool(semantic_applied) and set(semantic_applied)<={2,6},"multi_unity_diagnostic_receipt")
    check_semantic_modes(raw,semantic_applied)
    out.update(multi_unity_semantic_default_applied_passes=semantic_applied,multi_unity_semantic_default_production_authorized=False,multi_unity_compiler_switch_default_passes=[2,6],multi_unity_compiler_switch_explicit_dxc_passes=[0,1,3,4,5],multi_unity_compiler_switch_actual_backend_verified=False,multi_unity_compiler_switch_production_authorized=False,multi_unity_fragment_coordinate_applied_passes=fragment_applied,multi_unity_fragment_coordinate_production_authorized=False,multi_unity_stage_guard_applied_passes=applied,multi_unity_stage_guard_production_authorized=False,multi_unity_repair_noopt_passes=[],multi_unity_repair_production_authorized=False,full_compiler_diagnostics=errors(r,raw),full_sample_bundle_built=r["success"],full_sample_compile_failed=not r["success"],full_compiler_detail=compiler_details(sample.PRIVATE,-1,r,raw))
    lanes=r["lanes"];direct.need(type(lanes) is list and len(lanes)==(0 if r["success"] else 7),"multi_unity_diagnostic_receipt")
    if r["success"]:
        out.update(isolation_required=False,isolation_measurement_complete=False);return
    direct.need(r["shaderError"] is True and r["errors"]>0,"multi_unity_diagnostic_receipt")
    results=[]
    for i,(lane,p) in enumerate(zip(lanes,packet["lanes"],strict=True)):
        raw_lane=layout.read(sample.PRIVATE/f"lane-{i}.shader",32*1024**2)
        direct.need(lane["ordinal"]==p["ordinal"]==i and lane["sourceSha"]==lane["assetSha"]==p["sha"]==layout.digest(raw_lane)
            and len(line_ranges(raw_lane))==1 and p["name"]==f"Hidden/WM01/OriginalPairIsolation{i}","multi_unity_diagnostic_receipt")
        q=errors(lane,raw_lane)
        q["compiler_detail"]=compiler_details(sample.PRIVATE,i,lane,raw_lane)
        q.update(ordinal=i,imported=lane["imported"],shader_error=lane["shaderError"],bundle_built=lane["bundleBuilt"],property_count=lane["propertyCount"])
        if lane["bundleBuilt"]:
            direct.need(lane["imported"] is True and lane["shaderError"] is False and lane["errors"]==0 and lane["propertyCount"]==27,"multi_unity_diagnostic_receipt")
            b=layout.read(sample.PROJECT/f"ProbeResults/Isolation/{i}/wm01-isolation-{i}",128*1024**2)
            direct.need(layout.digest(b)==lane["bundleSha"],"multi_unity_diagnostic_receipt")
            matches=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
            matches=[t for t in matches if t["m_ParsedForm"]["m_Name"]==p["name"]]
            direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"multi_unity_diagnostic_receipt")
            tree=matches[0];(platform,segments),=list(decoded_platforms(tree));passes=[x for s in tree["m_ParsedForm"]["m_SubShaders"] for x in s["m_Passes"]]
            direct.need(platform==18 and len(passes)==1,"multi_unity_diagnostic_receipt")
            tmp=sample.PRIVATE/f"isolated-spv-{i}";tmp.mkdir(mode=0o700)
            try:
                actual=sample.pass_modules(passes[0],records(segments),a.decoder,tmp)
                q.update(sample.compare_modules(packet["modules"][i],actual))
                q["resource_detail"]=resource_details(packet["modules"][i],actual)
                q["serialized_resource_metadata"]=metadata_census(passes[0],records(segments),packet["modules"][i],actual)
            except Exception as e:q["module_measurement_failure"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"
        else:
            q["compiler_failure_observed"]=lane["shaderError"] is True and lane["errors"]>0
        results.append(q)
    out.update(isolation_required=True,isolation_measurement_complete=True,isolation_per_pass=results,isolation_bundles_built=sum(x["bundle_built"] is True for x in results),
        isolation_compiler_failures=sum(x.get("compiler_failure_observed") is True for x in results),
        isolation_interstage_compatible=sum(x.get("interstage_compatible") is True for x in results),isolation_production_authorized=False,multi_unity_detail_measurement_complete=True)
