"""Actual Unity sample from the seven exact source passes, one original pair
per pass. Not the complete keyword space, not a production shader or game fix.
Only aggregate evidence leaves the runner.
"""
import argparse,contextlib,hashlib,json,re,subprocess
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose
from tools.white_mesh_batch import wm01_direct_multi_pinned_varyings as pinned
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
from tools.white_mesh_batch import wm01_direct_multi_state_diff as diff
from tools.white_mesh_batch import wm01_unity_varying_discriminator as authored

STAGED="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE"
OBSERVED="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE"
PRIVATE=Path("wm01-multi-layout-private")
PROJECT=Path("wm01-multi-layout-project")

def history():
    authored.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47427578091.json").read_text())
    direct.need(a["run"]==47427578091 and a["head"]=="2ee413c93d1868164f4b770d5f015c9d00e23160" and a["conclusion"]=="success" and a["authored_controls_per_job"]==62 and len(a["lanes"])==2,"multi_unity_sample_history")
    for lane,job,artifact,mode,exact,vs,fs in zip(a["lanes"],(145372033501,145372033813),(15891742261,15890968671),("pinned","semantic"),(True,False),([{"3":"vec2","5":"vec2","7":"vec4"}],[{"0":"vec2","1":"vec2","2":"vec4"}]),([{"3":"vec2","7":"vec4"}],[{"0":"vec2","1":"vec4"}]),strict=True):
        q=lane["verify"]
        direct.need(lane["job"]==job and lane["artifact"]["id"]==artifact and lane["mode"]==mode and q["mode"]==mode
            and q["status"]=="OBSERVED_AUTHORED_UNITY_VARYING_PROBE" and q["authored_only"] is True and q["bundle_built"] is True and q["imported"] is True
            and q["compiler_error_count"]==0 and q["compiler_rejected"] is False and q["shader_error"] is False and q["exact_explicit_locations"] is exact and q["interstage_compatible"] is exact
            and q["vertex_output_location_shapes"]==vs and q["fragment_input_location_shapes"]==fs and q["vertex_module_count"]==q["fragment_module_count"]==1
            and all(q[k] is False for k in ("original_shader_verified","game_runtime","XAPK")),"multi_unity_sample_history")

def select(tasks):
    direct.need(len(tasks)==524 and [sum(t[0]==i for t in tasks) for i in range(7)]==pinned.PASS_COUNTS,"multi_unity_sample_population")
    # Deterministic first exact source pair in the already sorted pass cohort;
    # do not imply material, keyword or runtime route selection.
    return [next((j,t) for j,t in enumerate(tasks) if t[0]==i) for i in range(7)]

def signature(r):
    # Private packet only. No source resource names or locations in receipt.
    def io(side):return {str(k):v for k,v in compose.shape(r,side).items()}
    resources=sorted(([kind,name,typ,list(arr),n] for (kind,name,typ,arr),n in compose.resource_shape(r).items()),key=repr)
    descriptors=[dict(kind=k,name=x.get("name"),type=x.get("type"),array=x.get("array",[]),binding=x.get("binding"),set=x.get("set")) for k in ("separate_images","separate_samplers") for x in r.get(k,[])]
    return dict(inputs=io("inputs"),outputs=io("outputs"),resources=resources,descriptors=descriptors)

def program(hlsl):
    direct.need("gt_vs_main(" in hlsl and "gt_fs_main(" in hlsl and "#pragma" not in hlsl and "ENDHLSL" not in hlsl,"multi_unity_sample_stage")
    return "\n".join(("HLSLPROGRAM","#pragma target 5.0","#pragma only_renderers vulkan","#pragma use_dxc vulkan","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main",hlsl,"ENDHLSL"))

def assemble(raw,programs):
    marker=layout.PROGRAM.encode()
    direct.need(len(programs)==7 and raw.count(marker)==7,"multi_unity_sample_stage")
    parts=raw.split(marker)
    out=parts[0]
    for p,b in zip(programs,parts[1:],strict=True):out+=p.encode()+b
    return out.replace(b"// AUTHORED DIAGNOSTIC PROGRAMS ONLY - never a recovered shader",b"// EXACT SOURCE PAIR SAMPLE ONLY - not a full original shader",1)

def stage(parsed,tasks,stage_results,pair_results,dirs,temp,out,run,*,route_rows=None,material_keywords=None):
    from scripts.t3_spirv_interface_name_drift import read_reflection
    history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_diagnostics import history as diagnostic_history,prepare
    diagnostic_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_detail import history as detail_history
    detail_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_stage_guard import history as guard_history,probe
    guard_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_fragment_coordinate import history as fragment_history,probe as fragment_probe
    fragment_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_compiler_switch import history as switch_history,compiler_switch
    switch_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_semantic_default import history as semantic_history,probe as semantic_probe
    semantic_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_binding_calibration import history as calibration_history,stage_calibration
    calibration_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_tagged_binding import history as tagged_history
    tagged_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_samplerless import image_accesses
    from tools.white_mesh_batch.wm01_direct_multi_unity_shared_sampler import history as shared_history,stage_controls
    shared_history()
    from tools.white_mesh_batch.wm01_direct_multi_unity_material_population import history as material_history,stage_routes
    material_history()
    direct.need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not PRIVATE.exists() and not PROJECT.exists()
        and out["multi_parameter_bindings_all_exact"] is True and len(stage_results)==1435 and len(pair_results)==524
        and all(r["accepted"] for r in stage_results) and all(r["accepted"] for r in pair_results),"multi_unity_sample_stage")
    root=temp/"unity-sample";root.mkdir(mode=0o700)
    programs=[];expected=[];rows=[];guard_rows=[];fragment_rows=[];semantic_rows=[]
    for j,t in select(tasks):
        q=compose.combined_pair((j,t),dirs,temp,root,pinned_varyings=True,stage_guard_probe=t[0] in (2,6));rows.append(q)
        direct.need(pinned.exact_interstage(q) and q["vertex_io_locations_exact"] and q["fragment_io_locations_exact"] and q["vertex_resource_names_types_exact"] and q["fragment_resource_names_types_exact"],"multi_unity_sample_stage")
        folder=root/f"pair-{j:04d}"
        text=(folder/"combined.hlsl").read_text()
        text,guard=probe(text,folder,t[0]);guard_rows.append(guard)
        if t[0] in (2,6):
            direct.need(guard["applied"] is True and guard["mode"]=="bodies_and_fragment_resources","multi_unity_fragment_coordinate_prepare")
        text,measurement=fragment_probe(text,folder,t[0]);fragment_rows.append(measurement)
        if t[0] in (2,6):
            direct.need(measurement["applied"] is True and measurement["offline_binary_identity"] is True and measurement["mode"]=="all","multi_unity_compiler_switch_prepare")
        text,semantic=semantic_probe(text,folder,t[0]);semantic_rows.append(semantic)
        programs.append(compiler_switch(program(text),t[0]))
        from tools.white_mesh_batch.wm01_direct_multi_unity_binding_calibration import sampled_pairs
        expected.append({str(model):signature(read_reflection(folder/(suffix+".spv")))|{"sampled_pairs":sampled_pairs((folder/(suffix+".spv")).read_bytes()),"image_accesses":image_accesses((folder/(suffix+".spv")).read_bytes())} for model,suffix in ((0,"vert"),(4,"frag"))})
    out.update(multi_unity_stage_guard_rows=guard_rows,multi_unity_stage_guard_applied_passes=[x["ordinal"] for x in guard_rows if x["applied"]],multi_unity_stage_guard_measurement_complete=True)
    direct.need(bool(out["multi_unity_stage_guard_applied_passes"]),"multi_unity_stage_guard_no_exact_candidate")
    out.update(multi_unity_fragment_coordinate_rows=fragment_rows,multi_unity_fragment_coordinate_applied_passes=[r["ordinal"] for r in fragment_rows if r["applied"]],multi_unity_fragment_coordinate_measurement_complete=True)
    direct.need(out["multi_unity_fragment_coordinate_applied_passes"]==[2,6],"multi_unity_fragment_coordinate_no_exact_candidate")
    out.update(multi_unity_semantic_default_rows=semantic_rows,multi_unity_semantic_default_applied_passes=[r["ordinal"] for r in semantic_rows if r["applied"]],multi_unity_semantic_default_measurement_complete=True)
    direct.need(bool(out["multi_unity_semantic_default_applied_passes"]),"multi_unity_semantic_default_no_candidate")
    out.update(multi_unity_compiler_switch_default_passes=[2,6],multi_unity_compiler_switch_explicit_dxc_passes=[0,1,3,4,5])
    base,snapshot=layout.make_probe(parsed);raw=assemble(base,programs)
    direct.need(0<len(raw)<=32*1024**2,"multi_unity_sample_stage")
    PRIVATE.mkdir(mode=0o700);(PRIVATE/"candidate.shader").write_bytes(raw)
    lanes=prepare(parsed,programs,PRIVATE)
    calibration=stage_calibration(PRIVATE)
    shared=stage_controls(PRIVATE)
    material_routes=stage_routes(parsed,tasks,route_rows,material_keywords,dirs,temp,PRIVATE,out)
    (PRIVATE/"packet.json").write_bytes(layout.packed(dict(schema=2,run=run,candidate_sha=layout.digest(raw),expected=snapshot,modules=expected,lanes=lanes,calibration=calibration,shared_sampler=shared,material_routes=material_routes)))
    editor=PROJECT/"Assets/Editor";editor.mkdir(parents=True)
    (editor/"Wm01MultiSampleDiagnostics.cs").write_bytes(Path(__file__).with_name("Wm01MultiSampleDiagnostics.cs").read_bytes())
    (PROJECT/"Packages").mkdir();(PROJECT/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (PROJECT/"ProjectSettings").mkdir();(PROJECT/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    out.update(multi_unity_sample_stage_ready=True,multi_unity_sample_run_id=run,multi_unity_sample_original_pairs=7,multi_unity_sample_offline_exact_pairs=7,multi_unity_sample_engine_route_selection_verified=False,multi_unity_sample_isolation_staged=7,multi_unity_detail_staged=True,multi_unity_stage_guard_staged=True,multi_unity_fragment_coordinate_staged=True,multi_unity_compiler_switch_staged=True,multi_unity_semantic_default_staged=True,multi_unity_binding_calibration_staged=True,multi_unity_tagged_binding_staged=True,multi_unity_shared_sampler_staged=True,multi_unity_repair_noopt_passes=[])

def pass_modules(p,entries,decoder,tmp,*,binding_audit=False):
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
    from scripts.w1_recover_graphics_programs import command
    from scripts.t3_spirv_interface_name_drift import read_reflection
    rows=stage_variants(p["progVertex"])+stage_variants(p["progFragment"])
    indices={row["m_BlobIndex"] for _,_,row in rows}
    direct.need(bool(indices) and len(indices)<=32 and all(type(ix) is int and 0<=ix<len(entries) for ix in indices),"multi_unity_sample_module")
    models={"0":[],"4":[]};seen=set()
    for ix in sorted(indices):
        for raw in unity_vulkan_modules(entries[ix][1]):
            if raw[:4]==b"LOMS":
                r=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15)
                direct.need(r.returncode==0,"multi_unity_sample_module");raw=r.stdout
            h=hashlib.sha256(raw).hexdigest()
            if h in seen:continue
            seen.add(h);path=tmp/(h+".spv");path.write_bytes(raw)
            direct.need(command(["spirv-val","--target-env","vulkan1.1",str(path)]),"multi_unity_sample_module")
            model=spirv_execution_models(raw)
            direct.need(model in ({0},{4}),"multi_unity_sample_module")
            sig=signature(read_reflection(path))
            if binding_audit:
                from tools.white_mesh_batch.wm01_direct_multi_unity_binding_calibration import sampled_pairs
                sig["sampled_pairs"]=sampled_pairs(raw)
                from tools.white_mesh_batch.wm01_direct_multi_unity_samplerless import image_accesses
                sig["image_accesses"]=image_accesses(raw)
            models[str(next(iter(model)))].append(sig)
    direct.need(bool(models["0"]) and bool(models["4"]),"multi_unity_sample_module")
    return models

def compare_modules(expected,actual):
    direct.need(set(expected)==set(actual)=={"0","4"},"multi_unity_sample_module")
    v,f=actual["0"],actual["4"]
    both=bool(v and f)
    eq=lambda k,side:bool(actual[k]) and all(x[side]==expected[k][side] for x in actual[k])
    return dict(vertex_modules=len(v),fragment_modules=len(f),vertex_inputs_exact=eq("0","inputs"),vertex_outputs_exact=eq("0","outputs"),
        fragment_inputs_exact=eq("4","inputs"),fragment_outputs_exact=eq("4","outputs"),vertex_resource_names_types_exact=eq("0","resources"),fragment_resource_names_types_exact=eq("4","resources"),
        interstage_compatible=both and all(all(all(o["outputs"].get(k)==t for k,t in i["inputs"].items()) for o in v) for i in f))

def verify(a,out):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    history();q=json.loads(layout.read(a.stage_receipt,1024**2))
    direct.need(q["status"]==STAGED and q["phase"]=="complete" and q["source_owners_rehashed"] is True and q["multi_program_shader_owner_rehashed"] is True and q["multi_unity_sample_run_id"]==a.run_id and q["multi_unity_sample_stage_ready"] is True and q["multi_unity_sample_original_pairs"]==q["multi_unity_sample_offline_exact_pairs"]==7,"multi_unity_sample_stage")
    raw=layout.read(PRIVATE/"candidate.shader",32*1024**2);packet_bytes=layout.read(PRIVATE/"packet.json",64*1024**2);packet=json.loads(packet_bytes)
    direct.need(packet["schema"]==2 and packet["run"]==a.run_id and packet["candidate_sha"]==layout.digest(raw) and len(packet["modules"])==7 and (PRIVATE/"editor-output-private").read_text().strip()==a.run_id,"multi_unity_sample_stage")
    child=(PRIVATE/"editor-exit-code").read_text().strip()
    receipt=json.loads(layout.read(PROJECT/"ProbeResults/build-safe.json",4*1024**2))
    direct.need(receipt["runId"]==a.run_id and receipt["candidateSha"]==layout.digest(raw) and receipt["packetSha"]==layout.digest(packet_bytes),"multi_unity_sample_stage")
    out.update(editor_imported=receipt["imported"],editor_shader_has_error=receipt["shaderError"],editor_vulkan_only=receipt["vulkanOnly"],editor_property_count=receipt["propertyCount"],editor_exit_zero=child=="0",editor_phase=receipt["phase"] if receipt["phase"] in ("start","import","bundle","complete","isolation","isolation-complete") else "other")
    from tools.white_mesh_batch.wm01_direct_multi_unity_diagnostics import observe as observe_diagnostics
    observe_diagnostics(a,out,packet,receipt,child,raw)
    if receipt["success"] is not True:
        # Failure of the full bundle remains explicit. Successful isolation is a
        # diagnostic measurement, not admission of this seven-pass candidate.
        out["status"]="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION"
        return
    direct.need(child=="0" and receipt["success"] is True and receipt["imported"] is True and receipt["shaderError"] is False and receipt["vulkanOnly"] is True and receipt["propertyCount"]==27,"multi_unity_sample_editor")
    direct.need(layout.read(PROJECT/"Assets/Wm01LayoutProbe.shader",32*1024**2)==raw,"multi_unity_sample_stage")
    bundle=layout.read(PROJECT/"ProbeResults/Private/wm01-multi-layout",128*1024**2)
    direct.need(receipt["bundleSha"]==layout.digest(bundle),"multi_unity_sample_stage")
    expected=packet["expected"];matches=[o.read_typetree() for o in UnityPy.load(bundle).objects if o.type.name=="Shader"]
    matches=[t for t in matches if t["m_ParsedForm"]["m_Name"]==expected["name"]]
    direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"multi_unity_sample_module")
    tree=matches[0];parsed=tree["m_ParsedForm"];actual=layout.layout_snapshot(parsed)
    out.update(layout.compare(expected,actual))
    direct.need(out["pass_topology_exact"] is True and out["exact_property_rows"]==27 and out["exact_pass_lod_rows"]==7,"multi_unity_sample_stage")
    out.update(diff.census(expected,actual))
    (platform,segments),=list(decoded_platforms(tree));entries=records(segments)
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    direct.need(platform==18 and len(passes)==7,"multi_unity_sample_module")
    from tools.white_mesh_batch.wm01_direct_multi_unity_binding_calibration import history as calibration_history,observe_calibration,source_census
    calibration_history()
    calibration=observe_calibration(a,packet,receipt,q,out)
    from tools.white_mesh_batch.wm01_direct_multi_unity_shared_sampler import history as shared_history,observe_controls,source_census as shared_census
    shared_history()
    shared=observe_controls(a,packet,receipt,q,out)
    from tools.white_mesh_batch.wm01_direct_multi_unity_tagged_binding import history as tagged_history,source_tagged_census
    tagged_history()
    direct.need(q.get("multi_unity_tagged_binding_staged") is True,"multi_unity_sample_stage")
    rows=[];fail=Counter()
    for i,p in enumerate(passes):
        tmp=PRIVATE/f"spv-{i}";tmp.mkdir(mode=0o700)
        try:
            from tools.white_mesh_batch.wm01_direct_multi_unity_repair_probe import metadata_census
            from tools.white_mesh_batch.wm01_direct_multi_unity_detail import resource_details
            actual_modules=pass_modules(p,entries,a.decoder,tmp,binding_audit=True)
            row=compare_modules(packet["modules"][i],actual_modules)
            row["resource_detail"]=resource_details(packet["modules"][i],actual_modules)
            row["serialized_resource_metadata"]=metadata_census(p,entries,packet["modules"][i],actual_modules)
            cal=calibration["default" if i in (2,6) else "dxc"]
            row["binding_calibration_census"]=source_census(p,entries,packet["modules"][i],actual_modules,cal)
            row["tagged_binding_census"]=source_tagged_census(p,entries,packet["modules"][i],actual_modules,cal)
            row["shared_sampler_census"]=shared_census(p,entries,packet["modules"][i],actual_modules,cal,shared["default" if i in (2,6) else "dxc"])
            rows.append(row)
        except Exception as e:
            fail[type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"]+=1
            rows.append(dict(module_measurement_failed=True))
    counts={k:sum(x.get(k) is True for x in rows) for k in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact","interstage_compatible")}
    from tools.white_mesh_batch.wm01_direct_multi_unity_material_population import observe_routes as observe_material_routes
    observe_material_routes(a,packet,receipt,q,calibration["dxc"],shared["dxc"],out)
    extended=[x.get("shared_sampler_census",{}) for x in rows]
    out.update(multi_unity_shared_sampler_measurement_complete=len(extended)==7 and all(x.get("measurement_complete") is True for x in extended),
        multi_unity_shared_sampler_comparisons=sum(len(x.get("comparisons",[])) for x in extended),
        multi_unity_shared_sampler_exact=sum(y.get("extended_metadata_map_exact") is True for x in extended for y in x.get("comparisons",[])),
        multi_unity_shared_sampler_original_named_edges_exact=sum(y.get("original_named_edges_exact") is True for x in extended for y in x.get("comparisons",[])),
        multi_unity_shared_sampler_runtime_verified=False,multi_unity_shared_sampler_production_authorized=False)
    tagged=[x.get("tagged_binding_census",{}) for x in rows]
    out.update(multi_unity_tagged_binding_measurement_complete=len(tagged)==7 and all(x.get("measurement_complete") is True for x in tagged),
        multi_unity_tagged_binding_comparisons=sum(len(x.get("comparisons",[])) for x in tagged),
        multi_unity_tagged_binding_exact=sum(y.get("tagged_metadata_map_exact") is True for x in tagged for y in x.get("comparisons",[])),
        multi_unity_tagged_binding_original_named_sampler_edges_exact=sum(y.get("original_named_sampler_edge_groups_exact") is True for x in tagged for y in x.get("comparisons",[])),
        multi_unity_tagged_binding_production_authorized=False,multi_unity_tagged_binding_runtime_verified=False)
    out.update(status=OBSERVED,multi_unity_sample_per_pass=rows,multi_unity_sample_counts=counts,multi_unity_sample_module_failures=dict(fail),multi_unity_sample_measurement_complete=True,multi_unity_repair_probe_full_bundle_built=True,multi_unity_repair_noopt_passes=[],multi_unity_repair_production_authorized=False,private_bundle_bytes=len(bundle))

def main():
    p=argparse.ArgumentParser();p.add_argument("--stage-receipt",type=Path,required=True);p.add_argument("--decoder",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",sample_only=True,original_pairs_requested=7,full_original_shader_recovered=False,engine_routes_verified=False,original_payload_exported=False,game_runtime=False,XAPK=False)
    try:
        with (PRIVATE/"sample-verify-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in {"multi_unity_sample_history","multi_unity_sample_stage","multi_unity_sample_editor","multi_unity_sample_module","multi_unity_diagnostic_history","multi_unity_diagnostic_stage","multi_unity_diagnostic_receipt","multi_unity_detail_history","multi_unity_detail_receipt","multi_unity_detail_resources"} else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n");print("WM01_MULTI_UNITY_SAMPLE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (OBSERVED,"OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION") else 2
if __name__=="__main__":raise SystemExit(main())
