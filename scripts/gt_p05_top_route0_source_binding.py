#!/usr/bin/env python3
"""Exact source input reconstruction and isolated Unity material GPU binding probe.
Authored shell only, never claim original shader/game/device execution.
"""
import argparse,contextlib,json,math,re,shutil,struct
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import yaml
from scripts import gt_p05_top_route0_discard_texture_source as source
from scripts import gt_p05_rank17_native_readability as native
from scripts import gt_p05_rank17_native_texenv_binding as mat
need=source.need
BASE=source.BASE
PROOF=BASE/"p05-top-route0-discard-texture-source-actual-49377814903.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05Route0SourceBinding.cs")
SHADER="Assets/GTBinding.shader"
def bits(x):
    need(type(x) in (int,float) and math.isfinite(x),"finite_input")
    return struct.unpack("<i",struct.pack("<f",x))[0]
def previous():
    source.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49377814903 and r["head"]=="98459c8432111ff06f84c9d8fe063060759b6371" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"receipt")
    need(q["all_three_static_payloads_verified"] and q["all_three_bound_pointers_verified"] and q["distinct_verified_payloads"]==3 and q["distinct_verified_payload_bytes"]==196608 and q["distinct_saved_float32_values"]==q["distinct_saved_uv_transforms"]==1 and all(x["uv_identity"] and x["unsaved_uniform_name_relation"]=="sampled_texture_scale_offset" and x["pointer_state"]=="verified_local" and x["target_ordinal"]==i for i,x in enumerate(q["materials"])),"scope")
    need(all(t["ordinal"]==i and t["texture_class"]=="Texture2D" and t["payload_state"]=="inline_original_bytes_verified" and t["payload_bytes"]==65536 and t["content"]["state"]=="decoded_bc_chain" and t["content"]["mip_observation"]["format"]==12 and t["content"]["mip_observation"]["mips"]==1 for i,t in enumerate(q["distinct_targets"])),"texture_scope")
    return q
def shader_text(tex,scalar,st):
    need(all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",n) for n in (tex,scalar,st)) and st==tex+"_ST" and len({tex,scalar,st})==3,"source_names")
    # No source shader body or default values: only an authored witness for
    # Unity's ordinary material naming convention and a direct integer load.
    s='Shader "Hidden/GT/P05Route0SourceBinding" {\n Properties {\n'+tex+' ("GT source slot", 2D) = "white" {}\n'+scalar+' ("GT source scalar", Float) = 0\n }\n SubShader {\n Cull Off ZWrite Off ZTest Always Blend Off\n HLSLINCLUDE\n Texture2D<float4> '+tex+';\n float4 '+st+';\n float '+scalar+';\n float4 vert(uint id:SV_VertexID):SV_POSITION { float2 p=float2((id<<1)&2,id&2); return float4(p*2-1,0,1); }\n float4 f0():SV_Target { return '+st+'; }\n float4 f1():SV_Target { return '+scalar+'.xxxx; }\n float4 f2(float4 p:SV_POSITION):SV_Target { float a='+tex+'.Load(int3(int2(p.xy),0)).a; return float4(a,a,a,a); }\n ENDHLSL\n'
    for i in range(3):s+=' Pass {\n HLSLPROGRAM\n #pragma target 4.5\n #pragma vertex vert\n #pragma fragment f'+str(i)+'\n ENDHLSL\n }\n'
    return s+' }\n}\n'
def stage(a):
    prior=previous();items=[];info={};old_observe=source.observe_bc;old_closure=source.source_closure
    replay=a.work.parent/(a.work.name+"-replay-project")
    need(not a.project.exists() and not replay.exists() and not a.work.exists(),"paths")
    a.project.mkdir();p=a.project/"GTPrivate";p.mkdir()
    def observe(tree,first,second):
        q=old_observe(tree,first,second);i=len(items)
        need(i<3 and q==prior["distinct_targets"][i]["content"] and first==second,"raw_replay")
        row=native.config(tree,first,q["mip_observation"],i)
        (p/("t%d.raw"%i)).write_bytes(first);items.append(row);return q
    def closure(args,cap,declared,image,sampler,fields,record):
        q=old_closure(args,cap,declared,image,sampler,fields,record)
        need(not info and len(items)==3 and image==sampler and image+"_ST" in fields,"closure_names")
        scalar=[f for f in fields if declared.get(f)=="float"];need(len(scalar)==1,"scalar")
        info.update(textureName=image,floatName=scalar[0],stName=image+"_ST")
        import UnityPy
        dep=source.old.prop.top.dep;pins=dep.zip2.manifest(args.checkout);root=args.work/"owners/Raft/Raft_Data"
        for i,(key,w) in enumerate(sorted(cap["selected"].items(),key=lambda x:x[1][0])):
            path=root/key[0];pin=pins["Raft_Data/"+key[0]][1:];need(dep.zip2.fingerprint(path)==pin,"material_pin")
            env=UnityPy.load(str(path));obj=env.file.objects.get(key[1]);need(obj is not None and obj.type.name=="Material","material_class")
            props=obj.read_typetree(check_read=False)["m_SavedProperties"]
            uv=source.old.prop.normalize_texenvs(props["m_TexEnvs"])[image][1]
            v=dict(props["m_Floats"])[scalar[0]]
            need(tuple(uv)==(1,1,0,0) and bits(v)!=bits(-123.25),"source_control_distinct")
            items[i].update(floatBits=bits(v),uvBits=[bits(x) for x in uv])
            need(dep.zip2.fingerprint(path)==pin,"material_changed")
        return q
    with patch.object(source,"observe_bc",side_effect=observe),patch.object(source,"source_closure",side_effect=closure):
        q=source.actual(SimpleNamespace(checkout=a.checkout,work=a.work,project=replay,out=a.out))
    shutil.rmtree(replay)
    need(q==prior and len(items)==3 and len({i["floatBits"] for i in items})==1,"exact_source_replay")
    ed=a.project/"Assets/Editor";ed.mkdir(parents=True);shutil.copyfile(EDITOR,ed/EDITOR.name)
    (a.project/SHADER).write_text(shader_text(info["textureName"],info["floatName"],info["stName"]))
    settings=a.project/"ProjectSettings";settings.mkdir()
    (settings/"ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (settings/"ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTSourceBinding\n  m_ActiveColorSpace: 1\n")
    packages=a.project/"Packages";packages.mkdir();native.dump(packages/"manifest.json",{"dependencies":{}})
    native.dump(p/"input.json",dict(runId=a.run_id,items=items,**info))
    fs=[ed/EDITOR.name,a.project/SHADER,p/"input.json",*[p/("t%d.raw"%i) for i in range(3)]]
    native.dump(p/"input-state.json",{str(x.relative_to(a.project)):native.sha(x.read_bytes()) for x in fs})
    return dict(status="STAGED_P05_ROUTE0_SOURCE_BINDING",prior_run=49377814903,exact_source_replay=True,textures=3,materials=3,bytes=196608,authored_shell_only=True,source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)
def scalar_map(saved):
    raw=saved["m_Floats"]
    if type(raw) is dict:return raw
    need(type(raw) is list,"float_schema");out={}
    for x in raw:
        need(type(x) is dict and len(x)==1,"float_schema");k,v=next(iter(x.items()));need(k not in out,"float_duplicate");out[k]=v
    return out
def read_vec(p):
    b=p.read_bytes();need(len(b)==16,"vector_extent")
    return list(struct.unpack("<4i",b))
def alpha_compare(raw,data):
    from PIL import Image
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,256,256,len(raw),0,1)+bytes(44)+struct.pack("<8I",32,4,int.from_bytes(b"DXT5","little"),0,0,0,0,0)+struct.pack("<5I",0x1000,0,0,0,0))
    need(len(raw)==65536 and len(data)==256*256*16 and len(header)==128,"alpha_extent")
    with Image.open(BytesIO(header+raw)) as im:expected=list(im.convert("RGBA").getchannel("A").getdata())
    vals=[]
    for rgba in struct.iter_unpack("<4f",data):
        need(all(math.isfinite(v) and v==rgba[0] for v in rgba),"alpha_channels")
        vals.append(rgba[0])
    # ReadPixels and DDS row origins can differ. Only identity and a single
    # whole-image vertical reversal are admissible, never arbitrary remapping.
    def bad(e):return sum(abs(v*255-x)>3 for v,x in zip(vals,e,strict=True))
    direct=bad(expected);flip=bad([v for y in reversed(range(256)) for v in expected[y*256:(y+1)*256]])
    return dict(texels=len(vals),direct_bad=direct,vertical_flip_bad=flip,within_tolerance=min(direct,flip)==0)
def verify(a):
    prior=previous();root=a.project;p=root/"GTPrivate";c=json.loads((p/"input.json").read_text());r=json.loads((p/"result.json").read_text())
    expected={"Assets/Editor/"+EDITOR.name,SHADER,"GTPrivate/input.json",*("GTPrivate/t%d.raw"%i for i in range(3))}
    state=json.loads((p/"input-state.json").read_text());need(set(state)==expected and all(native.sha((root/k).read_bytes())==v for k,v in state.items()),"input_drift")
    need((root/SHADER).read_text()==shader_text(c["textureName"],c["floatName"],c["stName"]) and c["runId"]==r["runId"]==a.run_id and r["unityVersion"]=="2021.3.45f2" and r["phase"]==0 and r["exactFloatTargets"]==15 and all(r[k] is True for k in ("complete","privateGuard","softwareVulkan","linear")),"editor_result")
    marker=a.guard/"editor-output-private";driver=a.guard/"unity-driver.tsv";need(marker.is_file() and marker.read_text().strip()==a.run_id and driver.is_file() and len(driver.read_text().splitlines())==3,"private_guard")
    need([x["ordinal"] for x in c["items"]]==[x["ordinal"] for x in r["rows"]]==list(range(3)),"population")
    shader_meta=yaml.load((root/(SHADER+".meta")).read_text(),Loader=native.UniqueLoader);need(shader_meta["guid"]==r["shaderGuid"] and "ShaderImporter" in shader_meta and r["shaderLocal"]>0,"shader_identity")
    rows=[];ids={r["shaderGuid"]}
    for i,(x,y) in enumerate(zip(c["items"],r["rows"],strict=True)):
        need(all(y[k] is True for k in ("rawReloadExact","samplerExact","readabilityExact","materialApiExact","identityStable","assetsUnchanged")),"editor_row")
        raw=(p/("t%d.raw"%i)).read_bytes();need(native.sha(raw)==x["rawSha"] and len(raw)==x["rawBytes"]==65536,"raw_identity")
        tp=root/"Assets/GTNative"/("t%d.asset"%i);mp=root/"Assets/GTNative"/("m%d.mat"%i)
        for path,g,l in ((tp,y["textureGuid"],y["textureLocal"]),(mp,y["materialGuid"],y["materialLocal"])):
            meta=yaml.load(Path(str(path)+".meta").read_text(),Loader=native.UniqueLoader)
            need(re.fullmatch("[0-9a-f]{32}",g) and g not in ids and meta["guid"]==g and native.int_field(meta["NativeFormatImporter"],"mainObjectFileID")==l,"asset_identity");ids.add(g)
        need(native.verify_doc(tp.read_bytes(),raw,x,y["textureLocal"])==65536,"native_yaml")
        ident,d=mat.yaml_material(mp.read_bytes());need(ident==y["materialLocal"],"material_identity")
        sp=d["m_Shader"];need(sp["guid"]==r["shaderGuid"] and native.int_field(sp,"fileID")==r["shaderLocal"] and native.int_field(sp,"type") in (2,3),"shader_pointer")
        tex=mat.texenvs(d);need(set(tex)=={c["textureName"]},"texture_slot")
        mat.verify_slot(tex[c["textureName"]],dict(target=0,bits=x["uvBits"]),[dict(guid=y["textureGuid"],localId=y["textureLocal"])])
        fl=scalar_map(d["m_SavedProperties"]);need(set(fl)=={c["floatName"]} and bits(float(fl[c["floatName"]]))==x["floatBits"],"scalar_yaml")
        st=read_vec(p/("st%d.bin"%i))==x["uvBits"];scalar=read_vec(p/("float%d.bin"%i))==[x["floatBits"]]*4
        control_st=read_vec(p/("control-st%d.bin"%i))==[bits(v) for v in (.5,2,.25,-.25)]
        control_float=read_vec(p/("control-float%d.bin"%i))==[bits(-123.25)]*4
        alpha=alpha_compare(raw,(p/("alpha%d.bin"%i)).read_bytes())
        rows.append(dict(ordinal=i,independent_native_yaml_exact=True,material_texenv_scalar_yaml_exact=True,source_readability_exact=True,asset_and_meta_unchanged=True,source_st_gpu_exact=st,source_scalar_gpu_exact=scalar,perturbed_st_gpu_exact=control_st,perturbed_scalar_gpu_exact=control_float,alpha=alpha))
    passed=all(all(x[k] for k in ("source_st_gpu_exact","source_scalar_gpu_exact","perturbed_st_gpu_exact","perturbed_scalar_gpu_exact")) and x["alpha"]["within_tolerance"] for x in rows)
    return dict(status="OBSERVED_P05_ROUTE0_SOURCE_BINDING",prior_run=49377814903,unity_version=r["unityVersion"],software_vulkan_editor=True,exact_float_targets_created=15,authored_shell_only=True,material_count=3,texture_count=3,source_bytes=196608,source_texels=196608,alpha_tolerance_lsb=3,rows=rows,all_source_binding_witnesses_pass=passed,original_shader_execution_verified=False,original_export_guid_verified=False,original_runtime_binding_verified=False,actual_discard_cause_verified=False,source_identifiers_published=False,source_payloads_published=False,original_pixels_published=False,production=False,game=False,device=False,XAPK=False)

# Strict count-only diagnostics for a failed isolated editor run. Never emit
# exception messages, source names, shader text, values, paths, or raw logs.
SAFE_EXCEPTIONS={"InvalidOperationException","NullReferenceException","ArgumentException","ArgumentNullException","ArgumentOutOfRangeException","IOException","UnauthorizedAccessException","UnityException","FileNotFoundException","IndexOutOfRangeException","NotSupportedException","MissingReferenceException","InvalidCastException","OverflowException"}
PHASES={0,1,450,*range(101,110)}
for b in (200,300,400):
    PHASES.update(b+i for i in (*range(19),*range(20,50),50,*range(60,80),80))
def classify_failure(result,log,run_id,guard,readbacks):
    valid=type(result) is dict and result.get("runId")==run_id and result.get("unityVersion")=="2021.3.45f2" and type(result.get("phase")) is int and result["phase"] in PHASES
    # A marker before runId initialization is useful but not a trusted result.
    markers=re.findall(r"(?m)^\s*GT_P05_ROUTE0_BINDING_EDITOR_BLOCKED phase=(\d{1,3}) type=([A-Za-z][A-Za-z0-9]{0,63})\s*$",log)
    observed=[(int(p),e if e in SAFE_EXCEPTIONS else "other") for p,e in markers if int(p) in PHASES]
    code=sorted(set(re.findall(r"\berror (CS[0-9]{4})\b",log)))[:32]
    shader_errors=min(64,len(re.findall(r"(?im)^\s*Shader error\b",log)))
    flags=("rawReloadExact","samplerExact","readabilityExact","materialApiExact","identityStable","assetsUnchanged")
    rows=result.get("rows") if valid else None
    counts={k:sum(type(r) is dict and r.get(k) is True for r in rows) if type(rows) is list and len(rows)<=3 else 0 for k in flags}
    phase=result["phase"] if valid else None
    target_count=result.get("exactFloatTargets") if valid else None
    target_count=target_count if type(target_count) is int and 0<=target_count<=15 else None
    kind=result.get("failureKind") if valid else None
    if kind is not None:kind=kind if type(kind) is str and kind in SAFE_EXCEPTIONS else "other"
    return dict(status="OBSERVED_P05_ROUTE0_SOURCE_BINDING_FAILURE_DIAGNOSTIC",guard_run_exact=guard is True,
        result_identity_exact=valid,result_present=result is not None,phase=phase,exception_class=kind,
        marker_count=min(64,len(observed)),marker_phase=observed[-1][0] if observed else None,
        marker_exception_class=observed[-1][1] if observed else None,
        csharp_compiler_error_codes=code,shader_error_lines=shader_errors,
        completed_editor_row_flags=counts,exact_float_targets_created=target_count,complete_result=bool(valid and result.get("complete") is True),
        readbacks_present=sum(x>0 for x in readbacks),readbacks_exact_extent=sum(x==n for x,n in zip(readbacks,[16,16,1048576,16,16]*3,strict=True)),
        readbacks_expected=15,original_identifiers_published=False,source_payloads_published=False,actual_gpu_binding_verified=False)
def diagnostic(a):
    root=a.project/"GTPrivate";guard=a.guard/"editor-output-private"
    g=guard.is_file() and not guard.is_symlink() and guard.stat().st_size<512 and guard.read_text().strip()==a.run_id
    def bounded(path,limit):
        if not path.is_file() or path.is_symlink() or path.stat().st_size>limit:return None
        return path.read_bytes()
    b=bounded(root/"result.json",256*1024)
    try:r=json.loads(b) if b else None
    except (ValueError,UnicodeError):r=None
    log=""
    for name in ("editor.log","editor-stdout.log"):
        raw=bounded(a.guard/name,32*1024**2)
        if raw is not None:log+=raw.decode("utf-8",errors="replace")+"\n"
    sizes=[]
    for i in range(3):
        for stem in ("st","float","alpha","control-st","control-float"):
            path=root/(stem+str(i)+".bin");sizes.append(path.stat().st_size if path.is_file() and not path.is_symlink() else 0)
    q=classify_failure(r,log,a.run_id,g,sizes)
    print("GT_P05_ROUTE0_SOURCE_BINDING_FAILURE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    return q

def selftest():
    previous()
    need(shader_text("A","B","A_ST").count("#pragma fragment")==3,"shader_control")
    try:shader_text("A","B","Wrong")
    except ValueError:pass
    else:raise AssertionError("wrong ST admitted")
    raw=(bytes([127,0])+bytes(6)+struct.pack("<HHI",0xf800,0,0))*4096
    vals=struct.pack("<4f",*[127/255]*4)*65536
    need(alpha_compare(raw,vals)["within_tolerance"] and not alpha_compare(raw,bytes(len(vals)))["within_tolerance"],"alpha_control")
    result=dict(runId="fixture",unityVersion="2021.3.45f2",phase=223,failureKind="InvalidOperationException",exactFloatTargets=1,rows=[dict(rawReloadExact=True),None,None],complete=False)
    log='GT_P05_ROUTE0_BINDING_EDITOR_BLOCKED phase=223 type=InvalidOperationException\nsecret_source_path error CS1234\nShader error in secret_source_identifier\n'
    q=classify_failure(result,log,"fixture",True,[16,0,0,0,0]*3)
    need(q["result_identity_exact"] and q["phase"]==223 and q["marker_phase"]==223 and q["csharp_compiler_error_codes"]==["CS1234"] and q["shader_error_lines"]==1 and q["completed_editor_row_flags"]["rawReloadExact"]==1 and q["exact_float_targets_created"]==1 and q["readbacks_exact_extent"]==3 and "secret_source" not in json.dumps(q),"failure_classifier_positive")
    q=classify_failure(dict(result,runId="stale",failureKind="secret_source"),"GT_P05_ROUTE0_BINDING_EDITOR_BLOCKED phase=999 type=secret_source","fixture",False,[0]*15)
    need(not q["result_identity_exact"] and q["phase"] is None and q["marker_phase"] is None and q["exact_float_targets_created"] is None and "secret_source" not in json.dumps(q),"failure_classifier_negative")
    print("GT_P05_ROUTE0_SOURCE_BINDING_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify","diagnose"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    if a.mode=="diagnose":
        need(a.run_id and a.guard.is_absolute() and a.project.is_absolute(),"diagnostic_paths")
        diagnostic(a);return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        native.dump(a.out,q);print("GT_P05_ROUTE0_SOURCE_BINDING_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"receipt","scope","texture_scope","paths","raw_replay","closure_names","scalar","material_pin","material_class","source_control_distinct","material_changed","exact_source_replay","input_drift","editor_result","private_guard","population","shader_identity","editor_row","raw_identity","asset_identity","native_yaml","material_identity","shader_pointer","texture_slot","scalar_yaml","alpha_extent","alpha_channels","vector_extent"}
        print("GT_P05_ROUTE0_SOURCE_BINDING_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
