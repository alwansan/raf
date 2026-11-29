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
from tools.gt_top_engine_vertexlight import audit as base
from tools.gt_top_engine_orphan_routes import audit as orphan
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_instance import audit as instance
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_resource_closure import selected_source_abi as abi
from scripts.gt_original_921_shaderlab import PASS_MODES,engine_route_keys,verify_entrypoints

STATUS="OBSERVED_ISOLATED_FOUR_PASS_PROJECTED_VERTEXLIGHT"
COUNTS=(16,13,8,4)
SCENARIOS=("off","vertex_a","vertex_b","pixel_a","pixel_b","restored")
VIEWS=3
CAPTURES=("clear","marker","envelope","base","meter-normal","meter-tag","swapped","full","noadd","repeat")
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
    identity={};projection={};base_keys=None;variants=[]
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
                same=ov==ids[b][0]
                need(same==(not bool(m&(1<<names.index("LIGHTPROBE_SH")))) and (masks[m]==masks[b])==same,"historical_equivalence")
                projection[m]=b;swaps[m]=masks[b];ids[m]=[ov,pf]
            need(sorted(projection)==rc["orphan"] and sorted(projection.values())==rc["paired"],"projection_population")
            vs=sorted({v[0][1] for v in ids.values()});fs=sorted({v[1][1] for v in ids.values()})
            need(len(vs)==12 and len(fs)==8,"source_stage_population")
            identity={m:(vs.index(v[0][1])+1,fs.index(v[1][1])+1,m) for m,v in ids.items()}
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
            for kind,raw_ in (("base",normal),("meter",meter),("swapped",swapped),("envelope",instance.envelope_shader(p,rc))):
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
                projected_variants=variants,identity=identity,projection=projection,vertexlight_bit=bit)
    prior.put(p/"full-candidate-config.json",json.dumps(config,sort_keys=True).encode())
    cs=a.unity_project/"Assets/Editor/SelectedOriginalDraw.cs"
    cs.write_text(witness.once(cs.read_text(),"r.shader_passes==1&&r.shader_errors==0","r.shader_passes==4&&r.shader_errors==0"))
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="full_candidate_complete",original_passes=4,source_pairs=33,
               compiled_original_route_entries=66,source_properties=35,original_guid_preserved=True,
               original_material_bytes_preserved=True,unmapped_discard_diagnostic_only=True,
               private_selector_free=True,planned_captures=180,planned_variant_admissions=41,
               source_projected_pairs=8,compiled_full_entries=82,planned_typed_clones=5,production_admission_blocked=True)

def summarize(captures,identity,projection,bit,variants):
    need(set(captures)==set(SCENARIOS) and all(len(captures[s])==VIEWS for s in SCENARIOS),"capture_population")
    need(len(identity)==16 and len(projection)==8 and set(projection)|set(projection.values())==set(identity) and
         all(m==(b|bit) and not b&bit and identity[m][1]==identity[b][1] for m,b in projection.items()),"route_identity_table")
    need([(r["mode"],r["requested"]) for r in variants]==list(zip(PASS_MODES,COUNTS)),"variant_population")
    for r in variants:
        need(all(type(r[k]) is int and r[k]>=0 for k in ("requested","admitted","rejected","duplicate","contained")) and
             r["admitted"]+r["rejected"]+r["duplicate"]==r["requested"] and r["contained"]==r["admitted"],"variant_conservation")
    count=Counter();obs=[];masks={}
    for s in SCENARIOS:
        masks[s]=[]
        for row in captures[s]:
            clear=row["clear"];m,mask=instance.marker_mask(row["marker"],clear);e,env=instance.marker_mask(row["envelope"],clear)
            known=m==e=="observed" and mask==env and mask in identity
            masks[s].append(mask if known else None)
            active=s not in ("off","restored")
            count["marker_agreement"]+=int(known)
            count["expected_light_context"]+=int(known and (mask in projection)==active)
            tag=transport.tag_result(row["meter-tag"],clear,identity[mask])["status"] if known else "unmapped"
            count["base_stage_tags_match"]+=int(tag=="match")
            count["base_meter_normal_exact"]+=int(transport.color_result(row["base"],row["meter-normal"])=="exact")
            count["full_noadd_base_exact"]+=int(transport.color_result(row["base"],row["noadd"])=="exact")
            count["full_visible"]+=int(transport.color_result(row["full"],clear)=="color_drift")
            count["full_repeat_exact"]+=int(transport.color_result(row["full"],row["repeat"])=="exact")
            swap=transport.color_result(row["base"],row["swapped"])
            count["swap_expected"]+=int(swap==("color_drift" if active else "exact"))
            add=transport.color_result(row["full"],row["noadd"])
            count["full_add_comparison_valid"]+=int(add in ("exact","color_drift"))
            if not active:count["disabled_extra_lights_full_exact"]+=int(add=="exact")
            else:count["active_extra_lights_add_delta"]+=int(add=="color_drift")
            obs.append(dict(scenario=s,marker_agreement=known,stage_tag_status=tag,
                full_vs_noadd=add,base_vs_swap=swap))
    for v in range(VIEWS):
        off,va,vb,pa,pb,rest=[masks[s][v] for s in SCENARIOS]
        count["projected_mask_transition"]+=int(va in projection and va==vb==pa==pb and projection[va]==off==rest)
        def col(a,b,k):return transport.color_result(captures[a][v][k],captures[b][v][k])
        count["restore_full_exact"]+=int(col("off","restored","full")=="exact")
        for a,b in (("vertex_a","vertex_b"),("pixel_a","pixel_b")):
            count["base_intensity_response"]+=int(col(a,b,"base")=="color_drift")
            count["swapped_intensity_invariant"]+=int(col(a,b,"swapped")=="exact")
            count["full_intensity_response"]+=int(col(a,b,"full")=="color_drift")
    admissions=[r["admitted"] for r in variants]
    ok=(admissions==list(COUNTS) and all(count[k]==18 for k in (
        "marker_agreement","expected_light_context","base_stage_tags_match","base_meter_normal_exact",
        "full_noadd_base_exact","full_visible","full_repeat_exact","swap_expected","full_add_comparison_valid")) and
        all(count[k]==6 for k in ("disabled_extra_lights_full_exact","base_intensity_response","swapped_intensity_invariant","full_intensity_response")) and
        count["projected_mask_transition"]==count["restore_full_exact"]==3)
    return dict(status=STATUS if ok else "INCONCLUSIVE_FOUR_PASS_PROJECTED_VERTEXLIGHT",
        counts=dict(count),observations=obs,variant_admissions=admissions,
        isolated_full_projected_vertexlight_verified=ok,
        full_forwardadd_contribution_observed=count["active_extra_lights_add_delta"]>0,
        forwardadd_stage_identity_verified=False,collection_admission_is_not_runtime_route_execution=True,
        original_stage_sharing_verified=False,original_missing_fragment_program_recovered=False,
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
        allowed={"initial","marker_import","collection","camera_setup","capture","final_checks","complete"}|{k+"_"+n for k in ("import","clone") for n in ("base","meter","swapped","envelope","noadd")}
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
         er["captures"]==180 and er["typed_clones"]==5 and er["actual_forward_views"]==18 and
         er["phase"]=="complete" and er["single_pass_imports"]==4 and er["four_pass_imports"]==1 and er["source_instancing"] and
         er["unchanged_material_keywords"] and er["original_guid_identity"] and er["properties"]==35,"editor_controls")
    asset=next(x for x in cfg["assets"] if x["path"]==cfg["shader_path"])
    need(asset["sha256"]==fc["sha"]==draw.sha((p/fc["shader_blob"]).read_bytes()) and
         asset["meta_sha256"]==fc["original_meta_sha"]==draw.sha((p/asset["meta_blob"]).read_bytes()) and
         draw.sha((p/"original-single-pass-before.bytes").read_bytes())==fc["old_single_pass_sha"],"candidate_bytes")
    need(draw.sha((p/"engine.shader.bytes").read_bytes())==rc["routed_sha"],"base_shader_hash")
    need(fc["route_counts"]==list(COUNTS) and [len(k) for k in fc["all_source_keyword_routes"]]==list(COUNTS),"source_route_population")
    for item in fc["projected_variants"]:need(draw.sha((p/item["blob"]).read_bytes())==item["sha"],"projected_clone_hash")
    need([i["name"] for i in fc["projected_variants"]]==["base","meter","swapped","envelope","noadd"],"projected_clone_population")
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
    out.update(summarize(rows,identity,projection,fc["vertexlight_bit"],er["passes"]));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",isolated_full_projected_vertexlight_verified=False)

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
                      "projected_clone_hash","projected_clone_population","marker_hash"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_FULL_VERTEXLIGHT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
