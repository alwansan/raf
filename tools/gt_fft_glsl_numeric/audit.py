"""G4: execute untouched GLSL-compiled Half pairs vs native DXBC and prior raw commitments.
CPU Vulkan only. No binary rewrite, Unity import, game scene or player.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import tempfile
from tools.gt_fft_glsl_half import audit as g
from tools.gt_fft_native_bank_oracle import audit as n
from tools.gt_fft_source_format_pair import audit as t
from tools.gt_fft_typed_dxc import audit as typed
from scripts.probe_original_compute_containers import scan_blob
from scripts.probe_fft_variant_table import correlate_original_variant_bytecode, EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT
from scripts.probe_original_fft_resource_bindings import resource_rows

FORMATS={"RGHalf":("rg16f",2),"ARGBHalf":("rgba16f",4)}
SLOTS=(6,7,16,17)
TABLE_SHA="4014d74468986685069bd2c47b675c7b6c6ad40a5d9e106df61e18ada78ea4ed"
PINS={"RGHalf":"3ff1104c8f45c9702dc7bddda1c31868ffd95985","ARGBHalf":"ef565f21f05ab35b07137d93b2423777f0e23d7e"}
need=g.need
digest=g.digest

def historical(fmt):
    p=Path("clients/GT/sessions/20261128-fft-half-image-format")/f"actual-46177311114-{fmt}.json"
    raw=p.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PINS[fmt],"historical_receipt_pin")
    j=json.loads(raw)
    need(j["run"]==46177311114 and j["conclusion"]=="success" and j["stage"]["format"]==fmt and j["stage"]["table_native_sha"]==TABLE_SHA,"historical_identity")
    return j["stage"]

def host_source(source):
    return n.replace(typed.render_host(source),"enabled.shaderStorageImageWriteWithoutFormat=VK_TRUE;",
        'require(features.shaderStorageImageExtendedFormats==VK_TRUE,"Extended typed storage unsupported");\n    enabled.shaderStorageImageWriteWithoutFormat=VK_TRUE;\n    enabled.shaderStorageImageExtendedFormats=VK_TRUE;')

def binding_contract(images,fmt):
    need(len(images)==3 and {(x["set"],x["binding"]):x["sampled_enum"] for x in images}=={(0,0):1,(0,1):1,(0,2):2},"host_descriptor_roles")
    need(all(x["format_enum"]==(fmt if x["sampled_enum"]==2 else 0) for x in images),"host_storage_format")

def compile_candidate(source,fmt,path,native_images=None):
    token=FORMATS[fmt][0]
    changed,address=g.change_layout(source,token);need(address==(0,2),"source_storage_binding")
    p=path.with_suffix(".comp");p.write_bytes(changed);need(not path.exists(),"fresh_compiler_output")
    g.run_private(["glslangValidator","-V","--target-env","vulkan1.1","-S","comp","-o",str(path),str(p)],"glslang")
    raw=path.read_bytes()
    g.run_private(["spirv-val","--target-env","vulkan1.1",str(path)],"validator")
    images,_=g.profile(raw,512);binding_contract(images,g.FORMATS[token])
    if native_images is not None:need(g.same_bindings(native_images,images),"native_descriptor_mapping")
    need(path.read_bytes()==raw and p.read_bytes()==changed,"compiler_output_changed")
    return dict(module_sha256=digest(raw),source_sha256=digest(changed),storage_enum=g.FORMATS[token],validator_exit=0,source_layout_only=True)

def capture(runner,modules,root,source,table,fmt):
    pins=[g.file_sha(p) for p in modules]
    raw=typed.capture(runner,modules,root,source,table,fmt)
    need([g.file_sha(p) for p in modules]==pins,"executed_module_changed")
    return raw

def canary(runner,root,fmt):
    _,lanes=FORMATS[fmt];add=root/f"{fmt}-add.spv";sub=root/f"{fmt}-sub.spv"
    source=n.GLSL.encode();minus=source.replace(b" + texelFetch",b" - texelFetch");need(minus!=source,"negative_canary")
    a=compile_candidate(source,fmt,add);b=compile_candidate(minus,fmt,sub)
    vals=(.25,.5,.75,1.);table=struct.pack("<4e",*vals)*(n.SIZE*n.STAGES)
    raw=capture(runner,[add,add,add,sub],root/f"{fmt}-canary",n.input_bytes("zero"),table,fmt)
    pack=lambda v:struct.pack("<"+"e"*lanes,*v[:lanes])*n.COUNT
    need(raw==[pack(vals),pack(tuple(x*2 for x in vals)),pack(vals),bytes(n.COUNT*lanes*2)],"canary_exact_values")
    return dict(status="PASS",pixels=n.COUNT,wrong_second_lanes=typed.compare(raw[1],raw[3],fmt)["raw_bit_different"],modules=[a,b])

def analyze(src,managed,root,run_id,r):
    import UnityPy
    r["phase"]="host_build";host=root/"host.cpp";runner=root/"host"
    host.write_text(host_source(Path("scripts/a1_fft_two_pass_vulkan.cpp").read_text()))
    g.run_private(["g++","-std=c++17","-O2",str(host),"-lvulkan","-o",str(runner)],"host_build")
    r["host_sha256"]=g.file_sha(host);r["phase"]="typed_canaries"
    for fmt in FORMATS:r["canaries"][fmt]=canary(runner,root,fmt)
    r["phase"]="authenticate_source_table";private=root/"private"
    t.stage(src,managed,root/"unused_editor",private,run_id)
    full=(private/"table-float.f32").read_bytes();half=(private/"table-half.f32").read_bytes();table=typed.pack_table(half,True)
    r["table"]=t.table_check(full,half);need(digest(full)==n.TABLE_SHA and digest(table)==TABLE_SHA,"historical_table_identity")
    r["table_half_raw_sha256"]=digest(table)
    owner=src/g.OWNER;need(g.file_sha(owner)==g.OWNER_SHA,"owner_sha")
    obj=UnityPy.load(str(owner)).file.objects[g.PATH_ID];raw=obj.get_raw_data()
    need(obj.type.name=="ComputeShader" and digest(raw)==g.ORIGINAL_OBJECT_SHA256,"source_object")
    tree=obj.read_typetree();scanned=scan_blob(raw)["valid_dxbc_containers"];groups=EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT
    need(len(scanned)==20 and len(resource_rows(tree))==20 and correlate_original_variant_bytecode(tree,scanned,groups)["authentic_compiled_variants_verified_in_original_order"]==20,"original_serialized_order")
    r["authenticated_original_slots"]=20;r["source_object_sha256"]=digest(raw)
    hist={fmt:historical(fmt) for fmt in FORMATS}
    cfg=json.loads((private/"config.json").read_text());need([x["slot"] for x in cfg["rows"]]==list(SLOTS),"source_slots")
    modules={};r["phase"]="compile_unchanged_modules"
    for row in cfg["rows"]:
        i=row["slot"];rec=scanned[i];blob=raw[rec["offset_in_original_object"]:rec["offset_in_original_object"]+rec["bytes"]]
        need(digest(blob)==rec["binary_sha256"]==row["dxbc_sha256"] and groups[i]==512,"source_program_pin")
        dx=root/f"{i}.dxbc";native=root/f"{i}-native.spv";dx.write_bytes(blob)
        g.run_private(["vkd3d-compiler","-x","dxbc-tpf","-b","spirv-binary","-o",str(native),str(dx)],"vkd3d")
        g.run_private(["spirv-val","--target-env","vulkan1.1",str(native)],"native_validator")
        data=native.read_bytes();images,_=g.profile(data,512);binding_contract(images,0)
        need(all(digest(data)==h["oracle_module_pins"][str(i)]["native"] for h in hist.values()),"historical_native_module_pin")
        source=g.run_private(["spirv-cross",str(native),"--vulkan-semantics","--version","450"],"spirv_cross")
        r["modules"].append(dict(slot=i,dxbc_sha256=digest(blob),native_sha256=digest(data),glsl_sha256=digest(source),formats={}))
        modules[i]={"native":native}
        for fmt in FORMATS:
            p=root/f"{i}-{fmt}.spv";r["modules"][-1]["formats"][fmt]=compile_candidate(source,fmt,p,images);modules[i][fmt]=p
        need(native.read_bytes()==data and dx.read_bytes()==blob,"original_module_changed")
    r["phase"]="dispatch_comparison"
    for fmt,(_,lanes) in FORMATS.items():
        commitments=hist[fmt]["oracle_commitments"]
        for first in (6,16):
            for mode in ("signed","zero"):
                source=n.input_bytes(mode);need(digest(source)==commitments[f"source-{mode}.rgba32f"],"historical_input_pin")
                pair=[modules[first]["native"],modules[first][fmt],modules[first+1]["native"],modules[first+1][fmt]]
                raws=capture(runner,pair,root/f"{fmt}-{first}-{mode}",source,table,fmt)
                rows=[dict(sha256=digest(x),**typed.profile(x,fmt)) for x in raws]
                matches=[rows[p]["sha256"]==commitments[f"cpu-{first}-{mode}-p{p}.raw"] for p in (0,1)]
                diffs=[typed.compare(raws[p],raws[p+2],fmt)["raw_bit_different"] for p in (0,1)]
                valid=all(x["written_pixels"]==n.COUNT and x["nonfinite_lanes"]==0 for x in rows)
                r["cases"].append(dict(format=fmt,first_slot=first,input_mode=mode,source_sha256=digest(source),profiles=rows,
                    native_historical_matches=matches,candidate_native_differing_lanes=diffs,full_finite_coverage=valid,exact=valid and all(matches) and diffs==[0,0]))
    r["bank_controls"]={}
    for fmt in FORMATS:
        signed=[x for x in r["cases"] if x["format"]==fmt and x["input_mode"]=="signed"]
        need([x["first_slot"] for x in signed]==[6,16],"bank_control_population")
        r["bank_controls"][fmt]=signed[0]["profiles"][3]["sha256"]!=signed[1]["profiles"][3]["sha256"]
    exact=sum(x["exact"] for x in r["cases"])
    r.update(exact_cases=exact,attempted_cases=len(r["cases"]),candidate_output_pixels=n.COUNT*2*len(r["cases"]),exact_candidate_output_pixels=n.COUNT*2*exact)
    need(len(r["cases"])==exact==8 and all(r["bank_controls"].values()),"numeric_parity_or_bank_control")
    r.update(status="OBSERVED_SOURCE_COMPILED_HALF_TWO_PASS",phase="complete",source_compiled_half_numeric_parity=True,actual_cpu_vulkan_dispatch=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("source","managed","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    r=dict(status="INCONCLUSIVE",run_id=a.run_id,phase="setup",canaries={},modules=[],cases=[],source_compiled_half_numeric_parity=False,
           unity_compiled_half_storage_verified=False,original_managed_dispatch_verified=False,all_four_format_runtime_selection_verified=False,
           water_rendering_verified=False,android_device=False,production=False,XAPK=False,final_spirv_patched=False)
    try:
        need(re.fullmatch(r"\d+-\d+",a.run_id) is not None,"run_id")
        with tempfile.TemporaryDirectory(prefix="gt-fft-glsl-numeric-") as tmp:analyze(a.source,a.managed,Path(tmp),a.run_id,r)
    except Exception as ex:
        r["failure_type"]=type(ex).__name__
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):r["failure_reason"]=str(ex)
    a.out.write_text(json.dumps(r,sort_keys=True,allow_nan=False)+"\n")
    print("GT_FFT_GLSL_NUMERIC "+json.dumps(r,sort_keys=True,allow_nan=False))
    return 0 if r["source_compiled_half_numeric_parity"] else 2

if __name__=="__main__":raise SystemExit(main())
