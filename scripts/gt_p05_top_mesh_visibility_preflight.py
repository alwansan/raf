#!/usr/bin/env python3
"""Exact recovered shader/diagnostic clone Linux Vulkan editor preflight.
Only the direct-draw control uses authored geometry; no original Mesh or
Material, full export, Android, gameplay, or visibility repair claim.
"""
import argparse,contextlib,hashlib,json,os,re,shutil,stat
from pathlib import Path

FAILED=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-mesh-visibility-failed-49118830377.json")
TAG_FAILURE=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-mesh-visibility-editor-preflight-actual-49122067420.json")
NAME=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-original-name-unity-actual-49104221101.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshVisibilityPreflight.cs")
ARMS=("clear","auto","direct","direct2")
SIZE=192
MARKER="""Shader "Hidden/GT/VisibilityPreflightAuthored" {
SubShader {
Pass {
Tags { "LightMode" = "ForwardBase" }
Cull Off
ZTest Always
ZWrite Off
CGPROGRAM
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
float4 vert(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}
float4 frag():SV_Target {return float4(1,1,1,1);}
ENDCG
}
}
Fallback Off
}
"""
def need(x,label):
    if not x:raise ValueError(label)
def digest(b):return hashlib.sha256(b).hexdigest()
def prior():
    r=json.loads(FAILED.read_text());n=json.loads(NAME.read_text());q=n["observed"]
    need(r["run"]==49118830377 and r["conclusion"]=="failure" and r["failed_step"]==17 and r["editor_exit_code"]==2 and r["source_stage"]["all_source_hlsl_blocks_identical"] and not r["editor_readbacks_verified"],"failed_receipt")
    need(n["run"]==49104221101 and n["conclusion"]=="success" and n["independent_aggregate_pass"] and n["cleanup_pass"] and q["original_name_compile_verified"] and q["declaration_only_module_parity"],"native_receipt")
    t=json.loads(TAG_FAILURE.read_text());o=t["observed"]
    need(t["run"]==49122067420 and t["conclusion"]=="failure" and t["independent_aggregate_pass"] and t["cleanup_pass"] and o["phase"]=="marker_inspection" and o["failure_type"]=="InvalidOperationException" and o["readbacks_verified"]==0 and not o["old_shader_guard_pass"] and all(x["loaded"] and x["supported"] and x["errors"]==0 and x["forwardBaseCount"]==0 for x in (o["native_shader"],o["clone_shader"],o["authored_marker_shader"])),"tag_failure_receipt")
    return q["source_stage"]
def stage(a):
    from scripts import gt_p05_top_weighted_residual_original_name_unity as native
    from scripts import gt_p05_top_weighted_residual_mesh_visibility as vis
    expected=prior();s=native.stage(a)
    need(s==expected,"native_stage_replay")
    p=a.project/"Assets/GTNative0.shader";raw=p.read_bytes()
    need(digest(raw)==expected["shader_sha256"][0],"native_shader_sha")
    clone=vis.state_clone(raw)
    (a.project/"Assets/GTNative1.shader").unlink()
    d=a.project/"Assets/GTVisibilityStateControl.shader";d.write_bytes(clone)
    marker=a.project/"Assets/GTVisibilityAuthoredControl.shader";marker.write_text(MARKER)
    ed=a.project/"Assets/Editor";existing=list(ed.iterdir())
    need(len(existing)==1 and existing[0].is_file() and existing[0].suffix==".cs","editor_population")
    existing[0].unlink();shutil.copyfile(EDITOR,ed/"P05TopMeshVisibilityPreflight.cs")
    req=dict(nativePath="Assets/GTNative0.shader",clonePath="Assets/GTVisibilityStateControl.shader",markerPath="Assets/GTVisibilityAuthoredControl.shader",width=SIZE,height=SIZE)
    rawreq=json.dumps(req,sort_keys=True,separators=(",",":")).encode();(a.project/"GTVisibilityPreflightRequest.json").write_bytes(rawreq)
    (a.project/"ProjectSettings/ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  serializedVersion: 26\n  m_ActiveColorSpace: 1\n")
    return dict(status="STAGED_P05_TOP_MESH_VISIBILITY_PREFLIGHT",prior_failed_run=49118830377,prior_native_run=49104221101,exact_native_stage_replay=True,original_native_sha256=digest(raw),clone_sha256=digest(clone),marker_sha256=digest(marker.read_bytes()),request_sha256=digest(rawreq),all_source_hlsl_blocks_identical=True,expected_prior_guard_pass_count=3,expected_forwardbase_index=0,prior_tag_guard_failure_run=49122067420,marker_explicit_pass_zero_admitted_by_authored_single_pass=True,authored_geometry_only=True,full_export=False,game=False,device=False,XAPK=False,production=False)
def read_private(root,relative,maximum):
    p=root/relative
    if not p.exists():return None
    need(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()),"private_file")
    info=p.stat();need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and 0<info.st_size<=maximum,"private_extent")
    return p.read_bytes()
def inspect_shader(q):
    need(isinstance(q,dict),"shader_receipt")
    keys=("loaded","supported","hasError","subshaderInspectionCompleted","editorInspectionCompleted")
    counts=("passCount","materialPassCount","errors","forwardBaseCount","exactCaseForwardBaseCount","activeIdMatches","activeCaseFoldMatches","activeNoneCount","subshaderCount","activeDataPassCount","subshaderIdOrCaseFoldMatches","editorIdOrCaseFoldMatches")
    indices=("forwardBaseIndex","activeSubshaderIndex","subshaderForwardBaseIndex","editorForwardBaseIndex")
    need(all(type(q.get(k)) is bool for k in keys),"shader_booleans")
    need(all(type(q.get(k)) is int and 0<=q[k]<=4096 for k in counts),"shader_counts")
    need(all(type(q.get(k)) is int and -1<=q[k]<=4096 for k in indices),"shader_indices")
    need(q["forwardBaseCount"]<=q["passCount"] and q["exactCaseForwardBaseCount"]<=q["activeCaseFoldMatches"]<=q["forwardBaseCount"] and q["activeIdMatches"]<=q["forwardBaseCount"] and q["activeNoneCount"]<=q["passCount"],"active_tag_counts")
    need(q["forwardBaseCount"]<=q["activeIdMatches"]+q["activeCaseFoldMatches"],"active_tag_union")
    for c,i,b in (("forwardBaseCount","forwardBaseIndex",q["passCount"]),("subshaderIdOrCaseFoldMatches","subshaderForwardBaseIndex",64),("editorIdOrCaseFoldMatches","editorForwardBaseIndex",q["activeDataPassCount"])):
        need(q[c]<=b and -1<=q[i]<max(1,b) and (q[i]==-1)==(q[c]==0),"shader_tag")
    need(q["activeSubshaderIndex"]<q["subshaderCount"] or not q["subshaderInspectionCompleted"],"active_subshader")
    return {k:q[k] for k in (*keys,*counts,*indices)}

def lane_confirmed(q):
    return bool(q["loaded"] and q["supported"] and not q["hasError"] and q["errors"]==0 and q["passCount"]==q["materialPassCount"]==3 and q["activeSubshaderIndex"]==0 and q["subshaderInspectionCompleted"] and q["editorInspectionCompleted"] and q["activeDataPassCount"]==3 and q["subshaderIdOrCaseFoldMatches"]==q["editorIdOrCaseFoldMatches"]==1 and q["subshaderForwardBaseIndex"]==q["editorForwardBaseIndex"]==0)
def coverage(a,b):
    need(len(a)==len(b)==SIZE*SIZE*4,"readback_extent")
    covered=white=magenta=0
    for i in range(0,len(a),4):
        if max(abs(a[i+j]-b[i+j]) for j in range(3))<=4:continue
        covered+=1
        white+=int(min(a[i:i+3])>=245)
        magenta+=int(a[i]>=245 and a[i+1]<=20 and a[i+2]>=245)
    return dict(covered=covered,white=white,magenta=magenta)
def verify(a):
    s=json.loads(a.staged.read_text());need(s["status"]=="STAGED_P05_TOP_MESH_VISIBILITY_PREFLIGHT" and s["exact_native_stage_replay"],"stage_receipt")
    qbytes=read_private(a.project,"GTVisibilityPreflightRequest.json",1024*1024);need(qbytes is not None and digest(qbytes)==s["request_sha256"],"request_sha")
    q=json.loads(qbytes)
    for k,h in (("nativePath","original_native_sha256"),("clonePath","clone_sha256"),("markerPath","marker_sha256")):
        need(q[k] in ("Assets/GTNative0.shader","Assets/GTVisibilityStateControl.shader","Assets/GTVisibilityAuthoredControl.shader"),"shader_path")
        raw=read_private(a.project,q[k],64*1024*1024);need(raw is not None and digest(raw)==s[h],"shader_bytes")
    rbytes=read_private(a.project,"ProbeResults/preflight.json",1024*1024)
    result=dict(status="OBSERVED_P05_TOP_MESH_VISIBILITY_PREFLIGHT",source_stage=s,editor_receipt_present=rbytes is not None,editor_completed=False,synthetic_direct_control_pass=False,old_shader_guard_pass=False,source_shader_admission_observed=False,readbacks_verified=0,original_mesh_tested=False,original_material_tested=False,original_runtime_cause_verified=False,full_export=False,production=False,game=False,device=False,XAPK=False)
    if rbytes is None:
        # Private log text is never emitted or uploaded. Retain only counts.
        log=read_private(a.private,"editor.log",64*1024*1024)
        result["private_log_present"]=log is not None
        result["csharp_error_occurrences"]=len(re.findall(rb"\berror CS[0-9]{4}\b",log or b""))
        result["shader_error_occurrences"]=len(re.findall(rb"Shader error in ",log or b""))
        return result
    r=json.loads(rbytes);need(r["unityVersion"]=="2021.3.45f2" and r["requestSha256"]==s["request_sha256"],"editor_identity")
    phases={"admission","native_inspection","clone_inspection","marker_inspection","scene","draw","complete"}
    failures={None,"","InvalidOperationException","ArgumentException","ArgumentOutOfRangeException","NullReferenceException","UnityException","IOException","NotSupportedException","FileNotFoundException"}
    result.update(editor_completed=r["complete"] is True,software_vulkan=r["softwareVulkan"] is True,linear=r["linear"] is True,phase=r["phase"] if r["phase"] in phases else "other",failure_type=r.get("failureType") if r.get("failureType") in failures else "other")
    if r.get("sourceInspected") is True:
        native=inspect_shader(r["native"]);clone=inspect_shader(r["clone"])
        result.update(source_shader_admission_observed=True,native_shader=native,clone_shader=clone)
        result["old_shader_guard_pass"]=all(x["loaded"] and x["supported"] and not x["hasError"] and x["errors"]==0 and x["passCount"]==3 and x["exactCaseForwardBaseCount"]==1 and x["forwardBaseIndex"]==0 for x in (native,clone))
        result["unique_forwardbase_pass_each"]=all(x["forwardBaseCount"]==1 and 0<=x["forwardBaseIndex"]<x["materialPassCount"] for x in (native,clone))
        result["independent_subshader_editor_forwardbase_zero_each"]=all(lane_confirmed(x) for x in (native,clone))
    if r.get("markerInspected") is True:
        result["authored_marker_shader"]=inspect_shader(r["marker"])
        m=result["authored_marker_shader"];result["authored_single_pass_zero_admitted"]=bool(m["loaded"] and m["supported"] and not m["hasError"] and m["errors"]==0 and m["passCount"]==m["materialPassCount"]==1)
    reads={k:read_private(a.project,"ProbeResults/"+k+".rgba",SIZE*SIZE*4) for k in ARMS}
    present=sum(x is not None for x in reads.values());result["readbacks_verified"]=present
    need(type(r["draws"]) is int and 0<=r["draws"]<=4 and present==r["draws"],"readback_population")
    if present==4:
        rows={k:coverage(reads[k],reads["clear"]) for k in ARMS[1:]}
        repeat=reads["direct"]==reads["direct2"]
        result.update(authored_readbacks=rows,direct_repeat_byte_exact=repeat)
        result["synthetic_direct_control_pass"]=repeat and all(x["covered"]>=32 and x["white"]>=32 and x["magenta"]==0 for x in rows.values())
    if result["editor_completed"]:need(present==4 and result["source_shader_admission_observed"] and result["software_vulkan"] and result["linear"] and result["phase"]=="complete","complete_scope")
    return result
def selftest():
    from scripts import gt_p05_top_weighted_residual_mesh_visibility as vis
    prior();vis.selftest()
    raw=bytes([0,0,0,255])*(SIZE*SIZE);white=bytes([255,255,255,255])+raw[4:]
    need(coverage(white,raw)==dict(covered=1,white=1,magenta=0),"pixel_control")
    print("GT_P05_TOP_MESH_PREFLIGHT_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","staged","out","private"):p.add_argument("--"+k,type=Path)
    p.add_argument("--uid",type=int);p.add_argument("--gid",type=int)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"output_path")
        if a.mode=="stage":
            with (a.out.parent/"gt-p05-mesh-preflight-stage-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a)
        else:q=verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        if a.uid is not None:os.chown(a.out,a.uid,a.gid);os.chmod(a.out,0o600)
        print("GT_P05_TOP_MESH_PREFLIGHT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"failed_receipt","native_receipt","tag_failure_receipt","native_stage_replay","native_shader_sha","editor_population","private_file","private_extent","shader_receipt","shader_booleans","shader_counts","shader_indices","active_tag_counts","active_tag_union","active_subshader","shader_pass","shader_tag","readback_extent","stage_receipt","request_sha","shader_path","shader_bytes","editor_identity","readback_population","complete_scope","output_path"}
        print("GT_P05_TOP_MESH_PREFLIGHT_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
