#!/usr/bin/env python3
"""Replay exact failed rank16 shaders; change only control compiler pragma.
Authenticated host image-coordinate audit and actual Android bundle inspection.
No runtime, visual, original compiler-equivalence or production claim.
"""
import argparse,contextlib,json,re,shutil,subprocess,tempfile
from collections import Counter
from pathlib import Path
from scripts import gt_p05_sixteenth_weighted_residual_native_original_name as native
from scripts.restore_builtin_shaders import exported_shader_identity

need=native.need
sha=native.sha
PROOF=native.PROOF.parent/"p05-sixteenth-weighted-residual-native-original-name-negative-49194581779.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05SixteenthCompilerDifferentialProbe.cs")
PRAGMA="#pragma use_dxc vulkan\n"

def previous():
    native.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49194581779 and r["head"]=="31dc27c258e71de44cab715239d691a6d0971a38" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and not r["actual_candidate_compilation_pass"],"negative_receipt")
    need(not q["both_full_exact"] and not q["single_untagged_pass_module_parity"] and len(q["arms"])==2 and all(not x["compiled"] and x["errors"]==1 and x["checkpoint"]=="check" for x in q["arms"]),"negative_scope")
    need(r["diagnostic"]["entry"]=="gt_fs_main" and r["diagnostic"]["matching_log_occurrences"]==3 and r["diagnostic"]["failure"]=="generated SPIR-V is invalid: Expected Coordinate to be float scalar or vector","negative_diagnostic")
    return q["source_stage"]

def remove_pragma(text):
    need(text.count(PRAGMA)==1,"pragma_population")
    i=text.index(PRAGMA);out=text[:i]+text[i+len(PRAGMA):]
    need(out[:i]+PRAGMA+out[i:]==text and PRAGMA not in out,"pragma_delta")
    return out

def command(args):
    p=subprocess.run(args,capture_output=True,timeout=90)
    need(p.returncode==0,"host_tool")
    return p.stdout

def image_contract(text):
    defs={};instructions=[]
    for line in text.splitlines():
        m=re.match(r"^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$",line)
        if not m:continue
        result,op,tail=m.groups();a=(tail or "").split()
        if result:
            need(result not in defs,"duplicate_result");defs[result]=(op,a)
        if op.startswith("OpImage") or op=="OpImageTexelPointer":instructions.append((op,a))
    def coordinate_type(value):
        op,a=defs.get(value,("",[]));need(a and a[0] in defs,"coordinate_value")
        t,params=defs[a[0]];lanes=1
        if t=="OpTypeVector":
            need(len(params)==2 and params[1].isdigit() and params[0] in defs,"coordinate_vector")
            lanes=int(params[1]);t,params=defs[params[0]]
        need(t in ("OpTypeFloat","OpTypeInt") and params and params[0].isdigit() and 1<=lanes<=4,"coordinate_type")
        return ("float" if t=="OpTypeFloat" else "int",int(params[0]),lanes)
    counts=Counter()
    for op,a in instructions:
        float_coord=op.startswith(("OpImageSample","OpImageSparseSample")) or op in ("OpImageGather","OpImageDrefGather","OpImageSparseGather","OpImageSparseDrefGather","OpImageQueryLod")
        int_coord=op in ("OpImageFetch","OpImageSparseFetch","OpImageRead","OpImageSparseRead","OpImageWrite","OpImageTexelPointer")
        if not (float_coord or int_coord):continue
        index=1 if op=="OpImageWrite" else 2
        need(len(a)>index,"coordinate_operand")
        kind,bits,lanes=coordinate_type(a[index])
        need(kind==("float" if float_coord else "int"),"invalid_host_coordinate")
        counts[f"{op}:{kind}{bits}x{lanes}"]+=1
    return dict(sorted(counts.items()))

def host_audit(shader,work):
    blocks=re.findall(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",shader)
    need(len(blocks)==1,"host_block")
    source=re.sub(r"(?m)^#pragma [^\n]*\n","",blocks[0])
    out={}
    with tempfile.TemporaryDirectory(prefix="rank16-coordinates-",dir=work) as td:
        root=Path(td);h=root/"stage.hlsl";h.write_text(source)
        for suffix,macro,entry in (("vert","VERTEX","gt_vs_main"),("frag","FRAGMENT","gt_fs_main")):
            p=root/(suffix+".spv")
            command(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e",entry,f"-DSHADER_STAGE_{macro}=1","-o",str(p),str(h)])
            command(["spirv-val","--target-env","vulkan1.1",str(p)])
            out[suffix]=dict(module_sha256=sha(p.read_bytes()),image_coordinate_operations=image_contract(command(["spirv-dis","--raw-id",str(p)]).decode("utf-8")))
    return out

def stage(a):
    expected=previous();q=native.stage(a);need(q==expected,"exact_negative_stage_replay")
    paths=[a.project/"Assets"/f"GTNative{i}.shader" for i in (0,1)]
    baseline,control=[p.read_text() for p in paths]
    alternate=remove_pragma(control)
    native_name=exported_shader_identity(baseline)
    need(exported_shader_identity(control)==exported_shader_identity(alternate)==native.CONTROL and control.replace('Shader "'+native.CONTROL+'" {','Shader "'+native_name+'" {',1)==baseline,"name_only_prior")
    old_audit=host_audit(control,a.work);new_audit=host_audit(alternate,a.work)
    need(old_audit==new_audit,"host_pragma_invariance")
    paths[1].write_text(alternate)
    old_editor=a.project/"Assets/Editor/P05SixteenthUnityUntaggedProbe.cs";old_editor.unlink()
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05SixteenthCompilerDifferentialProbe.cs")
    need(sha(paths[0].read_bytes())==expected["shader_sha256"][0] and sha((a.project/"GTNativeRequests.json").read_bytes())==expected["request_sha256"],"baseline_identity")
    return dict(status="STAGED_P05_SIXTEENTH_COMPILER_DIFFERENTIAL",prior_negative_run=49194581779,exact_failed_stage_replay=True,baseline_shader_unchanged=True,alternate_only_removed_use_dxc_pragma=True,host_shader_bodies_byte_identical=True,host_modules_pragma_invariant=True,host_coordinate_audit=old_audit,source_stage=expected,shader_sha256=[sha(p.read_bytes()) for p in paths],request_sha256=expected["request_sha256"],production=False,game=False,device=False,XAPK=False)

def verify(a):
    expected=previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_SIXTEENTH_COMPILER_DIFFERENTIAL" and s["source_stage"]==expected and s["exact_failed_stage_replay"] and s["alternate_only_removed_use_dxc_pragma"] and s["host_modules_pragma_invariant"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();req=json.loads(raw)
    need(sha(raw)==s["request_sha256"] and req==dict(counts=[1],modes=["Untagged"],keys=[[[]]]),"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    paths=[a.project/"Assets"/f"GTNative{i}.shader" for i in (0,1)]
    names=[exported_shader_identity(p.read_text()) for p in paths]
    need(bool(names[0]) and names[0]!=native.CONTROL and names[1]==native.CONTROL,"source_name")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="rank16-coordinate-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==s["shader_sha256"][i]==sha(paths[i].read_bytes()) and type(r["coordinateErrors"]) is int and 0<=r["coordinateErrors"]<=r["errors"],"shader_receipt")
            arm=dict(arm=i,compiled=r["compiled"],errors=r["errors"],coordinate_errors=r["coordinateErrors"])
            if not r["compiled"]:
                arm["checkpoint"]=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"
                arms.append(arm);maps.append({});continue
            data=(a.project/"ProbeResults"/f"Private{i}"/f"gt-native{i}").read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by=native.inspect(data,i,req,a.decoder,Path(td),names)
            arm["passes"]=rows;arms.append(arm);maps.append(by)
    def full(arm):
        return bool(arm["compiled"] and len(arm["passes"])==1 and arm["passes"][0]["both_stages"]==1 and arm["passes"][0]["extra_vs"]==arm["passes"][0]["extra_fs"]==0 and arm["passes"][0]["rows_without_execution_model"]==[0,0])
    common=set(maps[0])&set(maps[1])
    baseline_failure=not arms[0]["compiled"] and arms[0]["coordinate_errors"]>0
    return dict(status="OBSERVED_P05_SIXTEENTH_COMPILER_DIFFERENTIAL",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,baseline_coordinate_failure_reproduced=baseline_failure,alternate_compiled_full_exact=full(arms[1]),explicit_dxc_pragma_removal_isolated_success=baseline_failure and full(arms[1]),common_route_stage_entries=len(common),equal_debug_stripped_module_sets=sum(maps[0][k]==maps[1][k] for k in common),actual_original_name_alternate_compile_verified=False,original_numeric_or_visual_equivalence_verified=False,original_runtime_keyword_mapping_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    native.selftest();previous()
    source="prefix\n"+PRAGMA+"suffix\n";need(remove_pragma(source)=="prefix\nsuffix\n","pragma_control")
    for bad in ("",PRAGMA+PRAGMA):
        try:remove_pragma(bad)
        except ValueError:pass
        else:raise AssertionError("invalid pragma population admitted")
    sample="%1 = OpTypeFloat 32\n%2 = OpTypeVector %1 2\n%3 = OpUndef %2\n%4 = OpImageSampleImplicitLod %2 %9 %3\n"
    need(image_contract(sample)=={"OpImageSampleImplicitLod:float32x2":1},"coordinate_control")
    try:image_contract(sample.replace("OpTypeFloat 32","OpTypeInt 32 0"))
    except ValueError:pass
    else:raise AssertionError("invalid sample coordinate admitted")
    print("GT_P05_SIXTEENTH_COMPILER_DIFFERENTIAL_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-sixteenth-compiler-differential-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SIXTEENTH_COMPILER_DIFFERENTIAL_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"negative_receipt","negative_scope","negative_diagnostic","pragma_population","pragma_delta","host_tool","duplicate_result","coordinate_value","coordinate_vector","coordinate_type","coordinate_operand","invalid_host_coordinate","host_block","exact_negative_stage_replay","name_only_prior","host_pragma_invariance","baseline_identity","stage_receipt","request_scope","editor_receipt","shader_receipt","bundle_sha","source_name","paths"}
        print("GT_P05_SIXTEENTH_COMPILER_DIFFERENTIAL_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
