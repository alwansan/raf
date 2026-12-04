"""Exact-binary-gated fragment coordinate repair for the two measured failures.
Use the actual composer fragment section, not a guessed vertex call location.
Sampling coordinates are floating point; Load coordinates remain integer.
No private names, source expressions, SPIR-V IDs or disassembly in output.
"""
import json,re
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_one_stage as prior
from tools.white_mesh_batch import wm01_direct_multi_unity_stage_guard as guard
from tools.white_mesh_batch.wm01_direct_multi_unity_coordinate_probe import DIMENSIONS,DECL,CALL,balanced,METHODS
from scripts.gt_resource_register_contract import mask_noncode

BAD=(2,6)
LOAD=re.compile(r"\b([A-Za-z_]\w*)\s*\.\s*Load\s*\(")
TYPED=re.compile(r"^\s*(?:\(\s*)?(float[1-4]?|half[1-4]?|int[1-4]?|uint[1-4]?|asfloat|asint|asuint)\b")
IMAGE_OP=re.compile(r"\bOp(?:Image[A-Za-z0-9]+|SampledImage)\b")

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47440127812.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47440127812 and a["job"]==145415391341 and a["head"]=="56213fb6be22afdb9559b15e1d63bb58d9437a94" and a["conclusion"]=="success" and a["authored_controls"]==123 and a["artifact"]["id"]==15898427095
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_one_stage_staged"] is True and s["multi_unity_one_stage_offline_admitted"]==4
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["full_sample_bundle_built"] is False and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2
        and q["multi_unity_one_stage_measurement_complete"] is True and q["multi_unity_one_stage_bundles_built"]==2 and q["multi_unity_one_stage_compiler_failures"]==2
        and all(q[k] is False for k in ("multi_unity_one_stage_production_authorized","game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered")),"multi_unity_fragment_coordinate_history")
    rows=s["multi_unity_one_stage_offline_rows"];actual=q["multi_unity_one_stage_results"]
    direct.need(len(rows)==len(actual)==4,"multi_unity_fragment_coordinate_history")
    for i,((lane,pi,model),r,v) in enumerate(zip(prior.LANES,rows,actual,strict=True)):
        direct.need(r["lane"]==v["lane"]==lane and r["pass_ordinal"]==v["pass_ordinal"]==pi and r["retained_stage"]==v["retained_stage"]==("vertex" if model=="0" else "fragment")
            and all(r[k] is True for k in ("admitted","vertex_compiled","fragment_compiled","vertex_valid","fragment_valid","retained_stage_binary_exact")),"multi_unity_fragment_coordinate_history")
        if model=="0":
            direct.need(v["bundle_built"] is True and v["retained_inputs_exact"] is True and v["retained_outputs_exact"] is True and v["retained_module_count"]==1 and v["shader_error"] is False,"multi_unity_fragment_coordinate_history")
        else:
            d=v["compiler_detail"]["detail_records"]
            direct.need(v["bundle_built"] is False and v["compiler_failure_observed"] is True and len(d)==1 and d[0]["validator_diagnostic_class"]=="image_coordinate_not_float","multi_unity_fragment_coordinate_history")

def coordinate_edits(parts):
    shared,vertex,fragment=parts
    direct.need(type(shared) is list and "gt_vs_main(" in vertex and "gt_fs_main(" in fragment,"multi_unity_fragment_coordinate_prepare")
    decls={}
    for m in DECL.finditer(mask_noncode("\n".join(shared))):
        direct.need(m[2] not in decls,"multi_unity_fragment_coordinate_prepare")
        decls[m[2]]=DIMENSIONS[m[1]]
    masked=mask_noncode(fragment);changes=[];method=Counter();types=Counter();dimensions=Counter();unknown=0
    for m in CALL.finditer(masked):
        stop,commas=balanced(masked,m.end()-1)
        if m[1] not in decls:
            unknown+=1;continue
        direct.need(bool(commas),"multi_unity_fragment_coordinate_prepare")
        lo=commas[0]+1;hi=commas[1] if len(commas)>1 else stop
        expr=fragment[lo:hi]
        direct.need(bool(expr.strip()),"multi_unity_fragment_coordinate_prepare")
        typ=TYPED.match(masked[lo:hi]);types[typ[1] if typ else "unclassified_expression"]+=1
        n=decls[m[1]];cast="float"+str(n) if n>1 else "float"
        changes.append((lo,hi," ("+cast+")("+expr.strip()+")"));method[m[2]]+=1;dimensions[str(n)]+=1
    changes.sort()
    direct.need(not any(x[1]>y[0] for x,y in zip(changes,changes[1:])),"multi_unity_fragment_coordinate_prepare")
    loads=sum(m[1] in decls for m in LOAD.finditer(masked))
    return changes,dict(fragment_sampling_calls=len(changes),fragment_load_calls=loads,unknown_texture_calls=unknown,sampling_method_counts=dict(method),coordinate_type_token_counts=dict(types),coordinate_dimensions=dict(dimensions))

def apply_edits(parts,changes):
    shared,v,f=parts
    for lo,hi,text in reversed(changes):f=f[:lo]+text+f[hi:]
    # The VS and shared declarations are byte-identical; only the recognized
    # fragment argument spans are modified, under the already-proven guard.
    return guard.guard_source([shared,v,f],True)[0]

def probe(source,folder,pi):
    from scripts.w1_recover_graphics_programs import command
    row=dict(ordinal=pi,applied=False,offline_binary_identity=False)
    if pi not in BAD:return source,row
    try:
        parts=json.loads((folder/"stage-sections.json").read_text())
        direct.need(source==guard.guard_source(parts,True)[0],"multi_unity_fragment_coordinate_prepare")
        dis=folder/"fragment-coordinate-audit.spvasm"
        direct.need(command(["spirv-dis",str(folder/"frag.spv"),"-o",str(dis)]),"multi_unity_fragment_coordinate_prepare")
        row["original_fragment_image_opcodes"]=dict(Counter(IMAGE_OP.findall(dis.read_text())))
        changes,counts=coordinate_edits(parts);row.update(counts)
        if not changes:
            row["failure_phase"]="no_recognized_sampling_coordinates";return source,row
        # Try the complete correction first, then bounded single-call candidates.
        # No production admission even when the independent compiler is exact.
        candidates=[("all",changes)]
        if len(changes)>1:
            candidates.extend((f"single_{i}",[x]) for i,x in enumerate(changes[:16]))
        attempts=[]
        for label,selected in candidates:
            candidate=apply_edits(parts,selected)
            direct.need(candidate!=source,"multi_unity_fragment_coordinate_prepare")
            r=guard.binary_identity(candidate,folder,"fragment-coordinate-"+label)
            attempts.append(dict(mode=label,casts=len(selected),**r))
            if r["accepted"]:
                row.update(applied=True,offline_binary_identity=True,mode=label,casts=len(selected),attempts=attempts)
                return candidate,row
        row.update(failure_phase="no_exact_fragment_coordinate_candidate",attempts=attempts)
    except Exception as e:row.update(failure_phase="private_fragment_coordinate_failure",failure_type=type(e).__name__ if type(e).__name__ in {"ValueError","OSError","KeyError","TypeError","IndexError"} else "other")
    return source,row
