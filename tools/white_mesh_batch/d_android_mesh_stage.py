"""Stage exact four original single-material Mesh objects for future Android draw.
Run only in a future authenticated D job while originals/export still exist.
No original files or identifiers are published. No renderer draw here.
"""
import argparse,contextlib,json
from collections import defaultdict
from pathlib import Path
from tools.white_mesh_batch import active_scene_five_materials as d
from tools.white_mesh_batch import d_single_draw as prior
from tools.white_mesh_batch.d_android_mesh_contract import select_cases,descriptor,serialized_descriptor,layout_diagnosis,RUNTIME_LAYOUT_LIMITS,readability
from tools.white_mesh_batch.d_android_mesh_export_readability import exact_export_observation
from tools.white_mesh_batch.d_android_mesh_bundle_contract import layout_history,original_runtime_history,latest_mesh_history,authored_flag_history
old,probe,graph,bundle,need=d.old,d.probe,d.graph,d.bundle,d.need
PRE="PREPARED_WM01_ANDROID_SINGLE_MESH_STAGE"
SAFE={"mesh_readability_schema","mesh_authored_flag_history","mesh_actual_drift_history","mesh_authored_runtime_history","mesh_serialized_channel_shape","mesh_original_runtime_history","mesh_bundle_layout_history","mesh_case_population","mesh_case_identity","mesh_source_identity","mesh_descriptor_drift","mesh_buffer_extent","mesh_channel_layout","mesh_channel_overlap","mesh_single_material_scope","mesh_stage_commitment","mesh_stage_export_join","mesh_stage_geometry","mesh_stage_inventory","mesh_stage_population"}|prior.SAFE
def stage(a,out):
    layout_history();original_runtime_history();latest_mesh_history();authored_flag_history()
    out["phase"]="mesh_stage_commitment"
    plan=old.load(a.plan_private/"d-plan.json");cfg=old.load(a.native_private/"input.json")
    receipt=old.load(a.D_receipt);commit=old.load(a.bundle_private/"wm01-D-stage.json")
    need(plan["run_id"]==cfg["run_id"]==commit["run_id"]==a.run_id and receipt["status"]==d.CHECKED
         and receipt["D_full_asset_and_fanout_rollback_exact"] is True and receipt["D_all_selected_ordered_renderer_material_edges_exact"] is True
         and receipt["D_source_bytes_reverified"] is True and receipt["D_large_scene_bytes_exact_through_full_ABA"] is True
         and receipt["D_selected_graph_counts"]=={"source_export_active_graph_exact":5}
         and cfg["D_report_sha"]==commit["report_sha"]==bundle.digest(bundle.packed(receipt)) and commit["shader_sha"]==plan["candidate_sha"]==cfg["shader"]["sha256"]
         and len(cfg["materials"])==5 and not a.private.exists(),"mesh_stage_commitment")
    out["phase"]="mesh_stage_case_selection"
    cases=select_cases(plan["materials"],plan["selected"])
    src=d.candidate.Frozen(a);inv=d.large.stage_inventory(a,src);before=d.batch.inventory.inventory(a.project)
    need(inv==dict(plan["before"],**plan["additions"]),"mesh_stage_inventory")
    out["phase"]="mesh_stage_trace_join"
    w,_,_,_=d.large.indexes(a);trace=old.load(a.renderer_trace)
    need(w["export_instance"]==trace["export_instance"]!=plan["c_instance"],"mesh_stage_export_join")
    shader=tuple(plan["shader"]);rkeys=set();mkeys={(48,*shader)}
    for c in cases:
        q=c["source"];rkeys.update(((23,q["scene"],q["renderer"]),(33,q["scene"],q["filter"]),(43,*c["mesh"])))
        mkeys.add((21,*c["material"]))
    rt=d.selected_trace(trace,rkeys,w1=False,out=out,label="android_mesh_renderer_trace")
    mt=d.selected_trace(w,mkeys,w1=True,out=out,label="android_mesh_material_trace")
    # Fanout preflight covers the entire selected D set, including its unique
    # large scene; supply all selected renderers for the admitted reader.
    fullkeys=set(rkeys)
    for q in plan["selected"]:
        fullkeys.update(((23,q["scene"],q["renderer"]),(33,q["scene"],q["filter"]),(43,*q["mesh"])))
    fullrt=d.selected_trace(trace,fullkeys,w1=False,out=out,label="android_mesh_full_trace")
    read=d.admitted_scene_reader(a,out,fullrt,d.fanout_preflight(a,out))
    # Resolve all required exported documents once, not once per case.
    wanted=defaultdict(set)
    joins=[]
    for c in cases:
        q=c["source"];i=c["material_ordinal"]
        rk=rt[(23,q["scene"],q["renderer"])];fk=rt[(33,q["scene"],q["filter"])];xk=rt[(43,*c["mesh"])]
        mk=mt[(21,*c["material"])];sk=mt[(48,*shader)]
        for g,k in (rk,fk,xk,mk):wanted[g].add(k)
        joins.append((c,rk,fk,xk,mk,sk))
    out["phase"]="mesh_stage_document_read"
    docs=graph.actual_docs(a.project,wanted,scene_snapshot=read)
    ix=probe.file_index(a.project,{xk[0] for _,_,_,xk,_,_ in joins})
    source_by_export={mt[(21,*c["material"])]:c["material"] for c in cases}
    a.private.mkdir(mode=0o700)
    rows=[];observations=[];out["layout_observations"]=observations
    for c,rk,fk,xk,mk,sk in joins:
        out.update(phase="mesh_stage_source_graph",material_ordinal=c["material_ordinal"],completed_meshes=len(rows))
        q=c["source"];i=c["material_ordinal"];refs=d.source_graph(src,q)
        b=cfg["materials"][i]["material"]
        need((b["guid"],b["file_id"])==mk and (cfg["shader"]["guid"],cfg["shader"]["file_id"])==sk,"mesh_stage_export_join")
        need(all(k in docs and docs[k][0]==cl for k,cl in ((rk,23),(fk,33),(xk,43),(mk,21))),"mesh_stage_export_join")
        rd,fd,md=[docs[k][1] for k in (rk,fk,mk)]
        graph.check_links(rd,fd,md,rk[0],fk[0],mk,sk,xk)
        owner=graph.actual_key(rd["m_GameObject"],rk[0])
        need(owner==graph.actual_key(fd["m_GameObject"],fk[0]) and rk[0]==fk[0]==owner[0] and d.scene_enabled(rd["m_Enabled"]),"mesh_stage_export_join")
        path=ix[xk[0]][0]
        need(path.suffix==".asset","mesh_stage_export_join")
        out["phase"]="mesh_stage_geometry"
        source_tree=src.obj(c["mesh"],"Mesh").read_typetree()
        geo=d.geo.source_geometry(source_tree,a.original/"Raft_Data",src.records,set())
        out["phase"]="mesh_stage_readability"
        source_readable=readability(source_tree)
        # graph.actual_docs returns (43,None) for Mesh43, by design.
        # Parse the same exact single-document YAML used by export_geometry.
        exported,export_readable=exact_export_observation(path,xk[1])
        out["phase"]="mesh_stage_geometry_compare"
        diff,_=d.geo.compare_geometry(geo,exported)
        need(not diff and len(geo)==10,"mesh_stage_geometry")
        actual_edges=[graph.actual_key(p,rk[0]) for p in rd["m_Materials"]]
        need(all(x in source_by_export for x in actual_edges),"mesh_stage_export_join")
        export_refs=[source_by_export[x] for x in actual_edges]
        out["phase"]="mesh_stage_descriptor"
        serialized=serialized_descriptor(geo,exported,refs,export_refs,q["material_slot"])
        spec=None;limit=None
        try:spec=descriptor(geo,exported,refs,export_refs,q["material_slot"])
        except ValueError as e:
            if str(e) not in RUNTIME_LAYOUT_LIMITS:raise
            limit=str(e)
        observations.append(dict(material_ordinal=i,source_export_exact=True,serialized_descriptor_exact=True,
            runtime_single_stream_eligible=spec is not None,runtime_layout_limit=limit,source_readable=source_readable,export_readable=export_readable,**layout_diagnosis(serialized)))
        # Source mesh is copied verbatim, with its exact meta and fileID.
        # Renderer/world context remains private; this is not scene recreation.
        label=f"mesh{i}"
        mesh=prior.draw.private_blob(a.private,path,f"Assets/WM01Mesh/{label}.asset",xk[0],xk[1],label,64*1024**2)
        rows.append(dict(material_ordinal=i,mesh=mesh,serialized_descriptor=serialized,descriptor=spec,runtime_layout_limit=limit,source_readable=source_readable,export_readable=export_readable))
    need(len(rows)==4 and len({x["mesh"]["guid"] for x in rows})==4,"mesh_stage_population")
    need(d.batch.inventory.inventory(a.project)==before and d.large.stage_inventory(a,src)==inv,"mesh_stage_inventory")
    (a.private/"meshes.json").write_bytes(bundle.packed(dict(run_id=a.run_id,D_report_sha=commit["report_sha"],candidate_sha=commit["shader_sha"],rows=rows)))
    out.update(completed_meshes=len(rows),status=PRE,phase="complete",single_material_meshes=4,source_export_geometry_fields_exact=40,runtime_single_stream_eligible=sum(x["descriptor"] is not None for x in rows),runtime_single_stream_deferred=sum(x["descriptor"] is None for x in rows),ordered_material_edges_exact=4,multi_material_mesh_deferred=1,source_and_export_unchanged=True)
def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan-private","native-private","bundle-private","D-receipt","private","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_payload_exported=False,original_game_runtime_verified=False,android_draw_verified=False,XAPK=False)
    try:
        with (a.out.parent/"wm01-android-mesh-stage-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):stage(a,out)
    except Exception as e:out.update(failure_reason=str(e) if str(e) in SAFE else "private_failure",failure_type=type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_ANDROID_SINGLE_MESH_STAGE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PRE else 2
if __name__=="__main__":raise SystemExit(main())
