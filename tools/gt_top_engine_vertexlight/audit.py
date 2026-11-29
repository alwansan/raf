"""Bounded projected ForwardBase candidate test, not original stage-sharing proof.

Keep each original stage record unchanged. Only the private candidate may use
the uniquely projected FS under VERTEXLIGHT_ON. No production installation.
"""
import argparse
import json
from pathlib import Path
import tempfile
from collections import Counter
from tools.gt_top_engine_orphan_routes import audit as orphan
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_instance import audit as instance
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_resource_closure import selected_original_draw as draw
from scripts.gt_original_921_shaderlab import verify_entrypoints

STATUS="OBSERVED_ISOLATED_PROJECTED_VERTEXLIGHT_CANDIDATE"
SCENARIOS=("off","vertex_a","vertex_b","pixel","restored")
VIEWS=3
CAPTURES=("clear","marker","envelope","candidate","meter-normal","meter-tag","swapped","repeat")

def need(ok,reason):
    if not ok:raise ValueError(reason)

def wrapper(names,bodies):
    need(len(names)==len(set(names))==5 and "VERTEXLIGHT_ON" in names and
         len(bodies)==16 and all(type(k) is int and 0<=k<32 and v.strip() for k,v in bodies.items()),"route_population")
    lines=[]
    for i,(mask,body) in enumerate(sorted(bodies.items())):
        lines.extend([("#if " if i==0 else "#elif ")+prior.condition(names,mask),body])
    # Unmapped diagnostic branch is an explicit negative sentinel, never an
    # accepted projected pair or a replacement for a source program.
    lines.extend(["#else",'#include "UnityCG.cginc"',
        "float4 gt_vs_main(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}",
        "float4 gt_fs_main():SV_Target {return float4(-101,-102,-103,1);}","#endif"])
    return "HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"+prior.PRAGMAS+"\n".join(lines)+"\nENDHLSL"

def tagged(body,vertex,fragment,mask):
    # The proven witness supports eight IDs per stage. Retain its reversible
    # edits, then extend ONLY the vertex ID assignment to the authenticated
    # combined 16-route SHA dictionary.
    need(1<=vertex<=16 and 1<=fragment<=8,"stage_identity")
    s=witness.instrument(body,1,fragment,mask)
    if vertex!=1:
        s=witness.once(s,witness.FIELD+"=1.0;",witness.FIELD+"="+str(vertex)+".0;")
    return s

def stage(a,out):
    from scripts.gt_original_921_all_variants import authenticated_shader_reader,enumerate_all
    from scripts.gt_original_921_keyword_routes import keyword_routes
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
    from scripts.gt_original_921_semantics import verify_varyings
    from tools.gt_top_material_pass_routes.audit import load_history
    history=load_history()
    # Bind this follow-up to the successful independent source census.
    receipt=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46226617098.json").read_text())
    need(receipt["run"]==46226617098 and receipt["head"]=="04e2b92814af7db23e1e56d4f846749c9f05a4d3" and
         receipt["all_eight_source_derived_candidate_pairs_feasible"] is True and
         receipt["common_public_engine_bits"]==["VERTEXLIGHT_ON"] and
         receipt["original_stage_sharing_verified"] is False,"historical_census")
    prior.prepare(a,out)
    out.update(status="INCONCLUSIVE",phase="projected_source_pairs")
    p=a.draw_private
    rc=json.loads((p/"engine-route-config.json").read_text())
    plan=json.loads(a.plan.read_text())
    tree=authenticated_shader_reader(a.original)(tuple(plan["shader"]))
    parsed=tree["m_ParsedForm"];names=rc["names"];nt=parsed["m_KeywordNames"]
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_platform")
    table=tables[0]
    pairs,orphans,passes,unique=enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program)
    _,stats=keyword_routes(parsed,pairs,orphans,passes)
    for k in ("source_exact_keyword_routes_by_pass","source_keyword_universe_size_by_pass","source_unmatched_vertex_keyword_sets_by_pass"):
        need(stats[k]==history[k],"historical_route_shape")
    need(len(pairs)==33 and len(orphans)==8 and len(unique)==58,"source_population")
    def mask(v):
        bits=orphan.keywords(v,nt)
        need(bits<=set(names),"keyword_universe")
        return sum(1<<i for i,n in enumerate(names) if n in bits)
    bit=1<<names.index("VERTEXLIGHT_ON")
    base={mask(x["vs"]):x for x in pairs if (x["subshader"],x["pass"])==(0,0)}
    need(sorted(base)==rc["paired"] and len(base)==8 and all(not m&bit for m in base),"paired_route_population")
    bodies={};swapped={};ids={};mapping={}
    for item in rc["oracles"]:
        m=item["mask"];raw=(p/item["blob"]).read_bytes()
        need(draw.sha(raw)==item["sha"],"oracle_hash")
        bodies[m]=prior.body_only(witness.shader_body(raw.decode()))
        swapped[m]=bodies[m];ids[m]=[base[m][role]["program_ref"] for role in ("vs","fs")]
    for o in orphans:
        need((o["subshader"],o["pass"],o["stage"])==(0,0,1),"orphan_scope")
        m=mask(o["variant"])
        q=orphan.projection(o,pairs,nt);pair=q["candidate"]
        need(q["kind"]=="unique_one_bit_subset" and q["removed"]=={"VERTEXLIGHT_ON"} and pair is not None,"projection_rule")
        b=mask(pair["fs"])
        need(m==(b|bit) and m not in bodies and b in base and pair==base[b] and b not in mapping.values(),"one_to_one_projection")
        vs=o["variant"]["program_ref"];fs=pair["fs"]["program_ref"]
        verify_varyings(unique[vs]["source_code"],unique[fs]["source_code"])
        with tempfile.TemporaryDirectory(prefix="gt-vertexlight-pair-",dir=a.out.parent) as td:
            folder=Path(td)
            orphan.compile_candidate(folder,o,pair,passes,table,unique)
            bodies[m]=prior.body_only((folder/"combined-explicit-wrapper.txt").read_text())
        # Explicit negative control: paired original VS+same projected FS in
        # the *same* engine keyword context. It is never an admission path.
        swapped[m]=bodies[b];ids[m]=[vs,fs];mapping[m]=b
        out["completed_projected_pairs"]=len(mapping)
    need(sorted(mapping)==rc["orphan"] and set(mapping.values())==set(base),"projection_population")
    vs=sorted({v[0][1] for v in ids.values()});fs=sorted({v[1][1] for v in ids.values()})
    need(8<=len(vs)<=16 and len(fs)==8 and all(v[0][0]==1 and v[1][0]==0 for v in ids.values()),"source_stage_population")
    identity={m:(vs.index(v[0][1])+1,fs.index(v[1][1])+1,m) for m,v in ids.items()}
    need(all(ids[m][1]==ids[b][1] for m,b in mapping.items()),"same_fragment_control")
    out.update(phase="compile_projected_route_tables",source_projected_pairs=8,source_original_pairs=8,
               source_candidate_vertex_programs=len(vs),source_candidate_fragment_programs=len(fs))
    raw=(p/"engine.shader.bytes").read_bytes()
    need(draw.sha(raw)==rc["routed_sha"],"source_envelope_hash")
    raw=raw.decode();old=witness.shader_body(raw)
    normal=witness.once(witness.once(raw,'Shader "Hidden/GTEngineRouted"','Shader "Hidden/GTVertexLightCandidate"'),old,wrapper(names,bodies))
    swap=witness.once(witness.once(raw,'Shader "Hidden/GTEngineRouted"','Shader "Hidden/GTVertexLightSwap"'),old,wrapper(names,swapped))
    meter=witness.shader_clone(normal,"Hidden/GTVertexLightCandidate","Hidden/GTVertexLightMeter",
                               wrapper(names,{m:tagged(body,*identity[m]) for m,body in bodies.items()}))
    keys=[[n for i,n in enumerate(names) if m&(1<<i)] for m in sorted(bodies)]
    for text in (normal,swap,meter):verify_entrypoints(text,p,routes=[keys])
    shaders=[]
    for name,text in (("candidate",normal),("meter",meter),("swapped",swap),("envelope",instance.envelope_shader(p,rc))):
        blob="vertexlight-"+name+".shader.bytes";data=text.encode();prior.put(p/blob,data)
        shaders.append(dict(name=name,blob=blob,sha=draw.sha(data)))
    cfg=dict(run_id=a.run_id,bit=bit,identity=identity,projection=mapping,shaders=shaders,
             source_vs_sha=vs,source_fs_sha=fs)
    prior.put(p/"vertexlight-config.json",json.dumps(cfg,sort_keys=True).encode())
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="complete",compiled_candidate_control_meter_entries=96,
               planned_captures=120,planned_typed_clones=4,original_stage_sharing_verified=False,
               production_admission_blocked=True)

def summarize(captures,identity,projection,bit):
    need(set(captures)==set(SCENARIOS) and all(len(captures[s])==VIEWS for s in SCENARIOS),"capture_population")
    need(bit>0 and bit&(bit-1)==0 and len(projection)==8 and len(identity)==16 and
         set(projection)|set(projection.values())==set(identity) and
         all(m==b|bit and not b&bit and identity[m][1]==identity[b][1] for m,b in projection.items()),"route_identity_table")
    masks={};counts=Counter();cases=[]
    for s in SCENARIOS:
        rows=captures[s];masks[s]=[]
        for row in rows:
            clear=row["clear"];m,mask=instance.marker_mask(row["marker"],clear)
            e,env=instance.marker_mask(row["envelope"],clear)
            matched=m==e=="observed" and mask==env and mask in identity
            counts["independent_marker_agreement"]+=int(matched)
            masks[s].append(mask if matched else None)
            active=s in ("vertex_a","vertex_b")
            bit_ok=matched and bool(mask&bit)==active and (mask in projection)==active
            counts["expected_keyword_context"]+=int(bit_ok)
            tag=transport.tag_result(row["meter-tag"],clear,identity[mask])["status"] if matched else "unmapped"
            counts["matched_source_stage_tags"]+=int(tag=="match")
            counts["normal_meter_exact"]+=int(transport.color_result(row["candidate"],row["meter-normal"])=="exact")
            counts["repeat_exact"]+=int(transport.color_result(row["candidate"],row["repeat"])=="exact")
            counts["visible"]+=int(transport.color_result(row["candidate"],clear)=="color_drift")
            control=transport.color_result(row["candidate"],row["swapped"])
            counts["swap_expected"]+=int(control==("color_drift" if active else "exact"))
            cases.append(dict(scenario=s,marker_agreement=matched,keyword_expected=bit_ok,stage_tag_status=tag,swap_result=control))
    for v in range(VIEWS):
        a,b,c,d=[captures[s][v] for s in ("off","vertex_a","vertex_b","restored")]
        off,on,on2,rest=[masks[s][v] for s in ("off","vertex_a","vertex_b","restored")]
        counts["projected_route_transition"]+=int(on in projection and on==on2 and projection[on]==off==rest)
        counts["light_intensity_response"]+=int(transport.color_result(b["candidate"],c["candidate"])=="color_drift")
        counts["swap_intensity_invariant"]+=int(transport.color_result(b["swapped"],c["swapped"])=="exact")
        counts["restored_color_exact"]+=int(transport.color_result(a["candidate"],d["candidate"])=="exact")
    per_view=("independent_marker_agreement","expected_keyword_context","matched_source_stage_tags","normal_meter_exact","repeat_exact","visible","swap_expected")
    paired=("projected_route_transition","light_intensity_response","swap_intensity_invariant","restored_color_exact")
    ok=all(counts[k]==15 for k in per_view) and all(counts[k]==3 for k in paired)
    return dict(status=STATUS if ok else "INCONCLUSIVE_PROJECTED_VERTEXLIGHT_CANDIDATE",
                counts=dict(counts),observations=cases,projected_candidate_runtime_selection_verified=ok,
                projected_vertexlight_visual_contribution_verified=ok,original_stage_sharing_verified=False,
                original_missing_fragment_program_recovered=False,production_admission_blocked=True,
                original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private;cfg=json.loads((p/"expected.json").read_text())
    rc=json.loads((p/"engine-route-config.json").read_text());vc=json.loads((p/"vertexlight-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==vc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["run_id"]==a.run_id and r["private_log_guard"] and
         r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["color_space"]=="Linear","editor")
    flags=("shader_identity","shader_supported","mesh_identity","mesh_vertex_bytes_match","mesh_index_bytes_match","mesh_descriptor_match",
           "array_identity","array_raw_bytes_match","array_sampler_match","material_shader_identity","reference_controls_expected",
           "all_four_nonnull_type2","all_six_serialized_UV_type2","all_material_YAML_unchanged")
    out["same_export_import_flags"]={k:r.get(k) is True for k in flags}
    need(all(out["same_export_import_flags"].values()) and r["shader_errors"]==0 and
         r["source_asset_identities"]==r["source_asset_bytes_unchanged"]==r["source_asset_meta_bytes_unchanged"]==5 and
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and
         r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_import")
    er=json.loads((p/"vertexlight-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==4 and er["captures"]==120 and
         er["source_keyword_projection_empty"] and er["unchanged_material_keywords"] and er["actual_forward_views"]==15,"editor_controls")
    need(draw.sha((p/"marker.shader.bytes").read_bytes())==rc["marker_sha"],"marker_hash")
    for item in vc["shaders"]:need(draw.sha((p/item["blob"]).read_bytes())==item["sha"],"candidate_hash")
    identity={int(m):v for m,v in vc["identity"].items()};projection={int(m):b for m,b in vc["projection"].items()}
    need(sorted(projection)==rc["orphan"] and sorted(projection.values())==rc["paired"] and vc["bit"]==1<<rc["names"].index("VERTEXLIGHT_ON"),"projection_config")
    captures={}
    for s in SCENARIOS:
        captures[s]=[]
        for v in range(VIEWS):
            row={}
            for k in CAPTURES:row[k]=draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+k+".f32"),prior.SIZE)
            captures[s].append(row)
    out.update(summarize(captures,identity,projection,vc["bit"]));out["phase"]="complete"

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",original_stage_sharing_verified=False,
        production_admission_blocked=True,original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("historical_census","historical_route_shape","source_population","source_platform","keyword_universe",
                      "paired_route_population","oracle_hash","orphan_scope","projection_rule","one_to_one_projection",
                      "projection_population","source_stage_population","same_fragment_control","source_envelope_hash",
                      "route_population","stage_identity","exact_edit_anchor","run_identity","private_guard","editor",
                      "actual_import","editor_controls","marker_hash","candidate_hash","projection_config",
                      "capture_population","route_identity_table","original_921_shaderlab_entrypoint_compile_failed"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_VERTEXLIGHT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2

if __name__=="__main__":raise SystemExit(main())
