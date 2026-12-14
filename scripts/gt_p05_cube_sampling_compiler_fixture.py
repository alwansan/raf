#!/usr/bin/env python3
"""Authored synthetic cube sampling compiler matrix; no original asset replay or install."""
import argparse,contextlib,json,shutil,tempfile
from pathlib import Path
from scripts import gt_p05_eighteenth_route_compiler_isolation as route

need=route.need
BASE=route.PROOF.parent
PROOF=BASE/"p05-eighteenth-sample-operand-audit-actual-49215276838.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05CubeSamplingCompilerFixtureProbe.cs")
LAYOUT='// authored fixture\nShader "Fixture" {\nProperties {\n_GT2D("Fixture 2D", 2D) = "white" {}\n_GTCube("Fixture Cube", Cube) = "" {}\n_GTCompare("Fixture Compare", Cube) = "" {}\n}\nSubShader {\nPass {\n}\n}\n}\n'
NAMES=("2d_implicit","cube_implicit","cube_level_zero","cube_compare_level_zero","combined_implicit_compare","cube_implicit_uint_bitcast","cube_explicit_gradients")
EXPRESSIONS=(
    "_GT2D.Sample(sampler_GT2D,direction.xy)",
    "_GTCube.Sample(sampler_GTCube,direction)",
    "_GTCube.SampleLevel(sampler_GTCube,direction,0.0)",
    "_GTCompare.SampleCmpLevelZero(sampler_GTCompare,direction,0.5).xxxx",
    "_GTCube.Sample(sampler_GTCube,direction)+_GTCompare.SampleCmpLevelZero(sampler_GTCompare,direction,0.5).xxxx",
    "_GTCube.Sample(sampler_GTCube,direction+asfloat(_GTBits))",
    "_GTCube.SampleGrad(sampler_GTCube,direction,ddx(direction),ddy(direction))",
)
EXPECTED=(
    {"OpImageSampleImplicitLod:2D:depth0:array0:ms0:float32":1},
    {"OpImageSampleImplicitLod:Cube:depth0:array0:ms0:float32":1},
    {"OpImageSampleExplicitLod:Cube:depth0:array0:ms0:float32":1},
    {"OpImageSampleDrefExplicitLod:Cube:depth1:array0:ms0:float32":1},
    {"OpImageSampleImplicitLod:Cube:depth0:array0:ms0:float32":1,"OpImageSampleDrefExplicitLod:Cube:depth1:array0:ms0:float32":1},
    {"OpImageSampleImplicitLod:Cube:depth0:array0:ms0:float32":1},
    {"OpImageSampleExplicitLod:Cube:depth0:array0:ms0:float32":1},
)

def previous():
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49215276838 and r["head"]=="f0be352a69464eadd0298ca8d229be0ab7012314" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["source_stage_replayed"] and not q["actual_compiler_failure_operation_proven"],"receipt")
    need(q["focus_routes"]==[3,8,9,10,11,12] and [len(x["cube_samples"]) for x in q["rows"]]==[1,0,1,4,2,5],"operand_scope")
    for r in q["rows"]:
        for x in r["cube_samples"]:
            if x["depth"]==1:need(x["lod"]["constant_zero"] and x["compare"]["type"]=="float" and x["coordinate"]["lanes"]==4,"operand_scope")
    return q

def body(i):
    need(type(i) is int and 0<=i<len(NAMES),"fixture_index")
    return """Texture2D<float4> _GT2D;
SamplerState sampler_GT2D;
TextureCube<float4> _GTCube;
SamplerState sampler_GTCube;
TextureCube<float> _GTCompare;
SamplerComparisonState sampler_GTCompare;
cbuffer GTFixtureBits { uint3 _GTBits; };
struct GTFixtureVarying { float4 pos:SV_Position; float3 direction:TEXCOORD0; };
GTFixtureVarying gt_vs_main(float4 position:POSITION) {
 GTFixtureVarying o; o.pos=position; o.direction=float3(position.xy,1.0); return o;
}
float4 gt_fs_main(GTFixtureVarying i):SV_Target {
 float3 direction=i.direction;
 return """+EXPRESSIONS[i]+""";
}
"""
def fixture(i,arm):
    need(arm in (0,1),"arm")
    return route.fixed(LAYOUT,body(i),1,i,arm)

def selftest():
    previous()
    need(len(NAMES)==len(EXPRESSIONS)==len(EXPECTED)==7 and len(set(NAMES))==7 and EDITOR.is_file(),"fixture_scope")
    for i in range(7):
        a,b=fixture(i,0),fixture(i,1)
        need(a.replace(route.DXC.encode(),b"").replace(route.name(1,i,0).encode(),route.name(1,i,1).encode())==b,"arm_delta")
    print("GT_P05_CUBE_FIXTURE_CONTROLS_PASS")

def stage(a):
    selftest()
    need(not a.project.exists() and a.project.parent.is_dir(),"project")
    for p in ("Assets/Editor","Packages","ProjectSettings","PrivateRouteSources"):(a.project/p).mkdir(parents=True,exist_ok=False)
    specs=[];hosts=[]
    with tempfile.TemporaryDirectory(prefix="gt-cube-fixture-") as td:
        root=Path(td)
        for i in range(7):
            modules=[route.host_module(body(i),[],root,j) for j in (0,1)]
            need(not modules[0]["sample_image_shapes"] and modules[1]["sample_image_shapes"]==EXPECTED[i],"host_fixture_shape")
            hosts.append(dict(fixture=i,kind=NAMES[i],stages=[{k:v for k,v in x.items() if k!="hash"} for x in modules]))
            for arm in (0,1):
                raw=fixture(i,arm);label=route.stem(1,i,arm)
                (a.project/"PrivateRouteSources"/(label+".shader")).write_bytes(raw)
                specs.append(dict(pass_=1,route=i,arm=arm,sha256=route.sha(raw)))
    for x in specs:x["pass"]=x.pop("pass_")
    request=json.dumps(dict(rows=specs),sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTRouteCompilerRequests.json").write_bytes(request)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor"/EDITOR.name)
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_CUBE_SAMPLING_FIXTURE",synthetic_only=True,source_assets_used=False,fixture_count=7,arm_count=14,specs=specs,host_rows=hosts,request_sha256=route.sha(request),production=False,game=False,device=False,XAPK=False)

def verify(a):
    previous();s=json.loads(a.staged.read_text());need(s["status"]=="STAGED_P05_CUBE_SAMPLING_FIXTURE" and s["synthetic_only"] and len(s["specs"])==14,"stage")
    raw=(a.project/"GTRouteCompilerRequests.json").read_bytes()
    need(route.sha(raw)==s["request_sha256"] and json.loads(raw)["rows"]==s["specs"],"request")
    u=json.loads((a.project/"ProbeResults/gt-route-compiler-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["complete"] and u["initialProjectEmpty"] and u["finalProjectEmpty"] and u["requestSha256"]==s["request_sha256"] and len(u["rows"])==14,"editor")
    need(not list((a.project/"Assets").rglob("*.shader")) and not list((a.project/"Assets").rglob("*.mat")),"asset_scope")
    rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-cube-fixture-decode-",dir=a.out.parent) as td:
        for spec,r in zip(s["specs"],u["rows"],strict=True):
            p,i,arm=spec["pass"],spec["route"],spec["arm"];label=route.stem(p,i,arm)
            need(p==1 and all(r[k]==spec[k] for k in ("pass","route","arm")) and r["emptyBefore"] and r["emptyAfter"],"row_scope")
            data=(a.project/"PrivateRouteSources"/(label+".shader")).read_bytes()
            need(data==fixture(i,arm) and route.sha(data)==spec["sha256"]==r["shaderSha256"],"source_identity")
            e=[r[k] for k in ("errors","coordinateErrors","textureLodErrors","otherErrors")]
            need(all(type(x) is int and x>=0 for x in e) and e[0]==sum(e[1:]),"error_partition")
            row=dict(fixture=i,kind=NAMES[i],arm=arm,editor_compiled=r["compiled"],manifest_present=r["buildManifestPresent"],single_shader=r["oneShaderBeforeBuild"],errors=e[0],coordinate_errors=e[1],texture_lod_errors=e[2],other_errors=e[3],verified_both_modules=False)
            if r["compiled"]:
                need(r["oneShaderBeforeBuild"] and r["buildManifestPresent"] and not r["shaderErrorAfterBuild"] and e[0]==0,"compiled_scope")
                b=(a.project/"ProbeResults"/label/label).read_bytes()
                need(0<len(b)<=64*1024*1024 and route.sha(b)==r["bundleSha256"],"bundle_identity")
                try:
                    obs,by=route.reader.inspect(b,0,{"keys":[[[]]]},a.decoder,Path(td),[route.name(p,i,arm)])
                    row["verified_both_modules"]=len(obs)==1 and obs[0]["both_stages"]==1 and obs[0]["extra_vs"]==obs[0]["extra_fs"]==0 and obs[0]["rows_without_execution_model"]==[0,0]
                    row["bundle_observation"]="verified" if row["verified_both_modules"] else "route_population_mismatch"
                except (ValueError,KeyError,IndexError,TypeError,RuntimeError):row["bundle_observation"]="bundle_decode_blocked"
            rows.append(row)
    return dict(status="OBSERVED_P05_CUBE_SAMPLING_FIXTURE",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,rows=rows,verified_by_arm=[sum(x["arm"]==a and x["verified_both_modules"] for x in rows) for a in (0,1)],all_asset_isolation_checks_passed=True,synthetic_only=True,source_assets_used=False,original_compiler_cause_proven=False,original_semantic_repair_verified=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-cube-fixture-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_CUBE_FIXTURE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"receipt","operand_scope","fixture_index","arm","fixture_scope","arm_delta","project","host_fixture_shape","stage","request","editor","asset_scope","row_scope","source_identity","error_partition","compiled_scope","bundle_identity","paths"}
        print("GT_P05_CUBE_FIXTURE_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
