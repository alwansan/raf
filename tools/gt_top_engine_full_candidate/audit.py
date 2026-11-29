"""Private full four-pass original-derived candidate on the exact imported
source Shader GUID. Keep source pass state and exact paired program selection.
Unmapped keyword sets explicitly discard in this isolated diagnostic only;
never substitute a different original route or install into production.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import tempfile
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_instance import audit as instance
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_resource_closure import selected_source_abi as abi
from scripts.gt_original_921_shaderlab import PASS_MODES, engine_route_keys, verify_entrypoints
from scripts.b49_shaderlab_pass_contract import pass_coverage

STATUS="OBSERVED_ISOLATED_FULL_FOUR_PASS_CANDIDATE"
COUNTS=(8,13,8,4)
PRAGMAS=("#pragma multi_compile_fwdbase",
         "#pragma multi_compile_fwdadd_fullshadows",
         "#pragma multi_compile_prepassfinal",
         "#pragma multi_compile_shadowcaster")
FALLTHROUGH=('#else\n#include "UnityCG.cginc"\n'
             'float4 gt_vs_main(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}\n'
             'float4 gt_fs_main():SV_Target {clip(-1.0);return float4(0,0,0,0);}\n#endif')
SCENARIOS=prior.SCENARIOS
VIEWS=prior.VIEWS

def need(ok,reason):
    if not ok:raise ValueError(reason)

def route_body(row,bodies,index):
    names=sorted(x["name"] for x in row["keyword_universe"])
    need(len(names)==len(set(names)) and 0<len(names)<=32 and all(re.fullmatch(r"[A-Za-z_]\w*",n) for n in names),"route_universe")
    keys=[tuple(sorted(r["enabled"])) for r in row["routes"]]
    need(len(keys)==COUNTS[index] and len(set(keys))==len(keys) and set(bodies)==set(keys),"route_population")
    need(all(set(k)<=set(names) for k in keys),"source_route_key")
    lines=[]
    for i,key in enumerate(sorted(keys)):
        mask=sum(1<<n for n,v in enumerate(names) if v in key)
        lines.extend([("#if " if i==0 else "#elif ")+prior.condition(names,mask),bodies[key]])
    lines.append(FALLTHROUGH)
    return ("HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
            +PRAGMAS[index]+"\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"+"\n".join(lines)+"\nENDHLSL")

def exact_state(row,index):
    state=row["original_state"]
    tags=state["m_Tags"]["tags"]
    modes=[(k,v) for k,v in tags if k.casefold()=="lightmode"]
    need(len(modes)==1 and modes[0][1].casefold()==PASS_MODES[index].casefold(),"source_pass_lightmode")
    k,v=modes[0];raw=draw.render_state(state,allow_selective_color_mask=True)
    return witness.once(raw,draw.quoted(k)+" = "+draw.quoted(v),draw.quoted("LightMode")+" = "+draw.quoted(PASS_MODES[index]))

def compose(parsed,passes,wrappers):
    need(len(parsed["m_SubShaders"])==1 and len(passes)==len(wrappers)==4 and
         [(p["subshader"],p["pass"]) for p in passes]==[(0,i) for i in range(4)],"source_pass_topology")
    props,counts=draw.serialize_properties(parsed,allow_hidden_and_toggle=True)
    need(counts["original_authored_property_count"]==35,"source_property_count")
    sub=parsed["m_SubShaders"][0]
    lines=["Shader "+draw.quoted(parsed["m_Name"])+" {",props,"SubShader {","LOD "+str(sub["m_LOD"]),draw.tags(sub["m_Tags"])]
    for i,p in enumerate(passes):lines.extend(["Pass {",exact_state(p,i),wrappers[i],"}"])
    lines.extend(["}","Fallback Off","}",""])
    raw="\n".join(lines)
    coverage=pass_coverage(raw)
    need(coverage["subshader_pass_counts"]==[4] and coverage["passes_with_complete_program"]==4,"candidate_pass_coverage")
    need("GT_ORIGINAL_921_" not in raw,"private_selector_in_candidate")
    return raw

def stage(a,out,route_observer=None):
    from scripts.gt_original_921_all_variants import authenticated_shader_reader, enumerate_all,stage_parameter_records
    from scripts.gt_original_921_keyword_routes import keyword_routes
    from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
    from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
    from tools.gt_top_material_pass_routes import audit as cohort
    out.update(phase="authenticate_historical_route_receipt")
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
         tuple(len(r["routes"]) for r in packet)==COUNTS,"source_route_population")
    for k in ("source_exact_keyword_routes_by_pass","source_keyword_universe_size_by_pass","source_unmatched_vertex_keyword_sets_by_pass"):
        need(stats[k]==historical[k],"historical_route_shape")
    name_table=parsed["m_KeywordNames"]
    wrappers=[];full_keys=[];unity_keys=[];all_programs=set();reused=0;new_pairs=0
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
        if route_observer is not None:route_observer(i,row,bodies,parsed,passes)
        wrappers.append(route_body(row,bodies,i))
        full_keys.append([list(sorted(r["enabled"])) for r in row["routes"]])
        unity_keys.append([list(k) for k in engine_route_keys(row,i)])
        out["completed_passes"]=i+1
    need(reused==8 and new_pairs==25 and len(all_programs)<=58,"candidate_stage_population")
    out.update(phase="compose_serialized_pass_states")
    raw=compose(parsed,passes,wrappers)
    out.update(phase="compile_exact_paired_entries",source_pairs_reused=reused,additional_source_pairs_recovered=new_pairs,
               distinct_paired_source_programs=len(all_programs),vertex_only_routes_retained=len(orphans))
    verify_entrypoints(raw,p,routes=full_keys)
    out.update(phase="stage_exact_guid_candidate",compiled_original_route_entries=66)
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
                original_meta_sha=asset["meta_sha256"],all_source_keyword_routes=full_keys)
    prior.put(p/"full-candidate-config.json",json.dumps(config,sort_keys=True).encode())
    cs=a.unity_project/"Assets/Editor/SelectedOriginalDraw.cs"
    cs.write_text(witness.once(cs.read_text(),"r.shader_passes==1&&r.shader_errors==0","r.shader_passes==4&&r.shader_errors==0"))
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="full_candidate_complete",original_passes=4,source_pairs=33,
               compiled_original_route_entries=66,source_properties=35,original_guid_preserved=True,
               original_material_bytes_preserved=True,unmapped_discard_diagnostic_only=True,
               private_selector_free=True,planned_captures=36,planned_variant_admissions=33)

def summarize(rows,variant_receipts):
    need(len(rows)==9 and [(r["mode"],r["requested"]) for r in variant_receipts]==list(zip(PASS_MODES,COUNTS)),"candidate_population")
    accepted=[];observations=[]
    for r in variant_receipts:
        need(all(type(r[k]) is int and r[k]>=0 for k in ("requested","admitted","rejected","duplicate","contained")) and
             r["admitted"]+r["rejected"]+r["duplicate"]==r["requested"] and r["contained"]==r["admitted"],"variant_conservation")
        accepted.append(r["admitted"])
    exact=visible=repeat=0
    for row in rows:
        e=transport.color_result(row["full"],row["base"])
        v=transport.color_result(row["full"],row["clear"])
        t=transport.color_result(row["full"],row["repeat"])
        exact+=int(e=="exact");visible+=int(v=="color_drift");repeat+=int(t=="exact")
        observations.append(dict(scenario=row["scenario"],full_vs_base=e,visible=v=="color_drift",repeat=t))
    base_ok=exact==visible==repeat==9
    all_variants=accepted==list(COUNTS)
    ok=base_ok and all_variants
    return dict(status=STATUS if ok else "INCONCLUSIVE_FULL_FOUR_PASS_CANDIDATE",
                isolated_full_pass_guid_import_verified=True,all_33_collection_variants_admitted=all_variants,
                variant_collection_admission_counts=accepted,variant_collection_admission_receipts=variant_receipts,
                full_forward_base_exact_views=exact,full_forward_base_visible_views=visible,
                full_repeat_exact_views=repeat,observations=observations,full_forward_base_isolated_parity_verified=base_ok,
                collection_admission_is_not_runtime_route_execution=True,other_three_pass_runtime_pixels_verified=False,
                unmapped_diagnostic_discard_not_production=True,original_game_runtime_verified=False,
                white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());rc=json.loads((p/"engine-route-config.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==fc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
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
         er["captures"]==36 and er["typed_clones"]==1 and er["source_instancing"] and
         er["unchanged_material_keywords"] and er["original_guid_identity"] and er["properties"]==35,"editor_controls")
    asset=next(x for x in cfg["assets"] if x["path"]==cfg["shader_path"])
    need(asset["sha256"]==fc["sha"]==draw.sha((p/fc["shader_blob"]).read_bytes()) and
         asset["meta_sha256"]==fc["original_meta_sha"]==draw.sha((p/asset["meta_blob"]).read_bytes()) and
         draw.sha((p/"original-single-pass-before.bytes").read_bytes())==fc["old_single_pass_sha"],"candidate_bytes")
    need(draw.sha((p/"engine.shader.bytes").read_bytes())==rc["routed_sha"],"base_shader_hash")
    need(fc["route_counts"]==list(COUNTS) and [len(k) for k in fc["all_source_keyword_routes"]]==list(COUNTS),"source_route_population")
    rows=[];invalid=Counter()
    for s in SCENARIOS:
        for v in range(VIEWS):
            def read(n):
                try:return draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[n]+=1;return None
            rows.append(dict(scenario=s,**{k:read(k) for k in ("clear","full","base","repeat")}))
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(rows,er["passes"]));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",full_forward_base_isolated_parity_verified=False)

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
                      "base_shader_hash","exact_edit_anchor","original_921_shaderlab_entrypoint_compile_failed"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_FULL_CANDIDATE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
