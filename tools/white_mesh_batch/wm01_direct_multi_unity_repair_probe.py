"""Isolate the documented Unity Vulkan optimization switch in the two failed
sample passes. No changes to original HLSL operations or other five passes.
Independently join compiled resource metadata; never infer a runtime binding.
"""
import json,re
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_detail as detail

BAD=(2,6);GOOD=(0,1,3,4,5)
PRAGMA="#pragma skip_optimizations vulkan\n"
OPCODES=set("""OpConvertFToS OpConvertFToU OpConvertSToF OpConvertUToF OpFConvert OpSConvert OpUConvert OpBitcast OpQuantizeToF16 OpFNegate OpFAdd OpFSub OpFMul OpFDiv OpFRem OpFMod OpFOrdEqual OpFOrdNotEqual OpFOrdLessThan OpFOrdGreaterThan OpFOrdLessThanEqual OpFOrdGreaterThanEqual OpFUnordEqual OpFUnordNotEqual OpFUnordLessThan OpFUnordGreaterThan OpFUnordLessThanEqual OpFUnordGreaterThanEqual OpExtInst OpVectorTimesScalar OpMatrixTimesScalar OpVectorTimesMatrix OpMatrixTimesVector OpMatrixTimesMatrix OpDot OpDPdx OpDPdy OpFwidth OpDPdxFine OpDPdyFine OpFwidthFine OpDPdxCoarse OpDPdyCoarse OpFwidthCoarse OpImageSampleImplicitLod OpImageSampleExplicitLod OpImageSampleDrefImplicitLod OpImageSampleDrefExplicitLod OpImageFetch OpImageRead OpImageWrite OpImageQueryLod OpLoad OpStore OpSelect OpPhi OpCompositeConstruct OpCompositeExtract OpVectorShuffle""".split())

def history():
    detail.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47432370085.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47432370085 and a["job"]==145388687438 and a["head"]=="071da6e49dbd42584134502b476f6a30466da3f6" and a["conclusion"]=="success" and a["authored_controls"]==99 and a["artifact"]["id"]==15893599879
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_detail_staged"] is True
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["multi_unity_detail_measurement_complete"] is True
        and q["full_sample_bundle_built"] is False and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2 and q["isolation_interstage_compatible"]==5
        and all(q[k] is False for k in ("engine_routes_verified","full_original_shader_recovered","isolation_production_authorized","game_runtime","XAPK")),"multi_unity_detail_history")
    r=q["isolation_per_pass"]
    direct.need(len(r)==7 and tuple(x["ordinal"] for x in r if x["bundle_built"])==GOOD and tuple(x["ordinal"] for x in r if x.get("compiler_failure_observed"))==BAD,"multi_unity_detail_history")
    for i in GOOD:
        f=r[i]["resource_detail"]["4"]
        direct.need(len(f)==1 and f[0]["kind_type_array_counts_exact"] is True and f[0]["exact_count"]==0 and f[0]["expected_count"]==f[0]["actual_count"] and f[0]["exact"] is False,"multi_unity_detail_history")
    direct.need(sum(r[i]["resource_detail"]["4"][0]["expected_count"] for i in GOOD)==50,"multi_unity_detail_history")
    for i in BAD:
        d=r[i]["compiler_detail"]["detail_records"]
        direct.need(len(d)==1 and "spir-v" in d[0]["phrases"] and d[0]["message_vocabulary"][-5:]==["be","float","scalar","or","vector"],"multi_unity_detail_history")
        direct.need("vertex" in d[0]["detail_vocabulary"],"multi_unity_detail_history")

def optimization_probe(program,pi):
    direct.need(type(pi) is int and 0<=pi<7 and program.count("#pragma use_dxc vulkan\n")==1 and PRAGMA not in program,"multi_unity_sample_stage")
    if pi not in BAD:return program
    result=program.replace("#pragma use_dxc vulkan\n","#pragma use_dxc vulkan\n"+PRAGMA,1)
    direct.need(result.replace(PRAGMA,"",1)==program,"multi_unity_sample_stage")
    return result

def public_opcodes(text):
    return sorted(set(re.findall(r"\bOp[A-Za-z0-9]+\b",text))&OPCODES)

def source_image_names(signature):
    return Counter({(name,typ,tuple(arr)):n for kind,name,typ,arr,n in signature["resources"] if kind=="separate_images"})

def texture_rows(common,names,overrides):
    slots={}
    for x in common.get("m_TextureParams",[]):
        ix=x["m_Index"];sampler=x["m_SamplerIndex"]
        direct.need(type(ix) is int and ix>=0 and ix not in slots and type(sampler) is int and x["m_NameIndex"] in names,"multi_unity_detail_resources")
        slots[ix]=(names[x["m_NameIndex"]],sampler)
    extra={}
    for x in overrides:
        if x["kind"]!=0:continue
        ix=x["index"]
        direct.need(type(ix) is int and ix>=0 and ix not in extra and type(x["extra_value"]) is int,"multi_unity_detail_resources")
        extra[ix]=(x["name"],x["extra_value"])
    slots.update(extra)
    return slots

def compare_texture_table(slots,expected,actual):
    # Compare actual compiler table by name independently of stripped SPIR-V
    # names. Direct binding equality is only a hypothesis, not a verified
    # descriptor encoding contract. Never use nearest names or sorted order.
    en=Counter()
    for (name,typ,arr),n in source_image_names(expected).items():en[name]+=n
    names=Counter(n for n,s in slots.values())
    images=[x for x in actual["descriptors"] if x["kind"]=="separate_images"]
    samplers=[x for x in actual["descriptors"] if x["kind"]=="separate_samplers"]
    image_matches=[x for x in images if x["set"]==0 and type(x["binding"]) is int and x["binding"] in slots]
    mapped=Counter(slots[x["binding"]][0] for x in image_matches)
    sampler_expected=Counter()
    for kind,name,typ,arr,n in expected["resources"]:
        if kind=="separate_samplers":sampler_expected[name]+=n
    sampler_slots={s for _,s in slots.values() if s>=0}
    sampler_matches=sum(x["set"]==0 and type(x["binding"]) is int and x["binding"] in sampler_slots for x in samplers)
    return dict(serialized_texture_rows=len(slots),expected_active_images=sum(en.values()),actual_images=len(images),
        expected_image_names_present=sum((en&names).values()),all_expected_image_names_present=en<=names,
        serialized_texture_name_population_exact=en==names,metadata_duplicate_texture_names=sum(n-1 for n in names.values() if n>1),
        direct_binding_index_image_matches=len(image_matches),direct_binding_index_image_names_exact=mapped==en,
        direct_binding_index_sampler_matches=sampler_matches,expected_samplers=sum(sampler_expected.values()),actual_samplers=len(samplers),
        binding_index_encoding_verified=False,runtime_binding_verified=False)

def metadata_census(p,entries,expected,actual):
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    out={}
    for model,field in (("0","progVertex"),("4","progFragment")):
        try:
            program=p[field];variants=stage_variants(program);combined=False
            if not variants and model=="4":program=p["progVertex"];variants=stage_variants(program);combined=True
            direct.need(bool(variants) and len(variants)<=32,"multi_unity_detail_resources")
            names=original_name_registry(p["m_NameIndices"]);common=program["m_CommonParameters"];indices=program.get("m_ParameterBlobIndices",[])
            rows=[];failure=Counter()
            for bucket,ordinal,row in variants:
                try:
                    overrides=[];blob_decoded=False
                    if bucket is not None and indices:
                        ix=indices[bucket][ordinal];direct.need(type(ix) is int and 0<=ix<len(entries),"multi_unity_detail_resources")
                        private={};parse_parameter_blob(entries[ix][1],private_layout=private);overrides=private["resources"];blob_decoded=True
                    elif row.get("m_Parameters"):
                        # No unproved inline/legacy parameter schema inference.
                        raise ValueError("inline_parameter_schema")
                    slots=texture_rows(common,names,overrides)
                    for module in actual[model]:
                        rows.append(compare_texture_table(slots,expected[model],module)|{"parameter_blob_decoded":blob_decoded})
                except Exception as e:failure[type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError"} else "other"]+=1
            out[model]=dict(variant_rows=len(variants),combined_vertex_table=combined,parameter_index_table_present=bool(indices),comparisons=rows,failures=dict(failure),measurement_complete=not failure)
        except Exception as e:
            out[model]=dict(measurement_complete=False,failure_type=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError"} else "other")
    return out
