#!/usr/bin/env python3
"""Fixed route VS raster boundary: same pinned/unpinned source VS and constant FS.
Original fragment body and other passes remain byte-identical. No player proof."""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from scripts import gt_p05_top_mesh_fixed_value_draw as old
from scripts.restore_builtin_shaders import exported_shader_identity
mesh=old.mesh
need=mesh.need
BASE=mesh.BASE
PROOF=BASE/"p05-top-mesh-fixed-value-draw-actual-49208400268.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshFixedRouteMarkerDrawProbe.cs")
ROUTES=[2,5]
PAIRS=("a","vertex-marker","reference-marker","forced2b","forced5b","marker2a","marker2b","marker5a","marker5b")
ARMS=("clear",)+tuple(k for n in PAIRS for k in (n,n+"2"))
MARKER=mesh.split.MARKER
def previous():
    old.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49208400268 and r["head"]=="b73ef3d7b306583febab05c1f9fca8ddd5490a07" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"draw_receipt")
    need(q["draw_count"]==114 and q["original_mesh_material_object_identity_verified"] and q["all_staged_files_unchanged"] and q["classified_output_views"]=={"2":0,"5":0},"draw_scope")
    need(len(q["views"])==3 and all(v["positive_control_valid"] and all(x["classification"]=="no_sentinel_coverage" for x in v["routes"].values()) for v in q["views"]),"sentinel_scope")
    return q["source_stage"]
def marker(raw,route,arm):
    t=raw.decode();name=exported_shader_identity(t);expected="Hidden/GT/P05VaryingFixed%d%s"%(route,arm)
    need(name==expected and MARKER not in t and "gt_visibility_marker_fs" not in t,"marker_identity")
    m=mesh.block0(t);b=m.group();p="#pragma fragment gt_fs_main";n="#pragma fragment gt_visibility_marker_fs"
    need(b.count(p)==1 and "#pragma vertex gt_vs_main" in b and b.endswith("\nENDHLSL"),"marker_entry")
    c=b.replace(p,n,1).replace("\nENDHLSL","\n"+MARKER+"\nENDHLSL",1)
    need(c.replace(n,p,1).replace("\n"+MARKER+"\nENDHLSL","\nENDHLSL",1)==b,"marker_reverse")
    text=t[:m.start()]+c+t[m.end():]
    label="Hidden/GT/P05FixedRouteMarker%d%s"%(route,arm)
    out=mesh.unity.renamed(text,name,label)
    need(mesh.unity.renamed(out,label,name)==text and mesh.block0(out).group()==c,"marker_wrapper")
    return out.encode()
def clones(fixed):
    p=previous();need(len(fixed)==4 and [mesh.sha(x) for x in fixed]==p["fixed_host_preflight"]["fixed_sha256"],"fixed_identity")
    return [marker(x,ROUTES[i//2],"AB"[i%2]) for i,x in enumerate(fixed)]
def compile_stage(raw,stage,entry,root):
    b=mesh.block0(raw.decode()).group()
    code=re.sub(r"(?m)^#pragma [^\n]*\n","",b[len("HLSLPROGRAM\n"):-len("\nENDHLSL")])
    src=root/"route.hlsl";spv=root/"route.spv";stripped=root/"route-stripped.spv"
    src.write_text(code);spv.unlink(missing_ok=True);stripped.unlink(missing_ok=True)
    flag="VERTEX" if stage=="vert" else "FRAGMENT"
    run=old.value.frag.run
    run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",stage,"-e",entry,"-DSHADER_STAGE_"+flag+"=1","-o",str(spv),str(src)])
    run(["spirv-val","--target-env","vulkan1.1",str(spv)])
    run(["spirv-opt","--strip-debug",str(spv),"-o",str(stripped)])
    return stripped.read_bytes()
def check(a):
    _,_,fixed=mesh.state_candidates(a.candidate.read_bytes(),a.pinned_candidate.read_bytes(),json.loads(a.native_request.read_bytes()))
    out=clones(fixed);rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-fixed-marker-",dir=a.out.parent) as td:
        root=Path(td)
        for i,(raw,m) in enumerate(zip(fixed,out,strict=True)):
            before=compile_stage(raw,"vert","gt_vs_main",root)
            after=compile_stage(m,"vert","gt_vs_main",root)
            need(before==after,"host_vertex_module_changed")
            fs=compile_stage(m,"frag","gt_visibility_marker_fs",root)
            rows.append(dict(route_ordinal=ROUTES[i//2],pinned=bool(i%2),source_shader_sha256=mesh.sha(raw),marker_shader_sha256=mesh.sha(m),vertex_debug_stripped_equal=True,marker_fragment_vulkan11_valid=bool(fs)))
    return dict(status="STAGED_P05_TOP_FIXED_ROUTE_MARKER_PREFLIGHT",prior_negative_run=49208400268,rows=rows,host_compiler_only=True,production=False,game=False,device=False,XAPK=False)
def stage(a):
    prior=previous();s=mesh.stage(a)
    need(s["fixed_host_preflight"]==prior["fixed_host_preflight"] and s["source_mesh_geometry_exact"] and s["source_renderer_meshfilter_material_join"] and s["original_vertex_count"]==prior["original_vertex_count"] and s["original_index_count"]==prior["original_index_count"],"source_replay")
    rq=a.probe/"GTMeshDrawRequest.json";raw=rq.read_bytes()
    need(mesh.sha(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);need(len(q["files"])==28 and len(q["forcedPaths"])==4,"request_scope")
    fixed=[(a.probe/p).read_bytes() for p in q["forcedPaths"]];out=clones(fixed)
    pre=json.loads(a.marker_preflight.read_text())
    need(pre["status"]=="STAGED_P05_TOP_FIXED_ROUTE_MARKER_PREFLIGHT" and pre["prior_negative_run"]==49208400268 and pre["rows"]==[dict(route_ordinal=ROUTES[i//2],pinned=bool(i%2),source_shader_sha256=mesh.sha(x),marker_shader_sha256=mesh.sha(y),vertex_debug_stripped_equal=True,marker_fragment_vulkan11_valid=True) for i,(x,y) in enumerate(zip(fixed,out,strict=True))],"marker_preflight")
    q["valuePaths"]=["Assets/GTMarker%d%s.shader"%(route,arm) for route in ROUTES for arm in "AB"]
    for rel,data in zip(q["valuePaths"],out,strict=True):
        dst=a.probe/rel;need(not dst.exists(),"clone_collision");dst.write_bytes(data);q["files"].append(dict(path=rel,sha256=mesh.sha(data)))
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshVaryingDrawProbe.cs").unlink();shutil.copyfile(EDITOR,a.probe/("Assets/Editor/"+EDITOR.name))
    return dict(s,status="STAGED_P05_TOP_FIXED_ROUTE_MARKER_DRAW",prior_negative_run=49208400268,marker_preflight=pre,marker_shader_sha256=[mesh.sha(x) for x in out],request_sha256=mesh.sha(raw),readback_arms=list(ARMS),draw_count_expected=114)
def classify(reads,name,valid):
    counts=[mesh.split.measure(r[name],r["clear"]) for r in reads]
    masks=[mesh.mask(r[name],r["clear"]) for r in reads]
    exact=masks[0]==masks[1]
    state="inconclusive_control" if not valid else "inconclusive_marker" if not exact or any(c["covered"]!=c["marker"] for c in counts) else "no_marker_coverage" if not counts[0]["marker"] else "below_threshold" if counts[0]["marker"]<32 else "fixed_vertex_marker_visible"
    return dict(counts_by_background=counts,coverage_masks_equal=exact,classification=state)
def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_FIXED_ROUTE_MARKER_DRAW" and s["prior_negative_run"]==49208400268 and s["readback_arms"]==list(ARMS) and s["draw_count_expected"]==114,"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    flags=("softwareVulkan","linear","identityMatches","meshShapeMatches","nativeForwardBaseVerified","stateForwardBaseVerified","vertexMarkerForwardBaseVerified","referenceMarkerVerified","discardBypassForwardBaseVerified","pinnedStateForwardBaseVerified","forcedRoutesForwardBaseVerified","valueRoutesForwardBaseVerified","complete")
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and all(r[k] for k in flags) and r["views"]==3 and r["draws"]==114,"editor_receipt")
    need(len(q["files"])==len({f["path"] for f in q["files"]})==32 and all((a.probe/f["path"]).is_file() and mesh.sha((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    out=clones([(a.probe/f).read_bytes() for f in q["forcedPaths"]])
    need(len(q["valuePaths"])==4 and all((a.probe/f).read_bytes()==x for f,x in zip(q["valuePaths"],out,strict=True)) and [mesh.sha(x) for x in out]==s["marker_shader_sha256"],"marker_hashes")
    views=[]
    for i in range(3):
        reads=[{k:(a.probe/"ProbeResults"/("view-%d-bg%d-%s.rgba"%(i,b,k))).read_bytes() for k in ARMS} for b in (0,1)]
        need(all(len(x)==mesh.SIZE*mesh.SIZE*4 for b in reads for x in b.values()),"readback_extent")
        clears=[b["clear"] for b in reads]
        distinct=all(max(abs(clears[0][j+k]-clears[1][j+k]) for k in range(3))>=32 for j in range(0,len(clears[0]),4))
        repeats=all(b[n]==b[n+"2"] for b in reads for n in PAIRS)
        controls=[{n:mesh.split.measure(b[n],b["clear"]) for n in ("a","vertex-marker","reference-marker")} for b in reads]
        no_magenta=all(mesh.split.measure(b[n],b["clear"])["magenta"]==0 for b in reads for n in PAIRS)
        valid=distinct and repeats and no_magenta and controls[0]["a"]["covered"]==[197,198,102][i] and all(c["a"]["covered"]>=32 and c["a"]["white"]==c["a"]["covered"] and all(c[n]["marker"]==c[n]["covered"]>=32 for n in ("vertex-marker","reference-marker")) for c in controls)
        markers={n:classify(reads,n,valid) for n in PAIRS[-4:]}
        forced={n:[mesh.split.measure(b[n],b["clear"]) for b in reads] for n in ("forced2b","forced5b")}
        views.append(dict(view_ordinal=i,backgrounds_distinct=distinct,repeated_readbacks_byte_exact=repeats,positive_controls=controls,no_magenta=no_magenta,positive_control_valid=valid,markers=markers,original_fixed_fragment_controls=forced))
    return dict(status="OBSERVED_P05_TOP_FIXED_ROUTE_MARKER_DRAW",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,draw_count=114,background_count=2,views=views,staged_files_compared=32,all_staged_files_unchanged=True,fixed_vertex_marker_visible_views={n:sum(v["markers"][n]["classification"]=="fixed_vertex_marker_visible" for v in views) for n in PAIRS[-4:]},diagnostic_fragment_entry_only=True,original_numeric_value_verified=False,fragment_invocation_count_verified=False,actual_runtime_native_route_verified=False,original_pc_pixel_equivalence_verified=False,actual_game_visual_repair_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    previous();old.selftest()
    c=bytes((12,32,64,255))*(mesh.SIZE**2);d=bytes((230,180,110,0))*(mesh.SIZE**2);m=bytes((32,191,64,255))*32
    reads=[{"clear":b,"marker":m+b[len(m):]} for b in (c,d)]
    need(classify(reads,"marker",True)["classification"]=="fixed_vertex_marker_visible","marker_fixture")
    reads[1]["marker"]=d;need(classify(reads,"marker",True)["classification"]=="inconclusive_marker","marker_fixture")
    reads[0]["marker"]=c;need(classify(reads,"marker",True)["classification"]=="no_marker_coverage","marker_fixture")
    need(len(ARMS)==len(set(ARMS))==19 and EDITOR.is_file(),"fixture")
    print("GT_P05_TOP_FIXED_ROUTE_MARKER_DRAW_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","check","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out","marker-preflight"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-fixed-marker-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q={"check":check,"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_FIXED_ROUTE_MARKER_DRAW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"draw_receipt","draw_scope","sentinel_scope","marker_identity","marker_entry","marker_reverse","marker_wrapper","fixed_identity","host_vertex_module_changed","source_replay","request_sha","request_scope","marker_preflight","clone_collision","stage_receipt","editor_receipt","file_drift","marker_hashes","readback_extent","paths"}
        print("GT_P05_TOP_FIXED_ROUTE_MARKER_DRAW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
