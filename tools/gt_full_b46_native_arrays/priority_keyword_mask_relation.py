"""Source-only priority keyword relation and five-public-bit collision census.
No inferred original runtime route or published private keyword names.
"""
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
from tools.gt_full_b46_native_arrays import direct_array_keyword_structure as structure
from tools.gt_full_b46_native_arrays import direct_array_orphan_candidate as orphan

def relation(saved,row):
    u={x["name"] for x in row["keyword_universe"]}
    paired=[frozenset(x["enabled"]) for x in row["routes"]]
    orphan=[frozenset(x) for x in row["unmatched_vertex_keywords"]]
    sets=paired+orphan
    need(len(set(sets))==len(sets) and all(s<=u for s in sets),"route_partition")
    if saved is None:return "saved_keywords_unproved", "compatibility_unproved", 0,0
    key=saved&u
    pe=key in paired;oe=key in orphan
    pc=sum(key<=x for x in paired);oc=sum(key<=x for x in orphan)
    exact="exact_paired" if pe else "exact_unpaired" if oe else "no_exact"
    status=("none" if pc+oc==0 else "unique_paired" if pc==1 and oc==0 else
            "unique_unpaired" if pc==0 and oc==1 else
            "multiple_paired_only" if pc>1 and oc==0 else
            "multiple_unpaired_only" if pc==0 else "multiple_mixed")
    return exact,status,pc,oc

def classify_source_export(src,exp):
    sm,sv,si=material_keywords(src);em,ev,ei=material_keywords(exp)
    if sv is None or ev is None:return "unproved",0,0,0,0
    return ("exact" if (sv,si)==(ev,ei) else "drift",
            len(sv-ev),len(ev-sv),len(si-ei),len(ei-si))

# The bit order is identical to the independently measured authored canary.
FIVE=("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON")
FIVE_SET=frozenset(FIVE)

def mask(key):
    return sum(1<<i for i,n in enumerate(FIVE) if n in key)

def classify_masks(paired,projected,canary_masks):
    rows=paired+projected
    need(bool(paired) and len(set(rows))==len(rows),"mask_relation_population")
    groups=defaultdict(Counter)
    for tag,keys in (("paired",paired),("projected_candidate",projected)):
        for k in keys:groups[mask(k)][tag]+=1
    counts=Counter()
    for m,g in groups.items():
        p=g["paired"];o=g["projected_candidate"];total=p+o
        counts["distinct_five_bit_masks"]+=1
        counts["singleton_masks" if total==1 else "collision_masks"]+=1
        counts["routes_in_collision_masks"]+=total if total>1 else 0
        counts["mixed_exact_projected_masks"]+=int(p>0 and o>0)
        counts["paired_routes_with_canary_mask" if m in canary_masks else "paired_routes_without_canary_mask"]+=p
        counts["projected_routes_with_canary_mask" if m in canary_masks else "projected_routes_without_canary_mask"]+=o
    need(sum(sum(g.values()) for g in groups.values())==len(rows),"mask_relation_partition")
    return dict(counts),[dict(mask=m,paired=groups[m]["paired"],projected_candidate=groups[m]["projected_candidate"],synthetic_canary_mask_observed=m in canary_masks) for m in sorted(groups)]

def saved_relation(saved,row,canary_masks):
    exact,status,pc,oc=relation(saved,row)
    if saved is None:return exact,status,0,0,0,0
    u={x["name"] for x in row["keyword_universe"]}
    key=saved&u
    paired=[frozenset(x["enabled"]) for x in row["routes"] if key<=frozenset(x["enabled"])]
    projected=[frozenset(x) for x in row["unmatched_vertex_keywords"] if key<=frozenset(x)]
    need(len(paired)==pc and len(projected)==oc,"saved_relation_partition")
    masks={mask(x) for x in paired+projected}
    return exact,status,pc,oc,len(masks),len(masks&canary_masks)

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"prior_graph")
    q=json.loads((BASE/"flagged-priority-shader-unity-modules-actual-47497802312.json").read_text())
    r=json.loads((BASE/"flagged-remaining-shader-unity-modules-actual-47499501767.json").read_text())
    need(q["actual_run"]==47497802312 and q["observed"]["all_33_exact_source_pair_unity_interfaces_verified"] is True and r["actual_run"]==47499501767 and r["observed"]["all_185_exact_source_pair_unity_interfaces_verified"] is True,"prior_compiler")
    expanded=json.loads((BASE/"expanded-projected-shader-unity-modules-actual-47505463815.json").read_text())
    joint=json.loads((BASE/"joint-priority-shader-native-material-actual-47506514615.json").read_text())
    canary=json.loads((BASE/"engine-keyword-routing-canary-actual-47506514665.json").read_text())
    prev=json.loads((BASE/"expanded-material-keyword-route-census-actual-47502902527.json").read_text())
    projected=json.loads((BASE/"expanded-shader-orphan-candidate-census-actual-47503816473.json").read_text())
    need(expanded["actual_run"]==47505463815 and expanded["observed"]["all_eight_complete_candidate_wrappers_verified"] is True and expanded["observed"]["source_scope"]["routes"]==270,"prior_expanded")
    need(joint["actual_run"]==47506514615 and joint["observed"]["joint_import_and_compiler_verified"] is True and joint["observed"]["joint_material_count"]==3 and joint["observed"]["joint_renderer_slot_weight"]==5883,"prior_joint")
    need(canary["actual_run"]==47506514665 and canary["observed"]["source_free"] is True and canary["observed"]["engine_pragma_compile_counts"]["exact_compiler_route"]==10,"prior_canary")
    need(prev["actual_run"]==47502902527 and prev["observed"]["source_material_scope"]["materials"]==53 and prev["observed"]["details"]["saved_valid_keywords"]==0,"prior_saved")
    need(projected["actual_run"]==47503816473 and projected["observed"]["projected_candidate_states"]=={"exact_binary_location_pair_verified":52} and projected["observed"]["original_fragment_identity_proven"] is False,"prior_projection")
    canary_masks={r["requestedMask"] for r in canary["observed"]["authored_compiler_rows"] if r["pass"]==2 and r["markerExact"] and r["compileSuccess"] and r["nonemptyBinary"] and not r["errors"] and not r["exception"]}
    need(canary_masks=={0,1,3,5,7,9,11,17,19,21},"prior_canary_masks")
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
    routes={};shader_names={};scope=Counter();flags=Counter();priority_raw={}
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
        if shader_weights[k]==5883:priority_raw[k]=(parsed,rows,codes,pairs,exact)
        scope.update(shaders=1,passes=len(packet),paired=len(pairs),unpaired=len(orphans),stages=len(rows),renderer_slots=shader_weights[k])
        flags.update(x["serialized_flag"] for row in packet for x in row["keyword_universe"])
    need(scope=={"shaders":8,"passes":29,"paired":218,"unpaired":52,"stages":488,"renderer_slots":9090},"source_route_scope")
    out["phase"]="priority_exact_route_population"
    need(len(priority_raw)==1,"priority_identity")
    sk=next(iter(priority_raw))
    need(shader_weights[sk]==max(shader_weights[k] for k in routes)==5883,"priority_rank")
    parsed,rows,codes,pairs,exact=priority_raw[sk]
    packet=routes[sk]
    used={r for pair in pairs for r in pair}
    missing=[r for r in rows if r not in used]
    need(len(packet)==4 and len(rows)==74 and len(pairs)==33 and len(missing)==8 and all(r[2]==1 for r in missing),"priority_population")
    meta=lambda r:json.loads(rows[r][0])
    candidate_counts=Counter()
    for o in missing:
        state,v,f,bit=orphan.project(o,exact[o[:2]],meta,parsed["m_KeywordNames"])
        need(state=="vertexlight_projection_candidate" and bit=="VERTEXLIGHT_ON" and orphan.verify_varyings(codes[rows[o][2]],codes[rows[f][2]])>=0,"priority_projection")
        candidate_counts[o[:2]]+=1
    report=[];all_masks=Counter();all_factors=Counter();exact_factors=Counter()
    for ordinal,row in enumerate(packet):
        coord=(row["subshader"],row["pass"])
        paired=[frozenset(x["enabled"]) for x in row["routes"]]
        projected=[frozenset(x) for x in row["unmatched_vertex_keywords"]]
        need(len(exact[coord])==len(paired) and candidate_counts[coord]==len(projected),"priority_pass_partition")
        universe={x["name"] for x in row["keyword_universe"]}
        counts,maskrows=classify_masks(paired,projected,canary_masks)
        full=structure.relation_census(paired+projected);pair=structure.relation_census(paired)
        all_masks.update(counts);all_factors.update(full);exact_factors.update(pair)
        report.append(dict(pass_ordinal=ordinal,paired_routes=len(paired),projected_candidates=len(projected),five_bit_keyword_count=len(universe&FIVE_SET),other_public_engine_keyword_count=len((universe&orphan.PUBLIC_ENGINE_BITS)-FIVE_SET),private_or_unclassified_keyword_count=len(universe-orphan.PUBLIC_ENGINE_BITS),paired_relation_factors=dict(pair),full_vertex_relation_factors=dict(full),mask_counts=counts,public_mask_groups=maskrows))
    need(sum(r["paired_routes"] for r in report)==33 and sum(r["projected_candidates"] for r in report)==8,"priority_pass_partition")
    out["phase"]="priority_saved_material_relations"
    members=[k for k in mats if bindings[k]==sk]
    need(len(members)==3 and sum(weights[k] for k in members)==5883,"priority_material_scope")
    source_export=Counter();saved_stats=Counter();relations=Counter();weighted=Counter()
    for k in members:
        t=materials[k];mode,saved,invalid=material_keywords(t)
        need(saved is not None and k in maps and k not in bad and k not in aliases,"priority_saved_material")
        g,fid=maps[k];path,meta_text=paths[g]
        need(fid==2100000 and path.suffix.lower()==".mat" and meta_text.count("\nNativeFormatImporter:")==1,"priority_saved_material_importer")
        doc=strict_mapping(probe.document(path,fid,21))
        need(set(doc)=={"Material"},"priority_saved_material_document")
        estate,*drift=classify_source_export(t,doc["Material"])
        source_export[estate]+=1
        need(estate=="exact" and not any(drift),"priority_saved_keyword_drift")
        saved_stats.update(valid=len(saved),invalid=len(invalid),valid_five_bit=len(saved&FIVE_SET),valid_other_public=len((saved&orphan.PUBLIC_ENGINE_BITS)-FIVE_SET),valid_private_or_unclassified=len(saved-orphan.PUBLIC_ENGINE_BITS))
        for row in packet:
            x,y,pc,oc,nm,nc=saved_relation(saved,row,canary_masks)
            relations[x+"__"+y]+=1;weighted[x+"__"+y]+=weights[k]
            saved_stats.update(compatible_paired_candidates=pc,compatible_projected_candidates=oc,compatible_distinct_masks=nm,compatible_canary_masks=nc,material_passes_with_one_mask=int(nm==1),material_passes_with_multiple_masks=int(nm>1),material_passes_without_mask=int(nm==0))
    need(sum(relations.values())==12 and sum(weighted.values())==23532 and source_export=={"exact":3},"priority_material_partition")
    out["phase"]="source_rehash"
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"source_hash")
    out.update(status="OBSERVED_PRIORITY_ORIGINAL_KEYWORD_MASK_RELATION",phase="complete",source_unchanged=True,source_scope=dict(shaders=1,passes=4,paired_routes=33,projected_candidates=8,materials=3,renderer_slots=5883),pass_reports=report,aggregate_mask_counts=dict(all_masks),paired_relation_factors=dict(exact_factors),full_vertex_relation_factors=dict(all_factors),source_export_saved_keyword_states=dict(source_export),saved_keyword_counts=dict(saved_stats),material_pass_relation_states=dict(relations),weighted_material_pass_relation_states=dict(weighted),five_bit_order=list(FIVE),synthetic_canary_masks=sorted(canary_masks),projection_is_candidate_only=True,canary_mask_overlap_is_not_original_compiler_route=True)

class Controls(unittest.TestCase):
    def test_collision_with_private_bits(self):
        c,g=classify_masks([frozenset(),frozenset({"PRIVATE_A"})],[frozenset({"VERTEXLIGHT_ON"})],{0})
        self.assertEqual(c["collision_masks"],1)
        self.assertEqual(c["routes_in_collision_masks"],2)
        self.assertEqual(c["paired_routes_with_canary_mask"],2)
        self.assertEqual(c["projected_routes_without_canary_mask"],1)
    def test_mixed_public_mask(self):
        c,g=classify_masks([frozenset({"DIRECTIONAL"})],[frozenset({"DIRECTIONAL","PRIVATE_A"})],{1})
        self.assertEqual(c["mixed_exact_projected_masks"],1)
        self.assertEqual(g,[dict(mask=1,paired=1,projected_candidate=1,synthetic_canary_mask_observed=True)])
    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,"mask_relation_population"):
            classify_masks([frozenset()],[frozenset()],{0})
    def test_bit_order(self):
        self.assertEqual([mask({x}) for x in FIVE],[1,2,4,8,16])
    def test_missing_saved_not_disabled(self):
        row=dict(keyword_universe=[dict(name=x) for x in ("DIRECTIONAL","VERTEXLIGHT_ON")],routes=[dict(enabled=[]),dict(enabled=["DIRECTIONAL"])],unmatched_vertex_keywords=[["DIRECTIONAL","VERTEXLIGHT_ON"]])
        self.assertEqual(saved_relation(frozenset(),row,{0,1}),("exact_paired","multiple_mixed",2,1,3,2))
        self.assertEqual(saved_relation(None,row,{0,1})[:2],("saved_keywords_unproved","compatibility_unproved"))

def main():
    ap=argparse.ArgumentParser()
    for k in ("zip2","private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_PRIORITY_ORIGINAL_KEYWORD_MASK_RELATION",phase="start",original_identifiers_exported=False,original_payload_exported=False,original_fragment_identity_proven=False,original_runtime_keyword_route_verified=False,original_compiler_route_verified=False,unity=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"priority-keyword-mask-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("prior_graph","prior_compiler","prior_expanded","prior_joint","prior_canary","prior_saved","prior_projection","prior_canary_masks","instance","source_scope","source_material","source_shader","shader_importer","source_route_scope","priority_identity","priority_rank","priority_population","priority_projection","priority_pass_partition","priority_material_scope","priority_saved_material","priority_saved_material_importer","priority_saved_material_document","priority_saved_keyword_drift","priority_material_partition","mask_relation_population","mask_relation_partition","saved_relation_partition","source_hash"):
            out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("GT_PRIORITY_KEYWORD_MASK_RELATION "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
