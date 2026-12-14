#!/usr/bin/env python3
"""Rank18 route-local compiler discriminator after both whole-shader failures.
Source-identical stage bodies, neutral untagged single-pass isolation only.
"""
import argparse,contextlib,json,re,shutil,tempfile,traceback
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from scripts import gt_p05_eighteenth_default_compiler_retry as retry
from scripts import gt_p05_sixteenth_compiler_differential as host
from scripts import gt_p05_sixteenth_weighted_residual_native_original_name as reader
old=retry.old
need=old.need
sha=old.sha
PROOF=retry.BASE/"p05-eighteenth-default-compiler-retry-negative-49208400353.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05EighteenthRouteCompilerProbe.cs")
COUNTS=[8,13]
HEADER="#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
DXC="#pragma use_dxc vulkan\n"

def previous():
    retry.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49208400353 and r["head"]=="b73ef3d7b306583febab05c1f9fca8ddd5490a07" and r["conclusion"]=="failure" and r["strict_repair_gate_failed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["compiler_error_class"]=="glslang_textureLod_no_matching_overload" and r["texturelod_log_occurrences"]==12,"negative_receipt")
    need(q["explicit_dxc_pragma_only_delta_verified"] and not q["isolated_compile_repair_verified"] and all(not a["compiled"] and a["errors"]==8 and a["checkpoint"]=="check" for a in q["arms"]),"negative_scope")
    return q

def stem(p,i,a):return "route-%d-%d-%d"%(p,i,a)
def name(p,i,a):return "Hidden/GT/P05Rank18/"+stem(p,i,a)

def fixed(layout,body,p,i,a):
    prefix,sep,_=layout.partition("\nSubShader {\n")
    need(sep and prefix.count('\nShader "')==1 and "Properties {" in prefix,"property_layout")
    prefix,n=re.subn(r'(?m)^Shader "[^"\n]+" \{$','Shader "'+name(p,i,a)+'" {',prefix)
    need(n==1 and "#pragma" not in body,"body_scope")
    return (prefix+"\nSubShader {\nPass {\nHLSLPROGRAM\n"+HEADER+(DXC if a==0 else "")+body+"\nENDHLSL\n}\n}\n}\n").encode()

def image_shapes(text):
    defs={};ops=[]
    for l in text.splitlines():
        m=re.match(r"^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$",l)
        if not m:continue
        k,op,tail=m.groups();a=(tail or "").split()
        if k:need(k not in defs,"duplicate_result");defs[k]=(op,a)
        if op.startswith(("OpImageSample","OpImageSparseSample")) or op in ("OpImageGather","OpImageDrefGather","OpImageSparseGather","OpImageSparseDrefGather","OpImageQueryLod"):
            ops.append((op,a))
    def typed(k):
        op,a=defs[k];need(a and a[0] in defs,"image_type");return defs[a[0]]
    counts=Counter()
    for op,a in ops:
        t,b=typed(a[1])
        if t=="OpTypeSampledImage":need(len(b)==1,"image_type");t,b=defs[b[0]]
        need(t=="OpTypeImage" and len(b)>=7 and b[1] in ("1D","2D","3D","Cube","Rect","Buffer","SubpassData") and b[2] in ("0","1","2") and b[3] in ("0","1") and b[4] in ("0","1"),"image_shape")
        scalar,params=defs[b[0]]
        need(scalar in ("OpTypeFloat","OpTypeInt") and params[0].isdigit(),"image_scalar")
        counts[op+":"+b[1]+":depth"+b[2]+":array"+b[3]+":ms"+b[4]+":"+("float" if scalar=="OpTypeFloat" else "int")+params[0]]+=1
    return dict(sorted(counts.items()))

def host_module(code,keys,root,stage):
    source=root/"route.hlsl";binary=root/"route.spv";stripped=root/"stripped.spv"
    source.write_text(code);binary.unlink(missing_ok=True);stripped.unlink(missing_ok=True)
    suffix,macro,entry=("vert","VERTEX","gt_vs_main") if stage==0 else ("frag","FRAGMENT","gt_fs_main")
    host.command(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e",entry,"-DSHADER_STAGE_"+macro+"=1",*["-D"+k+"=1" for k in keys],"-o",str(binary),str(source)])
    host.command(["spirv-val","--target-env","vulkan1.1",str(binary)])
    host.command(["spirv-opt","--strip-debug","--compact-ids",str(binary),"-o",str(stripped)])
    text=host.command(["spirv-dis","--raw-id",str(binary)]).decode()
    return dict(hash=sha(stripped.read_bytes()),coordinates=host.image_contract(text),sample_image_shapes=image_shapes(text))

def stage(a):
    q=previous();captured=[];wrap=old.wrappers
    def capture(layout,parsed,exact,orphans,bodies,private):
        result=wrap(layout,parsed,exact,orphans,bodies,private);captured.append((layout,bodies))
        return result
    with patch.object(old,"wrappers",side_effect=capture):s=retry.stage(a)
    need(s==q["source_stage"] and len(captured)==1,"exact_failed_stage_replay")
    layout,bodies=captured[0];need([len(x) for x in bodies]==COUNTS,"body_population")
    control=(a.project/"Assets/GTNative1.shader").read_text()
    blocks=re.findall(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",control);need(len(blocks)==2,"control_blocks")
    specs=[];rows=[]
    with tempfile.TemporaryDirectory(prefix="rank18-fixed-host-",dir=a.work) as td:
        root=Path(td)
        for p,rs in enumerate(bodies):
            full=re.sub(r"(?m)^#pragma [^\n]*\n","",blocks[p])
            for i,body in enumerate(rs):
                need(full.count(body)>=1,"exact_body_membership")
                original=[host_module(full,old.prior.selector(p,i),root,j) for j in (0,1)]
                local=[host_module(body,[],root,j) for j in (0,1)]
                need(all(x["coordinates"]==y["coordinates"] and x["sample_image_shapes"]==y["sample_image_shapes"] for x,y in zip(original,local,strict=True)),"host_signature_drift")
                rows.append(dict(pass_ordinal=p,route_ordinal=i,projected=p==0 and i>=old.EXACT[0],host_body_member_verified=True,host_coordinate_signature_equal=True,host_canonical_module_equal=[x["hash"]==y["hash"] for x,y in zip(original,local,strict=True)],stages=[{k:v for k,v in x.items() if k!="hash"} for x in local]))
                for arm in (0,1):
                    raw=fixed(layout,body,p,i,arm)
                    if arm==1:need(raw.replace(HEADER.encode(),(HEADER+DXC).encode(),1).replace(name(p,i,1).encode(),name(p,i,0).encode(),1)==fixed(layout,body,p,i,0),"arm_delta")
                    (a.project/"Assets"/(stem(p,i,arm)+".shader")).write_bytes(raw)
                    specs.append(dict(pass_=p,route=i,arm=arm,sha256=sha(raw)))
    for row in specs:row["pass"]=row.pop("pass_")
    for p in (a.project/"Assets").glob("GTNative*.shader"):p.unlink()
    (a.project/"Assets/Editor/P05EleventhUnityPairsProbe.cs").unlink()
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05EighteenthRouteCompilerProbe.cs")
    request=json.dumps(dict(rows=specs),sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTRouteCompilerRequests.json").write_bytes(request)
    return dict(status="STAGED_P05_EIGHTEENTH_ROUTE_COMPILER_ISOLATION",prior_negative_run=49208400353,exact_failed_stage_replay=True,source_routes_by_pass=COUNTS,source_route_count=21,isolated_arm_count=42,request_sha256=sha(request),specs=specs,host_rows=rows,neutral_untagged_isolation=True,production=False,game=False,device=False,XAPK=False)

def verify(a):
    previous();s=json.loads(a.staged.read_text());need(s["status"]=="STAGED_P05_EIGHTEENTH_ROUTE_COMPILER_ISOLATION" and s["exact_failed_stage_replay"],"stage_receipt")
    raw=(a.project/"GTRouteCompilerRequests.json").read_bytes();need(sha(raw)==s["request_sha256"] and json.loads(raw)["rows"]==s["specs"],"request_sha")
    u=json.loads((a.project/"ProbeResults/gt-route-compiler-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["complete"] and u["requestSha256"]==s["request_sha256"] and len(u["rows"])==42,"editor_receipt")
    reports=[]
    with tempfile.TemporaryDirectory(prefix="rank18-fixed-bundle-",dir=a.out.parent) as td:
        for spec,r in zip(s["specs"],u["rows"],strict=True):
            p,i,arm=spec["pass"],spec["route"],spec["arm"]
            label=stem(p,i,arm);path=a.project/"Assets"/(label+".shader")
            need(all(r[k]==spec[k] for k in ("pass","route","arm")) and r["shaderSha256"]==spec["sha256"]==sha(path.read_bytes()),"shader_identity")
            keys=("errors","coordinateErrors","textureLodErrors","otherErrors")
            need(all(type(r[k]) is int and r[k]>=0 for k in keys) and sum(r[k] for k in keys[1:])==r["errors"],"error_partition")
            obs=dict(pass_ordinal=p,route_ordinal=i,arm=arm,editor_compiled=r["compiled"],errors=r["errors"],coordinate_errors=r["coordinateErrors"],texture_lod_errors=r["textureLodErrors"],other_errors=r["otherErrors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "other",verified_both_modules=False)
            if r["compiled"]:
                data=(a.project/"ProbeResults"/label/label).read_bytes()
                need(0<len(data)<=64*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
                try:
                    rows,by=reader.inspect(data,0,{"keys":[[[]]]},a.decoder,Path(td),[name(p,i,arm)])
                    obs["verified_both_modules"]=len(rows)==1 and rows[0]["both_stages"]==1 and rows[0]["extra_vs"]==rows[0]["extra_fs"]==0 and rows[0]["rows_without_execution_model"]==[0,0]
                    obs["bundle_observation"]="verified" if obs["verified_both_modules"] else "route_population_mismatch"
                except (ValueError,KeyError,IndexError,TypeError,RuntimeError) as e:obs["bundle_observation"]="bundle_decode_blocked"
            reports.append(obs)
    return dict(status="OBSERVED_P05_EIGHTEENTH_ROUTE_COMPILER_ISOLATION",prior_negative_run=49208400353,source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,rows=reports,verified_by_arm=[sum(r["arm"]==a and r["verified_both_modules"] for r in reports) for a in (0,1)],neutral_untagged_isolation=True,actual_native_multi_pass_repair_verified=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();retry.selftest()
    layout='// fixture\nShader "Fixture" {\nProperties {\n}\nSubShader {\nPass {\n}\n}\n}\n'
    a=fixed(layout,"float4 gt_fs_main():SV_Target { return 1; }",0,0,0);b=fixed(layout,"float4 gt_fs_main():SV_Target { return 1; }",0,0,1)
    need(a.replace(DXC.encode(),b"").replace(name(0,0,0).encode(),name(0,0,1).encode())==b,"fixture")
    t="\n".join(["%1 = OpTypeFloat 32","%2 = OpTypeImage %1 2D 0 0 0 1 Unknown","%3 = OpTypeSampledImage %2","%4 = OpUndef %3","%5 = OpTypeVector %1 2","%6 = OpUndef %5","%7 = OpImageSampleExplicitLod %5 %4 %6 Lod %1"])
    need(image_shapes(t)=={"OpImageSampleExplicitLod:2D:depth0:array0:ms0:float32":1},"image_fixture")
    print("GT_P05_EIGHTEENTH_ROUTE_COMPILER_ISOLATION_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-eighteenth-route-compiler-isolation-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_EIGHTEENTH_ROUTE_COMPILER_ISOLATION_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"negative_receipt","negative_scope","exact_failed_stage_replay","body_population","property_layout","body_scope","duplicate_result","image_type","image_shape","image_scalar","control_blocks","exact_body_membership","host_signature_drift","arm_delta","stage_receipt","request_sha","editor_receipt","shader_identity","error_partition","bundle_sha","paths"}
        print("GT_P05_EIGHTEENTH_ROUTE_COMPILER_ISOLATION_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in {"gt_p05_eighteenth_route_compiler_isolation.py","gt_p05_eighteenth_default_compiler_retry.py","gt_p05_sixteenth_compiler_differential.py"}]
        print("GT_P05_EIGHTEENTH_ROUTE_COMPILER_ISOLATION_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
