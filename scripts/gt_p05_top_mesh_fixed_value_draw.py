#!/usr/bin/env python3
"""Original Mesh fixed-route diagnostic, not production or in-game proof."""
import argparse,contextlib,json,shutil,traceback
from pathlib import Path
from scripts import gt_p05_top_fixed_fragment_value_preflight as value
mesh=value.mesh
need=mesh.need
PROOF=mesh.BASE/"p05-top-fixed-fragment-value-preflight-actual-49207295382.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshFixedValueDrawProbe.cs")
ROUTES=[2,5]
SIZE=mesh.SIZE
PAIRS=("a","vertex-marker","reference-marker","forced2b","forced5b","bypass2","sentinel2","bypass5","sentinel5")
ARMS=("clear",)+tuple(k for n in PAIRS for k in (n,n+"2"))
PALETTE={"nonfinite":(255,0,0),"finite_zero":(0,0,255),"finite_nonzero":(0,255,255)}

def previous():
    value.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49207295382 and r["head"]=="a81832c686e33e15c8247e06c868a64b69ab1b6c" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["exact_fixed_draw_shader_replay"] and q["exact_pinned_stage_replay"],"preflight_receipt")
    need([r["route_ordinal"] for r in q["rows"]]==ROUTES and all([a["kind"] for a in r["arms"]]==list(value.KINDS) and [a["kill"] for a in r["arms"]]==[1,0,0] and [a["termination"] for a in r["arms"]]==[1,0,0] and all(a["image_samples"]==7 and a["vulkan11_valid"] for a in r["arms"]) and r["arms"][2]["integer_bit_classification_ops_present"] for r in q["rows"]),"preflight_scope")
    return q

def checked_clones(fixed):
    p=previous();need(len(fixed)==4,"fixed_population");out=[]
    for j,i in enumerate(ROUTES):
        raw=value.clones(fixed[2*j+1],i)
        need([mesh.sha(x) for x in raw]==[a["shader_sha256"] for a in p["rows"][j]["arms"]],"exact_preflight_shader_replay")
        out.extend(raw[1:])
    return out

def check(a):
    _,_,fixed=mesh.state_candidates(a.candidate.read_bytes(),a.pinned_candidate.read_bytes(),json.loads(a.native_request.read_bytes()))
    return dict(status="STAGED_P05_TOP_MESH_FIXED_VALUE_PREFLIGHT_REPLAY",prior_preflight_run=49207295382,diagnostic_shader_sha256=[mesh.sha(x) for x in checked_clones(fixed)],production=False,game=False,device=False,XAPK=False)

def stage(a):
    previous();s=mesh.stage(a)
    rq=a.probe/"GTMeshDrawRequest.json";raw=rq.read_bytes()
    need(mesh.sha(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);need(len(q["files"])==28 and len(q["forcedPaths"])==4,"request_scope")
    clones=checked_clones([(a.probe/p).read_bytes() for p in q["forcedPaths"]])
    q["valuePaths"]=["Assets/GTValue%d%s.shader"%(i,k) for i in ROUTES for k in ("Bypass","Sentinel")]
    for rel,data in zip(q["valuePaths"],clones,strict=True):
        dst=a.probe/rel;need(not dst.exists(),"clone_collision");dst.write_bytes(data);q["files"].append(dict(path=rel,sha256=mesh.sha(data)))
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshVaryingDrawProbe.cs").unlink();shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05TopMeshFixedValueDrawProbe.cs")
    return dict(s,status="STAGED_P05_TOP_MESH_FIXED_VALUE_DRAW",prior_preflight_run=49207295382,exact_four_diagnostic_shaders_replayed=True,diagnostic_shader_sha256=[mesh.sha(x) for x in clones],request_sha256=mesh.sha(raw),readback_arms=list(ARMS),draw_count_expected=114)

def palette_map(data,clear):
    out=[]
    for i,hit in enumerate(mesh.mask(data,clear)):
        if not hit:out.append("background");continue
        rgb=data[4*i:4*i+3];matches=[k for k,v in PALETTE.items() if all(abs(x-y)<=2 for x,y in zip(rgb,v,strict=True))]
        out.append(matches[0] if len(matches)==1 else "other")
    return out

def classify(reads,route,valid):
    p=mesh.pair_measure(reads,"forced%db"%route,"bypass%d"%route)
    maps=[palette_map(x["sentinel%d"%route],x["clear"]) for x in reads]
    counts=[{k:m.count(k) for k in (*PALETTE,"other","background")} for m in maps]
    equal=maps[0]==maps[1];markers=sum(counts[0][k] for k in PALETTE)
    state="inconclusive_control" if not valid else "inconclusive_marker" if not equal or any(c["other"] for c in counts) else "no_sentinel_coverage" if markers==0 else "below_threshold" if markers<32 else "classified_output_observed"
    return dict(pinned_vs_bypass=p,sentinel_counts_by_background=counts,sentinel_pixel_classes_equal_across_backgrounds=equal,classified_marker_pixels=markers,classification=state)

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_MESH_FIXED_VALUE_DRAW" and s["prior_preflight_run"]==49207295382 and s["exact_four_diagnostic_shaders_replayed"] and s["readback_arms"]==list(ARMS) and s["draw_count_expected"]==114,"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(mesh.sha(raw)==s["request_sha256"],"request_sha");q=json.loads(raw)
    r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    flags=("softwareVulkan","linear","identityMatches","meshShapeMatches","nativeForwardBaseVerified","stateForwardBaseVerified","vertexMarkerForwardBaseVerified","referenceMarkerVerified","discardBypassForwardBaseVerified","pinnedStateForwardBaseVerified","forcedRoutesForwardBaseVerified","valueRoutesForwardBaseVerified","complete")
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and all(r[k] for k in flags) and r["views"]==3 and r["draws"]==114,"editor_receipt")
    need(len(q["files"])==len({f["path"] for f in q["files"]})==32 and all((a.probe/f["path"]).is_file() and mesh.sha((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    clones=checked_clones([(a.probe/f).read_bytes() for f in q["forcedPaths"]])
    need(len(q["valuePaths"])==4 and all((a.probe/f).read_bytes()==x for f,x in zip(q["valuePaths"],clones,strict=True)) and [mesh.sha(x) for x in clones]==s["diagnostic_shader_sha256"],"diagnostic_hashes")
    views=[]
    for i in range(3):
        reads=[{k:(a.probe/"ProbeResults"/("view-%d-bg%d-%s.rgba"%(i,b,k))).read_bytes() for k in ARMS} for b in (0,1)]
        need(all(len(x)==SIZE*SIZE*4 for b in reads for x in b.values()),"readback_extent")
        clears=[b["clear"] for b in reads]
        distinct=all(max(abs(clears[0][j+k]-clears[1][j+k]) for k in range(3))>=32 for j in range(0,len(clears[0]),4))
        repeats=all(b[n]==b[n+"2"] for b in reads for n in PAIRS)
        controls=[{n:mesh.split.measure(b[n],b["clear"]) for n in ("a","vertex-marker","reference-marker")} for b in reads]
        no_magenta=all(mesh.split.measure(b[n],b["clear"])["magenta"]==0 for b in reads for n in PAIRS)
        valid=distinct and repeats and no_magenta and controls[0]["a"]["covered"]==[197,198,102][i] and all(c["a"]["covered"]>=32 and c["a"]["white"]==c["a"]["covered"] and all(c[n]["marker"]==c[n]["covered"]>=32 for n in ("vertex-marker","reference-marker")) for c in controls)
        views.append(dict(view_ordinal=i,backgrounds_distinct=distinct,repeated_readbacks_byte_exact=repeats,positive_controls=controls,no_magenta=no_magenta,positive_control_valid=valid,routes={str(k):classify(reads,k,valid) for k in ROUTES}))
    return dict(status="OBSERVED_P05_TOP_MESH_FIXED_VALUE_DRAW",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,draw_count=114,background_count=2,views=views,staged_files_compared=32,all_staged_files_unchanged=True,classified_output_views={str(k):sum(v["routes"][str(k)]["classification"]=="classified_output_observed" for v in views) for k in ROUTES},fixed_source_body_selection_only=True,diagnostic_modified_fragment_only=True,original_unmodified_runtime_values_verified=False,fragment_invocation_count_verified=False,actual_runtime_native_route_verified=False,original_pc_pixel_equivalence_verified=False,actual_game_visual_repair_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();mesh.selftest()
    clear=bytes((12,32,64,255))*(SIZE*SIZE);alt=bytes((230,180,110,0))*(SIZE*SIZE);mark=bytes((255,0,0,255))*32
    reads=[{"clear":bg,"forced2b":bg,"bypass2":bg,"sentinel2":mark+bg[len(mark):]} for bg in (clear,alt)]
    q=classify(reads,2,True);need(q["classification"]=="classified_output_observed" and q["sentinel_counts_by_background"][0]["nonfinite"]==32,"palette_fixture")
    reads[1]["sentinel2"]=alt;need(classify(reads,2,True)["classification"]=="inconclusive_marker","background_fixture")
    reads[0]["sentinel2"]=clear;need(classify(reads,2,True)["classification"]=="no_sentinel_coverage" and classify(reads,2,False)["classification"]=="inconclusive_control","zero_fixture")
    need(len(ARMS)==len(set(ARMS))==19 and EDITOR.is_file(),"fixture")
    print("GT_P05_TOP_MESH_FIXED_VALUE_DRAW_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","check","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-fixed-value-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q={"check":check,"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MESH_FIXED_VALUE_DRAW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"preflight_receipt","preflight_scope","fixed_population","exact_preflight_shader_replay","request_sha","request_scope","clone_collision","stage_receipt","editor_receipt","file_drift","diagnostic_hashes","readback_extent","paths"}
        print("GT_P05_TOP_MESH_FIXED_VALUE_DRAW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in {"gt_p05_top_mesh_fixed_value_draw.py","gt_p05_top_fixed_fragment_value_preflight.py","gt_p05_top_mesh_varying_draw.py"}]
        print("GT_P05_TOP_MESH_FIXED_VALUE_DRAW_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
