#!/usr/bin/env python3
"""Explicit float3 cast at one original regular Cube.Sample coordinate.
Only emit a candidate when both canonical host modules are byte-identical.
No original runtime or production repair claim.
"""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_eighteenth_route_compiler_isolation as route
from scripts import gt_p05_eighteenth_sample_operand_audit as audit

need=route.need
BASE=route.PROOF.parent
PROOF=BASE/"p05-cube-sampling-compiler-fixture-actual-49216446514.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05CubeCoordinateCastProbe.cs")
FOCUS=(3,11,12)

def previous():
    prior=audit.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49216446514 and r["head"]=="1e7f8daec605789dae18e981e2b20bccb6824e58" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["synthetic_only"] and q["verified_by_arm"]==[7,5],"fixture_receipt")
    need([(x["fixture"],x["arm"]) for x in q["rows"] if not x["verified_both_modules"]]==[(3,1),(4,1)] and all(x["texture_lod_errors"]==1 for x in q["rows"] if not x["verified_both_modules"]),"fixture_partition")
    return prior

def cast_coordinate(source):
    names=re.findall(r"(?m)^[ \t]*TextureCube(?:[ \t]*<[^>\n]+>)?[ \t]+([A-Za-z_]\w*)[ \t]*;",source)
    need(bool(names) and len(names)==len(set(names)),"cube_declaration")
    calls=list(re.finditer(r"\b(?:"+"|".join(re.escape(n) for n in names)+r")\s*\.\s*Sample\s*\(",source))
    need(len(calls)==1,"regular_sample_population")
    # The private generated HLSL has no string or comment in this expression.
    # Identify precisely the second argument, including balanced nested calls.
    start=calls[0].end();stack=[];commas=[];end=None
    for i in range(start,len(source)):
        ch=source[i]
        if ch in "([":stack.append(ch)
        elif ch in ")]":
            if not stack:
                need(ch==")","sample_balance");end=i;break
            need(stack.pop()==("(" if ch==")" else "["),"sample_balance")
        elif ch=="," and not stack:commas.append(i)
        elif ch in "\"'{};":raise ValueError("sample_expression_scope")
    need(end is not None and not stack and len(commas)==1,"sample_arity")
    left=commas[0]+1;right=end
    while left<right and source[left].isspace():left+=1
    while right>left and source[right-1].isspace():right-=1
    value=source[left:right]
    need(bool(value) and len(value)<=4096 and "//" not in value and "/*" not in value,"sample_expression_scope")
    edited=source[:left]+"float3("+value+")"+source[right:]
    need(edited[:left]+edited[left+7:right+7]+edited[right+8:]==source,"reverse_identity")
    return edited

def selftest():
    previous();need(EDITOR.is_file(),"editor")
    s="TextureCube<float4> fixture;\nfloat4 f(float3 x){return fixture.Sample(s,asfloat(asuint(x)));}\n"
    need(cast_coordinate(s)==s.replace("asfloat(asuint(x))","float3(asfloat(asuint(x)))"),"fixture")
    for bad in (s.replace("TextureCube","Texture2D"),s.replace(".Sample(",".SampleLevel("),s.replace("asfloat(asuint(x))","x,0"),s+s):
        try:cast_coordinate(bad)
        except ValueError:pass
        else:raise AssertionError("invalid candidate admitted")
    print("GT_P05_CUBE_CAST_CONTROLS_PASS")

def stage(a):
    previous();expected=route.previous()["source_stage"];prior=audit.previous();saved=[];wrap=route.old.wrappers
    def capture(layout,parsed,exact,orphans,bodies,private):
        x=wrap(layout,parsed,exact,orphans,bodies,private);saved.append((layout,bodies));return x
    with patch.object(route.old,"wrappers",side_effect=capture):original=route.retry.stage(a)
    need(original==expected and len(saved)==1,"source_replay")
    layout,bodies=saved[0];need([len(x) for x in bodies]==[8,13],"body_population")
    prior_stage=prior["source_stage"];rows=[];specs=[];private=a.project/"PrivateRouteSources";private.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="gt-rank18-cube-cast-",dir=a.work) as td:
        root=Path(td)
        for i in FOCUS:
            body=bodies[1][i];oldspec=next(x for x in prior_stage["specs"] if x["pass"]==1 and x["route"]==i and x["arm"]==0)
            need(route.sha(route.fixed(layout,body,1,i,0))==oldspec["sha256"],"source_identity")
            edited=cast_coordinate(body)
            before=[route.host_module(body,[],root,j) for j in (0,1)]
            after=[route.host_module(edited,[],root,j) for j in (0,1)]
            need(before==after,"canonical_module_delta")
            baseline=next(x["stages"] for x in prior_stage["host_rows"] if x["pass_ordinal"]==1 and x["route_ordinal"]==i)
            need([{k:v for k,v in x.items() if k!="hash"} for x in before]==baseline,"host_signature")
            raw=route.fixed(layout,edited,1,i,0);need(route.sha(raw)!=oldspec["sha256"],"candidate_delta")
            (private/(route.stem(1,i,0)+".shader")).write_bytes(raw)
            specs.append(dict(pass_=1,route=i,arm=0,sha256=route.sha(raw)))
            rows.append(dict(route_ordinal=i,source_sha256=oldspec["sha256"],candidate_sha256=route.sha(raw),one_coordinate_cast=True,host_canonical_module_equal=[True,True],host_signature_replayed=True))
    for x in specs:x["pass"]=x.pop("pass_")
    for p in (a.project/"Assets").glob("GTNative*.shader"):p.unlink()
    (a.project/"Assets/Editor/P05EleventhUnityPairsProbe.cs").unlink()
    shutil.copyfile(EDITOR,a.project/"Assets/Editor"/EDITOR.name)
    need(not list((a.project/"Assets").rglob("*.shader")) and not list((a.project/"Assets").rglob("*.mat")),"asset_scope")
    raw=json.dumps(dict(rows=specs),sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTRouteCompilerRequests.json").write_bytes(raw)
    return dict(status="STAGED_P05_CUBE_COORDINATE_CAST",focus_routes=list(FOCUS),specs=specs,rows=rows,request_sha256=route.sha(raw),exact_source_replay=True,host_canonical_identity=True,production=False,game=False,device=False,XAPK=False)

def verify(a):
    previous();s=json.loads(a.staged.read_text());need(s["status"]=="STAGED_P05_CUBE_COORDINATE_CAST" and s["focus_routes"]==list(FOCUS) and s["host_canonical_identity"] and len(s["specs"])==3,"stage")
    raw=(a.project/"GTRouteCompilerRequests.json").read_bytes();need(route.sha(raw)==s["request_sha256"] and json.loads(raw)["rows"]==s["specs"],"request")
    u=json.loads((a.project/"ProbeResults/gt-route-compiler-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["complete"] and u["initialProjectEmpty"] and u["finalProjectEmpty"] and u["requestSha256"]==s["request_sha256"] and len(u["rows"])==3,"editor")
    need(not list((a.project/"Assets").rglob("*.shader")) and not list((a.project/"Assets").rglob("*.mat")),"asset_scope")
    rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-cube-cast-decode-",dir=a.out.parent) as td:
        for spec,r in zip(s["specs"],u["rows"],strict=True):
            p,i,arm=spec["pass"],spec["route"],spec["arm"];label=route.stem(p,i,arm)
            need(p==1 and i in FOCUS and arm==0 and all(r[k]==spec[k] for k in ("pass","route","arm")) and r["emptyBefore"] and r["emptyAfter"],"row_scope")
            raw=(a.project/"PrivateRouteSources"/(label+".shader")).read_bytes()
            need(route.sha(raw)==spec["sha256"]==r["shaderSha256"],"candidate_identity")
            e=[r[k] for k in ("errors","coordinateErrors","textureLodErrors","otherErrors")]
            need(all(type(x) is int and x>=0 for x in e) and e[0]==sum(e[1:]),"error_partition")
            row=dict(route_ordinal=i,editor_compiled=r["compiled"],manifest_present=r["buildManifestPresent"],single_shader=r["oneShaderBeforeBuild"],errors=e[0],coordinate_errors=e[1],texture_lod_errors=e[2],other_errors=e[3],verified_both_modules=False)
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
    return dict(status="OBSERVED_P05_CUBE_COORDINATE_CAST",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,rows=rows,verified=sum(x["verified_both_modules"] for x in rows),all_asset_isolation_checks_passed=True,original_runtime_keyword_mapping_verified=False,original_numeric_or_visual_equivalence=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-cube-cast-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_CUBE_CAST_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"fixture_receipt","fixture_partition","cube_declaration","regular_sample_population","sample_balance","sample_expression_scope","sample_arity","reverse_identity","source_replay","body_population","source_identity","canonical_module_delta","host_signature","candidate_delta","asset_scope","stage","request","editor","row_scope","candidate_identity","error_partition","compiled_scope","bundle_identity","paths"}
        print("GT_P05_CUBE_CAST_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
