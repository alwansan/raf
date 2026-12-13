#!/usr/bin/env python3
"""Original Mesh visibility stage isolation; diagnostic clones only.

The source vertex body is retained and a constant-output fragment is selected.
A separate UnityObjectToClipPos/constant-output shader is a positive geometry
control. Absence of coverage is not proof of a specific runtime root cause.
"""
import argparse,contextlib,copy,json,re,shutil
from pathlib import Path
from scripts import gt_p05_top_weighted_residual_mesh_visibility as vis
from scripts.restore_builtin_shaders import exported_shader_identity
old=vis.old
need=vis.need
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-mesh-visibility-actual-49123945496.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshStageSplitProbe.cs")
ARMS=vis.ARMS+("vertex-marker","vertex-marker2","reference-marker","reference-marker2")
VERTEX_NAME="Hidden/GT/P05VisibilityVertexMarker"
REFERENCE_NAME="Hidden/GT/P05VisibilityReferenceMarker"
MARKER="float4 gt_visibility_marker_fs() : SV_Target0 { return float4(0.125,0.75,0.25,1.0); }"

def previous():
    vis.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49123945496 and r["head"]=="a734301bb5c00100cfbe5d9aded77e599ecfb5f9" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["private_handoff_pass"],"prior_receipt")
    need(q["draw_count"]==30 and q["all_staged_files_unchanged"] and q["original_mesh_material_object_identity_verified"] and len(q["views"])==3 and not r["restored_visibility_observed"],"prior_scope")
    for i,v in enumerate(q["views"]):
        need(v["arms"]["a"]["covered"]==[197,198,102][i] and all(v["arms"][k]["covered"]==0 for k in ("b","state","direct-b","direct-state")) and v["baseline_repeat_byte_exact"] and v["direct_original_repeat_byte_exact"] and v["direct_state_repeat_byte_exact"],"prior_visibility")
    return q

def vertex_marker(raw):
    text=raw.decode("utf-8")
    need(exported_shader_identity(text)==vis.STATE_NAME,"state_shader_identity")
    matches=list(re.finditer(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",text))
    need(len(matches)==3,"marker_pass_layout")
    m=matches[0];block=m.group()
    orig="#pragma fragment gt_fs_main"
    repl="#pragma fragment gt_visibility_marker_fs"
    need(block.count(orig)==1 and "#pragma vertex gt_vs_main" in block and "gt_visibility_marker_fs" not in text,"marker_entrypoints")
    changed=block.replace(orig,repl).replace("\nENDHLSL","\n"+MARKER+"\nENDHLSL")
    need(changed.replace(repl,orig).replace("\n"+MARKER+"\nENDHLSL","\nENDHLSL")==block,"marker_source_preservation")
    out=text[:m.start()]+changed+text[m.end():]
    out,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',lambda _: 'Shader "'+VERTEX_NAME+'" {',out)
    need(n==1 and exported_shader_identity(out)==VERTEX_NAME,"marker_shader_name")
    after=list(re.finditer(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",out))
    need(len(after)==3 and [x.group() for x in after[1:]]==[x.group() for x in matches[1:]],"marker_other_passes")
    return out.encode()

def reference_marker():
    return ('''Shader "'''+REFERENCE_NAME+'''" {
SubShader {
Pass {
Tags { "LightMode" = "ForwardBase" }
Blend Off
BlendOp Add
ColorMask RGBA
AlphaToMask Off
ZClip On
ZTest Always
ZWrite Off
Cull Off
Offset 0, 0
Lighting Off
HLSLPROGRAM
#pragma target 5.0
#pragma vertex gt_reference_vs
#pragma fragment gt_visibility_marker_fs
#pragma use_dxc vulkan
#include "UnityCG.cginc"
float4 gt_reference_vs(float4 vertex : POSITION) : SV_POSITION { return UnityObjectToClipPos(vertex); }
'''+MARKER+'''
ENDHLSL
}
}
}
''').encode()

def replay_scope(current,previous):
    # Request SHA256 authenticates its own freshly exported GUIDs, paths and
    # asset bytes. It is not an invariant source-object identifier across exports.
    # Preserve every other observed stage field, including nested material census.
    a=copy.deepcopy(current);b=copy.deepcopy(previous)
    equal={}
    for name,x,y in (("mesh_request",a,b),("material_request",a["material_stage"],b["material_stage"])):
        hx=x.pop("request_sha256");hy=y.pop("request_sha256")
        need(all(type(v) is str and re.fullmatch(r"[0-9a-f]{64}",v) for v in (hx,hy)),"cross_export_digest_schema")
        equal[name]=hx==hy
    if a!=b:
        # Publish only approved static field paths, not values or private hashes.
        keys=set(a)|set(b)
        differences=sorted(k for k in keys if a.get(k)!=b.get(k))
        allowed=set(b)
        safe=[k if k in allowed else "unexpected_field" for k in differences]
        if "material_stage" in differences:
            x=a["material_stage"];y=b["material_stage"]
            safe.extend("material_stage."+k if k in y else "material_stage.unexpected_field" for k in sorted(set(x)|set(y)) if x.get(k)!=y.get(k))
        print("GT_P05_TOP_STAGE_SPLIT_REPLAY_DIFF_FIELDS "+json.dumps(safe,separators=(",",":")))
        raise ValueError("source_stage_invariants")
    return equal

def stage(a):
    prior=previous();s=vis.stage(a)
    equal=replay_scope(s,prior["source_stage"])
    req=a.probe/"GTMeshDrawRequest.json";raw=req.read_bytes()
    need(old.imp.digest(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw)
    for key,name,data in (("vertexMarkerPath","GTVisibilityVertexMarker.shader",vertex_marker((a.probe/q["statePath"]).read_bytes())),("referenceMarkerPath","GTVisibilityReferenceMarker.shader",reference_marker())):
        path="Assets/"+name
        need(not (a.probe/path).exists(),"marker_collision")
        (a.probe/path).write_bytes(data)
        q[key]=path;q["files"].append(dict(path=path,sha256=old.imp.digest(data)))
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();req.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshVisibilityProbe.cs").unlink()
    shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05TopMeshStageSplitProbe.cs")
    s.update(status="STAGED_P05_TOP_MESH_STAGE_SPLIT",prior_visibility_run=49123945496,request_sha256=old.imp.digest(raw),readback_arms=list(ARMS),original_vertex_body_preserved=True,diagnostic_fragment_entry_only=True,reference_unity_clip_transform=True,source_stage_invariants_replayed=True,previous_export_request_digest_equal=equal,previous_export_exact_asset_byte_identity_verified=False)
    return s

def measure(data,bg):
    c,w,m,h=old.pixels(data,bg)
    # RGBA32 linear target, tolerance 2 quantization levels around the marker.
    marker=sum(hit and all(abs(data[i*4+j]-v)<=2 for j,v in enumerate((32,191,64))) for i,hit in enumerate(c))
    return dict(covered=sum(c),white=sum(w),magenta=sum(m),chromatic=sum(h),marker=marker)

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_MESH_STAGE_SPLIT" and s["prior_visibility_run"]==49123945496 and s["original_vertex_body_preserved"] and s["diagnostic_fragment_entry_only"] and s["reference_unity_clip_transform"] and s["source_stage_invariants_replayed"] and set(s["previous_export_request_digest_equal"])=={"mesh_request","material_request"} and all(type(x) is bool for x in s["previous_export_request_digest_equal"].values()) and not s["previous_export_exact_asset_byte_identity_verified"],"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(old.imp.digest(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and r["softwareVulkan"] and r["linear"] and r["identityMatches"] and r["meshShapeMatches"] and r["nativeForwardBaseVerified"] and r["stateForwardBaseVerified"] and r["vertexMarkerForwardBaseVerified"] and r["referenceMarkerVerified"] and r["complete"] and r["views"]==3 and r["draws"]==42,"editor_receipt")
    need(len(q["files"])==22 and len({f["path"] for f in q["files"]})==22 and vis.state_clone((a.probe/q["shaderPath"]).read_bytes())==(a.probe/q["statePath"]).read_bytes() and vertex_marker((a.probe/q["statePath"]).read_bytes())==(a.probe/q["vertexMarkerPath"]).read_bytes() and reference_marker()==(a.probe/q["referenceMarkerPath"]).read_bytes(),"marker_replay")
    unchanged=sum((a.probe/f["path"]).is_file() and old.imp.digest((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"])
    need(unchanged==22,"file_drift")
    views=[]
    for i in range(3):
        reads={k:(a.probe/"ProbeResults"/("view-%d-%s.rgba"%(i,k))).read_bytes() for k in ARMS}
        bg=reads["clear"];arms={k:measure(reads[k],bg) for k in ARMS[1:]}
        reps={k:reads[k]==reads[k2] for k,k2 in (("a","a2"),("direct-b","direct-b2"),("direct-state","direct-state2"),("vertex-marker","vertex-marker2"),("reference-marker","reference-marker2"))}
        ref=arms["reference-marker"];v=arms["vertex-marker"]
        valid=all(reps.values()) and arms["a"]["covered"]==[197,198,102][i] and arms["a"]["white"]==arms["a"]["covered"] and ref["marker"]>=32 and ref["marker"]==ref["covered"] and all(x["magenta"]==0 for x in arms.values())
        if not valid:classification="inconclusive_control"
        elif arms["direct-state"]["covered"]!=0:classification="prior_invisibility_not_reproduced"
        elif v["marker"]>=32 and v["marker"]==v["covered"]:classification="source_vertex_visible_with_marker"
        elif v["covered"]==0:classification="source_vertex_marker_no_coverage"
        else:classification="inconclusive_marker"
        views.append(dict(view_ordinal=i,arms=arms,repeats_byte_exact=reps,baseline_comparisons={k:old.compare(bg,reads["a"],reads[k],reads["a2"]) for k in ("b","state","direct-a","direct-b","direct-state","vertex-marker","reference-marker")},classification=classification,positive_control_valid=valid))
    return dict(status="OBSERVED_P05_TOP_MESH_STAGE_SPLIT",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,forwardbase_zero_three_lanes_verified=True,draw_count=42,views=views,staged_files_compared=22,all_staged_files_unchanged=True,diagnostic_only=True,fragment_varyings_may_be_optimized=True,original_runtime_cause_verified=False,original_pc_pixel_equivalence_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    vis.selftest();prior=previous()
    fixture=copy.deepcopy(prior["source_stage"])
    need(replay_scope(fixture,prior["source_stage"])=={"mesh_request":True,"material_request":True},"replay_fixture")
    fixture["request_sha256"]="0"*64;fixture["material_stage"]["request_sha256"]="1"*64
    need(replay_scope(fixture,prior["source_stage"])=={"mesh_request":False,"material_request":False},"replay_fixture")
    for key in ("original_vertex_count","source_submeshes"):
        bad=copy.deepcopy(fixture);bad[key]+=1
        try:replay_scope(bad,prior["source_stage"])
        except ValueError as e:need(str(e)=="source_stage_invariants","replay_fixture")
        else:raise AssertionError("geometry invariant mismatch admitted")
    bad=copy.deepcopy(fixture);bad["material_stage"]["expected_bound_texture_slots"]+=1
    try:replay_scope(bad,prior["source_stage"])
    except ValueError as e:need(str(e)=="source_stage_invariants","replay_fixture")
    else:raise AssertionError("material invariant mismatch admitted")
    print("GT_P05_TOP_STAGE_SPLIT_REPLAY_CONTROLS_PASS")
    fixture=('Shader "'+vis.STATE_NAME+'" {\nSubShader {\n'+''.join('Pass {\nHLSLPROGRAM\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n// retained '+str(i)+'\nENDHLSL\n}\n' for i in range(3))+'}\n}\n').encode()
    out=vertex_marker(fixture)
    need(out.count(b"#pragma fragment gt_visibility_marker_fs")==1 and out.count(b"#pragma fragment gt_fs_main")==2 and out.count(b"#pragma vertex gt_vs_main")==3 and b"// retained 0" in out,"marker_control")
    for bad in (fixture.replace(b"#pragma fragment gt_fs_main",b"#pragma fragment other",1),fixture.replace(b"#pragma vertex gt_vs_main",b"#pragma vertex other",1)):
        try:vertex_marker(bad)
        except ValueError:pass
        else:raise AssertionError("invalid entrypoint accepted")
    need(exported_shader_identity(reference_marker().decode())==REFERENCE_NAME and MARKER.encode() in reference_marker(),"reference_control")
    bg=bytes([3,9,21,255])*(192*192);sample=bytes([32,191,64,255])+bg[4:]
    need(measure(sample,bg)["marker"]==1 and measure(bg,bg)["covered"]==0,"measurement_control")
    print("GT_P05_TOP_MESH_STAGE_SPLIT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","trace","mesh-trace","source-report","shape-report","candidate","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.probe.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-draw-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MESH_STAGE_SPLIT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","prior_visibility","state_shader_identity","marker_pass_layout","marker_entrypoints","marker_source_preservation","marker_shader_name","marker_other_passes","source_stage_invariants","cross_export_digest_schema","replay_fixture","request_sha","marker_collision","stage_receipt","editor_receipt","marker_replay","file_drift","paths"}
        print("GT_P05_TOP_MESH_STAGE_SPLIT_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
