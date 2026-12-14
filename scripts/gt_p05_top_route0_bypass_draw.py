#!/usr/bin/env python3
"""One original Mesh view, original/marker/discard bypass; sentinel not drawn.
Host-authenticated diagnostic only; not an Android or game repair.
"""
import argparse,contextlib,json,shutil
from pathlib import Path
from scripts import gt_p05_top_mesh_route_pair_draw as pair
from scripts import gt_p05_top_route0_fragment_discriminator as disc
from scripts import gt_p05_top_mesh_fixed_value_draw as val
mesh,need,BASE=pair.mesh,pair.need,pair.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopRoute0BypassDrawProbe.cs")
PROOF=BASE/"p05-top-route0-fragment-discriminator-actual-49308244310.json"
CONTROLS=("a","vertex-marker","reference-marker")
NAMES=("route0-original","route0-bypass","route0-marker")
PAIRS=CONTROLS+NAMES
ARMS=("clear",)+tuple(k for n in PAIRS for k in (n,n+"2"))
DRAWS=26
FILES=28
FLAGS=("softwareVulkan","linear","identityMatches","meshShapeMatches","nativeForwardBaseVerified",
       "stateForwardBaseVerified","vertexMarkerForwardBaseVerified","referenceMarkerVerified",
       "discardBypassForwardBaseVerified","pinnedStateForwardBaseVerified","forcedRoutesForwardBaseVerified",
       "valueRoutesForwardBaseVerified","complete")

TIMEOUT=BASE/"p05-top-route0-fragment-draw-partial-49310474495.json"

def previous():
    t=json.loads(TIMEOUT.read_text());v=t["editor_phase"];s=t["source_stage"]
    need(t["run"]==49310474495 and t["job"]==151726361817 and t["head"]=="efb50a61e9ac74cdd651c6e8a6ea08ef462809e3"
         and t["conclusion"]=="failure" and t["actual_observed"] and t["artifact_api_and_upload_log_digest_agree"]
         and t["cleanup_pass"] and t["source_stage_pass"] and t["editor_evidence_step_pass"]
         and t["draws_recorded"]==14 and t["draws_expected"]==30 and t["completed_views"]==0
         and v["checkpoint"]==91 and v["current_draw"]==15 and v["request_identity_verified"]
         and not v["complete"] and not t["independent_aggregate_pass"] and t["readback_handoff_blocked"]
         and s["original_vertex_count"]==10648 and s["original_index_count"]==15972
         and s["exact_four_diagnostic_shaders_replayed"] and s["source_mesh_geometry_exact"],"timeout_receipt")
    _,partial,expected=disc.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49308244310 and r["head"]=="8626e152b3ceaa5c16738f03965524054f84eb09"
         and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"]
         and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"preflight_receipt")
    need(q["exact_observed_draw_shader_replay"] and q["all_four_vertex_modules_debug_stripped_equal"]
         and q["prior_partial_run"]==49294297660 and q["prior_fixed_sha256"]==expected["fixed_sha256"]
         and q["prior_marker_sha256"]==expected["marker_sha256"]
         and [x["kind"] for x in q["rows"]]==list(disc.KINDS)
         and [x["kill"] for x in q["rows"]]==[1,0,0,0]
         and [x["image_samples"] for x in q["rows"]]==[7,0,7,7]
         and q["rows"][3]["integer_bit_classification_ops_present"] and not q["unity_executed"],"preflight_scope")
    return q,partial["observed"]["views"][0]

def checked(state,request):
    q,_=previous()
    arms=disc.clones(disc.route_zero(state,request))
    need([mesh.sha(x) for x in arms]==[r["shader_sha256"] for r in q["rows"]],"diagnostic_hashes")
    return arms

def stage(a):
    previous();s=pair.stage(a)
    rq=a.probe/"GTMeshDrawRequest.json";raw=rq.read_bytes()
    need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    need(len(q["files"])==FILES and len(q["forcedPaths"])==len(q["valuePaths"])==2,"prior_stage")
    arms=checked((a.probe/q["statePath"]).read_bytes(),q["nativeRouteRequest"])
    need((a.probe/q["forcedPaths"][0]).read_bytes()==arms[0] and
         (a.probe/q["valuePaths"][0]).read_bytes()==arms[1],"prior_route0_identity")
    old=set(q["forcedPaths"]+q["valuePaths"]);need(len(old)==4 and old<=set(f["path"] for f in q["files"]),"old_clones")
    for rel in old:
        p=a.probe/rel;need(p.is_file() and p.suffix==".shader","clone_path");p.unlink()
    q["files"]=[f for f in q["files"] if f["path"] not in old]
    q["forcedPaths"]=["Assets/GTRoute0Original.shader","Assets/GTRoute0Bypass.shader"]
    q["valuePaths"]=["Assets/GTRoute0Marker.shader","Assets/GTRoute0Sentinel.shader"]
    for rel,data in zip(q["forcedPaths"]+q["valuePaths"],[arms[i] for i in (0,2,1,3)],strict=True):
        p=a.probe/rel;need(not p.exists(),"clone_collision");p.write_bytes(data)
        q["files"].append(dict(path=rel,sha256=mesh.sha(data)))
    need(len(q["files"])==len({f["path"] for f in q["files"]})==FILES,"file_population")
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshRoutePairDrawProbe.cs").unlink()
    shutil.copyfile(EDITOR,a.probe/("Assets/Editor/"+EDITOR.name))
    s.update(status="STAGED_P05_TOP_ROUTE0_BYPASS_DRAW",prior_route0_discriminator_run=49308244310,
             prior_partial_run=49294297660,selected_view_ordinal=0,selected_route_ordinal=0,
             exact_four_diagnostic_shaders_replayed=True,diagnostic_shader_sha256=[mesh.sha(x) for x in arms],
             request_sha256=mesh.sha(raw),readback_arms=list(ARMS),draw_count_expected=DRAWS,
             staged_files_expected=FILES,prior_timeout_run=49310474495,sentinel_shader_staged_not_drawn=True)
    t=json.loads(TIMEOUT.read_text())["source_stage"]
    need(all(s[k]==t[k] for k in ("original_vertex_count","original_index_count","source_submeshes","diagnostic_shader_sha256","selected_view_ordinal","selected_route_ordinal","source_mesh_geometry_exact","same_export_material_and_mesh_trace")),"timeout_source_replay")
    return s

def classify(reads,prior):
    clears=[b["clear"] for b in reads]
    distinct=all(max(abs(clears[0][j+k]-clears[1][j+k]) for k in range(3))>=32 for j in range(0,len(clears[0]),4))
    repeats=all(b[n]==b[n+"2"] for b in reads for n in PAIRS)
    controls=[{n:mesh.split.measure(b[n],b["clear"]) for n in CONTROLS} for b in reads]
    controls_exact=controls==prior["positive_controls"]
    marker=pair.old.classify(reads,"route0-marker",distinct and repeats and controls_exact)
    marker_exact=marker==prior["rows"][0]["marker"]
    valid=distinct and repeats and controls_exact and marker_exact and marker["classification"]=="fixed_vertex_marker_visible"
    original=pair.original_classify(reads,"route0-original","route0-marker",valid)
    original_exact=original==prior["rows"][0]["original"]
    bypass=pair.original_classify(reads,"route0-bypass","route0-marker",valid)
    return dict(backgrounds_distinct=distinct,repeated_readbacks_byte_exact=repeats,
                positive_controls=controls,positive_controls_exact_prior_view=controls_exact,
                marker=marker,marker_exact_prior_view=marker_exact,positive_control_valid=valid,
                original=original,original_exact_prior_view=original_exact,bypass=bypass,
                sentinel_executed=False,
                discard_bypass_new_visible_coverage=valid and original_exact and bypass["coverage_masks_equal"]
                   and all(c["covered"]>=32 and c["magenta"]==0 for c in bypass["counts_by_background"]))

def verify(a):
    p,prior=previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_ROUTE0_BYPASS_DRAW" and s["prior_route0_discriminator_run"]==49308244310
         and s["prior_partial_run"]==49294297660 and s["selected_view_ordinal"]==s["selected_route_ordinal"]==0
         and s["readback_arms"]==list(ARMS) and s["draw_count_expected"]==DRAWS and s["staged_files_expected"]==FILES
         and s["exact_four_diagnostic_shaders_replayed"] and s["prior_timeout_run"]==49310474495
         and s["sentinel_shader_staged_not_drawn"],"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2"
         and all(r[k] is True for k in FLAGS) and r["views"]==1 and r["draws"]==DRAWS
         and r["checkpoint"]==100 and r["currentDraw"]==DRAWS,"editor_receipt")
    need(len(q["files"])==len({f["path"] for f in q["files"]})==FILES and all((a.probe/f["path"]).is_file()
         and mesh.sha((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    arms=checked((a.probe/q["statePath"]).read_bytes(),q["nativeRouteRequest"])
    need([mesh.sha(x) for x in arms]==s["diagnostic_shader_sha256"] and
         len(q["forcedPaths"])==len(q["valuePaths"])==2 and
         all((a.probe/f).read_bytes()==arms[i] for f,i in zip(q["forcedPaths"]+q["valuePaths"],(0,2,1,3),strict=True)),"diagnostic_replay")
    reads=[{k:(a.probe/"ProbeResults"/("view-0-bg%d-%s.rgba"%(b,k))).read_bytes() for k in ARMS} for b in (0,1)]
    need(all(len(x)==mesh.SIZE*mesh.SIZE*4 for b in reads for x in b.values()),"readback_extent")
    view=classify(reads,prior)
    return dict(status="OBSERVED_P05_TOP_ROUTE0_BYPASS_DRAW",source_stage=s,unity_version=r["unityVersion"],
                software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,
                draw_count=DRAWS,completed_views=1,editor_complete=True,background_count=2,view_ordinal=0,route_ordinal=0,
                all_staged_files_unchanged=True,staged_files_compared=FILES,view=view,
                prior_visibility_reproduced=view["positive_control_valid"] and view["original_exact_prior_view"],
                diagnostic_modified_fragment_only=True,sentinel_executed=False,original_unmodified_runtime_values_verified=False,
                fragment_invocation_count_verified=False,actual_runtime_native_route_verified=False,
                original_pc_pixel_equivalence_verified=False,actual_game_visual_repair_verified=False,
                game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();pair.selftest();disc.selftest()
    need(len(ARMS)==len(set(ARMS))==13 and len(ARMS)*2==DRAWS and EDITOR.is_file(),"population")
    total=mesh.SIZE*mesh.SIZE
    c=bytes((12,32,64,255))*total;d=bytes((230,180,110,0))*total
    palette=bytes((255,0,0,255))*2+bytes((0,0,255,255))*2+bytes((0,255,255,255))*2
    for bg in (c,d):
        x=val.palette_map(palette+bg[24:],bg)
        need(x.count("nonfinite")==x.count("finite_zero")==x.count("finite_nonzero")==2
             and x.count("background")==total-6 and x.count("other")==0,"palette_fixture")
        need(val.palette_map(bytes((128,128,128,255))+bg[4:],bg)[0]=="other","palette_negative")
    print("GT_P05_TOP_ROUTE0_BYPASS_DRAW_CONTROLS_PASS")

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
        print("GT_P05_TOP_ROUTE0_BYPASS_DRAW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"preflight_receipt","preflight_scope","diagnostic_hashes","request_sha","prior_stage",
               "prior_route0_identity","old_clones","clone_path","clone_collision","file_population",
               "stage_receipt","editor_receipt","file_drift","diagnostic_replay","readback_extent","paths"}
        print("GT_P05_TOP_ROUTE0_BYPASS_DRAW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
