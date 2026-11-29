"""Integrate eight authenticated projected ForwardBase candidates with the
original 33 paired routes in a disposable exact-GUID four-pass shader.
ForwardAdd contribution is isolated via a diagnostic-only discard clone.
No original stage sharing or production admission.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile
from tools.gt_top_engine_full_candidate import audit as full
from tools.gt_top_engine_full_vertexlight import audit as previous
from tools.gt_top_engine_vertexlight_source_uniform import audit as uniform
from tools.gt_top_engine_vertexlight_slots import audit as slots
from tools.gt_top_engine_vertexlight import audit as base
from tools.gt_top_engine_orphan_routes import audit as orphan
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_instance import audit as instance
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_resource_closure import selected_source_abi as abi
from scripts.gt_original_921_shaderlab import PASS_MODES,engine_route_keys,verify_entrypoints

STATUS="OBSERVED_ISOLATED_FOUR_PASS_VERTEXLIGHT_CONTEXT_CLASSIFICATION"
COUNTS=(16,13,8,4)
SCENARIOS=("off","vertex_a","vertex_b","pixel_a","pixel_b","restored")
VIEWS=3
CAPTURES=previous.CAPTURES+("single-normal","single-tag","single-slots","multi-normal","multi-tag","multi-slots","multi-envelope")
need=full.need

# Private negative control only: preserve the exact ForwardAdd serialized
# pass state, but discard every fragment. Never use this as a fallback.
NO_ADD=("HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
        "#pragma multi_compile_fwdadd_fullshadows\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"
        '#include "UnityCG.cginc"\nfloat4 gt_vs_main(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}\n'
        "float4 gt_fs_main():SV_Target {clip(-1.0);return float4(0,0,0,0);}\nENDHLSL")

def discard_unmapped(wrapper):
    # Keep the exact original route branches. Only the previously explicit
    # unmatched sentinel becomes the established private diagnostic discard.
    return witness.once(wrapper,"return float4(-101,-102,-103,1);","clip(-1.0);return float4(0,0,0,0);")

def stage(a,out):
    from scripts.gt_original_921_all_variants import authenticated_shader_reader, enumerate_all,stage_parameter_records
    from scripts.gt_original_921_keyword_routes import keyword_routes
    from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
    from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
    from tools.gt_top_material_pass_routes import audit as cohort
    out.update(phase="authenticate_historical_route_receipt")
    history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46231653265.json").read_text())
    need(history["run"]==46231653265 and history["head"]=="5d9693ad8e024102c8a571170a80a4fbac3dea12" and
         history["all_four_absent_member_routes_exact_candidate_equivalent"] is True and
         history["all_four_present_member_routes_distinct_vertex_bytes"] is True and history["original_stage_sharing_verified"] is False,"equivalence_receipt")
    failed=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46233164958.json").read_text())
    need(failed["run"]==46233164958 and failed["head"]=="3965e8de7dce59fe0c92ab4d9e7d19e1ca0e47c0" and
         failed["status"]=="INCONCLUSIVE_FOUR_PASS_PROJECTED_VERTEXLIGHT" and failed["counts"]["full_noadd_base_exact"]==12 and
         failed["editor_controls"]["captures"]==180 and failed["original_stage_sharing_verified"] is False,"failed_context_receipt")
    historical=cohort.load_history()
    out["historical_route_receipt_verified"]=True
    prior.prepare(a,out)
    out.update(status="INCONCLUSIVE",phase="full_source_route_assembly")
    p=a.draw_private;rc=json.loads((p/"engine-route-config.json").read_text())
    plan=json.loads(a.plan.read_text())
    tree=authenticated_shader_reader(a.original)(tuple(plan["shader"]))
    parsed=tree["m_ParsedForm"]
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_platform")
    pairs,orphans,passes,unique=enumerate_all(parsed,tables[0],variants=stage_variants,permutation=variant_key,linker=linked_program)
    packet,stats=keyword_routes(parsed,pairs,orphans,passes)
    need(len(packet)==4 and len(pairs)==33 and len(orphans)==8 and len(unique)==58 and
         tuple(len(r["routes"]) for r in packet)==full.COUNTS,"source_route_population")
    for k in ("source_exact_keyword_routes_by_pass","source_keyword_universe_size_by_pass","source_unmatched_vertex_keyword_sets_by_pass"):
        need(stats[k]==historical[k],"historical_route_shape")
    name_table=parsed["m_KeywordNames"]
    wrappers=[];full_keys=[];unity_keys=[];all_programs=set();reused=0;new_pairs=0
    identity={};projection={};base_keys=None;variants=[];available={};uniform_wrapped=None;multi_envelope_wrapper=None
    out.update(phase="assemble_paired_source_routes",completed_passes=0,source_pairs_reused=0,additional_source_pairs_recovered=0)
    for i,row in enumerate(packet):
        out.update(assembling_pass=i,completed_pairs_in_pass=0)
        need((row["subshader"],row["pass"])==(0,i),"source_pass_identity")
        bodies={}
        for pair in pairs:
            if (pair["subshader"],pair["pass"])!=(0,i):continue
            active=tuple(sorted(name_table[x] for x in pair["vs"]["original_variant_metadata"]["m_KeywordIndices"]))
            need(active==tuple(sorted(name_table[x] for x in pair["fs"]["original_variant_metadata"]["m_KeywordIndices"])),"source_stage_route")
            need(active not in bodies,"route_collision")
            all_programs.update(pair[role]["program_ref"] for role in ("vs","fs"))
            if i==0:
                m=sum(1<<n for n,name in enumerate(rc["names"]) if name in active)
                item=next(x for x in rc["oracles"] if x["mask"]==m)
                raw=(p/item["blob"]).read_bytes();need(draw.sha(raw)==item["sha"],"reused_oracle_hash")
                bodies[active]=prior.body_only(witness.shader_body(raw.decode()));reused+=1
                out.update(source_pairs_reused=reused,completed_pairs_in_pass=len(bodies))
                continue
            with tempfile.TemporaryDirectory(prefix="gt-full-pair-",dir=a.out.parent) as td:
                q=Path(td);dirs={}
                for stage,role in ((1,"vs"),(0,"fs")):
                    ident=pair[role]["program_ref"];folder=q/role;folder.mkdir(mode=0o700)
                    result=translate(unique[ident]["source_code"],stage,folder)
                    need(ident[0]==stage and result["dxbc_sha256"]==ident[1] and all(result[k] is True for k in
                        ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"source_program_translation")
                    dirs[ident]=role
                stage_parameter_records([pair],[],passes,tables[0],q,dirs)
                rows=json.loads((q/"original-private-parameter-records.json").read_text())["stage_records"]
                abi.combined_candidate(q,rows,pair,dirs)
                bodies[active]=prior.body_only((q/"combined-explicit-wrapper.txt").read_text())
            new_pairs+=1
            out.update(additional_source_pairs_recovered=new_pairs,completed_pairs_in_pass=len(bodies))
        if i==0:
            names=rc["names"];bit=1<<names.index("VERTEXLIGHT_ON")
            need(set(names)=={"DIRECTIONAL","INSTANCING_ON","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON"},"keyword_population")
            def encode(keys):return sum(1<<n for n,name in enumerate(names) if name in keys)
            masks={encode(k):body for k,body in bodies.items()}
            ids={encode(orphan.keywords(x["vs"],name_table)):[x["vs"]["program_ref"],x["fs"]["program_ref"]]
                 for x in pairs if (x["subshader"],x["pass"])==(0,0)}
            swaps=dict(masks)
            for o in orphans:
                q=orphan.projection(o,pairs,name_table);pair=q["candidate"]
                need(q["kind"]=="unique_one_bit_subset" and q["removed"]=={"VERTEXLIGHT_ON"} and pair is not None,"projection_rule")
                active=orphan.keywords(o["variant"],name_table);m=encode(active);b=encode(orphan.keywords(pair["fs"],name_table))
                need(m==(b|bit) and m not in masks and b in masks and b not in projection.values(),"projection_population")
                ov=o["variant"]["program_ref"];pf=pair["fs"]["program_ref"]
                need(pf==ids[b][1],"fixed_fragment_identity")
                with tempfile.TemporaryDirectory(prefix="gt-full-projected-",dir=a.out.parent) as td:
                    folder=Path(td)
                    orphan.compile_candidate(folder,o,pair,passes,tables[0],unique)
                    masks[m]=prior.body_only((folder/"combined-explicit-wrapper.txt").read_text())
                    rows=json.loads((folder/"original-private-parameter-records.json").read_text())["stage_records"]
                    available[m]=uniform.source_member(masks[m],rows,(folder/"bound-stage-000"/"resource-bound.hlsl").read_text())
                same=ov==ids[b][0]
                need(same==(not bool(m&(1<<names.index("LIGHTPROBE_SH")))) and (masks[m]==masks[b])==same,"historical_equivalence")
                projection[m]=b;swaps[m]=masks[b];ids[m]=[ov,pf]
            need(sorted(projection)==rc["orphan"] and sorted(projection.values())==rc["paired"],"projection_population")
            vs=sorted({v[0][1] for v in ids.values()});fs=sorted({v[1][1] for v in ids.values()})
            need(len(vs)==12 and len(fs)==8,"source_stage_population")
            identity={m:(vs.index(v[0][1])+1,fs.index(v[1][1])+1,m) for m,v in ids.items()}
            need(len(available)==8 and sorted(available.values())==[0]*4+[4]*4,"source_uniform_population")
            base_keys=[[n for j,n in enumerate(names) if m&(1<<j)] for m in sorted(masks)]
            wrapped=base.wrapper(names,masks)
            wrapped=discard_unmapped(wrapped)
            wrappers.append(wrapped);full_keys.append(base_keys)
            # Engine-fixed keyword mapping uses the same proven public pass contract.
            ext=dict(row,routes=[dict(enabled=k) for k in base_keys])
            unity_keys.append([list(k) for k in engine_route_keys(ext,i)])
            raw0=(p/"engine.shader.bytes").read_bytes();need(draw.sha(raw0)==rc["routed_sha"],"base_shader_hash")
            raw0=raw0.decode();body0=witness.shader_body(raw0)
            normal=witness.once(witness.once(raw0,'Shader "Hidden/GTEngineRouted"','Shader "Hidden/GTFullProjectedBase"'),body0,wrapped)
            meter=witness.shader_clone(normal,"Hidden/GTFullProjectedBase","Hidden/GTFullProjectedMeter",
                discard_unmapped(base.wrapper(names,{m:base.tagged(body,*identity[m]) for m,body in masks.items()})))
            swapped=witness.once(witness.once(raw0,'Shader "Hidden/GTEngineRouted"','Shader "Hidden/GTFullProjectedSwap"'),body0,
                discard_unmapped(base.wrapper(names,swaps)))
            uniform_wrapped=discard_unmapped(base.wrapper(names,{m:uniform.instrument(body,identity[m],m in projection,available.get(m,0)) for m,body in masks.items()}))
            single_uniform=witness.shader_clone(normal,"Hidden/GTFullProjectedBase","Hidden/GTFullContextSingle",uniform_wrapped)
            envelope=instance.envelope_shader(p,rc);multi_envelope_wrapper=witness.shader_body(envelope)
            for kind,raw_ in (("base",normal),("meter",meter),("swapped",swapped),("envelope",envelope),("singleUniform",single_uniform)):
                if kind!="envelope":verify_entrypoints(raw_,p,routes=[base_keys])
                blob="full-projected-"+kind+".shader.bytes";data=raw_.encode();prior.put(p/blob,data)
                variants.append(dict(name=kind,blob=blob,sha=draw.sha(data)))
        else:
            wrappers.append(full.route_body(row,bodies,i))
            full_keys.append([list(sorted(r["enabled"])) for r in row["routes"]])
            unity_keys.append([list(k) for k in engine_route_keys(row,i)])
        out["completed_passes"]=i+1
    need(reused==8 and new_pairs==25 and len(all_programs)<=58,"candidate_stage_population")
    out.update(phase="compose_serialized_pass_states")
    raw=full.compose(parsed,passes,wrappers)
    noadd=full.compose(parsed,passes,[wrappers[0],NO_ADD,wrappers[2],wrappers[3]])
    noadd=witness.once(noadd,"Shader "+draw.quoted(parsed["m_Name"]),"Shader \"Hidden/GTFullProjectedNoAdd\"")
    data=noadd.encode();blob="full-projected-noadd.shader.bytes";prior.put(p/blob,data);variants.append(dict(name="noadd",blob=blob,sha=draw.sha(data)))
    # The same authenticated source-uniform body is compiled under the
    # exact four-pass no-add envelope. No other source state changes.
    multi_uniform=full.compose(parsed,passes,[uniform_wrapped,NO_ADD,wrappers[2],wrappers[3]])
    multi_uniform=witness.once(multi_uniform,"Shader "+draw.quoted(parsed["m_Name"]),'Shader "Hidden/GTFullContextMulti"')
    multi_uniform=witness.once(multi_uniform,"Properties {","Properties {\n"+witness.MODE+' ("GT context witness mode", Float) = 0')
    multi_envelope=full.compose(parsed,passes,[multi_envelope_wrapper,NO_ADD,wrappers[2],wrappers[3]])
    multi_envelope=witness.once(multi_envelope,"Shader "+draw.quoted(parsed["m_Name"]),'Shader "Hidden/GTFullContextEnvelope"')
    for kind,raw_ in (("multiUniform",multi_uniform),("multiEnvelope",multi_envelope)):
        blob="full-projected-"+kind+".shader.bytes";data=raw_.encode();prior.put(p/blob,data)
        variants.append(dict(name=kind,blob=blob,sha=draw.sha(data)))
    out.update(phase="compile_exact_paired_entries",source_pairs_reused=reused,additional_source_pairs_recovered=new_pairs,
               distinct_paired_source_programs=len(all_programs),vertex_only_routes_retained=len(orphans))
    verify_entrypoints(raw,p,routes=full_keys)
    out.update(phase="stage_exact_guid_candidate",compiled_original_route_entries=66,compiled_projected_route_entries=16,compiled_full_entries=82)
    # Install ONLY into the disposable exact-source import project. Preserve
    # the original GUID, importer meta, material YAML and all other bytes.
    cfg=json.loads((p/"expected.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()),"stage_config_identity")
    assets=[x for x in cfg["assets"] if x["path"]==cfg["shader_path"]]
    need(len(assets)==1 and assets[0]["guid"]==cfg["shader_guid"] and assets[0]["file_id"]==4800000,"shader_guid_identity")
    asset=assets[0];before=(p/asset["blob"]).read_bytes();need(draw.sha(before)==asset["sha256"],"old_shader_hash")
    raw_bytes=raw.encode()
    prior.put(p/"original-single-pass-before.bytes",before)
    (p/asset["blob"]).write_bytes(raw_bytes);asset["sha256"]=draw.sha(raw_bytes)
    data=json.dumps(cfg,sort_keys=True)
    (p/"expected.json").write_text(data);(a.unity_project/"GTInput.json").write_text(data)
    config=dict(run_id=a.run_id,sha=asset["sha256"],shader_blob=asset["blob"],
                old_single_pass_sha=draw.sha(before),passes=[dict(mode=m,variants=[dict(keywords=v) for v in keys])
                    for m,keys in zip(PASS_MODES,unity_keys,strict=True)],route_counts=list(COUNTS),
                original_meta_sha=asset["meta_sha256"],all_source_keyword_routes=full_keys,
                projected_variants=variants,identity=identity,projection=projection,vertexlight_bit=bit,available=available)
    prior.put(p/"full-candidate-config.json",json.dumps(config,sort_keys=True).encode())
    cs=a.unity_project/"Assets/Editor/SelectedOriginalDraw.cs"
    cs.write_text(witness.once(cs.read_text(),"r.shader_passes==1&&r.shader_errors==0","r.shader_passes==4&&r.shader_errors==0"))
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="full_candidate_complete",original_passes=4,source_pairs=33,
               compiled_original_route_entries=66,source_properties=35,original_guid_preserved=True,
               original_material_bytes_preserved=True,unmapped_discard_diagnostic_only=True,
               private_selector_free=True,planned_captures=306,planned_variant_admissions=41,
               source_projected_pairs=8,compiled_full_entries=82,additional_uniform_entries=32,planned_typed_clones=8,
               source_uniform_available_routes=4,previous_failed_gate_preserved=True,production_admission_blocked=True)

def identify(tag,clear,ids):
    # Never choose the expected route when the actual tag is different.
    matches=[m for m,v in ids.items() if transport.tag_result(tag,clear,v)["status"]=="match"]
    return matches[0] if len(matches)==1 else None

def compare_context(single,multi,single_mask,multi_mask,available,projection):
    if single_mask is None or multi_mask is None:return "invalid_stage_identity"
    if single_mask!=multi_mask:return "different_stage_route"
    if single is None or multi is None:return "invalid_slot_read"
    if single_mask not in projection:
        return "inactive_no_read" if single==multi==(0,0.,0) else "invalid_inactive_control"
    if available.get(single_mask,0)!=4:return "unsupported_source_member"
    if single[2]!=1 or multi[2]!=1:return "invalid_active_control"
    same=single[0]==multi[0] and abs(single[1]-multi[1])<=max(1e-4,abs(single[1])*1e-5)
    return "equal_source_slots" if same else "different_source_slots"

def summarize(captures,identity,projection,bit,variants,available):
    prior_result=previous.summarize(captures,identity,projection,bit,variants)
    need(set(available)==set(projection) and sorted(available.values())==[0]*4+[4]*4,"source_uniform_population")
    counts=Counter();obs=[]
    for s in SCENARIOS:
        for row in captures[s]:
            clear=row["clear"]
            single=identify(row["single-tag"],clear,identity);multi=identify(row["multi-tag"],clear,identity)
            old,marker=instance.marker_mask(row["envelope"],clear)
            new,fullmask=instance.marker_mask(row["multi-envelope"],clear)
            sp=slots.slot_value(row["single-slots"],clear);mp=slots.slot_value(row["multi-slots"],clear)
            state=compare_context(sp,mp,single,multi,available,projection)
            same_color=transport.color_result(row["base"],row["noadd"])
            single_parity=transport.color_result(row["base"],row["single-normal"])=="exact"
            multi_parity=transport.color_result(row["noadd"],row["multi-normal"])=="exact"
            single_ids=single is not None and old=="observed" and marker==single
            multi_ids=multi is not None and new=="observed" and fullmask==multi
            counts["single_normal_exact"]+=int(single_parity);counts["multi_normal_exact"]+=int(multi_parity)
            counts["single_envelope_agrees"]+=int(single_ids);counts["multi_envelope_agrees"]+=int(multi_ids)
            valid=state in ("different_stage_route","inactive_no_read","equal_source_slots","different_source_slots")
            counts["classified_views"]+=int(valid and single_ids and multi_ids)
            counts["same_stage_route"]+=int(single is not None and single==multi)
            counts["base_noadd_exact"]+=int(same_color=="exact")
            counts["color_drift_with_route_change"]+=int(same_color=="color_drift" and state=="different_stage_route")
            counts["color_drift_with_slot_change"]+=int(same_color=="color_drift" and state=="different_source_slots")
            counts["color_drift_with_equal_slots"]+=int(same_color=="color_drift" and state=="equal_source_slots")
            counts["color_drift_other"]+=int(same_color=="color_drift" and state not in ("different_stage_route","different_source_slots","equal_source_slots"))
            obs.append(dict(scenario=s,context_class=state,single_marker_match=single_ids,multi_marker_match=multi_ids,
                single_meter_normal_exact=single_parity,multi_meter_normal_exact=multi_parity,
                single_nonzero_slots=sp[0] if sp is not None and sp[2] else None,
                multi_nonzero_slots=mp[0] if mp is not None and mp[2] else None,
                single_vs_multi_color=same_color))
    old=prior_result["counts"]
    old_controls=(prior_result["variant_admissions"]==list(COUNTS) and all(old.get(k)==18 for k in
        ("marker_agreement","expected_light_context","base_stage_tags_match","base_meter_normal_exact",
        "full_visible","full_repeat_exact","swap_expected","full_add_comparison_valid")) and
        all(old.get(k)==6 for k in ("disabled_extra_lights_full_exact","base_intensity_response","swapped_intensity_invariant","full_intensity_response")) and
        old.get("projected_mask_transition")==old.get("restore_full_exact")==3)
    ok=old_controls and all(counts[k]==18 for k in ("single_normal_exact","multi_normal_exact","single_envelope_agrees","multi_envelope_agrees","classified_views"))
    return dict(status=STATUS if ok else "INCONCLUSIVE_FOUR_PASS_VERTEXLIGHT_CONTEXT_CLASSIFICATION",
        counts=dict(counts),observations=obs,prior_full_gate=prior_result,
        previous_failed_gate_preserved=True,context_matrix_observed=ok,
        isolated_full_projected_vertexlight_verified=prior_result["isolated_full_projected_vertexlight_verified"],
        correlation_is_not_causal_proof=True,original_stage_sharing_verified=False,forwardadd_stage_identity_verified=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,production_admission_blocked=True,
        production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());rc=json.loads((p/"engine-route-config.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==fc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
    # Keep only bounded authored phase/category and integer counters on failure.
    # Never emit raw editor logs or source-derived identifiers.
    progress=p/"full-candidate-editor.json"
    if progress.is_file():
        er=json.loads(progress.read_text())
        allowed={"initial","marker_import","collection","camera_setup","capture","final_checks","complete"}|{k+"_"+n for k in ("import","clone") for n in ("base","meter","swapped","envelope","singleUniform","noadd","multiUniform","multiEnvelope")}
        if er.get("run_id")==a.run_id:
            out["editor_progress"]={"phase":er.get("phase") if er.get("phase") in allowed else "unknown",
                "failure_category":er.get("failure_category") if er.get("failure_category") in ("","InvalidOperationException","ArgumentException","IOException","NullReferenceException","UnityException") else "other",
                **{k:er[k] for k in ("single_pass_imports","four_pass_imports","typed_clones","captures","actual_forward_views") if type(er.get(k)) is int and 0<=er[k]<=180}}
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["run_id"]==a.run_id and r["private_log_guard"] and
         r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["color_space"]=="Linear","editor")
    flags=("shader_identity","shader_supported","mesh_identity","mesh_vertex_bytes_match","mesh_index_bytes_match",
           "mesh_descriptor_match","array_identity","array_raw_bytes_match","array_sampler_match","material_shader_identity",
           "reference_controls_expected","all_four_nonnull_type2","all_six_serialized_UV_type2","all_material_YAML_unchanged")
    out["same_export_import_flags"]={k:r.get(k) is True for k in flags}
    need(all(out["same_export_import_flags"].values()) and r["shader_passes"]==4 and r["shader_errors"]==0 and
         r["source_asset_identities"]==r["source_asset_bytes_unchanged"]==r["source_asset_meta_bytes_unchanged"]==5 and
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and
         r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_full_import")
    er=json.loads((p/"full-candidate-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["shader_passes"]==4 and
         er["captures"]==306 and er["typed_clones"]==8 and er["actual_forward_views"]==18 and
         er["phase"]=="complete" and er["single_pass_imports"]==5 and er["four_pass_imports"]==3 and er["source_instancing"] and
         er["unchanged_material_keywords"] and er["original_guid_identity"] and er["properties"]==35,"editor_controls")
    asset=next(x for x in cfg["assets"] if x["path"]==cfg["shader_path"])
    need(asset["sha256"]==fc["sha"]==draw.sha((p/fc["shader_blob"]).read_bytes()) and
         asset["meta_sha256"]==fc["original_meta_sha"]==draw.sha((p/asset["meta_blob"]).read_bytes()) and
         draw.sha((p/"original-single-pass-before.bytes").read_bytes())==fc["old_single_pass_sha"],"candidate_bytes")
    need(draw.sha((p/"engine.shader.bytes").read_bytes())==rc["routed_sha"],"base_shader_hash")
    need(fc["route_counts"]==list(COUNTS) and [len(k) for k in fc["all_source_keyword_routes"]]==list(COUNTS),"source_route_population")
    for item in fc["projected_variants"]:need(draw.sha((p/item["blob"]).read_bytes())==item["sha"],"projected_clone_hash")
    need([i["name"] for i in fc["projected_variants"]]==["base","meter","swapped","envelope","singleUniform","noadd","multiUniform","multiEnvelope"],"projected_clone_population")
    need(draw.sha((p/"marker.shader.bytes").read_bytes())==rc["marker_sha"],"marker_hash")
    identity={int(m):v for m,v in fc["identity"].items()};projection={int(m):b for m,b in fc["projection"].items()}
    need(sorted(projection)==rc["orphan"] and sorted(projection.values())==rc["paired"] and fc["vertexlight_bit"]==1<<rc["names"].index("VERTEXLIGHT_ON"),"projection_population")
    rows={};invalid=Counter()
    for s in SCENARIOS:
        rows[s]=[]
        for v in range(VIEWS):
            def read(n):
                try:return draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[n]+=1;return None
            rows[s].append({k:read(k) for k in CAPTURES})
    out["invalid_capture_extents"]=dict(invalid)
    available={int(m):v for m,v in fc["available"].items()}
    out.update(summarize(rows,identity,projection,fc["vertexlight_bit"],er["passes"],available));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",context_matrix_observed=False,isolated_full_projected_vertexlight_verified=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",original_game_runtime_verified=False,
                              white_mesh_repair_verified=False,production=False,XAPK=False,android_device=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("route_universe","route_population","source_route_key","source_pass_lightmode","source_pass_topology",
                      "source_property_count","candidate_pass_coverage","private_selector_in_candidate","source_platform",
                      "source_route_population","historical_route_shape","source_pass_identity","source_stage_route",
                      "route_collision","reused_oracle_hash","source_program_translation","candidate_stage_population",
                      "stage_config_identity","shader_guid_identity","old_shader_hash","candidate_population","variant_conservation",
                      "run_identity","private_guard","editor","actual_full_import","editor_controls","candidate_bytes",
                      "base_shader_hash","exact_edit_anchor","original_921_shaderlab_entrypoint_compile_failed",
                      "equivalence_receipt","keyword_population","projection_rule","projection_population","fixed_fragment_identity",
                      "historical_equivalence","source_stage_population","capture_population","route_identity_table","variant_population",
                      "projected_clone_hash","projected_clone_population","marker_hash","failed_context_receipt","source_uniform_population"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_FULL_VERTEXLIGHT_CONTEXT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
