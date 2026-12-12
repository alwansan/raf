"""Bounded Pass2/3 linked half color-attachment storage diagnostic.

The preceding FP32 experiment is replayed exactly. Only the diagnostic
color attachment, guarded copy size and clear sentinel change in the second
arm. Original and candidate arithmetic, inputs, descriptors and viewport
policy are unchanged. No claim about the engine's actual graphics format,
resource chain or runtime invocation is made. No pixel payload is exported.
"""
import argparse
import json
import math
import struct
import sys
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_shared_pass23_linked_raster as base
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need, read

ROOT = Path("clients/GT/sessions")
PRIOR = ROOT / "20261212-volumetric-compiled-shared-pass23-linked-raster-actual-48995072971.json"
PRODUCER = ROOT / "20261212-volumetric-managed-shared-texture-producer-pass-actual-48989869405.json"
ALLOCATION = ROOT / "20261212-volumetric-managed-texture-allocation-arguments-actual-48987915189.json"
F = base.fill
HALF_FORMAT = "VK_FORMAT_R16G16B16A16_SFLOAT"
FULL_FORMAT = "VK_FORMAT_R32G32B32A32_SFLOAT"
CLEAR = 0xf800  # exact binary16 encoding of -32768.0
KEYS = [side+"_"+arm[0] for side in ("reference","candidate") for arm in base.ARMS] + ["wrong_viewport","swapped_images"]
FLAGS = dict(runtime_format_verified=False, runtime_texture_binding_verified=False,
             original_pass_chain_executed=False, original_resource_contents_verified=False,
             private_names_or_payload_exported=False, production=False, game=False,
             device=False, XAPK=False, general_numeric_equivalence_verified=False)

def admission():
    def load(path, run):
        q=json.loads(read(path,256*1024))
        need(q["run"]==run and q["conclusion"]=="success" and q["artifact_digest_locally_verified"]
             and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"halfout_receipt")
        return q
    old=load(PRIOR,48995072971)
    a=load(ALLOCATION,48987915189)["observed"]
    p=load(PRODUCER,48989869405)["observed"]
    need(old["observed"]["exact_total"]==178752 and old["observed"]["exact_linked_ordinals"]==2
         and old["observed"]["output_attachment_format"]==FULL_FORMAT,"halfout_prior")
    need(a["format_enum_definition_count"]==1 and a["format_category_columns"][a["format_category"]]=="ARGBHalf"
         and a["depth_class_columns"][a["depth_class"]]=="zero" and not a["runtime_format_verified"],"halfout_allocation")
    need(p["shared_destination_sites"]==1 and p["destination_ordinal_counts"][p["ordinal_columns"].index("pass3")]==1
         and p["shared_source_sites"]==2 and all(p["source_ordinal_counts"][p["ordinal_columns"].index(k)]==1 for k in ("pass2","pass12"))
         and not p["runtime_pass_order_verified"],"halfout_producer")
    return old

def encode(x):
    need(math.isfinite(x) and abs(x)<=65504.0,"halfout_finite_range")
    return struct.unpack("<H",struct.pack("<e",x))[0]

def promote(h):
    need(h & 0x7c00 != 0x7c00,"halfout_nonfinite_half")
    f=struct.unpack("<e",struct.pack("<H",h))[0]
    return base.xfb.norm(struct.unpack("<I",struct.pack("<f",f))[0])

def ordered(h):
    # Collapse signed zero; monotone across the finite negative/positive domains.
    return 0x8000-(h&0x7fff) if h&0x8000 else 0x8000+h

def encoding_controls():
    pairs=[(0.0,0),(1.,0x3c00),(-1.,0xbc00),(-32768.,CLEAR),
           (65504.,0x7bff),(2.**-24,1),(2.**-25,0),
           (1.+2.**-11,0x3c00),(1.+3.*2.**-11,0x3c02),
           (-1.-2.**-11,0xbc00),(-1.-3.*2.**-11,0xbc02)]
    for v,h in pairs:
        need(encode(v)==h and encode(F.as_float(promote(h)))==h,"halfout_encoding_control")
    need(ordered(0x8000)==ordered(0) and ordered(0x8001)+1==ordered(0)
         and ordered(1)==ordered(0)+1,"halfout_order")
    return len(pairs)+3

def compose(source,out):
    base.compose(source,out)
    s=out.read_text()
    def rep(a,b):
        nonlocal s
        need(s.count(a)==1,"halfout_runner_anchor")
        s=s.replace(a,b)
    rep("constexpr VkDeviceSize CAPTURE=VkDeviceSize(W)*H*16;",
        "constexpr VkDeviceSize CAPTURE=VkDeviceSize(W)*H*8;")
    rep("vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R32G32B32A32_SFLOAT,&colorProps);",
        "vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R16G16B16A16_SFLOAT,&colorProps);")
    rep("im.format=VK_FORMAT_R32G32B32A32_SFLOAT;im.extent={W,H,1};",
        "im.format=VK_FORMAT_R16G16B16A16_SFLOAT;im.extent={W,H,1};")
    rep("for(float& v:clear.color.float32)v=-1234567.f;",
        "for(float& v:clear.color.float32)v=-32768.f;")
    need("at.format=im.format;" in s and "iv.format=im.format;" in s
         and "vkCmdCopyImageToBuffer(cmd,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL" in s
         and "VK_FORMAT_R32G32B32A32_SFLOAT,0" in s,"halfout_attachment_identity")
    out.write_text(s)

def half_draw(d,arm):
    base.xfb.run([d/"probe",d,arm],"halfout_execution",120)
    caps=json.loads(read(d/"caps.json",16384))
    need(caps["cpu_vulkan"] and caps["raster_readback"] and
         caps["validation_errors"]==caps["validation_warnings"]==0,"halfout_validation")
    raw=read(d/"capture.bin",1048576)
    need(len(raw)==64+F.P*8 and raw[:32]==raw[-32:]==b"\xa5"*32,"halfout_guard")
    data=[]
    for i in range(F.P):
        h=struct.unpack_from("<4H",raw,32+i*8)
        data.append((F.SENTINEL,)*4 if h==(CLEAR,)*4 else tuple(map(promote,h)))
    return data,caps,raw

def collect(rv,av,pos,plans,parent,authored,half):
    captured=[]
    def draw(d,arm):
        if half:
            img,caps,raw=half_draw(d,arm)
        else:
            img,caps=F.draw(d,arm)
            raw=read(d/"capture.bin",1048576)
        captured.append((img,raw))
        return img,caps
    fill=SimpleNamespace(**dict(vars(F),draw=draw))
    changes={"fill":fill}
    if half:
        changes["setup"]=clone(base.setup,{"compose":compose})
    q=clone(base.execute,changes)(rv,av,pos,plans,parent,authored)
    need(len(captured)==2*len(KEYS) and all(a==b for a,b in zip(captured[::2],captured[1::2],strict=True)),"halfout_raw_repeat")
    return q,dict(zip(KEYS,captured[::2],strict=True))

def conversion(full,half):
    src,_=full
    dst,raw=half
    expected=[]
    distances=[]
    written=0
    for i,(a,b) in enumerate(zip(src,dst,strict=True)):
        h=struct.unpack_from("<4H",raw,32+i*8)
        wa,wb=F.written(a),F.written(b)
        need(wa==wb,"halfout_coverage")
        if not wa:
            need(h==(CLEAR,)*4,"halfout_clear_identity")
            expected.append((F.SENTINEL,)*4)
            continue
        targets=tuple(encode(F.as_float(v)) for v in a)
        need(targets!=(CLEAR,)*4,"halfout_clear_collision")
        need(h!=(CLEAR,)*4 and tuple(map(promote,h))==b,"halfout_readback_identity")
        expected.append(tuple(map(promote,targets)))
        distances.extend(abs(ordered(x)-ordered(y)) for x,y in zip(targets,h,strict=True))
        written+=1
    model=F.metric(expected,dst)
    storage=F.metric(src,dst)
    need(written>0 and model["compared_components"]==storage["compared_components"]==len(distances)==4*written
         and model["write_coverage_mismatch_pixels"]==storage["write_coverage_mismatch_pixels"]==0
         and model["nonfinite_pairs"]==storage["nonfinite_pairs"]==0,"halfout_model_population")
    return dict(host_rne=model,fp32_to_half=storage,
                exact_or_adjacent_half_components=sum(x<=1 for x in distances),
                max_half_code_distance=max(distances),clear_pixels=F.P-written)

def paired(rv,av,pos,plans,parent,authored=False):
    q,full=collect(rv,av,pos,plans,parent,authored,False)
    h,half=collect(rv,av,pos,plans,parent,authored,True)
    conv={k:conversion(full[k],half[k]) for k in KEYS}
    cross={k:F.metric(half["reference_"+k][0],half["candidate_"+k][0]) for k,*_ in base.ARMS}
    need(cross==h["reference_candidate"],"halfout_cross_recompute")
    need(h["wrong_viewport_negative"]["write_coverage_mismatch_pixels"]>0 and
         h["swapped_image_negative"]["max_finite_abs_difference"]>0.01,"halfout_negatives")
    need(all(conv[s+"_stress_fp32"]["fp32_to_half"]["max_finite_abs_difference"]>0 for s in ("reference","candidate")),"halfout_nonvacuous_rounding")
    need(all(h["repeat_bit_exact"].values()) and h["validation_errors"]==h["validation_warnings"]==0,"halfout_validation")
    exact=all(v["finite_exact_components"]==v["compared_components"]>0 and
              v["write_coverage_mismatch_pixels"]==v["nonfinite_pairs"]==0 for v in cross.values())
    report=dict(cases=56,format=HALF_FORMAT,baseline_format=FULL_FORMAT,
                reference_candidate=cross,conversion=conv,coverage=h["coverage"],
                repeat_raw_bit_exact=True,repeat_arms=len(KEYS),all_tested_components_exact=exact,
                wrong_viewport_negative=h["wrong_viewport_negative"],swapped_image_negative=h["swapped_image_negative"],
                validation_errors=h["validation_errors"],validation_warnings=h["validation_warnings"],
                host_rne_model_not_assumed=True,guard_bytes_each_end=32,bytes_per_texel=8,
                identical_shader_inputs=True,reference_binding_relocation=h["relocation"],
                candidate_pair_unchanged=True,reference_fragment_unchanged=True,**FLAGS)
    return q,report

def run(a):
    old=admission()
    controls=encoding_controls()
    rows=[]
    def execute(rv,av,pos,plans,parent,authored=False):
        q,h=paired(rv,av,pos,plans,parent,authored)
        rows.append(h)
        return q
    if a.calibrate:
        clone(base.calibrate,{"execute":execute})(a.output)
        need(len(rows)==1,"halfout_calibration_rows")
        out=dict(status="AUTHORED_SHARED_PASS23_HALF_OUTPUT_OBSERVED",original_read=False,
                 encoding_controls=controls,raster=rows[0],**FLAGS)
    else:
        cal=json.loads(read(a.half_calibration,256*1024))
        need(cal["status"]=="AUTHORED_SHARED_PASS23_HALF_OUTPUT_OBSERVED" and
             cal["encoding_controls"]==controls and not cal["original_read"],"halfout_calibration")
        clone(base.actual,{"execute":execute})(a)
        prior=json.loads(read(a.linked23_output,256*1024))
        need(base.prev.canonical(prior)==old["canonical_linked_json_digest"] and len(rows)==2,"halfout_exact_prior_replay")
        out=dict(status="OBSERVED_SHARED_PASS23_HALF_OUTPUT_AB",exact_prior_linked_replay=True,
                 prior_run=48995072971,producer_run=48989869405,allocation_run=48987915189,
                 rows=[dict(ordinal=i,raster=r) for i,r in zip((2,3),rows,strict=True)],
                 linked_ordinals=2,exact_linked_ordinals=sum(r["all_tested_components_exact"] for r in rows),
                 actual_unity_android_vulkan_candidate=True,encoding_controls=controls,**FLAGS)
    with a.half_output.open("x") as f:
        json.dump(out,f,sort_keys=True,indent=2)
    print("GT_SHARED_PASS23_HALF_OUTPUT_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("packet","bundle","decoder","baseline","output","fragment-output","fragment-calibration",
              "offset-calibration","offset-output","vertex-calibration","vertex-output","linked23-calibration",
              "linked23-output","half-calibration","half-output"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run")
    try:
        run(p.parse_args())
    except Exception as e:
        print("GT_SHARED_PASS23_HALF_OUTPUT_INCONCLUSIVE "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
