"""Test Unity's native compiler admission of explicit Vulkan half storage format.
Build-only, no dispatch, bundle loading, pipeline modification or original scene.
Compare actual serialized class72 SPIR-V against the required image format.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import tempfile
from tools.gt_fft_original_dispatch import audit as prev
from tools.gt_fft_compute_bundle import audit as bundle
from scripts.probe_fft_variant_table import EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT

need=prev.need
digest=prev.digest
sha=prev.sha
write_json=prev.write_json
FORMATS={"RGHalf":("RGFloat","rg16f",7,b"float2"),"ARGBHalf":("ARGBFloat","rgba16f",2,b"float4")}
HEADER=b"#pragma use_dxc\n#pragma only_renderers vulkan\n"

def attribute(fmt):
    return ('[[vk::image_format("'+FORMATS[fmt][1]+'")]] ').encode()

def annotate(data,fmt,count=20):
    ty=FORMATS[fmt][3]
    pat=rb"(?m)^RWTexture2D<"+ty+rb"> [A-Za-z_]\w* : register\(u2\);$"
    need(attribute(fmt) not in data and b"vk::image_format" not in data,"attribute_before")
    out,n=re.subn(pat,lambda m:attribute(fmt)+m[0],data)
    need(n==count,"attribute_population")
    need(out.replace(attribute(fmt),b"")==data,"attribute_reversal")
    return out

def control(fmt):
    ty=FORMATS[fmt][3].decode()
    attrs=attribute(fmt).decode()
    expr="(a+b).xy" if ty=="float2" else "a+b"
    return (HEADER.decode()+"#pragma kernel HalfCanary\n"
        "Texture2D<float4> InputA : register(t0);\n"
        "Texture2D<float4> InputB : register(t1);\n"+
        attrs+"RWTexture2D<"+ty+"> Output : register(u2);\n"
        "[numthreads(64,1,1)] void HalfCanary(uint3 id : SV_DispatchThreadID) {\n"
        "float4 a=InputA.Load(int3(id.xy,0)); float4 b=InputB.Load(int3(id.xy,0));\n"
        "Output[id.xy]="+expr+";\n}\n").encode()

def stage(dest,import_stage,fmt,run_id):
    s=json.loads(import_stage.read_text())
    need(s["status"]=="STAGED_EXACT_FFT_IMPORT" and s["run_id"]==run_id,"import_stage")
    src=dest/"Assets/Original.compute";meta=dest/"Assets/Original.compute.meta"
    need(sha(src)==s["candidate_sha256"]==prev.ORIGINAL_RGBA_SOURCE and sha(meta)==s["candidate_meta_sha256"],"same_export")
    base=prev.typed_candidate(src.read_bytes(),FORMATS[fmt][0])
    candidate=annotate(base,fmt)
    src.write_bytes(candidate)
    canary=dest/"Assets/HalfCanary.compute";need(not canary.exists(),"canary_path");canary.write_bytes(control(fmt))
    # Only our compile probe will be run. Keep same-export witness source/meta.
    shutil.copyfile(Path(__file__).with_name("GTFftHalfCompile.cs"),dest/"Assets/Editor/GTFftHalfCompile.cs")
    cfg=dict(run_id=run_id,format=fmt,source_sha=sha(src),meta_sha=sha(meta),control_sha=sha(canary),base_sha=digest(base),
             same_export_sha=s["candidate_sha256"],expected_enum=FORMATS[fmt][2])
    write_json(dest/"half-compile-private.json",cfg)
    return dict(status="STAGED_HALF_ATTRIBUTE",**cfg,config_sha=sha(dest/"half-compile-private.json"),annotated_routes=20,
                dispatch_executed=False,bundle_loaded=False,android_device=False,production=False,XAPK=False)

def inventory(file,slots,control_mode,work):
    import UnityPy
    need(file.is_file() and not file.is_symlink() and 0<file.stat().st_size<=64*1024*1024,"bundle_extent")
    env=UnityPy.load(str(file));objs=[o for o in env.objects if o.type.name=="ComputeShader"]
    need(len(objs)==1,"class72_population")
    tree=objs[0].read_typetree();variants=tree["variants"];need(len(variants)==1,"variant_population")
    kernels=variants[0]["kernels"];need(len(kernels)==len(slots),"kernel_population")
    rows=[]
    for slot,k in zip(slots,kernels,strict=True):
        need(k["name"]==("HalfCanary" if control_mode else f"RaftFftSlot{slot:02d}"),"kernel_name")
        need(not k["globalKeywords"] and not k["localKeywords"] and len(k["variantMap"])==1,"variant_identity")
        e=k["variantMap"][0][1];group=64 if control_mode else EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT[slot]
        need(e["threadGroupSize"]==[group,1,1],"group_identity")
        raw=bytes(e["code"]);need(raw[:4]==b"\x03\x02\x23\x07","raw_spirv_only")
        m=bundle.validate_module(raw,work,group)
        storage=[x["format_enum"] for x in m["images"] if x["sampled_enum"]==2]
        need(len(storage)==1,"storage_image_population")
        rows.append(dict(slot=slot,storage_enum=storage[0],module=m))
    return rows

def verify(dest,s,fmt,run_id,outcome):
    result=dict(status="INCONCLUSIVE",format=fmt,run_id=run_id,editor_outcome=outcome,dispatch_executed=False,bundle_loaded=False,
                original_managed_dispatch_verified=False,water_rendering_verified=False,android_device=False,production=False,XAPK=False)
    try:
        need(s["status"]=="STAGED_HALF_ATTRIBUTE" and s["run_id"]==run_id and s["format"]==fmt,"stage")
        p=dest/"half-compile-private.json";need(sha(p)==s["config_sha"],"config_identity")
        cfg=json.loads(p.read_text());src=(dest/"Assets/Original.compute").read_bytes()
        result["source_unchanged"]=digest(src)==s["source_sha"]==cfg["source_sha"]
        result["meta_unchanged"]=sha(dest/"Assets/Original.compute.meta")==s["meta_sha"]==cfg["meta_sha"]
        result["control_source_unchanged"]=sha(dest/"Assets/HalfCanary.compute")==s["control_sha"]==cfg["control_sha"]
        base=src.replace(attribute(fmt),b"")
        result["source_reversal_verified"]=annotate(base,fmt)==src and digest(base)==s["base_sha"] and prev.candidate_verified(base,FORMATS[fmt][0],s["same_export_sha"])
        need(all(result[k] for k in ("source_unchanged","meta_unchanged","control_source_unchanged","source_reversal_verified")),"source_identity")
        mark=dest/"editor-run-marker";ex=dest/"editor-exit-code"
        result["native_editor_exit"]=int(ex.read_text()) if ex.is_file() else None
        result["native_run_marker_matched"]=mark.is_file() and mark.read_text().strip()==run_id
        p=dest/"half-compile-receipt.json";need(p.is_file() and p.stat().st_size<65536,"editor_receipt")
        r=json.loads(p.read_text());need(r["run_id"]==run_id and r["format"]==fmt,"editor_identity")
        result["editor_receipt"]=r
        need(r["status"]=="BUILT" and r["vulkan_only"] and r["same_export_reference"] and r["registered_kernels"]==20 and r["control_registered"] and r["source_identity_verified"],"editor_build")
        path=dest/"compiled-half";names=("fft-original","fft-control")
        with tempfile.TemporaryDirectory(prefix="half-format-verify-") as tmp:
            work=Path(tmp)
            for i,name in enumerate(names):
                need(sha(path/name)==r["bundle_sha256"][i],"bundle_identity")
                rows=inventory(path/name,[-1] if i else list(range(20)),bool(i),work)
                result["control_modules" if i else "original_modules"]=rows
        expected=FORMATS[fmt][2];result["required_storage_enum"]=expected
        result["original_storage_matches"]=sum(row["storage_enum"]==expected for row in result["original_modules"])
        result["control_storage_matches"]=result["control_modules"][0]["storage_enum"]==expected
        need(result["native_run_marker_matched"] and result["native_editor_exit"]==0 and outcome=="success","native_build")
        need(result["original_storage_matches"]==20 and result["control_storage_matches"],"explicit_half_storage_not_emitted")
        result.update(status="OBSERVED_NATIVE_HALF_STORAGE",unity_compiled_half_storage_verified=True)
    except Exception as ex:
        result["failure_type"]=type(ex).__name__
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):result["failure_reason"]=str(ex)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("stage","verify"))
    for k in ("dest","import-stage","stage-report","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--format",choices=tuple(FORMATS),required=True);p.add_argument("--outcome",default="")
    a=p.parse_args()
    if a.action=="stage":
        try:result=stage(a.dest,a.import_stage,a.format,a.run_id)
        except Exception as ex:
            result=dict(status="INCONCLUSIVE",format=a.format,run_id=a.run_id,failure_type=type(ex).__name__,dispatch_executed=False,android_device=False,production=False,XAPK=False)
            if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):result["failure_reason"]=str(ex)
    else:result=verify(a.dest,json.loads(a.stage_report.read_text()),a.format,a.run_id,a.outcome)
    write_json(a.out,result);print("GT_FFT_HALF_ATTRIBUTE_"+a.action.upper()+" "+json.dumps(result,sort_keys=True))
    return 0 if result["status"] in ("STAGED_HALF_ATTRIBUTE","OBSERVED_NATIVE_HALF_STORAGE") else 2
if __name__=="__main__":raise SystemExit(main())
