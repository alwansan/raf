"""Bounded diagnostic refinement of the five successful and two failing
actual Unity sample passes. Raw messages remain private; publish only fixed
vocabulary projections and aggregate resource multiset comparisons.
"""
import json,re
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
from tools.white_mesh_batch import wm01_direct_multi_unity_diagnostics as prior

GOOD=(0,1,3,4,5)
BAD=(2,6)
# All output words are selected from this authored vocabulary. Never copy a
# private identifier, shader name, path, number, or source line into a receipt.
WORDS=set("""error warning invalid expected unexpected missing unsupported unrecognized syntax token identifier expression statement declaration type types value values scalar vector matrix float double half int uint bool integer unsigned signed boolean void struct array element member field operand operands result instruction opcode constant uniform buffer cbuffer register resource resources sampler texture image sampled sampledimage dimension dimensions index indices location locations semantic semantics input output inputs outputs vertex fragment shader stage entry point parameter parameters argument arguments function call return conversion convert cast cannot could not allowed requires require must should found got given actual source target format component components count number size length width bit bits literal instruction module spirv validation validator dxc glslang hlsl spv vulkan internal compiler failed failure compilation compile link linking duplicate overlapping overlap already defined redefinition mismatch matching equal same different exceeds bound bounds layout offset alignment aligned packoffset storage class pointer access chain decorated decoration builtin built in system variable variables structtype constantbuffer samplerstate texture2d texture3d texturecube texture2darray samplercomparisonstate sampled_image opimageread opimagewrite opimagesampleimplicitlod opimagesampleexplicitlod opimagefetch opimagequerysize opimagequerylod opimagequerylevels opsampledimage optypeimage optypesampler optypesampledimage optypevector optypefloat optypeint opvectorshuffle opload opstore opaccesschain opbitcast opfconvert opconvertftos opconvertftou opconvertstof opconvertutof opcompositeconstruct opcompositeextract opcompositeinsert opfunctioncall opreturnvalue opselect opphi opvariable opentrypoint opdecorate opmemberdecorate opcontrolbarrier opkill opterminateinvocation for to of from is are be with without on at in into by as and or than that this has have an a the only if but when between no all one two more less out over under non valid check checking declaration declared requested argument definition set binding descriptor comparison interpolate interpolation flat noperspective centroid sample sampling position target depth fragmentdepth sv_position sv_target sv_depth texcoord color indexable lvalue rvalue namespace attribute qualifier modifier operator operators assignment initializer initialization swizzle intrinsic overload compatible incompatible legal illegal range constant folding optimization optimized unused used precision ambiguous arrayed multisample multisampled integer literal duplicate empty nonempty while parsing parser parse preprocess preprocessor macro directive use needs provide provided specified specifying unsupported operation operation operations code generated generation invalidated""".split())
PHRASES=(
    "invalid type","expected type","expected a type","expected identifier","expected an identifier","expected expression","expected an expression",
    "invalid semantic","invalid operand","invalid operands","invalid instruction","invalid spir-v","invalid spirv","expected scalar","expected vector",
    "expected integer","expected float","expected result","expected image","expected sampled image","expected pointer","expected constant",
    "expected operand","expected a","expected an","expected token","expected value","invalid value","invalid argument","invalid subscript",
    "invalid identifier","invalid conversion","invalid swizzle","invalid location","invalid register","invalid resource","invalid shader",
    "internal compiler error","internal error","validation failed","failed to validate","failed to compile","cannot convert","cannot map",
    "not supported","not allowed","undeclared identifier","unrecognized identifier","syntax error","unexpected token","no matching",
    "out of bounds","duplicate location","duplicate binding","constant buffer","packoffset","entry point","shader model","spir-v",
)
KINDS=set("separate_images separate_samplers textures images ssbos".split())

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47430801009.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47430801009 and a["job"]==145383263977 and a["head"]=="f9a35baa502b880e113accc3254c7b4c1e898346" and a["conclusion"]=="success" and a["authored_controls"]==94 and a["artifact"]["id"]==15892493964
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["full_sample_bundle_built"] is False and q["full_sample_compile_failed"] is True
        and q["isolation_measurement_complete"] is True and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2 and q["isolation_interstage_compatible"]==5
        and q["full_compiler_diagnostics"]["error_category_counts"]=={"expected":1,"invalid":1}
        and all(q[k] is False for k in ("full_original_shader_recovered","engine_routes_verified","isolation_production_authorized","game_runtime","XAPK")),"multi_unity_detail_history")
    rows=q["isolation_per_pass"]
    direct.need(len(rows)==7 and [r["ordinal"] for r in rows]==list(range(7)) and tuple(r["ordinal"] for r in rows if r["bundle_built"])==GOOD
        and tuple(r["ordinal"] for r in rows if r.get("compiler_failure_observed"))==BAD,"multi_unity_detail_history")
    direct.need(all(all(rows[i][k] is True for k in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","vertex_resource_names_types_exact","interstage_compatible")) and rows[i]["fragment_resource_names_types_exact"] is False for i in GOOD)
        and all(rows[i]["error_category_counts"]=={"expected":1,"invalid":1} and rows[i]["compiler_errors"]==1 for i in BAD),"multi_unity_detail_history")

def vocabulary(text):
    # Whitelist exact tokens, not arbitrary substrings or numbers. Collapse
    # unknown runs. Preserve only fixed punctuation placeholders if useful.
    words=re.findall(r"[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[^\s]",text[:32768])
    result=[]
    for w in words[:512]:
        k=w.lower()
        if k not in WORDS:k="[redacted]"
        if k=="[redacted]" and result and result[-1]==k:continue
        result.append(k)
    return result[:128]

def compiler_details(private,ordinal,receipt,raw):
    path=private/f"compiler-details-{ordinal}.json"
    data=json.loads(layout.read(path,4*1024**2))
    direct.need(type(data["count"]) is int and data["count"]==receipt["errors"] and type(data["truncated"]) is bool and type(data["messages"]) is list and len(data["messages"])<=64
        and (data["truncated"] or len(data["messages"])==data["count"]),"multi_unity_detail_receipt")
    rows=[]
    ranges=prior.line_ranges(raw)
    for m in data["messages"]:
        direct.need(type(m["message"]) is str and type(m["details"]) is str and len(m["message"])<=16384 and len(m["details"])<=16384 and type(m["line"]) is int,"multi_unity_detail_receipt")
        combined=m["message"]+"\n"+m["details"];low=combined.lower()
        from tools.white_mesh_batch.wm01_direct_multi_unity_repair_probe import public_opcodes
        from tools.white_mesh_batch.wm01_direct_multi_unity_coordinate_probe import diagnostic_class
        rows.append(dict(phrases=[p for p in PHRASES if p in low],spirv_opcode_categories=public_opcodes(combined),validator_diagnostic_class=diagnostic_class(combined),message_vocabulary=vocabulary(m["message"]),detail_vocabulary=vocabulary(m["details"]),
                         candidate_line_correspondence=next((i for i,(lo,hi) in enumerate(ranges) if lo<=m["line"]<=hi),None),
                         message_detail_present=bool(m["details"])))
    return dict(observed_errors=data["count"],detail_records=rows,detail_truncated=data["truncated"],raw_messages_exported=False)

def unpack(rows):
    c=Counter()
    for item in rows:
        direct.need(type(item) is list and len(item)==5,"multi_unity_detail_resources")
        kind,name,typ,arr,n=item
        direct.need(kind in KINDS and (name is None or type(name) is str) and (typ is None or type(typ) is str) and type(arr) is list and all(type(x) is int for x in arr) and type(n) is int and n>0,"multi_unity_detail_resources")
        c[(kind,name,typ,tuple(arr))]+=n
    return c

def projection(c,fields):
    r=Counter()
    for k,n in c.items():r[tuple(k[i] for i in fields)]+=n
    return r

def normalize(name):
    if not isinstance(name,str):return name
    # Hypothesis-only spelling projection; collisions are counted.
    return name[len("sampler_"):] if name.startswith("sampler_") else name[len("sampler"):] if name.startswith("sampler") else name

def normalized(c):
    r=Counter()
    for (kind,name,typ,arr),n in c.items():r[(kind,normalize(name) if kind=="separate_samplers" else name,typ,arr)]+=n
    return r

def compare_resources(expected,actual):
    e,a=unpack(expected),unpack(actual)
    missing=e-a;extra=a-e
    def by_kind(c):return dict(sorted((k[0],n) for k,n in projection(c,(0,)).items()))
    return dict(expected_count=sum(e.values()),actual_count=sum(a.values()),exact_count=sum((e&a).values()),
        missing_by_kind=by_kind(missing),extra_by_kind=by_kind(extra),kind_counts_exact=projection(e,(0,))==projection(a,(0,)),
        kind_type_array_counts_exact=projection(e,(0,2,3))==projection(a,(0,2,3)),kind_name_counts_exact=projection(e,(0,1))==projection(a,(0,1)),
        sampler_prefix_projection_exact=normalized(e)==normalized(a),
        sampler_prefix_projection_collisions=sum(n-1 for n in normalized(e).values() if n>1)+sum(n-1 for n in normalized(a).values() if n>1),
        exact=e==a,resource_binding_equivalence_verified=False)

def resource_details(expected,actual):
    direct.need(set(expected)==set(actual)=={"0","4"} and all(actual[k] for k in actual),"multi_unity_detail_resources")
    return {stage:[compare_resources(expected[stage]["resources"],x["resources"]) for x in actual[stage]] for stage in ("0","4")}
