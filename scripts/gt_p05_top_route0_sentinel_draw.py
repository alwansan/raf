#!/usr/bin/env python3
"""Three distinct backgrounds, exact route0 marker/bypass/sentinel shaders.
Count private rendered pixels; no source payload or original-runtime claim."""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_route0_bypass_draw as old
mesh,need,BASE=old.mesh,old.need,old.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopRoute0SentinelDrawProbe.cs")
PROOF=BASE/"p05-top-route0-bypass-draw-actual-49325199250.json"
PAIRS=("route0-marker","route0-bypass","route0-sentinel")
ARMS=("clear",)+tuple(k for n in PAIRS for k in (n,n+"2"))
DRAWS=21
BACKGROUNDS=3
FILES=old.FILES
def previous():
    old.previous();r=json.loads(PROOF.read_text());q=r["observed"];v=q["view"];s=r["source_stage"];e=r["editor_phase"]
    need(r["run"]==49325199250 and r["head"]=="20b0c98e11a7be6f5c41eceaa854787d0fa96ba0" and r["job"]==151779023400
         and r["conclusion"]=="success" and r["actual_observed"] and r["source_stage_pass"] and r["cleanup_pass"]
         and r["independent_aggregate_pass"] and r["artifact_api_and_upload_log_digest_agree"] and r["diagnostic_gate_pass"]
         and not r["discard_bypass_visible_coverage_gate_pass"] and e["complete"] and e["draws"]==26
         and q["draw_count"]==26 and q["completed_views"]==1 and q["all_staged_files_unchanged"] and q["staged_files_compared"]==28
         and s["original_vertex_count"]==10648 and s["original_index_count"]==15972 and s["source_mesh_geometry_exact"]
         and s["same_export_material_and_mesh_trace"] and s["exact_four_diagnostic_shaders_replayed"]
         and v["repeated_readbacks_byte_exact"] and v["positive_control_valid"] and v["marker_exact_prior_view"] and v["original_exact_prior_view"]
         and [x["covered"] for x in v["bypass"]["counts_by_background"]]==[0,181]
         and [x["marker"] for x in v["marker"]["counts_by_background"]]==[181,181]
         and v["bypass"]["classification"]=="inconclusive_original" and not v["discard_bypass_new_visible_coverage"]
         and not q["sentinel_executed"] and not q["actual_game_visual_repair_verified"],"actual_bypass_receipt")
    return r
def stage(a):
    r=previous()
    with patch.object(old,"EDITOR",EDITOR):s=old.stage(a)
    prior=r["source_stage"]
    keys=("diagnostic_shader_sha256","original_vertex_count","original_index_count","source_submeshes","selected_view_ordinal","selected_route_ordinal","source_mesh_geometry_exact","same_export_material_and_mesh_trace","exact_four_diagnostic_shaders_replayed")
    need(all(s[k]==prior[k] for k in keys),"bypass_source_replay")
    s.update(status="STAGED_P05_TOP_ROUTE0_SENTINEL_DRAW",prior_bypass_draw_run=49325199250,
             readback_arms=list(ARMS),draw_count_expected=DRAWS,background_count=BACKGROUNDS,
             sentinel_shader_staged_not_drawn=False,sentinel_staged_for_execution=True,
             prior_control_geometry_replayed=True,original_shader_body_modified_for_diagnostic_only=True)
    return s
def distinct(clears):
    return all(all(max(abs(a[j+k]-b[j+k]) for k in range(3))>=32 for j in range(0,len(a),4)) for i,a in enumerate(clears) for b in clears[i+1:])
def classify(reads,prior):
    need(len(reads)==3,"background_population")
    clears=[b["clear"] for b in reads]
    distinct_bg=distinct(clears)
    repeats=all(b[n]==b[n+"2"] for b in reads for n in PAIRS)
    mm=[mesh.mask(b["route0-marker"],b["clear"]) for b in reads]
    markers=[mesh.split.measure(b["route0-marker"],b["clear"]) for b in reads]
    marker_equal=mm[0]==mm[1]==mm[2]
    marker_prior=markers[:2]==prior["marker"]["counts_by_background"]
    marker_valid=distinct_bg and repeats and marker_prior and marker_equal and all(x["marker"]==x["covered"]==181 and x["magenta"]==0 for x in markers)
    bypass=old.pair.original_classify(reads[:2],"route0-bypass","route0-marker",marker_valid)
    bypass_prior=bypass==prior["bypass"]
    bcounts=[mesh.split.measure(b["route0-bypass"],b["clear"]) for b in reads]
    bm=[mesh.mask(b["route0-bypass"],b["clear"]) for b in reads]
    union=[any(m[i] for m in bm) for i in range(len(mm[0]))]
    marker_indices=[i for i,hit in enumerate(mm[0]) if hit]
    def pixel(b,n,i):return b[n][4*i:4*i+4]
    # A byte-exact output across distinct backgrounds, even when one arm
    # happens to equal that clear, is evidence of background-independent output.
    same_rgb=sum(all(pixel(b,"route0-bypass",i)[:3]==pixel(reads[0],"route0-bypass",i)[:3] for b in reads[1:]) for i in marker_indices)
    same_rgba=sum(all(pixel(b,"route0-bypass",i)==pixel(reads[0],"route0-bypass",i) for b in reads[1:]) for i in marker_indices)
    clear_match=[sum(pixel(b,"route0-bypass",i)==pixel(b,"clear",i) for i in marker_indices) for b in reads]
    maps=[old.val.palette_map(b["route0-sentinel"],b["clear"]) for b in reads]
    counts=[{k:m.count(k) for k in (*old.val.PALETTE,"other","background")} for m in maps]
    sentinel_same=maps[0]==maps[1]==maps[2]
    sentinel_mask=[k in old.val.PALETTE for k in maps[0]]
    sentinel_count=sum(counts[0][k] for k in old.val.PALETTE)
    sentinel_exact=sentinel_same and sentinel_mask==mm[0] and all(x["other"]==0 for x in counts) and sentinel_count==181
    valid=marker_valid and bypass_prior
    return dict(backgrounds_distinct=distinct_bg,repeated_readbacks_byte_exact=repeats,marker_counts_by_background=markers,
                marker_coverage_masks_equal=marker_equal,marker_exact_prior_two_backgrounds=marker_prior,positive_control_valid=marker_valid,
                prior_bypass_classification_reproduced=bypass_prior,bypass_counts_by_background=bcounts,
                bypass_coverage_union_pixels=sum(union),bypass_union_matches_marker=union==mm[0],
                bypass_marker_pixels=len(marker_indices),bypass_background_independent_rgb_pixels=same_rgb,
                bypass_background_independent_rgba_pixels=same_rgba,bypass_equals_clear_rgba_pixels_by_background=clear_match,
                bypass_background_independent_output_observed=valid and union==mm[0] and same_rgba==len(marker_indices)==181,
                sentinel_counts_by_background=counts,sentinel_classes_equal_across_backgrounds=sentinel_same,
                sentinel_classified_pixels=sentinel_count,sentinel_exact_marker_coverage=sentinel_exact,
                sentinel_classification=("classified_output_observed" if valid and sentinel_exact else "inconclusive"),
                source_unmodified_fragment_values_verified=False)
def verify(a):
    r=previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_ROUTE0_SENTINEL_DRAW" and s["prior_bypass_draw_run"]==49325199250
         and s["selected_view_ordinal"]==s["selected_route_ordinal"]==0 and s["readback_arms"]==list(ARMS)
         and s["draw_count_expected"]==DRAWS and s["background_count"]==BACKGROUNDS and s["staged_files_expected"]==FILES
         and s["sentinel_staged_for_execution"],"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    e=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    need(e["requestSha256"]==s["request_sha256"] and e["unityVersion"]=="2021.3.45f2"
         and all(e[k] is True for k in old.FLAGS) and e["views"]==1 and e["draws"]==DRAWS and e["checkpoint"]==100 and e["currentDraw"]==DRAWS,"editor_receipt")
    need(len(q["files"])==len({f["path"] for f in q["files"]})==FILES and all((a.probe/f["path"]).is_file()
         and mesh.sha((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    arms=old.checked((a.probe/q["statePath"]).read_bytes(),q["nativeRouteRequest"])
    need([mesh.sha(x) for x in arms]==s["diagnostic_shader_sha256"]==r["source_stage"]["diagnostic_shader_sha256"]
         and len(q["forcedPaths"])==len(q["valuePaths"])==2 and all((a.probe/f).read_bytes()==arms[i] for f,i in zip(q["forcedPaths"]+q["valuePaths"],(0,2,1,3),strict=True)),"diagnostic_replay")
    reads=[{k:(a.probe/"ProbeResults"/("view-0-bg%d-%s.rgba"%(b,k))).read_bytes() for k in ARMS} for b in range(BACKGROUNDS)]
    need(all(len(x)==mesh.SIZE*mesh.SIZE*4 for b in reads for x in b.values()),"readback_extent")
    view=classify(reads,r["observed"]["view"])
    return dict(status="OBSERVED_P05_TOP_ROUTE0_SENTINEL_DRAW",source_stage=s,unity_version=e["unityVersion"],
                software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,
                draw_count=DRAWS,completed_views=1,editor_complete=True,background_count=BACKGROUNDS,view_ordinal=0,route_ordinal=0,
                all_staged_files_unchanged=True,staged_files_compared=FILES,view=view,
                prior_visibility_reproduced=view["positive_control_valid"] and view["prior_bypass_classification_reproduced"],
                diagnostic_modified_fragment_only=True,sentinel_executed=True,original_unmodified_runtime_values_verified=False,
                fragment_invocation_count_verified=False,actual_runtime_native_route_verified=False,
                original_pc_pixel_equivalence_verified=False,actual_game_visual_repair_verified=False,
                game_scene=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    previous();old.selftest()
    need(len(ARMS)==len(set(ARMS))==7 and len(ARMS)*BACKGROUNDS==DRAWS and EDITOR.is_file(),"population")
    total=mesh.SIZE*mesh.SIZE
    backgrounds=[bytes(x)*total for x in ((12,32,64,255),(230,180,110,0),(70,140,48,128))]
    need(distinct(backgrounds) and not distinct([backgrounds[0],backgrounds[0],backgrounds[2]]),"distinct_fixture")
    # Use exactly 181 authored foreground pixels and a constant output equal to the first clear.
    # Marker color matches the established diagnostic marker, not original game pixels.
    # Independent palette controls include all three classes and an out-of-palette color.
    palette=bytes((255,0,0,255))*2+bytes((0,0,255,255))*2+bytes((0,255,255,255))*2
    for bg in backgrounds:
        x=old.val.palette_map(palette+bg[24:],bg)
        need(x.count("nonfinite")==x.count("finite_zero")==x.count("finite_nonzero")==2
             and x.count("background")==total-6 and x.count("other")==0,"palette_fixture")
        need(old.val.palette_map(bytes((128,128,128,255))+bg[4:],bg)[0]=="other","palette_negative")
    print("GT_P05_TOP_ROUTE0_SENTINEL_DRAW_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report",
              "candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out","marker-preflight"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-route-pair-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_ROUTE0_SENTINEL_DRAW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"actual_bypass_receipt","bypass_source_replay","background_population","stage_receipt","request_sha","editor_receipt","file_drift","diagnostic_replay","readback_extent","paths"}
        print("GT_P05_TOP_ROUTE0_SENTINEL_DRAW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
