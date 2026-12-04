"""Narrow coordinate type discriminator, with exact offline SPIR-V gate.
The Unity validator vocabulary may indicate an image-coordinate type error.
Only explicit HLSL casts on recognized vertex texture sampling coordinates;
no bit reinterpretation, coordinate approximation, or original arithmetic edit.
"""
import json,re
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_repair_probe as prior
from scripts.gt_resource_register_contract import mask_noncode

BAD=(2,6)
DIMENSIONS={"1D":1,"1DArray":2,"2D":2,"2DArray":3,"3D":3,"Cube":3,"CubeArray":4}
METHODS=("Sample","SampleLevel","SampleBias","SampleGrad","SampleCmp","SampleCmpLevelZero","Gather","GatherRed","GatherGreen","GatherBlue","GatherAlpha","GatherCmp","GatherCmpRed","GatherCmpGreen","GatherCmpBlue","GatherCmpAlpha")
DECL=re.compile(r"\bTexture("+"|".join(sorted(DIMENSIONS,key=len,reverse=True))+r")\s*(?:<[^;{}>]+>)?\s+([A-Za-z_]\w*)\s*;")
CALL=re.compile(r"\b([A-Za-z_]\w*)\s*\.\s*("+"|".join(sorted(METHODS,key=len,reverse=True))+r")\s*\(")
ENTRY="gt_vs_main"
HELPERS=("gt_vs_spirv_cross_main","vert_main","gt_vs_vert_main")
FUNCTION=re.compile(r"\b(?:void|gt_vs_SPIRV_Cross_Output)\s+("+ "|".join((ENTRY,*HELPERS))+r")\s*\([^{};]*\)\s*\{")
INTRINSICS=("asfloat","asint","asuint","abs","sign","saturate","min","max","clamp","round","floor","ceil","trunc","frac","rsqrt","sqrt","rcp","pow","exp2","log2","normalize","dot","mul","lerp","fmod","countbits","firstbithigh","firstbitlow")

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47433941794.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47433941794 and a["job"]==145394184880 and a["head"]=="e4c0d14271cfdcfaa3564f4cb0ecc8aa7cbd2ed7" and a["conclusion"]=="success" and a["authored_controls"]==104 and a["artifact"]["id"]==15895802501
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7
        and s["multi_unity_repair_probe_staged"] is True and s["multi_unity_repair_noopt_passes"]==[2,6]
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["full_sample_bundle_built"] is False and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2 and q["isolation_interstage_compatible"]==5
        and q["multi_unity_repair_noopt_passes"]==[2,6] and q["multi_unity_repair_production_authorized"] is False and q["game_runtime"] is False and q["XAPK"] is False,"multi_unity_coordinate_history")
    rows=q["isolation_per_pass"];good=(0,1,3,4,5)
    direct.need(len(rows)==7 and tuple(x["ordinal"] for x in rows if x["bundle_built"])==good and tuple(x["ordinal"] for x in rows if x.get("compiler_failure_observed"))==BAD,"multi_unity_coordinate_history")
    for i in good:
        d=rows[i]["serialized_resource_metadata"]["4"]
        direct.need(d["measurement_complete"] is True and d["variant_rows"]==3 and len(d["comparisons"])==3 and all(x["parameter_blob_decoded"] is True and x["serialized_texture_name_population_exact"] is True and x["all_expected_image_names_present"] is True and x["runtime_binding_verified"] is False for x in d["comparisons"]),"multi_unity_coordinate_history")
    for i in BAD:
        d=rows[i]["compiler_detail"]["detail_records"]
        direct.need(len(d)==1 and d[0]["spirv_opcode_categories"]==[] and d[0]["message_vocabulary"][-5:]==["be","float","scalar","or","vector"] and "vertex" in d[0]["detail_vocabulary"],"multi_unity_coordinate_history")

def scanner_history():
    history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47435628331.json").read_text());q=a["observation"]
    direct.need(a["run"]==47435628331 and a["job"]==145399924703 and a["head"]=="5fbec1cd802024f51d5e1adddde6747c79a1e8ea" and a["conclusion"]=="failure" and a["authored_controls"]==109 and a["artifact"]["id"]==15894012691
        and q["status"]=="INCONCLUSIVE" and q["failure_reason"]=="multi_unity_coordinate_no_exact_candidate" and q["multi_unity_coordinate_probe_measurement_complete"] is True and q["multi_unity_coordinate_probe_applied_passes"]==[] and len(q["multi_unity_coordinate_probe_rows"])==7
        and all(q["multi_unity_coordinate_probe_rows"][i]["vertex_body_recognized"] is False for i in BAD),"multi_unity_coordinate_history")

def diagnostic_class(text):
    # Fixed public validator phrases only; no raw errors exported.
    if re.search(r"Expected Coordinate to be (?:a )?float scalar or vector",text,re.I):return "image_coordinate_not_float"
    if re.search(r"Expected input to be (?:a )?float scalar or vector",text,re.I):return "conversion_input_not_float"
    if re.search(r"Expected Result Type to be (?:a )?float scalar or vector",text,re.I):return "result_type_not_float"
    # Classify only fixed public semantic words, without exposing operand IDs.
    for word in ("operand","operand type","argument","argument type","object","object type","input type","value","value type","sample","sample type","coordinate type","result","type"):
        if re.search(r"Expected "+re.escape(word)+r" to be (?:a )?float scalar or vector",text,re.I):return word.replace(" ","_")+"_not_float"
    if re.search(r"Expected [^\r\n]{1,96} to be (?:a )?float scalar or vector",text,re.I):return "unclassified_float_type_expectation"
    return "other"

def balanced(text,start):
    pairs={"(":")","[":"]","{":"}"};stack=[pairs[text[start]]];commas=[]
    for j in range(start+1,len(text)):
        c=text[j]
        if c in pairs:stack.append(pairs[c])
        elif c in ")]}":
            if not stack or c!=stack.pop():raise ValueError("unbalanced")
            if not stack:return j,commas
        elif c=="," and len(stack)==1:commas.append(j)
    raise ValueError("unclosed")

def vertex_ranges(masked):
    # Bound the scan to the actual entry wrapper and only exact known helper
    # symbols called from it. Never scan the fragment body or arbitrary names.
    found={}
    for m in FUNCTION.finditer(masked):
        name=m[1];start=m.end()-1;end,_=balanced(masked,start)
        if name in found:raise ValueError("ambiguous_vertex_function")
        found[name]=(start+1,end)
    if ENTRY not in found:
        # Legacy authored tests may contain only the explicitly prefixed body.
        return [found["gt_vs_spirv_cross_main"]] if set(found)=={"gt_vs_spirv_cross_main"} else []
    queue=[ENTRY];visited=set();ranges=[]
    while queue:
        name=queue.pop()
        if name in visited:continue
        visited.add(name);lo,hi=found[name];ranges.append((lo,hi))
        for helper in HELPERS:
            if re.search(r"\b"+helper+r"\s*\(",masked[lo:hi]):
                if helper not in found:raise ValueError("missing_vertex_helper_definition")
                queue.append(helper)
    return sorted(ranges)

def cast_coordinates(source):
    masked=mask_noncode(source)
    ranges=vertex_ranges(masked)
    if not ranges:return source,{"vertex_body_recognized":False,"recognized_calls":0,"casts":0}
    bodies="\n".join(masked[lo:hi] for lo,hi in ranges)
    intrinsic_counts={n:len(re.findall(r"\b"+n+r"\s*\(",bodies)) for n in INTRINSICS}
    intrinsic_counts={n:v for n,v in intrinsic_counts.items() if v}
    declared_types=Counter(re.findall(r"\b(?:float|half|int|uint|bool)[1-4]?\b",bodies))
    declarations={}
    for m in DECL.finditer(masked):
        if m[2] in declarations:raise ValueError("ambiguous_texture_declaration")
        declarations[m[2]]=DIMENSIONS[m[1]]
    changes=[];counts=Counter();unknown=0
    for start,end in ranges:
        for m in CALL.finditer(masked,start,end):
            stop,commas=balanced(masked,m.end()-1)
            if stop>=end or not commas:raise ValueError("sample_call_arguments")
            if m[1] not in declarations:unknown+=1;continue
            lo=commas[0]+1;hi=commas[1] if len(commas)>1 else stop
            expr=source[lo:hi]
            if not expr.strip():raise ValueError("sample_coordinate_empty")
            n=declarations[m[1]];typ="float"+str(n) if n>1 else "float"
            replacement=" ("+typ+")("+expr.strip()+")"
            changes.append((lo,hi,replacement));counts[m[2]]+=1
    changes.sort()
    if any(a[1]>b[0] for a,b in zip(changes,changes[1:])):raise ValueError("nested_sample_coordinates")
    result=source
    for lo,hi,new in reversed(changes):result=result[:lo]+new+result[hi:]
    return result,dict(vertex_body_recognized=True,vertex_function_count=len(ranges),vertex_intrinsic_counts=intrinsic_counts,vertex_type_token_counts=dict(declared_types),recognized_calls=len(changes),unknown_texture_calls=unknown,casts=len(changes),method_counts=dict(counts))

def probe(source,folder,pi):
    from scripts.w1_recover_graphics_programs import command
    row=dict(ordinal=pi,applied=False,offline_binary_identity=False,recognized_calls=0,casts=0)
    if pi not in BAD:return source,row
    try:
        candidate,counts=cast_coordinates(source);row.update(counts)
        if candidate==source:
            row["failure_phase"]="no_recognized_coordinate_cast";return source,row
        p=folder/"coordinate-probe.hlsl";p.write_text(candidate)
        exact={}
        for suffix,label,macro in (("vert","vs","VERTEX"),("frag","fs","FRAGMENT")):
            b=folder/("coordinate-"+suffix+".spv")
            if not command(["glslangValidator","-V","-D","--target-env","vulkan1.1","--auto-map-bindings","--auto-map-locations","-S",suffix,"-e",f"gt_{label}_main",f"-DSHADER_STAGE_{macro}=1","-o",str(b),str(p)]):
                row["failure_phase"]=suffix+"_compile";return source,row
            if not command(["spirv-val","--target-env","vulkan1.1",str(b)]):
                row["failure_phase"]=suffix+"_validate";return source,row
            old=folder/(suffix+".spv");norm=[]
            for n,original in (("baseline",old),("probe",b)):
                dst=folder/(suffix+"-"+n+"-normalized.spv")
                if not command(["spirv-opt","--strip-debug","--compact-ids",str(original),"-o",str(dst)]):
                    row["failure_phase"]=suffix+"_normalize";return source,row
                norm.append(dst.read_bytes())
            exact[suffix]=norm[0]==norm[1]
        row.update(vertex_normalized_binary_exact=exact["vert"],fragment_normalized_binary_exact=exact["frag"],offline_binary_identity=all(exact.values()))
        if row["offline_binary_identity"]:
            row["applied"]=True;return candidate,row
        row["failure_phase"]="normalized_binary_drift"
    except Exception as e:row["failure_phase"]="private_scanner_failure";row["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","OSError","KeyError","TypeError","IndexError"} else "other"
    return source,row
