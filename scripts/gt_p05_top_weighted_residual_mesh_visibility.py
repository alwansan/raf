#!/usr/bin/env python3
"""Private exact-source mesh visibility classifier. Diagnostic state clone only.
No production shader change, original game camera, Android or player claim.
"""
import argparse,contextlib,json,re,shutil
from pathlib import Path
from scripts import gt_p05_top_weighted_residual_mesh_draw as old
from scripts.restore_builtin_shaders import exported_shader_identity
need=old.need
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshVisibilityProbe.cs")
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-mesh-draw-actual-49114709891.json")
TAG_PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-mesh-visibility-editor-tag-retry-actual-49122928476.json")
ARMS=("clear","a","b","a2","state","direct-a","direct-b","direct-b2","direct-state","direct-state2")
STATE_NAME="Hidden/GT/P05VisibilityStateControl"

def previous():
    old.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49114709891 and r["head"]=="24bd416fd81fc9e50e92f2700c1eea2e7c7895d9" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["private_handoff_pass"],"prior_receipt")
    need(q["draw_count"]==12 and q["valid_overlap_views"]==0 and q["all_staged_files_unchanged"] and [x["baseline_covered"] for x in q["views"]]==[197,198,102] and all(x["restored_covered"]==0 and x["baseline_repeat_byte_exact"] for x in q["views"]),"prior_visibility")
    t=json.loads(TAG_PROOF.read_text());o=t["observed"]
    need(t["run"]==49122928476 and t["head"]=="398aa4c287d55b8bd6761f6d87c10fa76f892f17" and t["conclusion"]=="success" and t["independent_aggregate_pass"] and t["cleanup_pass"],"tag_receipt")
    need(o["synthetic_direct_control_pass"] and o["editor_completed"] and o["readbacks_verified"]==4 and o["independent_subshader_editor_forwardbase_zero_each"] and o["unique_forwardbase_pass_each"] and not o["old_shader_guard_pass"] and o["direct_repeat_byte_exact"] and all(x["covered"]==x["white"]==11020 and x["magenta"]==0 for x in o["authored_readbacks"].values()),"tag_preflight")
    return q

def state_clone(raw):
    text=raw.decode("utf-8");name=exported_shader_identity(text)
    need(bool(name) and name!=STATE_NAME,"shader_name")
    h=list(re.finditer(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',text))
    m=list(re.finditer(r'(?ms)^Pass \{\n(.*?)^HLSLPROGRAM\n',text))
    need(len(h)==1 and len(m)==3 and '"LightMode" = "ForwardBase"' in m[0][1],"pass_layout")
    prefix=m[0][1].splitlines()
    tags=[x for x in prefix if x.startswith("Tags {")]
    names=[x for x in prefix if x.startswith("Name ")]
    need(len(tags)==1 and len(names)<=1 and all(x in prefix for x in tags+names),"pass_tags")
    neutral="\n".join(names+tags+["Blend Off","BlendOp Add","ColorMask RGBA","AlphaToMask Off","ZClip On","ZTest Always","ZWrite Off","Cull Off","Offset 0, 0","Lighting Off"])+"\n"
    a,b=m[0].span(1);changed=text[:a]+neutral+text[b:]
    need(changed[:a]+text[a:b]+changed[a+len(neutral):]==text,"state_only")
    mh=list(re.finditer(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',changed));need(len(mh)==1,"shader_name")
    x=mh[0];out=changed[:x.start()]+'Shader "'+STATE_NAME+'" {'+changed[x.end():]
    need(exported_shader_identity(out)==STATE_NAME,"shader_name")
    blocks=lambda s:re.findall(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",s)
    need(len(blocks(text))==3 and blocks(out)==blocks(text),"source_program_bytes")
    return out.encode()

def stage(a):
    prior=previous();s=old.stage(a)
    need(s["original_vertex_count"]==prior["source_stage"]["original_vertex_count"] and s["original_index_count"]==prior["source_stage"]["original_index_count"] and s["source_mesh_geometry_exact"],"source_geometry")
    reqpath=a.probe/"GTMeshDrawRequest.json";raw=reqpath.read_bytes()
    need(old.imp.digest(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);p=a.probe/q["shaderPath"];clone=state_clone(p.read_bytes());d=a.probe/"Assets/GTVisibilityStateControl.shader";need(not d.exists(),"state_collision")
    d.write_bytes(clone);q["statePath"]="Assets/GTVisibilityStateControl.shader";q["files"].append(dict(path=q["statePath"],sha256=old.imp.digest(clone)))
    raw=json.dumps(q,sort_keys=True,separators=(",",":")).encode();reqpath.write_bytes(raw)
    (a.probe/"Assets/Editor/P05TopMeshDrawProbe.cs").unlink();shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05TopMeshVisibilityProbe.cs")
    s.update(status="STAGED_P05_TOP_MESH_VISIBILITY",prior_draw_run=49114709891,prior_tag_preflight_run=49122928476,request_sha256=old.imp.digest(raw),state_control_forwardbase_only=True,all_source_hlsl_blocks_identical=True,original_shader_unchanged=True,readback_arms=list(ARMS))
    proof=json.loads(TAG_PROOF.read_text())["observed"]["source_stage"]
    need(old.imp.digest(p.read_bytes())==proof["original_native_sha256"] and old.imp.digest(clone)==proof["clone_sha256"],"preflight_shader_bytes")
    return s

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_MESH_VISIBILITY" and s["all_source_hlsl_blocks_identical"] and s["source_mesh_geometry_exact"],"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(old.imp.digest(raw)==s["request_sha256"],"request_sha")
    q=json.loads(raw);r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and r["softwareVulkan"] and r["linear"] and r["identityMatches"] and r["meshShapeMatches"] and r["nativeForwardBaseVerified"] and r["stateForwardBaseVerified"] and r["complete"] and r["views"]==3 and r["draws"]==30,"editor_receipt")
    need(len(q["files"])==20 and state_clone((a.probe/q["shaderPath"]).read_bytes())==(a.probe/q["statePath"]).read_bytes(),"state_replay")
    unchanged=sum((a.probe/f["path"]).is_file() and old.imp.digest((a.probe/f["path"]).read_bytes())==f["sha256"] for f in q["files"])
    need(unchanged==20,"file_drift")
    views=[]
    for i in range(3):
        reads={k:(a.probe/"ProbeResults"/("view-%d-%s.rgba"%(i,k))).read_bytes() for k in ARMS}
        bg=reads["clear"];rows={}
        for k in ARMS[1:]:
            cov,wh,mg,ch=old.pixels(reads[k],bg)
            rows[k]=dict(covered=sum(cov),white=sum(wh),magenta=sum(mg),chromatic=sum(ch))
        comparisons={k:old.compare(bg,reads["a"],reads[k],reads["a2"]) for k in ("b","state","direct-a","direct-b","direct-state")}
        views.append(dict(view_ordinal=i,arms=rows,baseline_repeat_byte_exact=reads["a"]==reads["a2"],direct_original_repeat_byte_exact=reads["direct-b"]==reads["direct-b2"],direct_state_repeat_byte_exact=reads["direct-state"]==reads["direct-state2"],baseline_comparisons=comparisons))
    return dict(status="OBSERVED_P05_TOP_MESH_VISIBILITY",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,forwardbase_zero_three_lanes_verified=True,draw_count=30,views=views,staged_files_compared=20,all_staged_files_unchanged=True,diagnostic_state_only=True,original_runtime_cause_verified=False,original_pc_pixel_equivalence_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    old.selftest();previous()
    fixture=('Shader "Fixture" {\nSubShader {\n'+''.join('Pass {\nTags { "LightMode" = "'+m+'" }\nZTest LEqual\nCull Back\nHLSLPROGRAM\n// retained '+str(i)+'\nENDHLSL\n}\n' for i,m in enumerate(("ForwardBase","ForwardAdd","Deferred")))+'}\n}\n').encode()
    out=state_clone(fixture);need(out.count(b"ZTest Always")==1 and out.count(b"ZTest LEqual")==2 and b"// retained 0" in out,"state_control")
    print("GT_P05_TOP_MESH_VISIBILITY_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","trace","mesh-trace","source-report","shape-report","candidate","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.probe.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-draw-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MESH_VISIBILITY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_visibility","tag_receipt","tag_preflight","preflight_shader_bytes","source_geometry","shader_name","pass_layout","pass_tags","state_only","source_program_bytes","state_collision","request_sha","stage_receipt","editor_receipt","state_replay","file_drift","paths"}
        print("GT_P05_TOP_MESH_VISIBILITY_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
