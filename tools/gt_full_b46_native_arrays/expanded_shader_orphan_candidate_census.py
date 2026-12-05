"""Private source orphan-stage and keyword factorization evidence; no inferred original route."""
import argparse,contextlib,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays.original_array_draw_input_census import material_keywords
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts import gt_zip2_payloads as zip2

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=gate.need

import tempfile
from tools.gt_full_b46_native_arrays import direct_array_orphan_candidate as orphan
from tools.gt_full_b46_native_arrays import direct_array_keyword_structure as structure
from tools.gt_full_b46_native_arrays import flagged_remaining_shader_unity_modules as compiler
from scripts.gt_original_921_semantics import verify_varyings

# Only explicitly known public Unity engine names are exposed as categories.
# No unknown original keyword, property, shader or source path is published.
def category(name):
    return name if name in orphan.PUBLIC_ENGINE_BITS else "other_private_keyword"

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"prior_graph")
    q=json.loads((BASE/"flagged-priority-shader-unity-modules-actual-47497802312.json").read_text())
    r=json.loads((BASE/"flagged-remaining-shader-unity-modules-actual-47499501767.json").read_text())
    need(q["actual_run"]==47497802312 and q["observed"]["all_33_exact_source_pair_unity_interfaces_verified"] is True and r["actual_run"]==47499501767 and r["observed"]["all_185_exact_source_pair_unity_interfaces_verified"] is True,"prior_compiler")
    k0=json.loads((BASE/"expanded-material-keyword-route-census-actual-47502902527.json").read_text())
    r0=json.loads((BASE/"flagged-expanded-material-pointer-repair-actual-47502215693.json").read_text())
    need(k0["actual_run"]==47502902527 and k0["observed"]["material_passes"]==206 and k0["observed"]["details"]["saved_valid_keywords"]==0 and k0["observed"]["compatible_superset_states"]=={"multiple_mixed":53,"multiple_paired_only":153} and r0["actual_run"]==47502215693 and r0["observed"]["actual_material_texture_links_verified"] is True,"prior_actual_relations")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"]
    need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"instance")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(keys)==11,"source_scope")
    bindings={};materials={}
    for k,t,ext in payload.source_trees(root,known,mats):
        need(t is not None and k not in materials,"source_material")
        s=resolve_pointer(k[1],ext,t["m_Shader"]);bindings[k]=(48,*s) if s else None
        materials[k]=t
    need(set(materials)==mats,"source_material")
    weights,shader_weights,unresolved=shader.consumer_weights(plan["origin_edges"],mats,bindings,keys)
    maps,bad,aliases=link.target_maps(((mt,{21,48}),),mats|keys)
    smaps={k:v for k,v in maps.items() if k in keys}
    kinds=shader.trace_kind(mt,keys,smaps)
    paths=probe.file_index(project,{v[0] for k,v in maps.items() if k not in aliases and k not in bad})
    out["phase"]="source_shader_routes"
    routes={};shader_names={};scope=Counter();flags=Counter();cohort={}
    for k,t,_ in payload.source_trees(root,known,keys):
        need(t is not None,"source_shader")
        if k not in smaps or k in aliases or k in bad:continue
        g,fid=smaps[k];path,meta=paths[g]
        need(shader.importer_state(path,meta,fid,kinds[k]),"shader_importer")
        c=closure.inspect_text(t["m_ParsedForm"],native.snapshot(path,32*1024**2).decode("utf-8-sig"))
        if c["shader_export_classification"]!="DUMMY_SHADERLAB_EXPORT":continue
        _,_,rows,codes,pairs=direct.program_inventory(t)
        parsed=t["m_ParsedForm"]
        pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
        packet,_=keyword_routes(parsed,pairlist,orphans,passes)
        exact=candidate.exact_route_pairs(parsed,rows,pairs,packet)
        need(sum(map(len,exact.values()))==len(pairs) and len(orphans)==len(rows)-2*len(pairs),"source_route_scope")
        routes[k]=packet;shader_names[k]=set(parsed["m_KeywordNames"])
        tables=[abi.records(parts) for platform,parts in abi.decoded_platforms(t) if platform==4]
        need(len(tables)==1,"source_program_table")
        cohort[k]=(parsed,tables[0],rows,codes,pairs,pairlist,orphans,exact)
        scope.update(shaders=1,passes=len(packet),paired=len(pairs),unpaired=len(orphans),stages=len(rows),renderer_slots=shader_weights[k])
        flags.update(x["serialized_flag"] for row in packet for x in row["keyword_universe"])
    need(scope=={"shaders":8,"passes":29,"paired":218,"unpaired":52,"stages":488,"renderer_slots":9090},"source_route_scope")
    out["phase"]="source_orphan_inventory"
    public=Counter();paired_factors=Counter();full_factors=Counter();raw_counts=Counter()
    raw_stage=Counter();raw_unlinked=Counter();relations=Counter();delta_counts=Counter()
    projection=Counter();identity=Counter();witness_counts=Counter();candidate_scopes=Counter()
    with tempfile.TemporaryDirectory(prefix="expanded-orphan-private-",dir=p) as tmp:
        work=Path(tmp)
        for i,(key,(parsed,table,rows,codes,pairs,pairlist,orphans,exact)) in enumerate(sorted(cohort.items())):
            refs=orphan.references(pairlist,orphans)
            all_programs,unlinked,entries,unlinked_entries,mixed=orphan.inventory(table,refs)
            linked={r[2] for r in rows.values()}
            need(linked<=all_programs,"raw_inventory_missing_reference")
            new=unlinked-linked
            raw_counts.update(records=len(table),referenced_entries=len(refs),shader_distinct_raw_programs=len(all_programs),shader_distinct_linked_programs=len(linked),shader_distinct_unlinked_fragment_programs=sum(s==0 for s,h in new),shader_distinct_unlinked_vertex_programs=sum(s==1 for s,h in new),multi_program_records=mixed)
            raw_stage.update({str(k):v for k,v in entries.items()});raw_unlinked.update({str(k):v for k,v in unlinked_entries.items()})
            for row in routes[key]:
                public.update(category(x["name"]) for x in row["keyword_universe"])
                ks=[frozenset(x["enabled"]) for x in row["routes"]]
                os=[frozenset(x) for x in row["unmatched_vertex_keywords"]]
                paired_factors.update(structure.relation_census(ks))
                full_factors.update(structure.relation_census(ks+os))
            used={k for pair in pairs for k in pair}
            missing=[k for k in rows if k not in used]
            need(len(missing)==len(orphans) and all(k[2]==1 for k in missing),"orphan_scope")
            meta=lambda k:json.loads(rows[k][0])
            prog=lambda k:rows[k][2]
            params={};cache={}
            param=lambda k:structure.param_identity(parsed,table,k,params)
            def compatible(v,f):
                try:verify_varyings(codes[prog(v)],codes[prog(f)]);return True
                except ValueError:return False
            eligible=[]
            for o in missing:
                group=exact[o[:2]]
                relations.update(structure.projection_state(o,group,meta,prog,param,compatible))
                state,v,f,bit=orphan.project(o,group,meta,parsed["m_KeywordNames"])
                if bit:delta_counts[category(bit)]+=1
                if state=="vertexlight_projection_candidate":
                    eq_code=prog(o)==prog(v);eq_params=param(o)==param(v)
                    identity[("equal_code" if eq_code else "different_code")+"_"+("equal_parameters" if eq_params else "different_parameters")]+=1
                    if compatible(o,f):eligible.append((o,v,f,eq_code and eq_params))
                    else:projection["projected_signature_incompatible"]+=1
                else:projection[state]+=1
            if not eligible:continue
            out["phase"]="private_projection_witness"
            selected={prog(x) for o,v,f,_ in eligible for x in (o,v,f)}
            subset={k:codes[k] for k in selected}
            dirs,states=compiler.translated(subset,work/("shader-%02d"%i))
            for o,v,f,same in eligible:
                if not all(states[prog(x)]=="roundtrip_vulkan11_valid" for x in (o,v,f)):
                    projection["projected_translation_unproved"]+=1;continue
                try:
                    state,c=orphan.exact_candidate(parsed,table,rows,o,v,f,dirs,codes,cache,work)
                    projection[state]+=1;witness_counts.update(c)
                    if state=="exact_binary_location_pair_verified" and same and c["projected_combined_source_equal_to_paired"]==1:
                        witness_counts["identical_vertex_parameter_projected_source_witnesses"]+=1
                except Exception:projection["projected_private_compile_or_abi_unproven"]+=1
            candidate_scopes.update(shaders_with_candidates=1,source_renderer_slots_with_candidates=shader_weights[key])
    need(sum(projection.values())==52 and sum(relations.get("one_bit_"+x,0) for x in ("none","unique","multiple"))==52 and sum(relations.get("compatible_"+x,0) for x in ("none","unique","multiple"))==52,"orphan_partition")
    need(sum(public.values())==sum(flags.values())==145,"public_keyword_partition")
    out["phase"]="source_rehash"
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"source_hash")
    out.update(status="OBSERVED_EXPANDED_SHADER_ORPHAN_CANDIDATE_CENSUS",phase="complete",source_unchanged=True,source_scope=dict(scope),public_engine_keyword_population=dict(public),paired_relation_factor_counts=dict(paired_factors),full_vertex_relation_factor_counts=dict(full_factors),raw_table_counts=dict(raw_counts),raw_program_entries_by_stage=dict(raw_stage),raw_unlinked_entries_by_stage=dict(raw_unlinked),orphan_projection_relation_counts=dict(relations),removed_public_engine_bit_counts=dict(delta_counts),projected_vertex_identity_counts=dict(identity),projected_candidate_states=dict(projection),projected_candidate_counts=dict(witness_counts),candidate_scope=dict(candidate_scopes),original_fragment_identity_proven=False,original_runtime_keyword_route_verified=False)

class Controls(unittest.TestCase):
    def test_public_categories(self):
        self.assertEqual(category("VERTEXLIGHT_ON"),"VERTEXLIGHT_ON")
        self.assertEqual(category("PRIVATE_TEST"),"other_private_keyword")
    def test_distinct_candidates(self):
        a=frozenset(["VERTEXLIGHT_ON"]);b=frozenset()
        c=structure.relation_census([a,b])
        self.assertEqual(c["independent_binary_dimension"],1)

def main():
    ap=argparse.ArgumentParser()
    for k in ("zip2","private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_EXPANDED_SHADER_ORPHAN_CANDIDATE_CENSUS",phase="start",original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False,original_runtime_keyword_route_verified=False)
    try:
        with (a.private/"shader-orphan-census-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("prior_graph","prior_compiler","prior_actual_relations","source_program_table","raw_inventory_missing_reference","orphan_scope","orphan_partition","public_keyword_partition","instance","source_scope","source_material","source_shader","shader_importer","source_route_scope","material_importer","material_document","material_scope","material_partition","pass_partition","route_partition","source_hash"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("GT_EXPANDED_SHADER_ORPHAN_CANDIDATES "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
