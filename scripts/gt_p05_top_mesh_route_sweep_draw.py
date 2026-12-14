#!/usr/bin/env python3
"""Original Mesh isolated all-route fixed shader versus constant marker sweep.
Same diagnostic state, camera and lighting; not actual game or Android pixels."""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from scripts import gt_p05_top_mesh_fixed_route_marker_draw as old
from scripts import gt_p05_top_vertex_position_audit as pos
from scripts.restore_builtin_shaders import exported_shader_identity
mesh=old.mesh
need=old.need
BASE=old.BASE
MARKER_PROOF=BASE/"p05-top-mesh-fixed-route-marker-draw-actual-49226461168.json"
UNITY_PROOF=BASE/"p05-top-vertex-unity-descriptor-audit-actual-49234756732.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshRouteSweepDrawProbe.cs")
SPECS=[(i,p) for i in range(16) for p in ((False,True) if i in (2,5) else (False,))]
LABELS=["r%02d%s"%(i,"b" if p else "a") for i,p in SPECS]
CONTROLS=("a","vertex-marker","reference-marker")
FIXED=tuple("fixed-"+x for x in LABELS)
MARKERS=tuple("marker-"+x for x in LABELS)
PAIRS=CONTROLS+FIXED+MARKERS
ARMS=("clear",)+tuple(k for n in PAIRS for k in (n,n+"2"))
DRAWS=474
FILES=60
def previous():
    old.previous();pos.previous()
    r=json.loads(MARKER_PROOF.read_text());q=r["observed"]
    need(r["run"]==49226461168 and r["head"]=="8ff4a9a34cbe6aa106afbd1b00787da15ee2c369" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["draw_count"]==114 and all(v["positive_control_valid"] for v in q["views"]) and q["fixed_vertex_marker_visible_views"]==dict.fromkeys(("marker2a","marker2b","marker5a","marker5b"),0),"prior_marker")
    u=json.loads(UNITY_PROOF.read_text());d=u["observed"]
    need(u["run"]==49234756732 and u["head"]=="dd7010bb72788d1b2b3fa5b5db3039d254f313c4" and u["conclusion"]=="success" and u["independent_aggregate_pass"] and u["cleanup_pass"] and d["exact_host_memory_replay"] and d["exact_unity_interface_replay"] and len(d["arms"])==2 and all(a["routes_with_declared_collision"]==0 and a["routes_position_analyzed"]==16 for a in d["arms"]),"prior_unity")
    return q

def clones(state,pstate,request):
    texts=[x.decode() for x in (state,pstate)]
    need([exported_shader_identity(x) for x in texts]==[mesh.vis.STATE_NAME,mesh.PIN_NAME],"state_names")
    rows=[mesh.body_rows(x,request) for x in texts]
    need([i for i,(a,b) in enumerate(zip(*rows,strict=True)) if a!=b]==[2,5],"route_delta")
    fixed=[]
    for i,p in SPECS:
        arm=int(p);t=texts[arm];m=mesh.block0(t);body=rows[arm][i]["body"]
        need(not any(re.search(r"\b"+re.escape(k)+r"\b",body) for k in mesh.native.pragma.PUBLIC),"fixed_keywords")
        program="\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan",body,"ENDHLSL"])
        changed=t[:m.start()]+program+t[m.end():]
        name="Hidden/GT/P05VaryingFixed%d%s"%(i,"B" if p else "A")
        x=mesh.unity.renamed(changed,exported_shader_identity(t),name)
        need(mesh.block0(x).group()==program and "multi_compile" not in program,"fixed_body")
        fixed.append(x.encode())
    p=previous()["source_stage"]
    prior_ix=[SPECS.index((i,b)) for i in (2,5) for b in (False,True)]
    need([mesh.sha(fixed[i]) for i in prior_ix]==p["fixed_host_preflight"]["fixed_sha256"],"fixed_previous_identity")
    marker=[old.marker(x,i,"B" if b else "A") for x,(i,b) in zip(fixed,SPECS,strict=True)]
    need([mesh.sha(marker[i]) for i in prior_ix]==p["marker_shader_sha256"],"marker_previous_identity")
    return fixed,marker

def check(a):
    previous();q=old.check(a)
    req=json.loads(a.native_request.read_bytes());state,pstate,_=mesh.state_candidates(a.candidate.read_bytes(),a.pinned_candidate.read_bytes(),req)
    fixed,markers=clones(state,pstate,req);rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-route-sweep-",dir=a.out.parent) as td:
        root=Path(td)
        for (i,p),raw,mark in zip(SPECS,fixed,markers,strict=True):
            before=old.compile_stage(raw,"vert","gt_vs_main",root)
            after=old.compile_stage(mark,"vert","gt_vs_main",root)
            dynamic,_=pos.compile_code(pos.program(pstate if p else state),req["passes"][0]["routes"][i]["keywords"],root)
            need(before==after==dynamic,"vertex_module_parity")
            fs=old.compile_stage(mark,"frag","gt_visibility_marker_fs",root)
            rows.append(dict(route_ordinal=i,pinned=p,fixed_sha256=mesh.sha(raw),marker_sha256=mesh.sha(mark),fixed_marker_dynamic_vertex_equal=True,marker_fragment_vulkan11_valid=bool(fs)))
    q["sweep_rows"]=rows
    q["prior_unity_descriptor_run"]=49234756732
    return q

def stage(a):
    p=previous();s=old.stage(a)
    need(s["source_mesh_geometry_exact"] and s["source_renderer_meshfilter_material_join"] and s["original_vertex_count"]==p["source_stage"]["original_vertex_count"] and s["original_index_count"]==p["source_stage"]["original_index_count"],"source_replay")
    rq=a.probe/"GTMeshDrawRequest.json";raw=rq.read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    need(len(q["files"])==32 and len(q["forcedPaths"])==len(q["valuePaths"])==4,"prior_stage")
    fixed,markers=clones((a.probe/q["statePath"]).read_bytes(),(a.probe/q["pinnedStatePath"]).read_bytes(),q["nativeRouteRequest"])
    expected=[dict(route_ordinal=i,pinned=b,fixed_sha256=mesh.sha(x),marker_sha256=mesh.sha(y),fixed_marker_dynamic_vertex_equal=True,marker_fragment_vulkan11_valid=True) for (i,b),x,y in zip(SPECS,fixed,markers,strict=True)]
    need(s["marker_preflight"]["sweep_rows"]==expected,"sweep_preflight")
    prior_map={spec:(q["forcedPaths"][i],q["valuePaths"][i]) for i,spec in enumerate([(2,False),(2,True),(5,False),(5,True)])}
    q["forcedPaths"]=[];q["valuePaths"]=[]
    for spec,label,x,y in zip(SPECS,LABELS,fixed,markers,strict=True):
        files=prior_map.get(spec,("Assets/GTSweepFixed"+label+".shader","Assets/GTSweepMarker"+label+".shader"))
        for k,rel,data in zip(("forcedPaths","valuePaths"),files,(x,y),strict=True):
            dst=a.probe/rel
            if spec in prior_map:need(dst.read_bytes()==data,"prior_clone_identity")
            else:
                need(not dst.exists(),"clone_collision");dst.write_bytes(data);q["files"].append(dict(path=rel,sha256=mesh.sha(data)))
            q[k].append(rel)
    need(len(q["files"])==FILES and len({f["path"] for f in q["files"]})==FILES,"file_population")
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshFixedRouteMarkerDrawProbe.cs").unlink();shutil.copyfile(EDITOR,a.probe/("Assets/Editor/"+EDITOR.name))
    s.update(status="STAGED_P05_TOP_MESH_ROUTE_SWEEP_DRAW",prior_marker_run=49226461168,prior_unity_descriptor_run=49234756732,sweep_specs=[dict(route_ordinal=i,pinned=b,label=l) for (i,b),l in zip(SPECS,LABELS)],request_sha256=mesh.sha(raw),readback_arms=list(ARMS),draw_count_expected=DRAWS,staged_files_expected=FILES)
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
    need(s["status"]=="STAGED_P05_TOP_MESH_ROUTE_SWEEP_DRAW" and s["prior_marker_run"]==49226461168 and s["prior_unity_descriptor_run"]==49234756732 and s["readback_arms"]==list(ARMS) and s["draw_count_expected"]==DRAWS and s["staged_files_expected"]==FILES,"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    flags=("softwareVulkan","linear","identityMatches","meshShapeMatches","nativeForwardBaseVerified","stateForwardBaseVerified","vertexMarkerForwardBaseVerified","referenceMarkerVerified","discardBypassForwardBaseVerified","pinnedStateForwardBaseVerified","forcedRoutesForwardBaseVerified","valueRoutesForwardBaseVerified","complete")
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and all(r[k] for k in flags) and r["views"]==3 and r["draws"]==DRAWS,"editor_receipt")
    need(len(q["files"])==len({f["path"] for f in q["files"]})==FILES and all((a.probe/f["path"]).is_file() and mesh.sha((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    fixed,markers=clones((a.probe/q["statePath"]).read_bytes(),(a.probe/q["pinnedStatePath"]).read_bytes(),q["nativeRouteRequest"])
    need(len(q["forcedPaths"])==len(q["valuePaths"])==18 and all((a.probe/f).read_bytes()==x for f,x in zip(q["forcedPaths"]+q["valuePaths"],fixed+markers,strict=True)),"clone_replay")
    need(s["marker_preflight"]["sweep_rows"]==[dict(route_ordinal=i,pinned=b,fixed_sha256=mesh.sha(x),marker_sha256=mesh.sha(y),fixed_marker_dynamic_vertex_equal=True,marker_fragment_vulkan11_valid=True) for (i,b),x,y in zip(SPECS,fixed,markers,strict=True)],"sweep_preflight")
    views=[]
    for i in range(3):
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
    return dict(status="OBSERVED_P05_TOP_MESH_ROUTE_SWEEP_DRAW",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,draw_count=DRAWS,background_count=2,views=views,route_totals=totals,staged_files_compared=FILES,all_staged_files_unchanged=True,diagnostic_fragment_entry_only=True,original_numeric_value_verified=False,fragment_invocation_count_verified=False,actual_runtime_native_route_verified=False,original_pc_pixel_equivalence_verified=False,actual_game_visual_repair_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();old.selftest()
    need(len(SPECS)==len(LABELS)==18 and len(PAIRS)==39 and len(ARMS)==79 and len(set(ARMS))==79 and len(ARMS)*6==DRAWS and FILES==60 and EDITOR.is_file(),"population")
    c=bytes((12,32,64,255))*(mesh.SIZE**2);d=bytes((230,180,110,0))*(mesh.SIZE**2);m=bytes((32,191,64,255))*32
    reads=[{"clear":b,"o":m+b[len(m):],"m":m+b[len(m):]} for b in (c,d)]
    q=original_classify(reads,"o","m",True);need(q["classification"]=="original_chromatic_visible" and q["coverage_matches_marker_both_backgrounds"],"chromatic_fixture")
    reads[1]["o"]=d;need(original_classify(reads,"o","m",True)["classification"]=="inconclusive_original","mask_fixture")
    reads[0]["o"]=c;need(original_classify(reads,"o","m",True)["classification"]=="no_original_coverage","empty_fixture")
    print("GT_P05_TOP_MESH_ROUTE_SWEEP_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","check","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out","marker-preflight"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-route-sweep-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q={"check":check,"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MESH_ROUTE_SWEEP_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_marker","prior_unity","state_names","route_delta","fixed_keywords","fixed_body","fixed_previous_identity","marker_previous_identity","vertex_module_parity","source_replay","request_sha","prior_stage","sweep_preflight","prior_clone_identity","clone_collision","file_population","stage_receipt","editor_receipt","file_drift","clone_replay","readback_extent","paths"}
        print("GT_P05_TOP_MESH_ROUTE_SWEEP_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
