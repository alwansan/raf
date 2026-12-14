#!/usr/bin/env python3
"""Exact two-route varying correction, isolated original Mesh draw witness.
Native A/B plus fixed-body route A/B under two clears. No player or game proof.
"""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_mesh_discard_diagnostic as discard
from scripts import gt_p05_top_varying_unity_verify_retry as retry
from scripts import gt_p05_top_varying_unity_witness as unity
from scripts import gt_p05_top_varying_pin_witness as witness
from scripts.restore_builtin_shaders import exported_shader_identity
native=unity.native
vis=discard.vis
split=discard.split
old=discard.old
need=discard.need
sha=native.old.sha
BASE=discard.BASE
UNITY=BASE/"p05-top-varying-unity-verify-retry-actual-49184470751.json"
DISCARD=BASE/"p05-top-mesh-discard-diagnostic-actual-49161164139.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshVaryingDrawProbe.cs")
PIN_NAME="Hidden/GT/P05VisibilityPinnedState"
ROUTES=[2,5]
PAIRS=("a","vertex-marker","reference-marker","base","pinned","forced2a","forced2b","forced5a","forced5b")
ARMS=("clear",)+tuple(k for n in PAIRS for k in (n,n+"2"))
COMPARE=(("base","pinned"),("forced2a","forced2b"),("forced5a","forced5b"))
SIZE=192

def previous():
    retry.failed_stage();discard.previous()
    u=json.loads(UNITY.read_text());q=u["observed"]
    need(u["run"]==49184470751 and u["head"]=="40c7f6a4d3aab608a02347825b1b7bfea6652e82" and u["conclusion"]=="success" and u["independent_aggregate_pass"] and u["cleanup_pass"],"unity_receipt")
    need(q["actual_unity_emitted_two_route_type_repair_verified"] and q["both_full_native_route_population"] and q["baseline_mismatch_route_ordinals"]==q["corrected_route_ordinals"]==ROUTES and not q["regressed_route_ordinals"] and q["untouched_expected_module_entries"]==q["untouched_debug_stripped_module_sets_equal"]==54 and not q["actual_visibility_verified"],"unity_scope")
    d=json.loads(DISCARD.read_text());r=d["observed"]
    need(d["run"]==49161164139 and d["conclusion"]=="success" and d["independent_aggregate_pass"] and d["cleanup_pass"] and r["draw_count"]==48 and r["all_staged_files_unchanged"] and r["original_mesh_material_object_identity_verified"] and all(v["classification"]=="discard_bypass_no_coverage" and v["positive_control_valid"] and v["prior_invisibility_reproduced"] for v in r["views"]),"discard_receipt")
    return q,r

def block0(text):
    blocks=list(re.finditer(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",text))
    need(len(blocks)==3,"block_layout")
    return blocks[0]

def body_rows(text,request):
    m=block0(text);block=m.group()
    routes=request["passes"][0]["routes"]
    need(len(routes)==16 and sum(r["projected"] for r in routes)==8,"route_scope")
    keys=[r["keywords"] for r in routes]
    universe=sorted(set().union(*(set(k) for k in keys)))
    need(set(universe)<=native.pragma.PUBLIC and len({tuple(k) for k in keys})==16,"keyword_scope")
    bounds=[]
    for i,k in enumerate(keys):
        cond=" && ".join(("" if name in k else "!")+"defined("+name+")" for name in universe) or "1"
        token="\n"+("#if " if i==0 else "#elif ")+cond+"\n"
        need(block.count(token)==1,"branch_identity")
        j=block.index(token);bounds.append((j,j+len(token)))
    tail="\n#else\n#error Unmapped_original_keyword_set\n#endif\n\nENDHLSL"
    need(block.endswith(tail) and all(a[0]<b[0] for a,b in zip(bounds,bounds[1:])),"branch_identity")
    rows=[]
    for i,(a,b) in enumerate(bounds):
        end=bounds[i+1][0] if i+1<len(bounds) else len(block)-len(tail)
        need(b<end,"branch_identity")
        rows.append(dict(keywords=keys[i],body=block[b:end]))
    need(native.block(0,rows,True)==block,"branch_reverse")
    return rows

def state_candidates(base,pinned,request):
    b=base.decode("utf-8");p=pinned.decode("utf-8")
    need(native.sl.unity_varying_semantics(unity.renamed(p,unity.PINNED,native.NAMES[1]))==b,"pin_reverse")
    state=vis.state_clone(base);pstate=vis.state_clone(pinned)
    pstate=unity.renamed(pstate.decode(),vis.STATE_NAME,PIN_NAME).encode()
    need(native.sl.unity_varying_semantics(unity.renamed(pstate.decode(),PIN_NAME,vis.STATE_NAME)).encode()==state,"state_reverse")
    rs=[body_rows(x.decode(),request) for x in (state,pstate)]
    need([i for i,(x,y) in enumerate(zip(*rs,strict=True)) if x!=y]==ROUTES,"changed_routes")
    clones=[]
    for i in ROUTES:
        for arm,shader in enumerate((state,pstate)):
            text=shader.decode();m=block0(text);body=rs[arm][i]["body"]
            # Body already translated from this original serialized route. No
            # public route macro may affect its fixed diagnostic compilation.
            need(not any(re.search(r"\b"+re.escape(k)+r"\b",body) for k in native.pragma.PUBLIC),"fixed_body_keyword_reference")
            program="\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan",body,"ENDHLSL"])
            changed=text[:m.start()]+program+text[m.end():]
            label="Hidden/GT/P05VaryingFixed%d%s"%(i,"A" if arm==0 else "B")
            out=unity.renamed(changed,vis.STATE_NAME if arm==0 else PIN_NAME,label)
            need(block0(out).group()==program and "multi_compile" not in program and "#error Unmapped_original_keyword_set" not in program,"fixed_body")
            clones.append(out.encode())
        a,b=clones[-2:];aa=exported_shader_identity(a.decode());bb=exported_shader_identity(b.decode())
        need(native.sl.unity_varying_semantics(unity.renamed(b.decode(),bb,aa)).encode()==a,"fixed_reverse")
    return state,pstate,clones

def host_controls(a,clones):
    witness.previous()
    r=json.loads((BASE/"p05-top-varying-pin-witness-actual-49181369434.json").read_text())
    q=r["observed"];out=[]
    with tempfile.TemporaryDirectory(prefix="gt-fixed-varying-",dir=a.out.parent) as td:
        root=Path(td)
        for j,raw in enumerate(clones):
            ordinal=ROUTES[j//2];arm=j%2
            code=re.sub(r"(?m)^#pragma [^\n]*\n","",block0(raw.decode()).group()[len("HLSLPROGRAM\n"):-len("\nENDHLSL")])
            report=witness.summarize(*witness.compile_pair(code,[],root))
            label="unity_shaped_unpinned" if arm==0 else "host_pinned"
            need(report==q["rows"][ordinal]["comparisons"][label],"fixed_host_interface_replay")
            out.append(dict(route_ordinal=ordinal,pinned=bool(arm),complete=report["complete_scalar_vector_contract"],type_match=report["all_decoded_fragment_locations_type_match"]))
    return out

def native_stage(a):
    q,_=previous();captured=[];original=native.stage
    def capture(args):
        result=original(args)
        files=[(args.project/("Assets/GTNative%d.shader"%i)).read_bytes() for i in (0,1)]
        captured.append((result,files))
        return result
    with patch.object(native,"stage",side_effect=capture):
        observed=retry.stage(a)
    need(observed==q["source_stage"] and len(captured)==1,"unity_stage_replay")
    s,shaders=captured[0];req=(a.project/"GTNativeRequests.json").read_bytes()
    pinned=(a.project/"Assets/GTNative1.shader").read_bytes()
    need([sha(shaders[1]),sha(pinned)]==observed["shader_sha256"] and sha(req)==s["request_sha256"]==observed["request_sha256"],"native_hashes")
    state,pstate,clones=state_candidates(shaders[1],pinned,json.loads(req))
    controls=host_controls(a,clones)
    need(len(controls)==4 and [x["type_match"] for x in controls]==[False,True,False,True],"fixed_host_interface_replay")
    for i,x in enumerate(shaders):(a.project/("Assets/GTNative%d.shader"%i)).write_bytes(x)
    (a.project/"GTPinned.shader").write_bytes(pinned)
    (a.project/"GTFixedPreflight.json").write_text(json.dumps(dict(controls=controls,state_sha256=sha(state),pinned_state_sha256=sha(pstate),fixed_sha256=[sha(x) for x in clones]),sort_keys=True))
    need([sha(x) for x in shaders]==s["shader_sha256"],"native_hashes")
    return s

def stage(a):
    u,p=previous()
    s=discard.stage(a)
    need(discard.scope(s)==discard.scope(p["source_stage"]),"discard_stage_replay")
    baseline=a.candidate.read_bytes();pinned=a.pinned_candidate.read_bytes();req=a.native_request.read_bytes()
    need([sha(baseline),sha(pinned)]==u["source_stage"]["shader_sha256"] and sha(req)==u["source_stage"]["request_sha256"],"unity_source_hashes")
    state,pstate,clones=state_candidates(baseline,pinned,json.loads(req))
    f=json.loads(a.fixed_preflight.read_text())
    need(f["state_sha256"]==sha(state) and f["pinned_state_sha256"]==sha(pstate) and f["fixed_sha256"]==[sha(x) for x in clones] and f["controls"]==[dict(route_ordinal=i,pinned=bool(j),complete=True,type_match=bool(j)) for i in ROUTES for j in (0,1)],"fixed_preflight")
    rq=a.probe/"GTMeshDrawRequest.json";raw=rq.read_bytes()
    need(sha(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);need((a.probe/q["statePath"]).read_bytes()==state and len(q["files"])==23,"baseline_state")
    q["pinnedStatePath"]="Assets/GTVisibilityPinnedState.shader"
    q["forcedPaths"]=["Assets/GTVisibilityFixed%d%s.shader"%(i,j) for i in ROUTES for j in ("A","B")]
    q["nativeRouteRequest"]=json.loads(req)
    for rel,data in zip([q["pinnedStatePath"],*q["forcedPaths"]],[pstate,*clones],strict=True):
        dest=a.probe/rel;need(not dest.exists(),"clone_collision");dest.write_bytes(data)
        q["files"].append(dict(path=rel,sha256=sha(data)))
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();rq.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshDiscardProbe.cs").unlink();shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05TopMeshVaryingDrawProbe.cs")
    s.update(status="STAGED_P05_TOP_MESH_VARYING_DRAW",prior_unity_run=49184470751,prior_discard_run=49161164139,prior_discard_stage_invariants_replayed=True,exact_unity_source_candidate_replay=True,source_fixed_route_ordinals=ROUTES,fixed_host_preflight=f,request_sha256=sha(raw),readback_arms=list(ARMS),background_count=2,draw_count_expected=114)
    return s

def mask(data,bg,channels=3):
    need(len(data)==len(bg)==SIZE*SIZE*4,"readback_extent")
    return [max(abs(data[i+j]-bg[i+j]) for j in range(channels))>4 for i in range(0,len(data),4)]

def pair_measure(reads,before,after):
    a=[mask(x[before],x["clear"]) for x in reads];b=[mask(x[after],x["clear"]) for x in reads]
    ua=[x or y for x,y in zip(*a,strict=True)];ub=[x or y for x,y in zip(*b,strict=True)]
    rgba=[sum(mask(x[after],x["clear"],4)) for x in reads]
    return dict(before_rgb_union=sum(ua),after_rgb_union=sum(ub),before_rgb_by_background=list(map(sum,a)),after_rgb_by_background=list(map(sum,b)),after_rgba_by_background=rgba,after_only_rgb_pixels=sum(y and not x for x,y in zip(ua,ub,strict=True)),before_only_rgb_pixels=sum(x and not y for x,y in zip(ua,ub,strict=True)),rgb_changed_pixels_by_background=[sum(mask(x[before],x[after])) for x in reads])

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_MESH_VARYING_DRAW" and s["prior_discard_stage_invariants_replayed"] and s["exact_unity_source_candidate_replay"] and s["source_fixed_route_ordinals"]==ROUTES and s["readback_arms"]==list(ARMS) and s["background_count"]==2,"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    flags=("softwareVulkan","linear","identityMatches","meshShapeMatches","nativeForwardBaseVerified","stateForwardBaseVerified","vertexMarkerForwardBaseVerified","referenceMarkerVerified","discardBypassForwardBaseVerified","pinnedStateForwardBaseVerified","forcedRoutesForwardBaseVerified","complete")
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and all(r[k] for k in flags) and r["views"]==3 and r["draws"]==114,"editor_receipt")
    need(len(q["files"])==len({f["path"] for f in q["files"]})==28 and all((a.probe/f["path"]).is_file() and sha((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"]),"file_drift")
    state=(a.probe/q["statePath"]).read_bytes();pinned=(a.probe/q["pinnedStatePath"]).read_bytes()
    f=s["fixed_host_preflight"]
    need(sha(state)==f["state_sha256"] and sha(pinned)==f["pinned_state_sha256"] and [sha((a.probe/p).read_bytes()) for p in q["forcedPaths"]]==f["fixed_sha256"],"clone_hashes")
    need(native.sl.unity_varying_semantics(unity.renamed(pinned.decode(),PIN_NAME,vis.STATE_NAME)).encode()==state,"state_reverse")
    views=[]
    for i in range(3):
        reads=[{k:(a.probe/"ProbeResults"/("view-%d-bg%d-%s.rgba"%(i,b,k))).read_bytes() for k in ARMS} for b in (0,1)]
        need(all(len(x)==SIZE*SIZE*4 for b in reads for x in b.values()),"readback_extent")
        clears=[b["clear"] for b in reads]
        distinct=all(max(abs(clears[0][j+k]-clears[1][j+k]) for k in range(3))>=32 for j in range(0,len(clears[0]),4))
        repeats=all(b[n]==b[n+"2"] for b in reads for n in PAIRS)
        controls=[{n:split.measure(b[n],b["clear"]) for n in ("a","vertex-marker","reference-marker")} for b in reads]
        no_magenta=all(split.measure(b[n],b["clear"])["magenta"]==0 for b in reads for n in PAIRS)
        valid=distinct and repeats and no_magenta and controls[0]["a"]["covered"]==[197,198,102][i] and all(c["a"]["covered"]>=32 and c["a"]["white"]==c["a"]["covered"] and all(c[n]["marker"]==c[n]["covered"]>=32 for n in ("vertex-marker","reference-marker")) for c in controls)
        pairs={k:pair_measure(reads,a,b) for k,(a,b) in zip(("native","fixed2","fixed5"),COMPARE,strict=True)}
        for v in pairs.values():
            v["classification"]="inconclusive_control" if not valid else "new_rgb_coverage" if v["before_rgb_union"]==0 and v["after_rgb_union"]>=32 else "no_rgb_change_observed" if not any(v["rgb_changed_pixels_by_background"]) else "rgb_difference_observed"
        views.append(dict(view_ordinal=i,backgrounds_distinct=distinct,repeated_readbacks_byte_exact=repeats,positive_controls=controls,no_magenta=no_magenta,positive_control_valid=valid,pairs=pairs))
    return dict(status="OBSERVED_P05_TOP_MESH_VARYING_DRAW",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,draw_count=114,background_count=2,views=views,staged_files_compared=28,all_staged_files_unchanged=True,native_new_rgb_coverage_views=sum(v["pairs"]["native"]["classification"]=="new_rgb_coverage" for v in views),fixed_route_new_rgb_coverage_views={k:sum(v["pairs"][k]["classification"]=="new_rgb_coverage" for v in views) for k in ("fixed2","fixed5")},fixed_source_body_selection_only=True,actual_runtime_native_route_verified=False,fragment_invocation_count_verified=False,original_pc_pixel_equivalence_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();discard.selftest()
    c0=bytes((0,0,0,255))*(SIZE*SIZE);c1=bytes((255,255,255,0))*(SIZE*SIZE)
    rgb=bytes((0,0,0,255))*32+c1[32*4:]
    reads=[dict(clear=c0,a=c0,b=c0),dict(clear=c1,a=c1,b=rgb)]
    q=pair_measure(reads,"a","b")
    need(q["before_rgb_union"]==0 and q["after_rgb_union"]==q["after_only_rgb_pixels"]==32 and q["after_rgb_by_background"]==[0,32],"dual_clear_fixture")
    need(len(ARMS)==19 and len(set(ARMS))==19 and EDITOR.is_file(),"fixture")
    print("GT_P05_TOP_MESH_VARYING_DRAW_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","native","stage","verify"))
    for k in ("source","supplemental","checkout","project","work","trace","mesh-trace","source-report","shape-report","candidate","pinned-candidate","native-request","fixed-preflight","preflight","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        log=a.out.parent/("gt-p05-mesh-varying-"+a.mode+"-private.log")
        with log.open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q={"native":native_stage,"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MESH_VARYING_DRAW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"unity_receipt","unity_scope","discard_receipt","block_layout","route_scope","keyword_scope","branch_identity","branch_reverse","pin_reverse","state_reverse","changed_routes","fixed_body_keyword_reference","fixed_body","fixed_reverse","fixed_host_interface_replay","unity_stage_replay","native_hashes","discard_stage_replay","unity_source_hashes","fixed_preflight","request_sha","baseline_state","clone_collision","readback_extent","stage_receipt","editor_receipt","file_drift","clone_hashes","paths"}
        print("GT_P05_TOP_MESH_VARYING_DRAW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
