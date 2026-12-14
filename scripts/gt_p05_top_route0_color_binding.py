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
from scripts import gt_p05_top_route0_color_input_closure as color
from scripts import gt_p05_rank17_native_readability as native
from scripts import gt_p05_rank17_native_texenv_binding as mat
need=source.need
BASE=source.BASE
PROOF=BASE/"p05-top-route0-discard-texture-source-actual-49377814903.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05Route0ColorBinding.cs")
SHADER="Assets/GTBinding.shader"
COLOR_PROOF=BASE/"p05-top-route0-color-input-closure-actual-49398175458.json"
BINDING_PROOF=BASE/"p05-top-route0-source-binding-actual-49385752761.json"
def color_previous():
    c=json.loads(COLOR_PROOF.read_text());b=json.loads(BINDING_PROOF.read_text());v=c["observed"];w=b["observed"]
    for r,run,head in ((c,49398175458,"89e3b0f83fa8e20f1f8f4b3a2387f4514a58fc20"),(b,49385752761,"7f6da296a948c0d2858e47a46ee9f316d7bf3adf")):
        need(r["run"]==run and r["head"]==head and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"color_receipt")
    need(v["exact_prior_source_replay"] and v["exact_color_graph_replay"] and v["uniform_loads"]==105 and len(v["fields"])==21 and not v["unresolved_uniform_load_counts"] and v["distinct_verified_payload_bytes"]==196608 and not v["actual_gpu_color_binding_verified"],"color_scope")
    need(b["strict_binding_gate_pass"] and w["all_source_binding_witnesses_pass"] and w["exact_float_targets_created"]==15 and all(r["alpha"]["direct_bad"]==0 for r in w["rows"]),"binding_receipt")
    need(all([f["field_ordinal"] for f in m["uniform_fields"] if f["declared_family"]=="color" and f["saved_numeric_class"]=="saved_numeric_nonzero"]==[2] for m in v["materials"]),"color_field_receipt")
    return v,b

def bits(x):
    need(type(x) in (int,float) and math.isfinite(x),"finite_input")
    return struct.unpack("<i",struct.pack("<f",x))[0]
def previous():
    color_previous();source.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49377814903 and r["head"]=="98459c8432111ff06f84c9d8fe063060759b6371" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"receipt")
    need(q["all_three_static_payloads_verified"] and q["all_three_bound_pointers_verified"] and q["distinct_verified_payloads"]==3 and q["distinct_verified_payload_bytes"]==196608 and q["distinct_saved_float32_values"]==q["distinct_saved_uv_transforms"]==1 and all(x["uv_identity"] and x["unsaved_uniform_name_relation"]=="sampled_texture_scale_offset" and x["pointer_state"]=="verified_local" and x["target_ordinal"]==i for i,x in enumerate(q["materials"])),"scope")
    need(all(t["ordinal"]==i and t["texture_class"]=="Texture2D" and t["payload_state"]=="inline_original_bytes_verified" and t["payload_bytes"]==65536 and t["content"]["state"]=="decoded_bc_chain" and t["content"]["mip_observation"]["format"]==12 and t["content"]["mip_observation"]["mips"]==1 for i,t in enumerate(q["distinct_targets"])),"texture_scope")
    return q
def shader_text(tex,scalar,st,col):
    need(all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",n) for n in (tex,scalar,st,col)) and st==tex+"_ST" and len({tex,scalar,st,col})==4,"source_names")
    # No source shader body or inferred original defaults: an authored witness for
    # Unity's ordinary material naming convention and a direct integer load.
    s='Shader "Hidden/GT/P05Route0ColorBinding" {\n Properties {\n'+tex+' ("GT source slot", 2D) = "white" {}\n'+scalar+' ("GT source scalar", Float) = 0\n'+col+' ("GT source color", Color) = (0,0,0,0)\n }\n SubShader {\n Cull Off ZWrite Off ZTest Always Blend Off\n HLSLINCLUDE\n Texture2D<float4> '+tex+';\n float4 '+st+';\n float '+scalar+';\n float4 '+col+';\n float4 vert(uint id:SV_VertexID):SV_POSITION { float2 p=float2((id<<1)&2,id&2); return float4(p*2-1,0,1); }\n float4 f0():SV_Target { return '+st+'; }\n float4 f1():SV_Target { return '+scalar+'.xxxx; }\n float4 f2(float4 p:SV_POSITION):SV_Target { float a='+tex+'.Load(int3(int2(p.xy),0)).a; return float4(a,a,a,a); }\n float4 f3():SV_Target { return '+col+'; }\n float4 f4(float4 p:SV_POSITION):SV_Target { return '+tex+'.Load(int3(int2(p.xy),0)); }\n ENDHLSL\n'
    for i in range(5):s+=' Pass {\n HLSLPROGRAM\n #pragma target 4.5\n #pragma vertex vert\n #pragma fragment f'+str(i)+'\n ENDHLSL\n }\n'
    return s+' }\n}\n'
def stage(a):
    prior=previous();color_prior,binding_prior=color_previous();items=[];info={};traces=[];old_observe=source.observe_bc;old_closure=source.source_closure;old_focus=source.old.focus
    def focus(dis,record):
        q=old_focus(dis,record);t=color.trace(dis,record)
        safe={k:([{n:v for n,v in x.items() if n!="name"} for x in t[k]] if k in ("resources","fields") else t[k]) for k in t}
        need(not traces and all(safe[k]==color_prior[k] for k in safe),"color_trace_replay")
        traces.append(t);return q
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
        need(len(traces)==1,"color_trace_replay")
        f=traces[0]["fields"][2];col=f["name"]
        need(f["ordinal"]==2 and declared.get(col)=="color" and f["shape"]==dict(rows=1,columns=4,array_size=0,matrix=False),"color_source_field")
        info.update(textureName=image,floatName=scalar[0],stName=image+"_ST",colorName=col)
        import UnityPy
        dep=source.old.prop.top.dep;pins=dep.zip2.manifest(args.checkout);root=args.work/"owners/Raft/Raft_Data"
        for i,(key,w) in enumerate(sorted(cap["selected"].items(),key=lambda x:x[1][0])):
            path=root/key[0];pin=pins["Raft_Data/"+key[0]][1:];need(dep.zip2.fingerprint(path)==pin,"material_pin")
            env=UnityPy.load(str(path));obj=env.file.objects.get(key[1]);need(obj is not None and obj.type.name=="Material","material_class")
            props=obj.read_typetree(check_read=False)["m_SavedProperties"]
            uv=source.old.prop.normalize_texenvs(props["m_TexEnvs"])[image][1]
            v=dict(props["m_Floats"])[scalar[0]]
            need(tuple(uv)==(1,1,0,0) and bits(v)!=bits(-123.25),"source_control_distinct")
            rgb=source.old.prop.families.normalize_colors(props["m_Colors"])[col]
            need(len(rgb)==4 and any(x!=0 for x in rgb) and w[0]==color_prior["materials"][i]["scene_slots"] and w[1]==color_prior["materials"][i]["all_owner_slots"],"color_source_values")
            items[i].update(floatBits=bits(v),uvBits=[bits(x) for x in uv],colorBits=[bits(x) for x in rgb])
            need(dep.zip2.fingerprint(path)==pin,"material_changed")
        return q
    with patch.object(source.old,"focus",side_effect=focus),patch.object(source,"observe_bc",side_effect=observe),patch.object(source,"source_closure",side_effect=closure):
        q=source.actual(SimpleNamespace(checkout=a.checkout,work=a.work,project=replay,out=a.out))
    shutil.rmtree(replay)
    need(q==prior and len(items)==3 and len({i["floatBits"] for i in items})==1,"exact_source_replay")
    need(binding_prior["source_stage"]["bytes"]==sum(i["rawBytes"] for i in items)==196608,"binding_stage_replay")
    ed=a.project/"Assets/Editor";ed.mkdir(parents=True);shutil.copyfile(EDITOR,ed/EDITOR.name)
    (a.project/SHADER).write_text(shader_text(info["textureName"],info["floatName"],info["stName"],info["colorName"]))
    settings=a.project/"ProjectSettings";settings.mkdir()
    (settings/"ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (settings/"ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTColorBinding\n  m_ActiveColorSpace: 1\n")
    packages=a.project/"Packages";packages.mkdir();native.dump(packages/"manifest.json",{"dependencies":{}})
    native.dump(p/"input.json",dict(runId=a.run_id,items=items,**info))
    fs=[ed/EDITOR.name,a.project/SHADER,p/"input.json",*[p/("t%d.raw"%i) for i in range(3)]]
    native.dump(p/"input-state.json",{str(x.relative_to(a.project)):native.sha(x.read_bytes()) for x in fs})
    return dict(status="STAGED_P05_ROUTE0_COLOR_BINDING",prior_color_input_run=49398175458,prior_binding_run=49385752761,exact_color_trace_replay=True,saved_color_lanes=12,prior_run=49377814903,exact_source_replay=True,textures=3,materials=3,bytes=196608,authored_shell_only=True,source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)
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
def frombits(x):return struct.unpack("<f",struct.pack("<i",x))[0]
def srgb_linear(x):
    return x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4
def color_compare(expected,data):
    need(len(data)==16 and len(expected)==4,"color_extent")
    actual=list(struct.unpack("<4f",data));values=list(map(frombits,expected))
    need(all(math.isfinite(x) for x in actual+values),"color_finite")
    raw=list(struct.unpack("<4i",data))==expected
    eligible=all(0<=v<=1 for v in values[:3])
    linear=eligible and all(abs(a-srgb_linear(v))<=0.0001 for a,v in zip(actual[:3],values[:3])) and struct.unpack("<i",data[12:])[0]==expected[3]
    return dict(raw_bits_exact=raw,standard_srgb_to_linear_eligible=eligible,standard_srgb_to_linear_close=linear,matched=raw or linear)
def api_comparison(source,observed):
    need(type(source) is list and type(observed) is list and len(source)==len(observed)==4 and all(type(v) is int and -2**31<=v<2**31 for v in source+observed),"api_bits_shape")
    s=list(map(frombits,source));a=list(map(frombits,observed))
    need(all(math.isfinite(v) for v in s+a),"api_finite")
    mismatch=[i for i in range(4) if source[i]!=observed[i]]
    numeric=[i for i in range(4) if s[i]!=a[i]]
    # Classify possible relationships only; no normalization or guessed repair.
    return dict(bit_matches=4-len(mismatch),numeric_matches=4-len(numeric),bit_mismatch_ordinals=mismatch,numeric_mismatch_ordinals=numeric,
                source_outside_unit_ordinals=[i for i,v in enumerate(s) if not 0<=v<=1],
                unit_clamp_numeric_match=all(min(1,max(0,x))==y for x,y in zip(s,a,strict=True)),
                source_zero_to_nonzero=sum(x==0 and y!=0 for x,y in zip(s,a,strict=True)),
                source_nonzero_to_zero=sum(x!=0 and y==0 for x,y in zip(s,a,strict=True)))
def rgb_compare(raw,data,srgb):
    from PIL import Image
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,256,256,len(raw),0,1)+bytes(44)+struct.pack("<8I",32,4,int.from_bytes(b"DXT5","little"),0,0,0,0,0)+struct.pack("<5I",0x1000,0,0,0,0))
    need(len(raw)==65536 and len(data)==256*256*16 and len(header)==128 and type(srgb) is bool,"rgb_extent")
    with Image.open(BytesIO(header+raw)) as im:expected=list(im.convert("RGBA").getdata())
    vals=list(struct.iter_unpack("<4f",data))
    need(all(math.isfinite(x) for v in vals for x in v),"rgb_finite")
    # Bound decoder rounding in encoded space, then apply the admitted sRGB
    # sampling transfer only to RGB. Alpha is always linear.
    def compare(e):
        bad=[0,0,0,0]
        for v,p in zip(vals,e,strict=True):
            for k in range(4):
                lo,hi=max(0,p[k]-3)/255,min(255,p[k]+3)/255
                if srgb and k<3:lo,hi=srgb_linear(lo),srgb_linear(hi)
                bad[k]+=not (lo-0.0001<=v[k]<=hi+0.0001)
        return bad
    direct=compare(expected);flip=compare([v for y in reversed(range(256)) for v in expected[y*256:(y+1)*256]])
    return dict(texels=len(vals),source_srgb=srgb,direct_bad_channels=direct,vertical_flip_bad_channels=flip,source_nonzero_rgb_texels=sum(any(x!=0 for x in p[:3]) for p in expected),gpu_nonzero_rgb_texels=sum(any(x!=0 for x in p[:3]) for p in vals),direct_within_tolerance=not any(direct))
def verify(a):
    prior=previous();root=a.project;p=root/"GTPrivate";c=json.loads((p/"input.json").read_text());r=json.loads((p/"result.json").read_text())
    expected={"Assets/Editor/"+EDITOR.name,SHADER,"GTPrivate/input.json",*("GTPrivate/t%d.raw"%i for i in range(3))}
    state=json.loads((p/"input-state.json").read_text());need(set(state)==expected and all(native.sha((root/k).read_bytes())==v for k,v in state.items()),"input_drift")
    need((root/SHADER).read_text()==shader_text(c["textureName"],c["floatName"],c["stName"],c["colorName"]) and c["runId"]==r["runId"]==a.run_id and r["unityVersion"]=="2021.3.45f2" and r["phase"]==0 and r["exactFloatTargets"]==24 and all(r[k] is True for k in ("complete","privateGuard","softwareVulkan","linear")),"editor_result")
    marker=a.guard/"editor-output-private";driver=a.guard/"unity-driver.tsv";need(marker.is_file() and marker.read_text().strip()==a.run_id and driver.is_file() and len(driver.read_text().splitlines())==3,"private_guard")
    need([x["ordinal"] for x in c["items"]]==[x["ordinal"] for x in r["rows"]]==list(range(3)),"population")
    shader_meta=yaml.load((root/(SHADER+".meta")).read_text(),Loader=native.UniqueLoader);need(shader_meta["guid"]==r["shaderGuid"] and "ShaderImporter" in shader_meta and r["shaderLocal"]>0,"shader_identity")
    rows=[];ids={r["shaderGuid"]}
    for i,(x,y) in enumerate(zip(c["items"],r["rows"],strict=True)):
        need(all(y[k] is True for k in ("rawReloadExact","samplerExact","readabilityExact","nonColorApiExact","identityStable","assetsUnchanged")),"editor_row")
        admission=admission_counts(y)
        need(admission["preNonColorExact"] and admission["postColorStorageExact"] and admission["reloadedColorStorageExact"] and admission["postStorageBitMatches"]==4,"color_admission")
        comparisons={k:api_comparison(x["colorBits"],y[k]) for k in ("preApiBits","postApiBits","reloadApiBits","finalApiBits")}
        need(comparisons["preApiBits"]["bit_matches"]==admission["preApiBitMatches"] and comparisons["preApiBits"]["numeric_matches"]==admission["preApiNumericMatches"] and comparisons["postApiBits"]["bit_matches"]==admission["postApiBitMatches"],"api_receipt")
        need(y["materialApiExact"] is (comparisons["reloadApiBits"]["bit_matches"]==4) and y["reloadApiBits"]==y["finalApiBits"],"api_reloaded_receipt")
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
        colors=scalar_map({"m_Floats":d["m_SavedProperties"]["m_Colors"]})
        need(set(colors)=={c["colorName"]} and type(colors[c["colorName"]]) is dict and set(colors[c["colorName"]])==set("rgba") and [bits(float(colors[c["colorName"]][k])) for k in "rgba"]==x["colorBits"],"color_yaml")
        gpu_data=(p/("color%d.bin"%i)).read_bytes()
        col=color_compare(x["colorBits"],gpu_data)
        gpu_api=color_compare(y["reloadApiBits"],gpu_data)
        gpu_source_lanes=api_comparison(x["colorBits"],list(struct.unpack("<4i",gpu_data)))
        control_col=color_compare([bits(v) for v in (.25,.5,.75,.625)],(p/("control-color%d.bin"%i)).read_bytes())
        rgb=rgb_compare(raw,(p/("rgb%d.bin"%i)).read_bytes(),x["srgb"])
        st=read_vec(p/("st%d.bin"%i))==x["uvBits"];scalar=read_vec(p/("float%d.bin"%i))==[x["floatBits"]]*4
        control_st=read_vec(p/("control-st%d.bin"%i))==[bits(v) for v in (.5,2,.25,-.25)]
        control_float=read_vec(p/("control-float%d.bin"%i))==[bits(-123.25)]*4
        alpha=alpha_compare(raw,(p/("alpha%d.bin"%i)).read_bytes())
        rows.append(dict(ordinal=i,independent_native_yaml_exact=True,material_texenv_scalar_yaml_exact=True,source_readability_exact=True,asset_and_meta_unchanged=True,source_st_gpu_exact=st,source_scalar_gpu_exact=scalar,perturbed_st_gpu_exact=control_st,perturbed_scalar_gpu_exact=control_float,alpha=alpha,source_color_yaml_exact=True,color_admission=admission,color_api_comparisons=comparisons,color_api_reload_raw_exact=y['materialApiExact'],source_color_gpu=col,gpu_color_vs_reload_api=gpu_api,gpu_color_raw_lane_comparison=gpu_source_lanes,perturbed_color_gpu=control_col,rgba=rgb))
    passed=all(all(x[k] for k in ("source_st_gpu_exact","source_scalar_gpu_exact","perturbed_st_gpu_exact","perturbed_scalar_gpu_exact")) and x["alpha"]["within_tolerance"] and x["source_color_gpu"]["matched"] and x["perturbed_color_gpu"]["matched"] and x["rgba"]["direct_within_tolerance"] for x in rows)
    api_exact=all(x['color_api_reload_raw_exact'] and x['color_admission']['postColorApiExact'] for x in rows)
    return dict(status="OBSERVED_P05_ROUTE0_COLOR_BINDING",all_source_color_storage_exact=True,all_source_color_api_raw_exact=api_exact,all_source_gpu_witnesses_pass=passed,prior_color_input_run=49398175458,prior_binding_run=49385752761,source_color_yaml_lanes=12,source_rgb_texels=196608,source_rgba_component_comparisons=786432,authored_color_transfer_classified_only=True,actual_original_color_binding_verified=False,prior_run=49377814903,unity_version=r["unityVersion"],software_vulkan_editor=True,exact_float_targets_created=24,authored_shell_only=True,material_count=3,texture_count=3,source_bytes=196608,source_texels=196608,alpha_tolerance_lsb=3,rows=rows,all_source_binding_witnesses_pass=passed and api_exact,original_shader_execution_verified=False,original_export_guid_verified=False,original_runtime_binding_verified=False,actual_discard_cause_verified=False,source_identifiers_published=False,source_payloads_published=False,original_pixels_published=False,production=False,game=False,device=False,XAPK=False)

# Strict count-only diagnostics for a failed isolated editor run. Never emit
# exception messages, source names, shader text, values, paths, or raw logs.
SAFE_EXCEPTIONS={"InvalidOperationException","NullReferenceException","ArgumentException","ArgumentNullException","ArgumentOutOfRangeException","IOException","UnauthorizedAccessException","UnityException","FileNotFoundException","IndexOutOfRangeException","NotSupportedException","MissingReferenceException","InvalidCastException","OverflowException"}
PHASES={0,1,500,*range(101,110)}
for b in (200,300,400):
    PHASES.update(range(b,b+100))
def admission_counts(row):
    # Only an allowlist of boolean flags and lane counts; never values or names.
    if type(row) is not dict:return None
    flags=("preNonColorExact","preColorStorageExact","preColorApiExact","serializedColorRepairAttempted","postColorStorageExact","postColorApiExact","reloadedColorStorageExact")
    lanes=("preApiBitMatches","preApiNumericMatches","preStorageBitMatches","preStorageNumericMatches","postApiBitMatches","postStorageBitMatches")
    return {**{k:row.get(k) is True for k in flags},**{k:row[k] if type(row.get(k)) is int and -1<=row[k]<=4 else None for k in lanes}}
def classify_failure(result,log,run_id,guard,readbacks):
    valid=type(result) is dict and result.get("runId")==run_id and result.get("unityVersion")=="2021.3.45f2" and type(result.get("phase")) is int and result["phase"] in PHASES
    # A marker before runId initialization is useful but not a trusted result.
    markers=re.findall(r"(?m)^\s*GT_P05_ROUTE0_COLOR_BINDING_EDITOR_BLOCKED phase=(\d{1,3}) type=([A-Za-z][A-Za-z0-9]{0,63})\s*$",log)
    observed=[(int(p),e if e in SAFE_EXCEPTIONS else "other") for p,e in markers if int(p) in PHASES]
    code=sorted(set(re.findall(r"\berror (CS[0-9]{4})\b",log)))[:32]
    shader_errors=min(64,len(re.findall(r"(?im)^\s*Shader error\b",log)))
    flags=("rawReloadExact","samplerExact","readabilityExact","materialApiExact","identityStable","assetsUnchanged")
    rows=result.get("rows") if valid else None
    counts={k:sum(type(r) is dict and r.get(k) is True for r in rows) if type(rows) is list and len(rows)<=3 else 0 for k in flags}
    phase=result["phase"] if valid else None
    target_count=result.get("exactFloatTargets") if valid else None
    target_count=target_count if type(target_count) is int and 0<=target_count<=24 else None
    kind=result.get("failureKind") if valid else None
    if kind is not None:kind=kind if type(kind) is str and kind in SAFE_EXCEPTIONS else "other"
    return dict(status="OBSERVED_P05_ROUTE0_COLOR_BINDING_FAILURE_DIAGNOSTIC",guard_run_exact=guard is True,
        result_identity_exact=valid,result_present=result is not None,phase=phase,exception_class=kind,
        marker_count=min(64,len(observed)),marker_phase=observed[-1][0] if observed else None,
        marker_exception_class=observed[-1][1] if observed else None,
        csharp_compiler_error_codes=code,shader_error_lines=shader_errors,
        completed_editor_row_flags=counts,color_admission_rows=[admission_counts(r) for r in rows] if type(rows) is list and len(rows)<=3 else [],exact_float_targets_created=target_count,complete_result=bool(valid and result.get("complete") is True),
        readbacks_present=sum(x>0 for x in readbacks),readbacks_exact_extent=sum(x==n for x,n in zip(readbacks,[16,16,1048576,16,16,16,1048576,16]*3,strict=True)),
        readbacks_expected=24,original_identifiers_published=False,source_payloads_published=False,actual_gpu_binding_verified=False)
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
        for stem in ("st","float","alpha","color","control-st","control-float","rgb","control-color"):
            path=root/(stem+str(i)+".bin");sizes.append(path.stat().st_size if path.is_file() and not path.is_symlink() else 0)
    q=classify_failure(r,log,a.run_id,g,sizes)
    print("GT_P05_ROUTE0_COLOR_BINDING_FAILURE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    return q

def selftest():
    previous()
    need(shader_text("A","B","A_ST","C").count("#pragma fragment")==5,"shader_control")
    try:shader_text("A","B","Wrong","C")
    except ValueError:pass
    else:raise AssertionError("wrong ST admitted")
    raw=(bytes([127,0])+bytes(6)+struct.pack("<HHI",0xf800,0,0))*4096
    vals=struct.pack("<4f",*[127/255]*4)*65536
    need(alpha_compare(raw,vals)["within_tolerance"] and not alpha_compare(raw,bytes(len(vals)))["within_tolerance"],"alpha_control")
    rgba=struct.pack("<4f",1,0,0,127/255)*65536
    need(rgb_compare(raw,rgba,False)["direct_within_tolerance"] and rgb_compare(raw,rgba,True)["direct_within_tolerance"] and not rgb_compare(raw,bytes(len(rgba)),False)["direct_within_tolerance"],"rgb_control")
    c=[bits(v) for v in (.25,.5,.75,.625)]
    need(color_compare(c,struct.pack("<4i",*c))["raw_bits_exact"] and color_compare(c,struct.pack("<4f",*[srgb_linear(v) for v in (.25,.5,.75)],.625))["standard_srgb_to_linear_close"] and not color_compare(c,bytes(16))["matched"],"color_control")
    cmp=api_comparison([bits(v) for v in (1.25,.5,.75,.625)],[bits(v) for v in (1,.5,.75,.625)])
    need(cmp["bit_matches"]==cmp["numeric_matches"]==3 and cmp["source_outside_unit_ordinals"]==[0] and cmp["bit_mismatch_ordinals"]==[0] and cmp["unit_clamp_numeric_match"],"api_comparison_control")
    cmp=api_comparison([bits(v) for v in (-0.,.5,.75,.625)],[bits(v) for v in (0.,.5,.75,.625)])
    need(cmp["bit_matches"]==3 and cmp["numeric_matches"]==4,"api_signed_zero_control")
    test=admission_counts(dict(preApiBitMatches=3,preApiNumericMatches=4,postStorageBitMatches=4,preColorStorageExact=True,private_value="SECRET"))
    need(test["preApiBitMatches"]==3 and test["preApiNumericMatches"]==4 and test["postStorageBitMatches"]==4 and test["preColorStorageExact"] and "SECRET" not in json.dumps(test),"admission_control")
    need(admission_counts(dict(preApiBitMatches=99))["preApiBitMatches"] is None,"admission_bounds")
    result=dict(runId="fixture",unityVersion="2021.3.45f2",phase=223,failureKind="InvalidOperationException",exactFloatTargets=1,rows=[dict(rawReloadExact=True),None,None],complete=False)
    log='GT_P05_ROUTE0_COLOR_BINDING_EDITOR_BLOCKED phase=223 type=InvalidOperationException\nsecret_source_path error CS1234\nShader error in secret_source_identifier\n'
    q=classify_failure(result,log,"fixture",True,[16,0,0,0,0,0,0,0]*3)
    need(q["result_identity_exact"] and q["phase"]==223 and q["marker_phase"]==223 and q["csharp_compiler_error_codes"]==["CS1234"] and q["shader_error_lines"]==1 and q["completed_editor_row_flags"]["rawReloadExact"]==1 and q["exact_float_targets_created"]==1 and q["readbacks_exact_extent"]==3 and "secret_source" not in json.dumps(q),"failure_classifier_positive")
    q=classify_failure(dict(result,runId="stale",failureKind="secret_source"),"GT_P05_ROUTE0_COLOR_BINDING_EDITOR_BLOCKED phase=999 type=secret_source","fixture",False,[0]*24)
    need(not q["result_identity_exact"] and q["phase"] is None and q["marker_phase"] is None and q["exact_float_targets_created"] is None and "secret_source" not in json.dumps(q),"failure_classifier_negative")
    print("GT_P05_ROUTE0_COLOR_BINDING_CONTROLS_PASS")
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
        native.dump(a.out,q);print("GT_P05_ROUTE0_COLOR_BINDING_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"receipt","scope","texture_scope","color_receipt","color_scope","binding_receipt","color_field_receipt","color_trace_replay","color_source_field","color_source_values","color_admission","api_bits_shape","api_finite","api_receipt","api_reloaded_receipt","binding_stage_replay","color_yaml","color_extent","color_finite","rgb_extent","rgb_finite","rgb_control","color_control","paths","raw_replay","closure_names","scalar","material_pin","material_class","source_control_distinct","material_changed","exact_source_replay","input_drift","editor_result","private_guard","population","shader_identity","editor_row","raw_identity","asset_identity","native_yaml","material_identity","shader_pointer","texture_slot","scalar_yaml","alpha_extent","alpha_channels","vector_extent"}
        print("GT_P05_ROUTE0_COLOR_BINDING_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
