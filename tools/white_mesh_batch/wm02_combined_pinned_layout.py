"""WM02 private paired HLSL composition and original envelope admission.
Reproduce strict per-occurrence source bindings. Preserve exact original
paired programs and pinned interstage locations; no orphan routing, Unity
import, actual runtime selection or production installation.
"""
import argparse,json,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from scripts.gt_original_921_keyword_routes import shaderlab_layout
from scripts.t3_particle108_source_propstate import serialize_properties
from scripts.w1_depth_shaderlab import render_state,tags,quoted
from scripts.w1_recover_depth_passes import variant_key
from tools.white_mesh_batch import wm02_parameter_pinned_interface as prior
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose
from tools.white_mesh_batch import wm01_direct_multi_pinned_varyings as pinned
from tools.white_mesh_batch import wm01_direct_multi_route_layout as routes
from tools.white_mesh_batch import wm01_direct_multi_state_layout as state
pre=prior.pre;tx=prior.tx;need=prior.need;load=prior.load
STATUS="OBSERVED_WM02_COMBINED_PINNED_PAIRS_AND_SOURCE_LAYOUT"

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48293957752.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48293957752,148268344957,"2cf814435f58cd4245a5d2e5e1fcf6b94f7acfef","success",4,17))
    need(p["cleanup_success"] and q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["wm02_all_parameter_bindings_and_paired_interfaces_exact"] and q["wm02_pinned_original_interstage_location_all_exact"])
    need((q["wm02_source_occurrence_count"],q["wm02_parameter_blobs_decoded"],q["wm02_unpaired_vertex_pinned_valid"])==(70,42,8))
    need(q["wm02_named_stage_census"]["counts"]==dict(accepted=70,named_cb_offsets_exact=70,observed=70,parameter_decoded=70,resource_binding_exact=70,vertex_semantics_exact=39))
    need(q["wm02_named_pair_census"]["counts"]==dict(accepted=31,bound_stages_admitted=31,observed=31,original_signature_exact=31,vulkan_locations_exact=31))
    return q

def composition_counts(rows):
    fields=pinned.FIELDS
    def count(x):
        return dict(observed=len(x),**{k:sum(r.get(k) is True for r in x) for k in fields},exact_interstage=sum(pinned.exact_interstage(r) for r in x))
    need(len(rows)==31 and [sum(x["pass_ordinal"]==i for x in rows) for i in range(4)]==[8,13,8,2])
    return dict(total=count(rows),per_pass=[count([x for x in rows if x["pass_ordinal"]==i]) for i in range(4)],
                failure_counts=dict(Counter(x.get("failure_phase","unknown")+":"+x.get("failure_reason","unknown") for x in rows if not x["accepted"])))

def envelope(parsed):
    props=parsed["m_PropInfo"]["m_Props"];subs=parsed["m_SubShaders"]
    need(0<len(props)<=128 and len(subs)==1 and len(subs[0]["m_Passes"])==4)
    passes=[dict(subshader=0,pass_=pi,original_state=p["m_State"]) for pi,p in enumerate(subs[0]["m_Passes"])]
    for p in passes:p["pass"]=p.pop("pass_")
    result={}
    for name,opts in state.PROFILES.items():
        errors=Counter();count=0
        for prop in props:
            try:
                _,s=serialize_properties(dict(parsed,m_PropInfo=dict(parsed["m_PropInfo"],m_Props=[prop])),allow_hidden_and_toggle=True,**opts)
                need(s["original_authored_property_count"]==1);count+=1
            except Exception as e:errors[state.safe_error(e)]+=1
        row=dict(properties_admitted=count,property_failures=dict(errors),full_table_exact=False,full_layout_exact=False)
        try:
            text,s=serialize_properties(parsed,allow_hidden_and_toggle=True,**opts);need(bool(text) and s["original_authored_property_count"]==len(props))
            row["full_table_exact"]=True
        except Exception as e:row["full_table_failure"]=state.safe_error(e)
        try:
            text,s=shaderlab_layout(parsed,passes,expected_property_count=len(props),**opts)
            need(bool(text) and s["original_authored_property_count"]==len(props) and s["original_render_states_serialized"]==4)
            row["full_layout_exact"]=True
        except Exception as e:row["full_layout_failure"]=state.safe_error(e)
        result[name]=row
    states=[]
    for p in passes:
        try:need(bool(render_state(p["original_state"],allow_selective_color_mask=True)));states.append(dict(exact=True))
        except Exception as e:states.append(dict(exact=False,reason=state.safe_error(e)))
    header=False
    try:
        quoted(parsed["m_Name"])
        for sub in subs:tags(sub["m_Tags"])
        for f in ("m_FallbackName","m_CustomEditorName"):
            if parsed.get(f):quoted(parsed[f])
        header=True
    except Exception:pass
    return dict(property_count=len(props),pass_count=4,profiles=result,pass_states=states,header_exact=header,
                flag_type_counts=dict(Counter(str(p["m_Flags"])+":"+str(p["m_Type"]) for p in props)),
                attribute_count_histogram=dict(Counter(str(len(p["m_Attributes"])) for p in props)))

def route_classification(parsed,pairs,orphans,pt,ot,results,temp):
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    need(len(names)==len(flags)==len(set(names)) and len(names)<=256)
    per=[dict(pairs=[],orphans=[]) for _ in range(4)]
    def key(v):
        return routes.keyword_key((v["player_bucket"],variant_key(v["original_variant_metadata"])),len(names))
    for p,(pi,v,f) in zip(pairs,pt,strict=True):
        need(p["pass"]==pi and key(p["vs"])==key(p["fs"]))
        per[pi]["pairs"].append((key(p["vs"]),routes.bound_fingerprint(temp,results[v])+routes.bound_fingerprint(temp,results[f])))
    for p,n in zip(orphans,ot,strict=True):
        need(p["stage"]==1 and p["pass"]==results[n]["pass_ordinal"])
        per[p["pass"]]["orphans"].append(key(p["variant"]))
    rows=[routes.classify(x["pairs"],x["orphans"],[]) for x in per]
    need(sum(x["pairs_observed"] for x in rows)==31 and sum(x["orphan_vs_observed"] for x in rows)==8)
    return dict(keyword_registry_count=len(names),per_pass=rows,totals={k:sum(x[k] for x in rows) for k in rows[0]})

def observe_composition(parsed,pairs,orphans,tasks,pt,ot,results,dirs,temp,root,o):
    h=history();need(len(pairs)==len(pt)==31 and len(orphans)==len(ot)==8 and len(tasks)==len(results)==70)
    need(all(o[k]==h[k] for k in ("wm02_named_stage_census","wm02_named_pair_census","wm02_named_stage_totals","wm02_parameter_blobs_decoded","wm02_pinned_original_interstage_location_counts")))
    o["phase"]="wm02_original_property_and_render_state_envelope"
    o["wm02_source_layout"]=envelope(parsed)
    o["phase"]="wm02_source_keyword_set_collision_classification"
    try:
        o["wm02_source_route_classification"]=route_classification(parsed,pairs,orphans,pt,ot,results,temp)
        o["wm02_source_route_classification_complete"]=True
    except Exception as e:
        o.update(wm02_source_route_classification_complete=False,wm02_source_route_classification_failure=binding_safe(e))
    o["phase"]="wm02_combined_original_pinned_pairs"
    target=root/"combined";target.mkdir(mode=0o700)
    work=[]
    for i,(pi,v,f) in enumerate(pt):
        work.append((i,(pi,tasks[v][4],tasks[f][4],results[v],results[f])))
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda task:compose.combined_pair(task,dirs,temp,target,pinned_varyings=True),work))
    c=composition_counts(rows);o["wm02_combined_pinned_pair_census"]=c
    o.update(wm02_combined_pairs_all_exact_interstage=c["total"]["exact_interstage"]==31,
             wm02_combined_pairs_all_resource_names_types_exact=c["total"]["vertex_resource_names_types_exact"]==c["total"]["fragment_resource_names_types_exact"]==31,
             wm02_combined_pairs_all_location_shapes_exact=all(c["total"][k]==31 for k in ("vertex_inputs_locations_exact","vertex_outputs_locations_exact","fragment_inputs_locations_exact","fragment_outputs_locations_exact")),
             wm02_pinned_offline_composition_only=True,wm02_unity_shaderlab_import_verified=False,wm02_engine_route_selection_verified=False,
             wm02_orphan_fragment_synthesized=0,wm02_composition_measurement_complete=True)

def binding_safe(e):
    return str(e) if str(e) in {"multi_route_layout_keyword","multi_route_layout_bound_stage"} else type(e).__name__

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={};base_extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return pre.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:prior.observe(a,*xs,extra,composition_hook=observe_composition))
        captured.update(pre.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_composition_measurement_complete"] and extra["wm02_all_parameter_bindings_and_paired_interfaces_exact"])
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_COMBINED_PINNED_SOURCE_LAYOUT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_count_and_interface_failure(self):
        rows=[]
        for i,n in enumerate((8,13,8,2)):
            for j in range(n):
                r=dict(pass_ordinal=i,**{k:True for k in pinned.FIELDS})
                if i==2 and j==0:r["fragment_inputs_locations_exact"]=False
                rows.append(r)
        q=composition_counts(rows)
        self.assertEqual(q["total"]["accepted"],31)
        self.assertEqual(q["total"]["exact_interstage"],30)
        with self.assertRaises(ValueError):composition_counts(rows[:-1])
    def test_keyword_collision_not_admitted(self):
        q=routes.classify([((0,),("one",)),((0,),("other",)),((1,),("same",))],[(1,),(2,)],[])
        self.assertEqual((q["conflicting_pair_sets"],q["paired_sets_with_orphans"],q["orphan_only_sets"],q["unambiguous_singleton_sets"]),(1,1,1,0))
    def test_safe_error_not_raw(self):
        self.assertEqual(binding_safe(ValueError("/private/source")),"ValueError")

if __name__=="__main__":raise SystemExit(main())
