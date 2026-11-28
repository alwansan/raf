"""G4 original DXBC -> GLSL -> explicit storage SPIR-V, compile only.
No final binary patch, Unity import, dispatch, player, or production wiring.
Keep all recovered source and program bytes in a disposable private directory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from scripts.probe_directx_shader_bridge import inspect
from scripts.probe_fft_spirv_images import image_resource_contracts
from scripts.probe_original_compute_containers import scan_blob
from scripts.probe_fft_variant_table import (
    correlate_original_variant_bytecode, EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT,
)
from scripts.probe_authentic_fft_dxbc_translation import OWNER, PATH_ID, ORIGINAL_OBJECT_SHA256
from scripts.probe_original_fft_resource_bindings import resource_rows
from scripts.stage_zip2_fft_owner import SHA256 as OWNER_SHA

FORMATS = {"rgba32f": 1, "rgba16f": 2, "rg32f": 6, "rg16f": 7}
LAYOUT = re.compile(rb"(?m)^([ \t]*layout[ \t]*\()([^)\n]+)(\)[ \t]+uniform[ \t]+(?:\w+[ \t]+)*image2D[ \t]+[A-Za-z_]\w*[ \t]*;[ \t]*)$")
CANARY = b"""#version 450
layout(local_size_x=64, local_size_y=1, local_size_z=1) in;
layout(set=0,binding=0) uniform sampler2D A;
layout(set=0,binding=1) uniform sampler2D B;
layout(set=0,binding=2,rgba32f) uniform writeonly image2D Output;
void main(){
  ivec2 p=ivec2(gl_GlobalInvocationID.xy);
  imageStore(Output,p,texelFetch(A,p,0)+texelFetch(B,p,0));
}
"""

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def change_layout(source, fmt):
    need(fmt in FORMATS and 0 < len(source) <= 512*1024, "source_extent_or_format")
    matches = list(LAYOUT.finditer(source))
    need(len(matches) == 1, "storage_layout_population")
    need(len(re.findall(rb"\bimageStore\s*\(", source)) == 1 and
         not re.search(rb"\b(?:imageLoad|imageAtomic\w*)\s*\(", source), "storage_write_only")
    m = matches[0]
    old = m[2]
    parts = [x.strip() for x in old.split(b",")]
    address = {}
    layout_formats = []
    for x in parts:
        a = re.fullmatch(rb"(set|binding)\s*=\s*(\d+)", x)
        if a:
            need(a[1] not in address, "duplicate_descriptor_layout")
            address[a[1]] = int(a[2])
        else:
            need(x in {k.encode() for k in FORMATS}, "unexpected_storage_layout_qualifier")
            layout_formats.append(x)
    need(set(address) == {b"set", b"binding"} and len(layout_formats) <= 1, "storage_layout_identity")
    if layout_formats:
        old_token = layout_formats[0]
        pattern = rb"(?<!\w)" + re.escape(old_token) + rb"(?!\w)"
        new, n = re.subn(pattern, fmt.encode(), old)
        need(n == 1, "format_token_population")
    else:
        new = old + b", " + fmt.encode()
    a, b = m.span(2)
    changed = source[:a] + new + source[b:]
    need(changed[:a] + old + changed[a+len(new):] == source, "source_reversal")
    return changed, (address[b"set"], address[b"binding"])

def run_private(argv, reason):
    try:
        p = subprocess.run(argv, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError(reason + "_tool_unavailable") from None
    need(p.returncode == 0, reason + "_tool_exit")
    return p.stdout

def profile(data, group):
    p = inspect(data)
    need(p["container"] == "SPIR-V" and p["entrypoint_execution_models"] == {5: 1}
         and p["declared_local_workgroup_sizes"] == [[group,1,1]], "compiled_workgroup")
    images = image_resource_contracts(data)["typed_image_declarations"]
    storage = [x for x in images if x["sampled_enum"] == 2]
    sampled = [x for x in images if x["sampled_enum"] == 1]
    need(len(images)==3 and len(storage)==1 and len(sampled)==2, "image_population")
    need(all(x["set"] is not None and x["dimension_enum"]==1 and x["arrayed"]==0 and
             x["multisampled"]==0 and x["scalar_kind"]=="float" and x["scalar_bits"]==32 for x in images),
         "image_abi")
    return images, storage[0]

def same_bindings(a,b):
    # GLSL roundtrip may normalize depth (2 -> 0); preserve binding roles and dimensions.
    keys=("set","binding","sampled_enum","dimension_enum","arrayed","multisampled","scalar_kind","scalar_bits")
    return sorted(tuple(x[k] for k in keys) for x in a)==sorted(tuple(x[k] for k in keys) for x in b)

def without_storage_format(images):
    return [{k:v for k,v in x.items() if k!="format_enum" or x["sampled_enum"]!=2} for x in images]

def require_format(storage, fmt):
    need(storage["format_enum"] == FORMATS[fmt], "compiler_storage_format")

def compile_matrix(source, group, work, native_images=None):
    results={}
    baseline=None
    for fmt in FORMATS:
        candidate, address=change_layout(source,fmt)
        inp=work/"candidate.comp"
        out=work/"candidate.spv"
        inp.write_bytes(candidate)
        if out.exists():
            out.unlink()
        run_private(["glslangValidator","-V","--target-env","vulkan1.1","-S","comp","-o",str(out),str(inp)], "glslang")
        data=out.read_bytes()
        run_private(["spirv-val","--target-env","vulkan1.1",str(out)], "validator")
        need(out.read_bytes()==data and inp.read_bytes()==candidate, "compiler_output_or_source_changed")
        images,storage=profile(data,group)
        require_format(storage,fmt)
        need((storage["set"],storage["binding"])==address, "compiled_storage_binding")
        if native_images is not None:
            need(same_bindings(native_images,images), "native_descriptor_mapping")
        norm=without_storage_format(images)
        if baseline is None:
            baseline=norm
        else:
            need(norm==baseline, "cross_format_image_abi")
        results[fmt]={"source_sha256":digest(candidate),"module_sha256":digest(data),"bytes":len(data),
                      "storage_enum":storage["format_enum"],"storage_set":storage["set"],
                      "storage_binding":storage["binding"],"images":images,"validator_exit":0,
                      "source_reversal_verified":True}
    try:
        require_format({"format_enum":results["rg32f"]["storage_enum"]},"rg16f")
    except ValueError:
        pass
    else:
        raise ValueError("negative_format_control")
    return results

def audit(owner,work,report):
    report["phase"]="authored_canary"
    report["canary"]=compile_matrix(CANARY,64,work)
    report["negative_format_control_rejected"]=True
    report["phase"]="authenticate_owner"
    need(owner.is_file() and not owner.is_symlink() and file_sha(owner)==OWNER_SHA,"owner_sha")
    import UnityPy
    env=UnityPy.load(str(owner))
    obj=env.file.objects[PATH_ID]
    need(obj.type.name=="ComputeShader","owner_class")
    raw=obj.get_raw_data()
    need(digest(raw)==ORIGINAL_OBJECT_SHA256,"object_sha")
    tree=obj.read_typetree()
    scanned=scan_blob(raw)["valid_dxbc_containers"]
    groups=EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT
    need(len(scanned)==20,"original_slot_count")
    provenance=correlate_original_variant_bytecode(tree,scanned,groups)
    need(provenance["authentic_compiled_variants_verified_in_original_order"]==20,"serialized_order")
    need(len(resource_rows(tree))==20,"serialized_image_roles")
    report.update(source_object_sha256=digest(raw),source_owner_sha256=OWNER_SHA,authenticated_slots=20)
    report["phase"]="source_compile_matrix"
    for i,rec in enumerate(scanned):
        report["current_slot"]=i
        blob=raw[rec["offset_in_original_object"]:rec["offset_in_original_object"]+rec["bytes"]]
        need(digest(blob)==rec["binary_sha256"],"source_dxbc_sha")
        dx=work/"original.dxbc"
        native=work/"original.spv"
        dx.write_bytes(blob)
        if native.exists():
            native.unlink()
        run_private(["vkd3d-compiler","-x","dxbc-tpf","-b","spirv-binary","-o",str(native),str(dx)],"vkd3d")
        run_private(["spirv-val","--target-env","vulkan1.1",str(native)],"native_validator")
        native_data=native.read_bytes()
        native_images,native_storage=profile(native_data,groups[i])
        glsl=run_private(["spirv-cross",str(native),"--vulkan-semantics","--version","450"],"spirv_cross")
        need(native.read_bytes()==native_data and dx.read_bytes()==blob,"native_source_changed")
        row={"slot":i,"workgroup":[groups[i],1,1],"original_dxbc_sha256":digest(blob),
             "native_module_sha256":digest(native_data),"native_storage_enum":native_storage["format_enum"],
             "translated_glsl_sha256":digest(glsl)}
        row["formats"]=compile_matrix(glsl,groups[i],work,native_images)
        report["rows"].append(row)
    need(len(report["rows"])==20,"complete_matrix")
    report.update(status="OBSERVED_ORIGINAL_DERIVED_GLSL_HALF_STORAGE",phase="complete",
                  original_modules_verified=80,half_modules_verified=40,source_format_compile_verified=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--run-id",required=True)
    a=p.parse_args()
    r={"status":"INCONCLUSIVE","run_id":a.run_id,"phase":"setup","rows":[],
       "source_format_compile_verified":False,"unity_compiled_half_storage_verified":False,
       "original_managed_dispatch_verified":False,"all_four_format_runtime_selection_verified":False,
       "water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False,
       "final_spirv_patched":False,"source_or_binary_published":False}
    try:
        need(re.fullmatch(r"\d+-\d+",a.run_id) is not None,"run_identity")
        r["compiler_executable_sha256"]={x:file_sha(Path(shutil.which(x))) for x in
                                       ("glslangValidator","spirv-cross","vkd3d-compiler","spirv-val")}
        with tempfile.TemporaryDirectory(prefix="gt-fft-glsl-half-") as tmp:
            audit(a.source/OWNER,Path(tmp),r)
    except Exception as ex:
        r["failure_type"]=type(ex).__name__
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):
            r["failure_reason"]=str(ex)
    a.out.write_text(json.dumps(r,sort_keys=True,allow_nan=False)+"\n")
    print("GT_FFT_GLSL_HALF "+json.dumps({"status":r["status"],"phase":r["phase"],"complete_slots":len(r["rows"]),
          "failure_reason":r.get("failure_reason",""),"failure_type":r.get("failure_type","")},sort_keys=True))
    return 0 if r["source_format_compile_verified"] else 2

if __name__=="__main__":
    raise SystemExit(main())
