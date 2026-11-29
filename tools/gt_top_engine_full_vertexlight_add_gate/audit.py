"""Actual ForwardAdd source-route knockout on the complete projected candidate.

Keep the authenticated 41-route shader and all serialized render states.
A reversible fragment-entry gate for each of 13 original Add routes must
remove only its own actual contribution. Separate neutral marker and source
stage-ID readback calibrate route selection. Private diagnostics only.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from tools.gt_top_engine_full_candidate import audit as full
from tools.gt_top_engine_full_vertexlight import audit as projected
from tools.gt_top_engine_full_vertexlight_causal import audit as causal
from tools.gt_top_engine_forwardadd import audit as add
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_resource_closure import selected_original_draw as draw
from scripts.gt_original_921_shaderlab import verify_entrypoints
from scripts.gt_resource_register_contract import mask_noncode

STATUS="OBSERVED_ISOLATED_PROJECTED_FULL_FORWARDADD_ROUTE_GATE"
SCENARIOS=("baseline","vertex","point","spot","restored")
VIEWS=3
ROUTES=tuple(range(1,14))
KINDS=("clear","full","noadd","marker","tag","meter")+tuple("meter-"+str(i) for i in ROUTES)+("meter-repeat",)
need=add.need

def split_source_wrapper(wrapper,row):
    names=sorted(x["name"] for x in row["keyword_universe"])
    keys=sorted(tuple(sorted(x["enabled"])) for x in row["routes"])
    need(len(names)==len(set(names))==9 and len(keys)==len(set(keys))==13,"add_route_population")
    anchors=[("#if " if i==0 else "#elif ")+prior.condition(names,sum(1<<j for j,n in enumerate(names) if n in key))+"\n"
             for i,key in enumerate(keys)]
    need(all(wrapper.count(x)==1 for x in anchors),"add_route_anchors")
    positions=[wrapper.index(x) for x in anchors]
    need(positions==sorted(positions) and wrapper.count("\n"+full.FALLTHROUGH)==1,"add_route_anchors")
    end=wrapper.index("\n"+full.FALLTHROUGH)
    need(end>positions[-1],"add_route_anchors")
    bodies={key:wrapper[positions[i]+len(anchors[i]):positions[i+1]-1 if i+1<len(keys) else end]
            for i,key in enumerate(keys)}
    need(full.route_body(row,bodies,1)==wrapper,"add_route_roundtrip")
    return names,keys,bodies

def gate(body,index):
    need(index in ROUTES and witness.MODE not in body,"add_gate_identity")
    entries=list(re.finditer(r"\b[A-Za-z_]\w*\s+gt_fs_main\s*\([^;{}]*\)\s*(?::\s*[A-Za-z_]\w*)?\s*\{",mask_noncode(body)))
    need(len(entries)==1,"add_fragment_entry")
    pos=entries[0].end()
    decl="float "+witness.MODE+";\n"
    insert="\nif ("+witness.MODE+" == "+str(index)+".0) clip(-1.0);\n"
    tagged=decl+body[:pos]+insert+body[pos:]
    need(tagged[len(decl):len(decl)+pos]+tagged[len(decl)+pos+len(insert):]==body,"add_gate_inverse")
    return tagged

def stage(a,out):
    from scripts.gt_original_921_all_variants import authenticated_shader_reader,enumerate_all
    from scripts.gt_original_921_keyword_routes import keyword_routes
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
    prior_receipt=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46234668472.json").read_text())
    need(prior_receipt["run"]==46234668472 and prior_receipt["head"]=="e6f36857fff0307c57947820d3a387400c9b95f9" and
         prior_receipt["status"]==causal.STATUS and prior_receipt["counts"]["fixed_pair_cross_context_exact"]==18 and
         prior_receipt["context_matched_vertex_contribution_verified"] is True and
         prior_receipt["forwardadd_stage_identity_verified"] is False and prior_receipt["isolated_full_projected_vertexlight_verified"] is False,
         "causal_receipt")
    # Reuse the exact proven 41-route construction, not the older 33-route
    # candidate. No changes to previously verified preparation or evidence.
    projected.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="authenticate_add_routes")
    p=a.draw_private;fc=json.loads((p/"full-candidate-config.json").read_text())
    need(fc["route_counts"]==[16,13,8,4],"projected_full_population")
    raw=(p/fc["shader_blob"]).read_bytes();need(draw.sha(raw)==fc["sha"],"full_candidate_hash")
    shader=raw.decode();wrappers=add.blocks(shader)
    plan=json.loads(a.plan.read_text())
    tree=authenticated_shader_reader(a.original)(tuple(plan["shader"]))
    parsed=tree["m_ParsedForm"]
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_platform")
    pairs,orphans,passes,unique=enumerate_all(parsed,tables[0],variants=stage_variants,permutation=variant_key,linker=linked_program)
    packet,_=keyword_routes(parsed,pairs,orphans,passes)
    need(len(pairs)==33 and len(orphans)==8 and len(unique)==58 and len(packet)==4 and
         (packet[1]["subshader"],packet[1]["pass"])==(0,1),"source_population")
    row=packet[1]
    names,keys,bodies=split_source_wrapper(wrappers[1],row)
    need(set(keys)=={tuple(sorted(k)) for k in fc["all_source_keyword_routes"][1]},"source_route_identity")
    by_key={tuple(sorted(r["enabled"])):r for r in row["routes"]}
    vs=sorted({r["vs"][1] for r in row["routes"]});fs=sorted({r["fs"][1] for r in row["routes"]})
    need(len(vs)==7 and len(fs)==13,"source_stage_population")
    items=[];tags={};gates={}
    for i,key in enumerate(keys,1):
        r=by_key[key];m=sum(1<<j for j,n in enumerate(names) if n in key)
        need(r["vs"][0]==1 and r["fs"][0]==0,"source_stage_role")
        v=vs.index(r["vs"][1])+1;f=fs.index(r["fs"][1])+1
        tags[key]=add.instrument(bodies[key],v,f,m);gates[key]=gate(bodies[key],i)
        items.append(dict(index=i,mask=m,vertex=v,fragment=f,source_vs_sha=r["vs"][1],source_fs_sha=r["fs"][1]))
    tag=full.route_body(row,tags,1)
    tag=witness.once(tag,full.FALLTHROUGH,"#else\n"+add.marker_program(names,True)+"#endif")
    meter=full.route_body(row,gates,1)
    prefix="HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
    mark=prefix+full.PRAGMAS[1]+"\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"+add.marker_program(names)+"ENDHLSL"
    state=full.exact_state(passes[1],1);neutral=add.neutral(state)
    def diagnostic(wrapper,label):
        x=witness.once(shader,wrappers[0],add.discard(wrappers[0],0))
        x=witness.once(x,"Pass {\n"+state+"\n"+wrappers[1],"Pass {\n"+neutral+"\n"+wrapper)
        return add.clone_name(x,parsed,label)
    # Exact no-add clone already produced by the authenticated projected
    # stage, including all 16 Base routes. Verify inverse of its one edit.
    old_noadd=next(x for x in fc["projected_variants"] if x["name"]=="noadd")
    noadd_bytes=(p/old_noadd["blob"]).read_bytes();need(draw.sha(noadd_bytes)==old_noadd["sha"],"diagnostic_shader_hash")
    noadd=noadd_bytes.decode()
    original_name="Shader "+draw.quoted(parsed["m_Name"])
    need(witness.once(witness.once(noadd,'Shader "Hidden/GTFullProjectedNoAdd"',original_name),
        projected.NO_ADD,wrappers[1])==shader,"noadd_inverse")
    meter_shader=add.clone_name(witness.once(shader,wrappers[1],meter),parsed,"ProjectedGate")
    prop="Properties {\n"+witness.MODE+' ("GT add gate mode", Float) = 0'
    meter_shader=witness.once(meter_shader,"Properties {",prop)
    need(witness.once(witness.once(witness.once(meter_shader,prop,"Properties {"),
        'Shader "Hidden/GTAddProjectedGate"',original_name),meter,wrappers[1])==shader,"meter_inverse")
    verify_entrypoints(tag,p,routes=[fc["all_source_keyword_routes"][1]])
    verify_entrypoints(meter,p,routes=[fc["all_source_keyword_routes"][1]])
    shaders=[old_noadd]
    for name,text in (("marker",diagnostic(mark,"ProjectedMarker")),("tag",diagnostic(tag,"ProjectedTag")),("meter",meter_shader)):
        blob="projected-add-"+name+".shader.bytes";data=text.encode();prior.put(p/blob,data)
        shaders.append(dict(name=name,blob=blob,sha=draw.sha(data)))
    cfg=dict(run_id=a.run_id,source_sha=fc["sha"],names=names,items=items,shaders=shaders,
        source_route_count=13,distinct_vs=len(vs),distinct_fs=len(fs))
    prior.put(p/"forwardadd-config.json",json.dumps(cfg,sort_keys=True).encode())
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="projected_add_gate_complete",source_add_pairs=13,
        add_tag_entrypoints_compiled=26,add_gate_entrypoints_compiled=26,source_add_unique_vs=len(vs),source_add_unique_fs=len(fs),
        exact_full_candidate_unchanged=True,original_pass_envelope_unchanged=True,planned_captures=300,planned_typed_clones=4,
        previous_failed_gate_preserved=True,production_admission_blocked=True)

def summarize(rows,cfg):
    need(len(cfg["names"])==len(set(cfg["names"]))==9 and len(cfg["items"])==13 and
         [r["index"] for r in cfg["items"]]==list(ROUTES),"route_table")
    ids={r["mask"]:(r["vertex"],r["fragment"],r["mask"],r["index"]) for r in cfg["items"]}
    need(len(ids)==13 and all(0<=m<512 for m in ids),"route_table")
    need([(r["scenario"],r["view"]) for r in rows]==[(s,v) for s in SCENARIOS for v in range(VIEWS)],"capture_population")
    counts=Counter();obs=[];baseline={};observed={}
    for row in rows:
        s=row["scenario"];v=row["view"]
        active=s in ("point","spot")
        m,mk=add.sample(row["marker"],row["clear"]);t,tg=add.sample(row["tag"],row["clear"])
        color=transport.color_result(row["full"],row["noadd"])
        visible=all(transport.color_result(row[k],row["clear"])=="color_drift" for k in ("full","noadd"))
        normal=transport.color_result(row["full"],row["meter"])=="exact"
        repeat=transport.color_result(row["meter"],row["meter-repeat"])=="exact"
        removed=[];unchanged=[];other=[]
        for i in ROUTES:
            image=row["meter-"+str(i)]
            if color=="color_drift" and transport.color_result(image,row["noadd"])=="exact":removed.append(i)
            elif transport.color_result(image,row["full"])=="exact":unchanged.append(i)
            else:other.append(i)
        known=m=="observed" and mk[0]==mk[1] and mk[0] in ids
        light_kind=known and mk[2]==(1 if s=="point" else 2)
        tag_ok=known and t=="observed" and tg==ids[mk[0]][:3]
        selected=ids[mk[0]][3] if tag_ok else None
        matched=bool(active and light_kind and tag_ok and len(removed)==1 and removed[0]==selected and len(unchanged)==12 and not other)
        counts["normal_exact"]+=int(normal);counts["repeat_exact"]+=int(repeat);counts["visible"]+=int(visible)
        if active:
            counts["active_marker_tag_match"]+=int(light_kind and tag_ok)
            counts["active_gate_matches_marker"]+=int(matched)
            counts["active_contribution"]+=int(color=="color_drift")
            observed.setdefault(s,[]).append(selected if matched else None)
        else:
            counts["inactive_all_gates_exact"]+=int(color=="exact" and len(unchanged)==13 and not removed and not other and m==t=="invisible")
        if s=="baseline":baseline[v]=row
        if s=="restored":counts["restored_exact"]+=int(all(transport.color_result(row[k],baseline[v][k])=="exact" for k in KINDS))
        obs.append(dict(scenario=s,view=v,marker_status=m,stage_tag_status=t,stage_identity_match=bool(tag_ok),
            full_vs_noadd=color,meter_normal_exact=normal,meter_repeat_exact=repeat,
            gate_removes_exact_noadd=len(removed),gate_unchanged=len(unchanged),gate_unresolved=len(other),gate_matches_marker=matched))
    stable=set(observed)=={"point","spot"} and all(None not in x and len(set(x))==1 for x in observed.values())
    distinct=stable and observed["point"][0]!=observed["spot"][0]
    ok=(all(counts[k]==15 for k in ("normal_exact","repeat_exact","visible")) and
        all(counts[k]==6 for k in ("active_marker_tag_match","active_gate_matches_marker","active_contribution")) and
        counts["inactive_all_gates_exact"]==9 and counts["restored_exact"]==3 and distinct)
    return dict(status=STATUS if ok else "INCONCLUSIVE_PROJECTED_FULL_FORWARDADD_ROUTE_GATE",
        counts=dict(counts),observations=obs,point_spot_distinct_source_routes=bool(distinct),
        forwardadd_stage_identity_verified=ok,forwardadd_color_contribution_verified_in_selected_contexts=ok,
        previous_failed_gate_preserved=True,isolated_full_projected_vertexlight_verified=False,
        original_stage_sharing_verified=False,original_game_runtime_verified=False,white_mesh_repair_verified=False,
        production_admission_blocked=True,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());fc=json.loads((p/"full-candidate-config.json").read_text())
    ac=json.loads((p/"forwardadd-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==fc["run_id"]==ac["run_id"]==a.run_id,"run_identity")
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
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_full_import")
    er=json.loads((p/"forwardadd-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["captures"]==300 and er["typed_clones"]==4 and er["actual_forward_views"]==15 and er["shader_errors"]==0 and er["source_instancing"] and
         er["unchanged_material_keywords"] and er["source_guid_identity"] and er["source_material_unchanged"],"editor_controls")
    need(draw.sha((p/fc["shader_blob"]).read_bytes())==fc["sha"]==ac["source_sha"],"full_candidate_hash")
    for row in ac["shaders"]:need(draw.sha((p/row["blob"]).read_bytes())==row["sha"],"diagnostic_shader_hash")
    for role in ("vs","fs"):
        key="vertex" if role=="vs" else "fragment";field="source_"+role+"_sha"
        ids=sorted({x[field] for x in ac["items"]})
        need(len(ids)==ac["distinct_"+role] and all(re.fullmatch(r"[0-9a-f]{64}",x) for x in ids) and all(x[key]==ids.index(x[field])+1 for x in ac["items"]),"source_stage_id_binding")
    need(fc["route_counts"]==[16,13,8,4] and [r["index"] for r in ac["items"]]==list(ROUTES),"projected_full_population")
    expected={sum(1<<i for i,n in enumerate(ac["names"]) if n in k) for k in fc["all_source_keyword_routes"][1]}
    need(len(expected)==13 and expected=={x["mask"] for x in ac["items"]},"source_route_identity")
    rows=[];invalid=Counter()
    for s in SCENARIOS:
        for v in range(VIEWS):
            def read(n):
                try:return draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[n]+=1;return None
            rows.append(dict(scenario=s,view=v,**{k:read(k) for k in KINDS}))
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(rows,ac));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",forwardadd_stage_identity_verified=False,forwardadd_color_contribution_verified_in_selected_contexts=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("four_pass_blocks","discard_wrapper_shape","add_keyword_universe","tag_ids","add_fragment_input","add_varying_slot","add_single_target",
                      "tag_edit_overlap","tag_inverse","tag_body_reversible","neutral_state_shape","full_candidate_hash","add_route_population","source_stage_role",
                      "add_route_collision","route_table","capture_population","run_identity","private_guard","editor","actual_full_import","editor_controls",
                      "diagnostic_shader_hash","source_stage_id_binding","source_route_identity","exact_edit_anchor","original_921_shaderlab_entrypoint_compile_failed",
                      "causal_receipt","projected_full_population","source_platform","source_population","add_route_anchors","add_route_roundtrip",
                      "add_gate_identity","add_fragment_entry","add_gate_inverse","source_stage_population","noadd_inverse","meter_inverse"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_FULL_VERTEXLIGHT_ADD_GATE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
