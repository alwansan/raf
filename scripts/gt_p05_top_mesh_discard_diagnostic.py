#!/usr/bin/env python3
"""Diagnostic-only removal of ForwardBase discard statements on original Mesh.
Replay the previous stage-split probe; never install a bypass in the game.
"""
import argparse,contextlib,copy,json,re,shutil,tempfile
from pathlib import Path
from scripts import gt_p05_top_weighted_residual_mesh_stage_split as split
from scripts import gt_p05_top_fragment_termination_audit as frag
from scripts.restore_builtin_shaders import exported_shader_identity
vis=split.vis
old=split.old
need=split.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
SPLIT=BASE/"p05-top-mesh-stage-split-actual-49135580862.json"
FRAG=BASE/"p05-top-fragment-termination-audit-actual-49146351807.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshDiscardProbe.cs")
ARMS=split.ARMS+("discard-bypass","discard-bypass2")
NAME="Hidden/GT/P05VisibilityDiscardBypass"
TOKEN="/* GT_DIAGNOSTIC_DISCARD_BYPASS */ ;"

def previous():
    split.previous();native=frag.prior()
    s=json.loads(SPLIT.read_text());q=s["observed"]
    f=json.loads(FRAG.read_text());t=f["observed"]
    need(s["run"]==49135580862 and s["conclusion"]=="success" and s["independent_aggregate_pass"] and s["cleanup_pass"] and q["draw_count"]==42 and q["all_staged_files_unchanged"] and all(v["classification"]=="source_vertex_visible_with_marker" for v in q["views"]),"prior_split")
    need(f["run"]==49146351807 and f["head"]=="2a883952856c6aa07102797c8624bbd4ffc5c389" and f["conclusion"]=="success" and f["independent_aggregate_pass"] and f["cleanup_pass"] and t["exact_native_stage_replay"] and len(t["rows"])==16 and t["termination_presence_changes_raw"]==t["termination_presence_changes_named"]==0 and all(r[k]["termination"]==r[k]["kill"]==1 for r in t["rows"] for k in ("original_translated","raw_hlsl_roundtrip","named_combined_host")),"prior_fragment")
    return q,t,native

def bypass(raw):
    text=raw.decode("utf-8")
    need(exported_shader_identity(text)==vis.STATE_NAME and TOKEN not in text,"state_name")
    blocks=list(re.finditer(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",text))
    need(len(blocks)==3,"pass_layout")
    b=blocks[0];original=b.group()
    need("#pragma vertex gt_vs_main" in original and "#pragma fragment gt_fs_main" in original,"entrypoints")
    changed,n=re.subn(r"\bdiscard;",lambda _:TOKEN,original)
    need(n==16 and not re.search(r"\bdiscard\s*;",changed) and changed.replace(TOKEN,"discard;")==original,"discard_population")
    out=text[:b.start()]+changed+text[b.end():]
    old_header='Shader "'+vis.STATE_NAME+'" {'
    new_header='Shader "'+NAME+'" {'
    need(out.count(old_header)==1,"clone_header")
    out=out.replace(old_header,new_header,1)
    need(exported_shader_identity(out)==NAME and out.replace(new_header,old_header,1).replace(TOKEN,"discard;")==text,"reversible_clone")
    return out.encode()

def preflight(a):
    _,_,native=previous()
    raw=a.candidate.read_bytes();request=a.native_request.read_bytes()
    need(old.imp.digest(raw)==native["shader_sha256"][1] and old.imp.digest(request)==native["request_sha256"],"native_identity")
    state=vis.state_clone(raw);clone=bypass(state)
    req=json.loads(request);routes=req["passes"][0]["routes"]
    need(len(routes)==16 and sum(r["projected"] for r in routes)==8,"route_population")
    q=[]
    with tempfile.TemporaryDirectory(prefix="gt-discard-preflight-",dir=a.out.parent) as td:
        root=Path(td);src=root/"route.hlsl";spv=root/"route.spv"
        for raw_shader in (state,clone):
            block=re.findall(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",raw_shader.decode("utf-8"))[0]
            src.write_text(re.sub(r"(?m)^#pragma [^\n]*\n","",block))
            rows=[]
            for r in routes:
                spv.unlink(missing_ok=True)
                frag.run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S","frag","-e","gt_fs_main","-DSHADER_STAGE_FRAGMENT=1",*[f"-D{k}=1" for k in r["keywords"]],"-o",str(spv),str(src)])
                rows.append(frag.inspect(spv))
            q.append(rows)
    need(all(x["termination"]==x["kill"]==1 for x in q[0]) and all(x["termination"]==0 for x in q[1]),"termination_preflight")
    return dict(status="STAGED_P05_TOP_DISCARD_PREFLIGHT",source_state_sha256=old.imp.digest(state),diagnostic_shader_sha256=old.imp.digest(clone),routes=16,original_routes_with_kill=16,bypass_routes_with_termination=0,original_image_samples=[x["image_samples"] for x in q[0]],bypass_image_samples=[x["image_samples"] for x in q[1]],host_compiler_only=True,production=False,game=False,device=False,XAPK=False)

def scope(s):
    p=copy.deepcopy(s)
    for x in (p,p["material_stage"]):
        h=x.pop("request_sha256");need(type(h) is str and re.fullmatch(r"[0-9a-f]{64}",h) is not None,"digest_scope")
    d=p.pop("previous_export_request_digest_equal")
    need(set(d)=={"mesh_request","material_request"} and all(type(v) is bool for v in d.values()),"digest_scope")
    return p

def stage(a):
    q,_,_=previous();s=split.stage(a)
    need(scope(s)==scope(q["source_stage"]),"stage_split_replay")
    p=json.loads(a.preflight.read_text())
    need(p["status"]=="STAGED_P05_TOP_DISCARD_PREFLIGHT" and p["routes"]==p["original_routes_with_kill"]==16 and p["bypass_routes_with_termination"]==0,"preflight_receipt")
    req=a.probe/"GTMeshDrawRequest.json";raw=req.read_bytes()
    need(old.imp.digest(raw)==s["request_sha256"],"request_sha")
    r=json.loads(raw);state=(a.probe/r["statePath"]).read_bytes();clone=bypass(state)
    need(old.imp.digest(state)==p["source_state_sha256"] and old.imp.digest(clone)==p["diagnostic_shader_sha256"],"preflight_byte_replay")
    path="Assets/GTVisibilityDiscardBypass.shader";need(not (a.probe/path).exists(),"clone_collision")
    (a.probe/path).write_bytes(clone);r["discardBypassPath"]=path;r["files"].append(dict(path=path,sha256=old.imp.digest(clone)))
    raw=json.dumps(r,sort_keys=True,separators=(",",":")).encode();req.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshStageSplitProbe.cs").unlink();shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05TopMeshDiscardProbe.cs")
    s.update(status="STAGED_P05_TOP_MESH_DISCARD_DIAGNOSTIC",prior_stage_split_run=49135580862,prior_fragment_audit_run=49146351807,prior_stage_split_invariants_replayed=True,discard_tokens_replaced=16,exact_preflight_shader_replay=True,preflight=p,request_sha256=old.imp.digest(raw),readback_arms=list(ARMS))
    return s

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_MESH_DISCARD_DIAGNOSTIC" and s["prior_stage_split_invariants_replayed"] and s["exact_preflight_shader_replay"] and s["discard_tokens_replaced"]==16,"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(old.imp.digest(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and r["softwareVulkan"] and r["linear"] and r["identityMatches"] and r["meshShapeMatches"] and r["nativeForwardBaseVerified"] and r["stateForwardBaseVerified"] and r["vertexMarkerForwardBaseVerified"] and r["referenceMarkerVerified"] and r["discardBypassForwardBaseVerified"] and r["complete"] and r["views"]==3 and r["draws"]==48,"editor_receipt")
    state=(a.probe/q["statePath"]).read_bytes();clone=(a.probe/q["discardBypassPath"]).read_bytes()
    need(len(q["files"])==23 and len({f["path"] for f in q["files"]})==23 and vis.state_clone((a.probe/q["shaderPath"]).read_bytes())==state and split.vertex_marker(state)==(a.probe/q["vertexMarkerPath"]).read_bytes() and split.reference_marker()==(a.probe/q["referenceMarkerPath"]).read_bytes() and bypass(state)==clone and old.imp.digest(clone)==s["preflight"]["diagnostic_shader_sha256"],"clone_replay")
    unchanged=sum((a.probe/f["path"]).is_file() and old.imp.digest((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"])
    need(unchanged==23,"file_drift")
    views=[]
    for i in range(3):
        reads={k:(a.probe/"ProbeResults"/("view-%d-%s.rgba"%(i,k))).read_bytes() for k in ARMS}
        bg=reads["clear"];arms={k:split.measure(reads[k],bg) for k in ARMS[1:]}
        pairs=(("a","a2"),("direct-b","direct-b2"),("direct-state","direct-state2"),("vertex-marker","vertex-marker2"),("reference-marker","reference-marker2"),("discard-bypass","discard-bypass2"))
        reps={k:reads[k]==reads[k2] for k,k2 in pairs}
        a0=arms["a"];v=arms["vertex-marker"];ref=arms["reference-marker"];b=arms["discard-bypass"]
        valid=all(reps.values()) and a0["covered"]==[197,198,102][i] and a0["white"]==a0["covered"] and ref["marker"]>=32 and ref["marker"]==ref["covered"] and v["marker"]>=32 and v["marker"]==v["covered"] and all(x["magenta"]==0 for x in arms.values())
        invisible=all(arms[k]["covered"]==0 for k in ("b","direct-b","state","direct-state"))
        classification="inconclusive_control" if not valid else "prior_invisibility_not_reproduced" if not invisible else "discard_bypass_restores_coverage" if b["covered"]>=32 else "discard_bypass_no_coverage" if b["covered"]==0 else "inconclusive_low_coverage"
        views.append(dict(view_ordinal=i,arms=arms,repeats_byte_exact=reps,baseline_comparisons={k:old.compare(bg,reads["a"],reads[k],reads["a2"]) for k in ("b","state","direct-a","direct-b","direct-state","vertex-marker","reference-marker","discard-bypass")},classification=classification,positive_control_valid=valid,prior_invisibility_reproduced=invisible))
    return dict(status="OBSERVED_P05_TOP_MESH_DISCARD_DIAGNOSTIC",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,forwardbase_zero_three_lanes_verified=True,draw_count=48,views=views,staged_files_compared=23,all_staged_files_unchanged=True,diagnostic_only=True,compiler_optimization_may_change=True,discard_bypass_coverage_views=sum(v["classification"]=="discard_bypass_restores_coverage" for v in views),original_runtime_cause_verified=False,original_pc_pixel_equivalence_verified=False,restored_original_shader_visibility_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    split.selftest();frag.selftest();previous()
    fixture=('Shader "'+vis.STATE_NAME+'" {\nSubShader {\n'+''.join('Pass {\nHLSLPROGRAM\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n'+("if (x) discard;\n"*16 if i==0 else "if (x) discard;\n")+'ENDHLSL\n}\n' for i in range(3))+'}\n}\n').encode()
    out=bypass(fixture)
    need(out.count(TOKEN.encode())==16 and out.count(b"discard;")==2,"fixture")
    for bad in (fixture.replace(b"discard;",b"clip(-1);",1),fixture.replace(b"#pragma fragment gt_fs_main",b"#pragma fragment other",1)):
        try:bypass(bad)
        except ValueError:pass
        else:raise AssertionError("invalid diagnostic edit accepted")
    print("GT_P05_TOP_DISCARD_DIAGNOSTIC_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","preflight","stage","verify"))
    for k in ("source","supplemental","checkout","project","trace","mesh-trace","source-report","shape-report","candidate","native-request","preflight","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-draw-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q={"preflight":preflight,"stage":stage,"verify":verify}[a.mode](a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_DISCARD_DIAGNOSTIC_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_split","prior_fragment","state_name","pass_layout","entrypoints","discard_population","clone_header","reversible_clone","native_identity","route_population","termination_preflight","tool_exit","fragment_model","digest_scope","stage_split_replay","preflight_receipt","request_sha","preflight_byte_replay","clone_collision","stage_receipt","editor_receipt","clone_replay","file_drift","paths","source_stage_invariants"}
        print("GT_P05_TOP_DISCARD_DIAGNOSTIC_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
