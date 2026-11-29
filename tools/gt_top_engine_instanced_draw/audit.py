"""Actual explicit Unity instanced draws of the selected authentic mesh.
Compare one instance at each of two transforms against a two-instance draw
and reversed order. Keep same source material settings and exact source
route bodies. A command-buffer test is not proof of automatic game batching.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np
from tools.gt_top_engine_route_selfmask import audit as meter
from tools.gt_top_engine_route_instance import audit as context
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_resource_closure import selected_original_draw as draw

STATUS="OBSERVED_ISOLATED_EXPLICIT_INSTANCED_DRAW"
CASES=("left","right","pair","swap")
KINDS=("marker","mask","tag","meter_normal","normal")
VIEWS=3

def need(ok,reason):
    if not ok:raise ValueError(reason)

def stage(a,out):
    # Reuse the actual source/export import and source-bound shader preparation,
    # not the previous 243-capture camera experiment.
    meter.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="instanced_draw_stage")
    p=a.draw_private;rc=json.loads((p/"engine-route-config.json").read_text())
    need(rc["names"].count("INSTANCING_ON")==1,"source_instancing_keyword")
    path=a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs"
    path.write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="instanced_draw_complete",planned_draw_commands=60,
               planned_clear_captures=3,planned_captures=63,selected_submesh_only=True,
               no_previous_camera_experiment_replay=True)

def hit(pixels,clear):
    if pixels is None or clear is None or pixels.shape!=clear.shape or pixels.ndim!=3 or pixels.shape[-1]!=4:return None
    if not np.isfinite(pixels).all() or not np.isfinite(clear).all():return None
    return np.max(np.abs(pixels-clear),axis=-1)>1e-4

def spatial(left,right,pair,swap):
    if any(x is None for x in (left,right,pair,swap)):
        return dict(status="invalid_extent_or_nonfinite")
    if not (left.shape==right.shape==pair.shape==swap.shape):return dict(status="invalid_extent_or_nonfinite")
    u=left|right;overlap=int((left&right).sum())
    nleft,nright,npair,nswap=map(lambda x:int(x.sum()),(left,right,pair,swap))
    if nleft and nright:
        lc=float(np.nonzero(left)[1].mean());rc=float(np.nonzero(right)[1].mean())
        separated=abs(lc-rc)>=left.shape[1]*0.15
    else:separated=False
    union=int(u.sum())
    pair_missing=int((u&~pair).sum());pair_extra=int((pair&~u).sum())
    swap_missing=int((u&~swap).sum());swap_extra=int((swap&~u).sum())
    # Require distinct independent transforms and exact raster coverage, not
    # merely two visible pixels or a color-only match.
    ok=(min(nleft,nright)>=16 and overlap==0 and separated and pair_missing==pair_extra==swap_missing==swap_extra==0)
    return dict(status="exact_union" if ok else "inconclusive_geometry",
                left_pixels=nleft,right_pixels=nright,pair_pixels=npair,swap_pixels=nswap,
                overlap_pixels=overlap,separated_centers=bool(separated),expected_union_pixels=union,
                pair_missing_pixels=pair_missing,pair_extra_pixels=pair_extra,
                swap_missing_pixels=swap_missing,swap_extra_pixels=swap_extra)

def summarize(views,rc,wc):
    names=rc["names"];ids={r["mask"]:(r["vertex"],r["fragment"],r["mask"]) for r in wc["items"]}
    need(len(names)==len(set(names))==5 and names.count("INSTANCING_ON")==1 and sorted(ids)==rc["paired"]
         and len(ids)==8,"source_route_table")
    bit=1<<names.index("INSTANCING_ON")
    need(len(views)==VIEWS,"view_population")
    observations=[];counts=Counter()
    for row in views:
        clear=row["clear"];cases=row["cases"]
        need(set(cases)==set(CASES),"case_population")
        per_case=[]
        for case in CASES:
            c=cases[case]
            mk_status,mk=context.marker_mask(c["marker"],clear)
            mask_status,vs,fs,b=meter.decode_mask(c["mask"],clear,ids)
            tag_status,t,_=meter.decode_tag(c["tag"],clear,c["meter_normal"],ids)
            known=mk_status=="observed" and mk in ids and bool(mk&bit)
            matched=known and mask_status=="known_branch" and tag_status=="known_pair" and mk==vs==fs==b==t
            normal=transport.color_result(c["meter_normal"],c["normal"])
            visible=transport.color_result(c["normal"],clear)=="color_drift"
            counts["marker_instanced_paired"]+=int(known);counts["matched_original_stage_ids"]+=int(matched)
            counts["normal_color_exact"]+=int(normal=="exact");counts["visible_normal"]+=int(visible)
            per_case.append(dict(case=case,marker_status=mk_status,marker_instanced_paired=bool(known),
                 derived_mask_status=mask_status,derived_tag_status=tag_status,stage_ids_match_marker=bool(matched),
                 normal_color=normal,visible_normal=visible))
        geo={k:spatial(*(hit(cases[c][k],clear) for c in CASES)) for k in ("marker","tag","mask","normal")}
        for k,v in geo.items():counts[k+"_exact_union_views"]+=int(v["status"]=="exact_union")
        # Positive independent control must itself resolve two transforms.
        # If it fails, do not diagnose the source shader from this harness.
        marker_ok=geo["marker"]["status"]=="exact_union"
        derived_ok=all(geo[k]["status"]=="exact_union" for k in ("tag","mask","normal"))
        pair_order=transport.color_result(cases["pair"]["normal"],cases["swap"]["normal"])
        counts["normal_pair_order_exact_views"]+=int(pair_order=="exact")
        observations.append(dict(cases=per_case,geometry=geo,positive_control_geometry_valid=marker_ok,
                                 derived_geometry_valid=derived_ok,normal_pair_order=pair_order))
    calibrated=counts["marker_exact_union_views"]==VIEWS and counts["marker_instanced_paired"]==12
    ok=calibrated and counts["matched_original_stage_ids"]==12 and counts["normal_color_exact"]==12 and counts["visible_normal"]==12 and all(
        counts[k+"_exact_union_views"]==VIEWS for k in ("tag","mask","normal")) and counts["normal_pair_order_exact_views"]==VIEWS
    return dict(status=STATUS if ok else "INCONCLUSIVE_EXPLICIT_INSTANCED_DRAW",
                counts=dict(counts),observations=observations,positive_control_calibrated=calibrated,
                explicit_two_instance_transform_parity_verified=ok,selected_submesh_only=True,
                automatic_game_batching_verified=False,original_game_runtime_verified=False,
                white_mesh_repair_verified=False,previous_color_uniqueness_verified=False,
                production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());rc=json.loads((p/"engine-route-config.json").read_text())
    wc=json.loads((p/"engine-witness-config.json").read_text());mc=json.loads((p/"engine-selfmask-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and
         cfg["run_id"]==rc["run_id"]==wc["run_id"]==mc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["run_id"]==a.run_id and r["private_log_guard"] and
         r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["color_space"]=="Linear","editor")
    flags=("shader_identity","shader_supported","mesh_identity","mesh_vertex_bytes_match","mesh_index_bytes_match",
           "mesh_descriptor_match","array_identity","array_raw_bytes_match","array_sampler_match","material_shader_identity",
           "reference_controls_expected","all_four_nonnull_type2","all_six_serialized_UV_type2","all_material_YAML_unchanged")
    out["same_export_import_flags"]={k:r.get(k) is True for k in flags}
    need(all(out["same_export_import_flags"].values()) and r["shader_errors"]==0 and
         r["source_asset_identities"]==r["source_asset_bytes_unchanged"]==r["source_asset_meta_bytes_unchanged"]==5 and
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and
         r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_import")
    er=json.loads((p/"engine-instanced-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==2 and
         er["captures"]==63 and er["draw_commands"]==60 and er["two_instance_commands"]==30 and
         er["source_instancing"] and er["supports_instancing"] and er["unchanged_material_keywords"] and
         er["settings_restored"] and er["selected_submesh"]==0 and er["mesh_submeshes"]>=1,"instanced_editor_controls")
    for role in ("vs","fs"):
        field="source_"+role+"_sha";ids=sorted({i[field] for i in wc["items"]})
        need(len(ids)==8 and all(re.fullmatch(r"[0-9a-f]{64}",x) for x in ids),"source_stage_hashes")
        key="vertex" if role=="vs" else "fragment"
        need(all(i[key]==ids.index(i[field])+1 for i in wc["items"]),"source_stage_id_binding")
    for i in rc["oracles"]:need(draw.sha((p/i["blob"]).read_bytes())==i["sha"],"oracle_hash")
    for file,sha in (("engine.shader.bytes",rc["routed_sha"]),("marker.shader.bytes",rc["marker_sha"]),
                     ("engine-selfmask.shader.bytes",mc["sha"])):
        need(draw.sha((p/file).read_bytes())==sha,"shader_hash")
    need((p/"engine-selfmask.shader.bytes").read_bytes()==meter.meter_shader(p,rc,wc).encode(),"shader_reconstruction")
    out["phase"]="readback";views=[];invalid=Counter()
    for v in range(VIEWS):
        def read(n):
            try:return draw.read_provider_pixels(p/("batch-"+str(v)+"-"+n+".f32"),prior.SIZE)
            except (ValueError,OSError):invalid[n.split("-")[-1]]+=1;return None
        views.append(dict(clear=read("clear"),cases={c:{k:read(c+"-"+k) for k in KINDS} for c in CASES}))
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(views,rc,wc));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",explicit_two_instance_transform_parity_verified=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",original_game_runtime_verified=False,
                              white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("source_instancing_keyword","source_route_table","view_population","case_population",
            "run_identity","private_guard","editor","actual_import","instanced_editor_controls",
            "source_stage_hashes","source_stage_id_binding","oracle_hash","shader_hash","shader_reconstruction"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_INSTANCED_DRAW "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
