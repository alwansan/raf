"""Bounded Vulkan half-input diagnostic, motivated by source ARGBHalf contract.
Both slot masks tested because exact shared-field-to-sorted-edge slot is not
admitted here. Actual output stays RGBA32F; destination format is unknown.
Original vertex only has the previously verified reversible Binding relocation.
"""
import argparse,json,math,struct,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from tools.gt_volumetric_unity import compiled_linked_raster_ab as base
from tools.gt_volumetric_unity import compiled_vertex_xfb_ab as vertex
from tools.gt_volumetric_unity import compiled_fragment_raster_fill as fill
from tools.gt_volumetric_unity.original_vertex_xfb.linked_raster_compose import compose as old_compose
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read

ALLOCATION=Path("clients/GT/sessions/20261212-volumetric-managed-texture-allocation-arguments-actual-48987915189.json")
RASTER=Path("clients/GT/sessions/20261212-volumetric-compiled-linked-raster-ab-actual-48974551101.json")
# Every arm keeps the same synthetic image identity and sampler state.
# half mask determines the Vulkan image format; round mask determines data.
ARMS=(("dyadic_fp32",False,0,0),
      ("dyadic_half0",False,1,1),("dyadic_half1",False,2,2),("dyadic_half_both",False,3,3),
      ("stress_fp32",True,0,0),
      ("stress_half0",True,1,1),("stress_half1",True,2,2),("stress_half_both",True,3,3),
      ("stress_round0",True,0,1),("stress_round1",True,0,2),("stress_round_both",True,0,3))
MASK_NAMES=("half0","half1","half_both")
ROUND_NAMES=("round0","round1","round_both")

def prior():
    a=json.loads(read(ALLOCATION,256*1024));r=json.loads(read(RASTER,256*1024))
    need(a["run"]==48987915189 and a["conclusion"]=="success" and a["artifact_digest_locally_verified"] and a["independent_aggregate_pass"] and a["private_cleanup_pass"],"half_allocation_receipt")
    q=a["observed"];need(q["format_enum_definition_count"]==1 and q["format_category_columns"][q["format_category"]]=="ARGBHalf" and q["depth_class_columns"][q["depth_class"]]=="zero" and q["constructor_root_masks"]==[17,17,1,1] and not q["runtime_format_verified"],"half_allocation_scope")
    need(r["run"]==48974551101 and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"],"half_raster_receipt")
    old=r["observed"]
    need(all(x["finite_exact_components"]==x["compared_components"]==11172 and x["write_coverage_mismatch_pixels"]==0 for x in old["reference_candidate"].values()) and old["synthetic_textures"]==2 and old["linked_pipeline_executed"] and not old["runtime_binding_verified"],"half_prior_raster_scope")
    return old

def compose(source,out):
    old_compose(source,out);s=out.read_text()
    def rep(a,b):
        nonlocal s
        need(s.count(a)==1,"half_runner_anchor");s=s.replace(a,b)
    rep('    VkFormatProperties tf{};vkGetPhysicalDeviceFormatProperties(phys,VK_FORMAT_R32G32B32A32_SFLOAT,&tf);\n    need((tf.linearTilingFeatures&(VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT))==(VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT),"sample_format");',
        '    const auto maskBytes=read(root+"/texture-mask.bin",1);const uint32_t halfMask=maskBytes[0];need(halfMask<=3,"half_mask");')
    rep('        VkImageCreateInfo im{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};im.imageType=VK_IMAGE_TYPE_2D;im.format=VK_FORMAT_R32G32B32A32_SFLOAT;im.extent={8,8,1};',
        '''        const bool half=(halfMask&(1u<<t))!=0;const uint32_t texelBytes=half?8:16;
        const VkFormat sampledFormat=half?VK_FORMAT_R16G16B16A16_SFLOAT:VK_FORMAT_R32G32B32A32_SFLOAT;
        VkFormatProperties tf{};vkGetPhysicalDeviceFormatProperties(phys,sampledFormat,&tf);
        const VkFormatFeatureFlags required=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT;
        need((tf.linearTilingFeatures&required)==required,"half_sample_format");
        const auto pixels=read(root+"/texture"+std::to_string(t)+".bin",64*texelBytes);
        VkImageCreateInfo im{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};im.imageType=VK_IMAGE_TYPE_2D;im.format=sampledFormat;im.extent={8,8,1};''')
    rep('need(sl.rowPitch>=128&&sl.offset+7*sl.rowPitch+128<=mr.size,"sample_layout");',
        'need(sl.rowPitch>=8*texelBytes&&sl.offset+7*sl.rowPitch+8*texelBytes<=mr.size,"sample_layout");')
    rep('''        for(uint32_t y=0;y<8;y++)for(uint32_t x=0;x<8;x++){
            float rgba[4];for(uint32_t c=0;c<4;c++)rgba[c]=float(1+((x*(3+t)+y*(5+2*t)+c*7+t*11)%29))/32.f;
            std::memcpy(static_cast<uint8_t*>(p)+sl.offset+y*sl.rowPitch+x*16,rgba,16);
        }''',
        '''        for(uint32_t y=0;y<8;y++)
            std::memcpy(static_cast<uint8_t*>(p)+sl.offset+y*sl.rowPitch,pixels.data()+y*8*texelBytes,8*texelBytes);''')
    out.write_text(s)

def f32(x):return struct.unpack("<f",struct.pack("<f",x))[0]

def values(t,stress):
    # Dyadic is bit-for-bit the prior runner. Stress includes finite
    # non-dyadic HDR values >1, not merely 16F-exact texels.
    return [f32((1+((x*(3+t)+y*(5+2*t)+c*7+t*11)%29))/(13.0 if stress else 32.0))
            for y in range(8) for x in range(8) for c in range(4)]

def texture_bytes(t,stress,half,rounded):
    a=values(t,stress);h=struct.pack("<256e",*a);q=list(struct.unpack("<256e",h))
    need(all(math.isfinite(x) for x in q),"half_finite")
    if half:
        need(rounded,"half_mask_pair");return h
    return struct.pack("<256f",*(q if rounded else a))

def encoding_controls():
    changes=[];hdr=[]
    for t in range(2):
        dy=texture_bytes(t,False,False,False);prom=texture_bytes(t,False,False,True)
        need(dy==prom,"half_dyadic_exact")
        original=values(t,True);h=texture_bytes(t,True,True,True)
        roundtrip=struct.unpack("<256f",texture_bytes(t,True,False,True))
        need(roundtrip==struct.unpack("<256e",h),"half_promotion_exact")
        changes.append(sum(a!=b for a,b in zip(original,roundtrip,strict=True)))
        hdr.append(sum(x>1 for x in original))
        need(changes[-1]>0 and hdr[-1]>0,"half_nonvacuous_encoding")
    # Known round-to-nearest-even values, including a tie and next larger bin.
    need(struct.pack("<e",1+2**-11)==b"\x00\x3c" and struct.pack("<e",1+3*2**-11)==b"\x02\x3c","half_ties_to_even")
    need(len(ARMS)==11 and len({a[0] for a in ARMS})==11,"half_arm_population")
    return dict(texture_count=2,texels_per_texture=64,components_per_texture=256,
                stress_changed_components=changes,stress_hdr_components=hdr,
                dyadic_exactly_representable=True,promotion_matches_binary16=True,ties_to_even_control=True)

def bind_images(d,stress,hm,rm):
    need(0<=hm<=3 and 0<=rm<=3 and hm&rm==hm,"half_masks")
    (d/"texture-mask.bin").write_bytes(bytes([hm]))
    for t in range(2):
        b=texture_bytes(t,stress,bool(hm&(1<<t)),bool(rm&(1<<t)))
        need(len(b)==(512 if hm&(1<<t) else 1024),"half_byte_count")
        (d/f"texture{t}.bin").write_bytes(b)

def execute(rv,av,rf,af,pairs,plans,parent,authored=False,expected=None):
    need(plans[0][0] is rf and plans[1][0] is af,"half_stage_identity")
    enc=encoding_controls();setup=clone(base.setup,{"compose":compose})
    images={};coverage={};tiles={};repeats={};errors=warnings=0;bounds={}
    with tempfile.TemporaryDirectory(prefix="gt-half-input-",dir=parent) as td:
        d=Path(td);moved,mpairs=base.moved_reference(rv,rf,pairs,d,expected)
        rp,cp,tp=vertex.mapped_positions(moved,av,mpairs)
        ap=vertex.positions(cp,tp,"transpose_transpose" if authored else "copy_copy")
        for label,v,m,fp,sign in (("reference",moved,rp,plans[0],"positive"),("candidate",av,ap,plans[1],"negative")):
            path=d/label;bounds[label]=setup(v,m,fp,path)
            fill.bind_fill(path,fp[0]["ubo"][3],fp[2],"zero")
            (path/"uniform.bin").replace(path/"uniform2.bin")
            for key,stress,hm,rm in ARMS:
                bind_images(path,stress,hm,rm)
                a,c=fill.draw(path,sign+"_normal");b,e=fill.draw(path,sign+"_normal")
                k=label+"_"+key;images[k]=a;repeats[k]=a==b and c==e
                errors+=c["validation_errors"]+e["validation_errors"];warnings+=c["validation_warnings"]+e["validation_warnings"]
                cov=fill.coverage(a);coverage[k]=cov
                counts=[0]*56
                for i,row in enumerate(a):
                    if fill.written(row):counts[(i//fill.W//16)*8+(i%fill.W//16)]+=1
                tiles[k]=sum(x>0 for x in counts)
                need(cov["finite_pixels"]==cov["written_pixels"]>0 and cov["distinct_finite_pixels"]>16 and tiles[k]==56,"half_nonvacuous")
            need(read(path/"vertex.spv",1048576)==v["raw"] and read(path/"capture.spv",16*1024**2)==fp[0]["raw"],"half_binaries_unchanged")
    need(all(repeats.values()) and errors==warnings==0,"half_repeat_validation")
    cross={key:fill.metric(images["reference_"+key],images["candidate_"+key]) for key,_,_,_ in ARMS}
    dyadic={l:{n:fill.metric(images[l+"_dyadic_fp32"],images[l+"_dyadic_"+n]) for n in MASK_NAMES} for l in ("reference","candidate")}
    storage={l:{n:fill.metric(images[l+"_stress_"+n],images[l+"_stress_"+p]) for n,p in zip(MASK_NAMES,ROUND_NAMES,strict=True)} for l in ("reference","candidate")}
    rounding={l:{n:fill.metric(images[l+"_stress_fp32"],images[l+"_stress_"+p]) for n,p in zip(MASK_NAMES,ROUND_NAMES,strict=True)} for l in ("reference","candidate")}
    all_metrics=list(cross.values())+[m for group in (dyadic,storage,rounding) for rows in group.values() for m in rows.values()]
    need(all(m["nonfinite_pairs"]==0 and m["compared_components"]>0 for m in all_metrics),"half_finite_comparisons")
    if authored:
        need(all(m["write_coverage_mismatch_pixels"]==0 and m["finite_abs_1e5_components"]==m["compared_components"] for m in cross.values()),"half_authored_cross")
        need(all(rows["half_both"]["max_finite_abs_difference"]>0 for rows in rounding.values()),"half_authored_rounding_sensitive")
    return dict(status="AUTHORED_HALF_INPUT_RASTER" if authored else "OBSERVED_COMPILED_LINKED_HALF_INPUT_RASTER",
        cases=56,width=fill.W,height=fill.H,pixels_per_image=fill.P,arms=[dict(name=n,stress=s,half_mask=h,round_mask=r) for n,s,h,r in ARMS],
        encoding=enc,reference_candidate=cross,dyadic_storage_cross=dyadic,stress_half_vs_promoted_fp32=storage,stress_rounding_sensitivity=rounding,
        coverage=coverage,nonempty_tiles=tiles,repeat_bit_exact=repeats,validation_errors=errors,validation_warnings=warnings,bounded_uniform_loads=bounds,
        both_single_slot_masks_and_both_half=True,actual_half_sampled_image_format="VK_FORMAT_R16G16B16A16_SFLOAT",other_sampled_image_format="VK_FORMAT_R32G32B32A32_SFLOAT",
        output_attachment_format="VK_FORMAT_R32G32B32A32_SFLOAT",single_mip=True,synthetic_texture_dimensions=[8,8],original_slot_mapping_verified=False,
        reference_vertex_binding_operands_changed=2,reference_fragment_unchanged=True,candidate_pair_unchanged=True,all_uniform_bytes_initialized=True,
        same_sampler_states=True,linked_pipeline_executed=True,raw_payload_exported=False,runtime_format_verified=False,runtime_binding_verified=False,
        original_resource_contents_verified=False,final_output_verified=False,general_numeric_equivalence_verified=False,production=False,game=False,device=False,XAPK=False)

def wrapped(a):
    old=prior();reports=[]
    def run(rv,av,rf,af,pairs,plans,parent,authored=False,expected=None):
        baseline=base.execute(rv,av,rf,af,pairs,plans,parent,authored,expected)
        q=execute(rv,av,rf,af,pairs,plans,parent,authored,expected)
        need(q["bounded_uniform_loads"]==baseline["bounded_uniform_loads"],"half_ubo_replay")
        need(q["reference_candidate"]["dyadic_fp32"]==baseline["reference_candidate"]["zero"],"half_baseline_metric")
        for label in ("reference","candidate"):
            need(q["coverage"][label+"_dyadic_fp32"]==baseline["coverage"][label+"_zero"],"half_baseline_coverage")
        if not authored:
            for k in ("reference_candidate","unselected_fragment_fill_cross","coverage","nonempty_tiles","wrong_viewport_negative","swapped_image_negative"):
                need(baseline[k]==old[k],"half_exact_prior_baseline")
        q.update(prior_raster_run=48974551101,prior_allocation_run=48987915189,
                 baseline_dyadic_fp32_replayed=True,prior_actual_baseline_replayed=not authored,
                 actual_unity_compiled_candidate=not authored,original_read=not authored)
        reports.append(q);return baseline
    if a.calibrate:clone(base.calibrate,{"execute":run})(a.output)
    else:
        cal=json.loads(read(a.half_calibration,256*1024))
        need(cal["status"]=="AUTHORED_HALF_INPUT_RASTER" and not cal["original_read"] and cal["baseline_dyadic_fp32_replayed"] and all(cal["repeat_bit_exact"].values()),"half_authored_receipt")
        clone(base.actual,{"execute":run})(a)
    need(len(reports)==1,"half_observed_count")
    a.half_output.write_text(json.dumps(reports[0],sort_keys=True,indent=2)+"\n")
    print("GT_LINKED_HALF_INPUT_AUTHORED_PASS" if a.calibrate else "GT_LINKED_HALF_INPUT_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("private","decoder","output","linked-calibration","raster-calibration","half-calibration","half-output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:wrapped(a)
    except Exception as e:
        if a.calibrate:
            import traceback;traceback.print_exc()
        else:print("GT_LINKED_HALF_INPUT_INCONCLUSIVE "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
