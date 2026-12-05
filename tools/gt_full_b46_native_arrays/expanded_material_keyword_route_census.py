"""Count-only original source material keyword-to-pass relation census.

An exact serialized keyword set is not a runtime route observation. Missing
material keywords cannot be assumed disabled at draw time. Never infer absent
fragment stages or publish names, hashes, source program bytes or asset paths.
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

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"prior_graph")
    q=json.loads((BASE/"flagged-priority-shader-unity-modules-actual-47497802312.json").read_text())
    r=json.loads((BASE/"flagged-remaining-shader-unity-modules-actual-47499501767.json").read_text())
    need(q["actual_run"]==47497802312 and q["observed"]["all_33_exact_source_pair_unity_interfaces_verified"] is True and r["actual_run"]==47499501767 and r["observed"]["all_185_exact_source_pair_unity_interfaces_verified"] is True,"prior_compiler")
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
    routes={};shader_names={};scope=Counter();flags=Counter()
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
        scope.update(shaders=1,passes=len(packet),paired=len(pairs),unpaired=len(orphans),stages=len(rows),renderer_slots=shader_weights[k])
        flags.update(x["serialized_flag"] for row in packet for x in row["keyword_universe"])
    need(scope=={"shaders":8,"passes":29,"paired":218,"unpaired":52,"stages":488,"renderer_slots":9090},"source_route_scope")
    out["phase"]="material_keyword_relations"
    source_modes=Counter();source_scope=Counter();source_export=Counter();source_export_weighted=Counter()
    exact=Counter();compat=Counter();weighted_exact=Counter();weighted_compat=Counter()
    joint=Counter();weighted_joint=Counter();details=Counter();material_coverage=Counter();weighted_coverage=Counter();shader_partition=Counter()
    for k,t in materials.items():
        sk=bindings[k];weight=weights[k]
        if sk not in routes:
            shader_partition["outside_eight_materials"]+=1;shader_partition["outside_eight_slots"]+=weight;continue
        source_scope.update(materials=1,renderer_slots=weight)
        packet=routes[sk];mode,saved,invalid=material_keywords(t);source_modes[mode]+=1
        details["saved_valid_keywords"]+=len(saved or ());details["saved_invalid_keywords"]+=len(invalid)
        if saved is not None:details["saved_valid_outside_shader_universe"]+=len(saved-shader_names[sk])
        estate="non_native_or_missing";drift=(0,0,0,0)
        if k in maps and k not in bad and k not in aliases:
            g,fid=maps[k];path,meta=paths[g]
            need(fid==2100000 and path.suffix.lower()==".mat" and meta.count("\nNativeFormatImporter:")==1,"material_importer")
            try:
                doc=strict_mapping(probe.document(path,fid,21));need(set(doc)=={"Material"},"material_document")
                estate,*drift=classify_source_export(t,doc["Material"])
            except (ValueError,KeyError,TypeError,OverflowError):estate="unproved"
        source_export[estate]+=1;source_export_weighted[estate]+=weight
        for name,n in zip(("export_valid_missing","export_valid_extra","export_invalid_missing","export_invalid_extra"),drift,strict=True):details[name]+=n
        local=[]
        for row in packet:
            x,y,pc,oc=relation(saved,row);local.append((x,y))
            exact[x]+=1;compat[y]+=1;weighted_exact[x]+=weight;weighted_compat[y]+=weight
            label=x+"__"+y;joint[label]+=1;weighted_joint[label]+=weight
            details["compatible_pair_candidates"]+=pc;details["compatible_unpaired_candidates"]+=oc
            details["weighted_compatible_pair_candidates"]+=pc*weight;details["weighted_compatible_unpaired_candidates"]+=oc*weight
            if saved is not None:
                details["passes_with_saved_keywords_outside_pass"]+=int(bool(saved-{x["name"] for x in row["keyword_universe"]}))
        if all(x=="exact_paired" for x,y in local):coverage="all_passes_exact_saved_pair"
        elif any(x=="saved_keywords_unproved" for x,y in local):coverage="saved_keywords_unproved"
        elif any(x=="exact_unpaired" for x,y in local):coverage="at_least_one_exact_unpaired"
        else:coverage="at_least_one_no_exact_saved_set"
        material_coverage[coverage]+=1;weighted_coverage[coverage]+=weight
        if all(y=="unique_paired" for x,y in local):details["materials_all_passes_unique_compatible_pair"]+=1;details["slots_all_passes_unique_compatible_pair"]+=weight
    need(source_scope["materials"]==53 and source_scope["renderer_slots"]==9090,"material_scope")
    need(source_scope["materials"]+shader_partition["outside_eight_materials"]==203 and source_scope["renderer_slots"]+shader_partition["outside_eight_slots"]==17268,"material_partition")
    need(sum(source_modes.values())==sum(source_export.values())==sum(material_coverage.values())==53 and sum(source_export_weighted.values())==sum(weighted_coverage.values())==9090,"material_partition")
    material_passes=sum(len(routes[bindings[k]]) for k in mats if bindings[k] in routes)
    weighted_passes=sum(len(routes[bindings[k]])*weights[k] for k in mats if bindings[k] in routes)
    need(sum(exact.values())==sum(compat.values())==sum(joint.values())==material_passes and sum(weighted_exact.values())==sum(weighted_compat.values())==sum(weighted_joint.values())==weighted_passes,"pass_partition")
    out["phase"]="source_rehash"
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"source_hash")
    out.update(status="OBSERVED_EXPANDED_MATERIAL_KEYWORD_ROUTE_CENSUS",phase="complete",source_unchanged=True,source_shader_scope=dict(scope),source_material_scope=dict(source_scope),outside_eight_scope=dict(shader_partition),source_saved_keyword_modes=dict(source_modes),source_export_keyword_states=dict(source_export),source_export_keyword_renderer_slots=dict(source_export_weighted),serialized_flag_population=dict(flags),material_passes=material_passes,renderer_slot_pass_occurrences=weighted_passes,exact_saved_set_states=dict(exact),compatible_superset_states=dict(compat),exact_saved_set_weighted=dict(weighted_exact),compatible_superset_weighted=dict(weighted_compat),joint_states=dict(joint),joint_weighted=dict(weighted_joint),material_coverage=dict(material_coverage),weighted_material_coverage=dict(weighted_coverage),details=dict(details),original_runtime_keyword_route_verified=False)

class Controls(unittest.TestCase):
    def packet(self):
        return dict(keyword_universe=[{"name":x,"serialized_flag":0} for x in ["A","B","C"]],routes=[{"enabled":["A"]},{"enabled":["A","B"]}],unmatched_vertex_keywords=[["A","C"]])
    def test_exact_not_unique(self):
        self.assertEqual(relation(frozenset(["A"]),self.packet()),("exact_paired","multiple_mixed",2,1))
    def test_unique(self):
        self.assertEqual(relation(frozenset(["B"]),self.packet()),("no_exact","unique_paired",1,0))
    def test_orphan(self):
        self.assertEqual(relation(frozenset(["A","C"]),self.packet()),("exact_unpaired","unique_unpaired",0,1))
    def test_absent_and_extra(self):
        self.assertEqual(relation(None,self.packet())[:2],("saved_keywords_unproved","compatibility_unproved"))
        self.assertEqual(relation(frozenset(["A","UNRELATED"]),self.packet()),("exact_paired","multiple_mixed",2,1))
    def test_keyword_drift(self):
        self.assertEqual(classify_source_export({"m_ValidKeywords":["A"],"m_InvalidKeywords":["B"]},{"m_ValidKeywords":["A"],"m_InvalidKeywords":["B","C"]}),("drift",0,0,0,1))

def main():
    ap=argparse.ArgumentParser()
    for k in ("zip2","private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_EXPANDED_MATERIAL_KEYWORD_ROUTE_CENSUS",phase="start",original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False,original_runtime_keyword_route_verified=False)
    try:
        with (a.private/"material-keyword-census-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("prior_graph","prior_compiler","instance","source_scope","source_material","source_shader","shader_importer","source_route_scope","material_importer","material_document","material_scope","material_partition","pass_partition","route_partition","source_hash"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("GT_EXPANDED_MATERIAL_KEYWORD_ROUTES "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
