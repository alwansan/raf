#!/usr/bin/env python3
"""Original Mesh bounded first new-route shard: fixed shader versus constant marker.
Same diagnostic state, camera and lighting; not actual game or Android pixels."""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from scripts import gt_p05_top_mesh_fixed_route_marker_draw as old
from scripts import gt_p05_top_vertex_position_audit as pos
from scripts import gt_p05_top_mesh_route_sweep_draw as full
from scripts.restore_builtin_shaders import exported_shader_identity
mesh=old.mesh
need=old.need
BASE=old.BASE
MARKER_PROOF=BASE/"p05-top-mesh-fixed-route-marker-draw-actual-49226461168.json"
UNITY_PROOF=BASE/"p05-top-vertex-unity-descriptor-audit-actual-49234756732.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshRoutePairDrawProbe.cs")
SPECS=[(i,False) for i in (0,1)]
LABELS=["r%02d%s"%(i,"b" if p else "a") for i,p in SPECS]
CONTROLS=("a","vertex-marker","reference-marker")
FIXED=tuple("fixed-"+x for x in LABELS)
MARKERS=tuple("marker-"+x for x in LABELS)
PAIRS=CONTROLS+FIXED+MARKERS
ARMS=("clear",)+tuple(k for n in PAIRS for k in (n,n+"2"))
DRAWS=90
FILES=28
def previous():
    q=full.previous()
    r=json.loads((BASE/"p05-top-mesh-route-sweep-draw-blocked-49236083892.json").read_text())
    need(r["run"]==49236083892 and r["head"]=="c59af39b4277c25ae20d0f41287e13b70e9bef09" and r["conclusion"]=="cancelled" and r["actual_observed"] and r["full_export_pass"] and r["source_stage_pass"] and r["host_preflight_pass"] and r["unity_step_cancelled"] and r["cleanup_pass"] and not r["editor_phase"]["editor_receipt_present"] and not r["exact_internal_hang_cause_verified"],"blocked_sweep_receipt")
    need(len(r["host_preflight"]["sweep_rows"])==18 and r["source_stage"]["draw_count_expected"]==474,"blocked_sweep_scope")
    z=json.loads((BASE/"p05-top-mesh-route-shard-draw-blocked-49282275749.json").read_text());v=z["editor_phase"]
    need(z["run"]==49282275749 and z["head"]=="df18bee3585f85ec9db6c3320fea4c86daa2c44a" and z["conclusion"]=="failure" and z["actual_observed"] and z["artifact_api_and_upload_log_digest_agree"] and z["host_preflight_pass"] and z["full_export_pass"] and z["source_stage_pass"] and z["unity_step_timed_out"] and z["unity_timeout_minutes"]==40 and z["cleanup_pass"] and not z["classification_completed"] and v["draws"]==122 and v["views"]==2 and v["current_draw"]==123 and v["checkpoint"]==91 and v["request_identity_verified"] and not v["complete"] and z["source_stage"]["draw_count_expected"]==138,"blocked_shard_receipt")
    return q,r

def clones(state,pstate,request):
    fixed,markers=full.clones(state,pstate,request)
    ix=[full.SPECS.index(spec) for spec in SPECS]
    return [fixed[i] for i in ix],[markers[i] for i in ix]

def check(a):
    _,r=previous()
    q=full.check(a)
    need(q==r["host_preflight"],"full_host_preflight_replay")
    return q

def stage(a):
    p,r=previous()
    s=old.stage(a)
    need(s["source_mesh_geometry_exact"] and s["source_renderer_meshfilter_material_join"] and s["original_vertex_count"]==p["source_stage"]["original_vertex_count"] and s["original_index_count"]==p["source_stage"]["original_index_count"],"source_replay")
    rq=a.probe/"GTMeshDrawRequest.json";raw=rq.read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    need(len(q["files"])==32 and len(q["forcedPaths"])==len(q["valuePaths"])==4,"prior_stage")
    fixed,markers=clones((a.probe/q["statePath"]).read_bytes(),(a.probe/q["pinnedStatePath"]).read_bytes(),q["nativeRouteRequest"])
    expected=[dict(route_ordinal=i,pinned=b,fixed_sha256=mesh.sha(x),marker_sha256=mesh.sha(y),fixed_marker_dynamic_vertex_equal=True,marker_fragment_vulkan11_valid=True) for (i,b),x,y in zip(SPECS,fixed,markers,strict=True)]
    pre=s["marker_preflight"]
    need(pre==r["host_preflight"] and [row for row in pre["sweep_rows"] if (row["route_ordinal"],row["pinned"]) in SPECS]==expected,"sweep_preflight")
    prior=set(q["forcedPaths"]+q["valuePaths"]);need(len(prior)==8 and prior<=set(f["path"] for f in q["files"]),"prior_clone_population")
    for rel in prior:
        dst=a.probe/rel;need(dst.is_file() and dst.suffix==".shader","prior_clone_path");dst.unlink()
    q["files"]=[f for f in q["files"] if f["path"] not in prior]
    q["forcedPaths"]=[];q["valuePaths"]=[]
    for label,x,y in zip(LABELS,fixed,markers,strict=True):
        for k,rel,data in zip(("forcedPaths","valuePaths"),("Assets/GTSweepFixed"+label+".shader","Assets/GTSweepMarker"+label+".shader"),(x,y),strict=True):
            dst=a.probe/rel;need(not dst.exists(),"clone_collision");dst.write_bytes(data);q["files"].append(dict(path=rel,sha256=mesh.sha(data)));q[k].append(rel)
    need(len(q["files"])==FILES and len({f["path"] for f in q["files"]})==FILES,"file_population")
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshFixedRouteMarkerDrawProbe.cs").unlink();shutil.copyfile(EDITOR,a.probe/("Assets/Editor/"+EDITOR.name))
    s["marker_preflight"]=dict(pre,sweep_rows=expected)
    s.update(status="STAGED_P05_TOP_MESH_ROUTE_PAIR_DRAW",prior_marker_run=49226461168,prior_unity_descriptor_run=49234756732,prior_cancelled_sweep_run=49236083892,prior_timed_out_shard_run=49282275749,full_host_preflight_rows_replayed=18,sweep_specs=[dict(route_ordinal=i,pinned=b,label=l) for (i,b),l in zip(SPECS,LABELS)],request_sha256=mesh.sha(raw),readback_arms=list(ARMS),draw_count_expected=DRAWS,staged_files_expected=FILES)
    return s

def original_classify(reads,name,marker,valid):
    cs=[mesh.split.measure(r[name],r["clear"]) for r in reads]
    masks=[mesh.mask(r[name],r["clear"]) for r in reads]
    match=masks[0]==masks[1]
    same_marker=all(mask==mesh.mask(r[marker],r["clear"]) for mask,r in zip(masks,reads,strict=True))
    if not valid:state="inconclusive_control"
    elif not match or any(c["magenta"] for c in cs):state="inconclusive_original"
    elif cs[0]["covered"]==0:state="no_original_coverage"
    elif cs[0]["covered"]<32:state="below_threshold"
    elif all(c["chromatic"]>=32 for c in cs):state="original_chromatic_visible"
    elif all(c["white"]==c["covered"] for c in cs):state="original_white_visible"
    else:state="original_other_visible"
    return dict(counts_by_background=cs,coverage_masks_equal=match,coverage_matches_marker_both_backgrounds=same_marker,classification=state)

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_MESH_ROUTE_PAIR_DRAW" and s["prior_cancelled_sweep_run"]==49236083892 and s["prior_timed_out_shard_run"]==49282275749 and s["full_host_preflight_rows_replayed"]==18 and s["prior_marker_run"]==49226461168 and s["prior_unity_descriptor_run"]==49234756732 and s["readback_arms"]==list(ARMS) and s["draw_count_expected"]==DRAWS and s["staged_files_expected"]==FILES,"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    flags=("softwareVulkan","linear","identityMatches","meshShapeMatches","nativeForwardBaseVerified","stateForwardBaseVerified","vertexMarkerForwardBaseVerified","referenceMarkerVerified","discardBypassForwardBaseVerified","pinnedStateForwardBaseVerified","forcedRoutesForwardBaseVerified","valueRoutesForwardBaseVerified")
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and all(r[k] is True for k in flags),"editor_receipt")
    completed=r["views"];draws=r["draws"];complete=r["complete"]
    need(type(completed) is int and 1<=completed<=3 and type(draws) is int and completed*len(ARMS)*2<=draws<=min(DRAWS,(completed+1)*len(ARMS)*2) and type(complete) is bool,"editor_partial_scope")
    need(not complete or (completed==3 and draws==DRAWS and r["checkpoint"]==100 and r["currentDraw"]==DRAWS),"editor_full_scope")
    need(len(q["files"])==len({f["path"] for f in q["files"]})==FILES and all((a.probe/f["path"]).is_file() and mesh.sha((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    fixed,markers=clones((a.probe/q["statePath"]).read_bytes(),(a.probe/q["pinnedStatePath"]).read_bytes(),q["nativeRouteRequest"])
    need(len(q["forcedPaths"])==len(q["valuePaths"])==2 and all((a.probe/f).read_bytes()==x for f,x in zip(q["forcedPaths"]+q["valuePaths"],fixed+markers,strict=True)),"clone_replay")
    need(s["marker_preflight"]["sweep_rows"]==[dict(route_ordinal=i,pinned=b,fixed_sha256=mesh.sha(x),marker_sha256=mesh.sha(y),fixed_marker_dynamic_vertex_equal=True,marker_fragment_vulkan11_valid=True) for (i,b),x,y in zip(SPECS,fixed,markers,strict=True)],"sweep_preflight")
    views=[]
    for i in range(completed):
        reads=[{k:(a.probe/"ProbeResults"/("view-%d-bg%d-%s.rgba"%(i,b,k))).read_bytes() for k in ARMS} for b in (0,1)]
        need(all(len(x)==mesh.SIZE*mesh.SIZE*4 for b in reads for x in b.values()),"readback_extent")
        clear=[b["clear"] for b in reads]
        distinct=all(max(abs(clear[0][j+k]-clear[1][j+k]) for k in range(3))>=32 for j in range(0,len(clear[0]),4))
        controls=[{n:mesh.split.measure(b[n],b["clear"]) for n in CONTROLS} for b in reads]
        control_repeats=all(b[n]==b[n+"2"] for b in reads for n in CONTROLS)
        valid=distinct and control_repeats and controls[0]["a"]["covered"]==[197,198,102][i] and all(c["a"]["covered"]>=32 and c["a"]["white"]==c["a"]["covered"] and all(c[n]["marker"]==c[n]["covered"]>=32 for n in CONTROLS[1:]) and all(x["magenta"]==0 for x in c.values()) for c in controls)
        rows=[]
        for spec,label,original,marker in zip(SPECS,LABELS,FIXED,MARKERS,strict=True):
            repeats=all(b[n]==b[n+"2"] for b in reads for n in (original,marker))
            rows.append(dict(route_ordinal=spec[0],pinned=spec[1],label=label,repeated_readbacks_byte_exact=repeats,marker=old.classify(reads,marker,valid and repeats),original=original_classify(reads,original,marker,valid and repeats)))
        views.append(dict(view_ordinal=i,backgrounds_distinct=distinct,control_repeats_byte_exact=control_repeats,positive_controls=controls,positive_control_valid=valid,rows=rows))
    totals=[dict(route_ordinal=i,pinned=b,label=l,marker_visible_views=sum(v["rows"][j]["marker"]["classification"]=="fixed_vertex_marker_visible" for v in views),original_chromatic_views=sum(v["rows"][j]["original"]["classification"]=="original_chromatic_visible" for v in views),original_white_views=sum(v["rows"][j]["original"]["classification"]=="original_white_visible" for v in views)) for j,((i,b),l) in enumerate(zip(SPECS,LABELS))]
    return dict(status="OBSERVED_P05_TOP_MESH_ROUTE_PAIR_DRAW",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,draw_count=completed*len(ARMS)*2,editor_draw_count=draws,completed_views=completed,editor_complete=complete,partial_classification=not complete,background_count=2,views=views,route_totals=totals,staged_files_compared=FILES,all_staged_files_unchanged=True,diagnostic_fragment_entry_only=True,original_numeric_value_verified=False,fragment_invocation_count_verified=False,actual_runtime_native_route_verified=False,original_pc_pixel_equivalence_verified=False,actual_game_visual_repair_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();full.selftest()
    need(len(SPECS)==len(LABELS)==2 and len(PAIRS)==7 and len(ARMS)==15 and len(set(ARMS))==15 and len(ARMS)*6==DRAWS and FILES==28 and EDITOR.is_file(),"population")
    c=bytes((12,32,64,255))*(mesh.SIZE**2);d=bytes((230,180,110,0))*(mesh.SIZE**2);m=bytes((32,191,64,255))*32
    reads=[{"clear":b,"o":m+b[len(m):],"m":m+b[len(m):]} for b in (c,d)]
    q=original_classify(reads,"o","m",True);need(q["classification"]=="original_chromatic_visible" and q["coverage_matches_marker_both_backgrounds"],"chromatic_fixture")
    reads[1]["o"]=d;need(original_classify(reads,"o","m",True)["classification"]=="inconclusive_original","mask_fixture")
    reads[0]["o"]=c;need(original_classify(reads,"o","m",True)["classification"]=="no_original_coverage","empty_fixture")
    print("GT_P05_TOP_MESH_ROUTE_PAIR_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","check","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out","marker-preflight"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-route-pair-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q={"check":check,"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MESH_ROUTE_PAIR_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"blocked_shard_receipt","editor_partial_scope","editor_full_scope","blocked_sweep_receipt","blocked_sweep_scope","full_host_preflight_replay","prior_clone_population","prior_clone_path","prior_marker","prior_unity","state_names","route_delta","fixed_keywords","fixed_body","fixed_previous_identity","marker_previous_identity","vertex_module_parity","source_replay","request_sha","prior_stage","sweep_preflight","prior_clone_identity","clone_collision","file_population","stage_receipt","editor_receipt","file_drift","clone_replay","readback_extent","paths"}
        print("GT_P05_TOP_MESH_ROUTE_PAIR_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
