"""G1-G3: exact same-export rank-one renderer cohorts against all original pass routes.
No names, GUIDs, raw source, material values or payloads in public receipts.
Do not translate the already verified 58 programs again. Do not infer runtime
engine keywords from a saved Material or treat invalid export keywords as active.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from tools.gt_top_original_renderer import probe as prior
from scripts import gt_restore_first_shader_priority as priority
from scripts.gt_original_921_all_variants import authenticated_shader_reader, enumerate_all
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.w1_recover_graphics_programs import decoded_platforms, records
from scripts.w1_recover_depth_passes import linked_program, stage_variants, variant_key

STATUS="OBSERVED_TOP_SAME_EXPORT_MATERIAL_PASS_ROUTE_COHORTS"
HISTORY=Path("clients/GT/evidence/20261113_original_921_routes_layout_parameters.json")
HISTORY_BLOB="91c2bf852287739623ca50bfb717bb4e599840e6"
need=prior.need

def load_history():
    raw=HISTORY.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==HISTORY_BLOB,"historical_route_receipt_pin")
    j=json.loads(raw)
    need(j["exact_original_source_VS_FS_permutation_pairs"]==33 and j["original_unique_D3D11_stage_programs"]==58,"historical_route_population")
    return j["source_keyword_route_coverage"]

def keyword_state(tree):
    saved=prior.keywords(tree)
    if "m_ShaderKeywords" in tree:
        # Legacy source only proves the serialized set, not enablement.
        return {"kind":"legacy","saved":saved,"valid":None,"invalid":None}
    valid=frozenset(tree["m_ValidKeywords"]);invalid=frozenset(tree.get("m_InvalidKeywords",[]))
    need(not valid&invalid and valid|invalid==saved,"split_keyword_partition")
    return {"kind":"split","saved":saved,"valid":valid,"invalid":invalid}

def route_sets(row):
    universe=frozenset(x["name"] for x in row["keyword_universe"])
    pairs={frozenset(x["enabled"]):x for x in row["routes"]}
    orphan={frozenset(x) for x in row["unmatched_vertex_keywords"]}
    need(len(pairs)==len(row["routes"]) and len(orphan)==len(row["unmatched_vertex_keywords"]) and not pairs.keys()&orphan,"route_collision")
    need(all(x<=universe for x in set(pairs)|orphan),"keyword_universe")
    return universe,pairs,orphan

def classify(row,state):
    universe,pairs,orphan=route_sets(row)
    saved=state["saved"]&universe
    # This is a projection, not a runtime selection. Absent serialized bits
    # can be supplied by the engine; preserve every compatible route.
    def match(bits):
        compatible=[x for x in pairs if bits<=x]
        vertex_only=[x for x in orphan if bits<=x]
        return {"exact_pair":int(bits in pairs),"exact_orphan":int(bits in orphan),
                "compatible_pairs":len(compatible),"compatible_orphans":len(vertex_only),
                "pairless":int(not compatible),"ambiguous":int(len(compatible)>1),
                "unique_pair_no_orphan":int(len(compatible)==1 and not vertex_only)}
    result={"saved_projection":match(saved),"outside_pass_saved":len(state["saved"]-universe),
            "saved_bits_in_pass":len(saved)}
    if state["kind"]=="split":
        valid=state["valid"]&universe;invalid=state["invalid"]&universe
        result.update(valid_projection=match(valid),invalid_bits_in_pass=len(invalid),
                      invalid_changes_exact_projection=int((saved in pairs)!=(valid in pairs)),
                      invalid_changes_candidate_count=int(sum(saved<=x for x in pairs)!=sum(valid<=x for x in pairs)))
    return result

def accumulate(target, observation, weight):
    for k,v in observation.items():
        if type(v) is dict:accumulate(target.setdefault(k,{}),v,weight)
        else:
            need(type(v) is int and v>=0,"observation_counter")
            target[k]=target.get(k,0)+v*weight

def cohort_report(packet,materials):
    # Each Material appears once and carries its exact eligible Renderer weight.
    # Keep weighted and unweighted counts separate, and partition by schema.
    out=[];total=sum(x["renderers"] for x in materials)
    for row in packet:
        universe,pairs,orphan=route_sets(row)
        result={"subshader":row["subshader"],"pass":row["pass"],"source_pairs":len(pairs),
                "source_vertex_only":len(orphan),"keyword_universe":len(universe),"material_counts":{},
                "renderer_weighted_counts":{},"material_schema_counts":{},"renderer_schema_counts":{},
                "source_export_saved_set_exact":0}
        distinct=set()
        for m in materials:
            source=m["source"];export=m["export"];weight=m["renderers"]
            need(source["saved"]==export["saved"],"saved_union_changed")
            a=classify(row,source);b=classify(row,export)
            result["source_export_saved_set_exact"]+=1
            need(a["saved_projection"]==b["saved_projection"],"same_union_different_projection")
            distinct.add(frozenset(source["saved"]&universe))
            schema=export["kind"]
            for key,n in (("material_schema_counts",1),("renderer_schema_counts",weight)):
                result[key][schema]=result[key].get(schema,0)+n
            for key,n in (("material_counts",1),("renderer_weighted_counts",weight)):
                accumulate(result[key],b,n)
        result["distinct_projected_saved_cohorts"]=len(distinct)
        need(sum(result["material_schema_counts"].values())==len(materials) and sum(result["renderer_schema_counts"].values())==total,"cohort_weight_conservation")
        out.append(result)
    return out

def run(a,report):
    history=load_history()
    queue,_=priority.real_authenticated_queue(a.original,a.manifest,a.project,a.w1,a.b02)
    top=[v for v in queue if v["program_status"]=="dummy" and v["original_scene_renderer_material_slots"]==921]
    need(len(top)==1,"rank_one_identity")
    top=top[0];shader=top["original_owner"],top["original_shader_path_id"];sg=top["exported_Shader_GUID"]
    w1,b02,rt=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    need(all(t["schema_version"]==1 for t in (w1,b02,rt)) and prior.GUID.fullmatch(w1["export_instance"]) and w1["export_instance"]==b02["export_instance"]==rt["export_instance"],"same_export_instance")
    mt=prior.trace_map(w1,{21,48});rr=prior.trace_map(rt,{23,33,43})
    need(mt[(48,*shader)]==(4800000,sg,"3"),"shader_pointer")
    candidates,counts=prior.source_candidates(a.original,shader,mt,rr)
    wanted=defaultdict(set)
    for _,_,keys,_ in candidates:
        for guid,fid in keys:wanted[guid].add(fid)
    actual=prior.actual_docs(a.project,wanted);materials={};rejected=Counter();seen=set()
    report["phase"]="exact_renderer_cohorts"
    for matkey,rkey,keys,source_tree in candidates:
        try:
            need(all(k in actual and actual[k][0]==c for k,c in zip(keys,(23,33,21,43))),"typed_export_document")
            rk,fk,mk,xk=keys
            prior.check_links(actual[rk][1],actual[fk][1],actual[mk][1],rk[0],fk[0],mk,(sg,4800000),xk)
            src=keyword_state(source_tree);exp=keyword_state(actual[mk][1])
            need(src["saved"]==exp["saved"],"saved_keyword_union_changed")
            need(rkey not in seen,"duplicate_renderer")
            if matkey in materials:
                old=materials[matkey]
                need(old["source"]==src and old["export"]==exp and old["export_key"]==mk,"material_identity_drift")
            else:materials[matkey]={"source":src,"export":exp,"export_key":mk,"renderers":0}
            materials[matkey]["renderers"]+=1;seen.add(rkey)
        except (ValueError,KeyError,TypeError) as ex:
            rejected[type(ex).__name__]+=1
    freq=[m["renderers"] for m in materials.values()]
    report.update(rank_one_original_slots=921,source_candidate_counts=dict(counts),exact_renderer_graphs=len(seen),
                  exact_materials=len(materials),highest_material_renderer_weight=max(freq,default=0),rejected_categories=dict(rejected))
    need(len(seen)==855 and max(freq,default=0)==118 and sum(freq)==855,"historical_graph_population")
    report["phase"]="authenticate_original_route_population"
    tree=authenticated_shader_reader(a.original)(shader)
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"original_d3d11_table")
    pairs,orphans,passes,unique=enumerate_all(tree["m_ParsedForm"],tables[0],variants=stage_variants,permutation=variant_key,linker=linked_program)
    packet,stats=keyword_routes(tree["m_ParsedForm"],pairs,orphans,passes)
    need(len(packet)==4 and len(pairs)==33 and len(orphans)==8 and len(unique)==58,"original_route_population")
    for k in ("source_exact_keyword_routes_by_pass","source_keyword_universe_size_by_pass","source_unmatched_vertex_keyword_sets_by_pass"):
        need(stats[k]==history[k],"historical_route_shape")
    report["phase"]="join_saved_sets_to_all_passes"
    report["passes"]=cohort_report(packet,list(materials.values()))
    report.update(status=STATUS,phase="complete",same_export_material_shader_renderer_mesh_identity_verified=True,
                  saved_keyword_union_exact=True,source_route_population_verified=True,original_passes=4,original_pairs=33,
                  original_vertex_only_routes=8,original_unique_programs=58,original_program_translation_repeated=False,
                  material_pass_joins=len(materials)*4,renderer_pass_joins=len(seen)*4,
                  original_runtime_route_selected=False,engine_keyword_ownership_inferred=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("original","manifest","project","w1","b02","renderer-trace","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    report=dict(status="INCONCLUSIVE",phase="authenticate",white_mesh_repair_verified=False,original_shader_installed=False,
                runtime_keyword_selection_verified=False,unity_gpu_pixels_verified=False,android_device=False,production=False,XAPK=False)
    try:run(a,report)
    except Exception as ex:report["failure_type"]=type(ex).__name__
    a.out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_MATERIAL_PASS_ROUTE_COHORTS "+json.dumps(report,sort_keys=True))
    return 0 if report["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
