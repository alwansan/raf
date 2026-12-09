"""Revisit the four historically blocked high-use source materials.

Acquire only providers required by the authenticated four-material scope,
using subsets of the previously successful capped acquisition batches.
One fresh export, source-identity joins and bounded top-pixel gates, then
inspect up to three real single-slot scene graphs per admitted material.
No shader install, scene mutation, candidate build, or Android runtime.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_combined_provider_export_contrast as combined
from tools.white_mesh_batch import wm01_pixel_exact_cohort_scene_readiness as ready

single=combined.single;audit=combined.audit;pre=audit.pre;tx=single.tx;need=single.need;load=single.load
STATUS="OBSERVED_WM01_HIGH_USE_RESTORED_SCENE_READINESS"

def history():
    combined.history();ready.history()
    p=load(Path("clients/WHITE_MESH/actual-48201022030.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48201022030,147953063254,"3a2065c54ed9112b86c79040221e425aed4cb8e2","success",75,16))
    need(q["status"]==combined.STATUS and q["source_rehash_gate_passed"] and q["contrast_combined_all_targets_present"] and q["contrast_combined_all_materials_closed"])
    need((q["contrast_selected_provider_count"],q["contrast_provider_bytes"],q["contrast_added_provider_after_png_importer"],q["contrast_present_control_after_png_importer"],q["contrast_material_physical_closure"],q["contrast_material_closed_source_slots"],q["contrast_cross_batch_pixel_materials_exact"])==(8,3928964048,886,141,356,31991,2))
    need(q["contrast_material_installation_admitted"] is q["game_runtime"] is False)

def provider_subset(rows,refs,states,physical,groups,records):
    keys=set().union(*(refs[k] for k in rows))
    need(bool(keys) and all(physical[k]=="no_registered_guid" and states[k][0]=="stream_not_in_export_input" for k in keys))
    providers={states[k][1] for k in keys}
    batches=[set(g)&providers for g in groups];batches=[g for g in batches if g]
    need(set().union(*batches)==providers and len(providers)==sum(map(len,batches)))
    need(all(0<sum(records["Raft_Data/"+n][1] for n in g)<=audit.MAX_PROVIDER for g in batches))
    targets={k for k,v in states.items() if v[0]=="stream_not_in_export_input" and v[1] in providers}
    need(keys<=targets)
    return batches,targets

def focus(choices,first,first_rows,first_targets,refs,slots,states,physical,records):
    rows={k for _,k in choices}
    need(len(rows)==len(choices)==4 and sum(slots[k] for k in rows)==12263 and sum(len(refs[k]) for k in rows)==14)
    groups,_,_,_=combined.choose(first,first_rows,first_targets,refs,slots,states,physical,records)
    batches,targets=provider_subset(rows,refs,states,physical,groups,records)
    return batches,rows,targets

def inspect_scenes(choices,hits,source,project,w,b,t,key,matptr,complete,refs,slots,tested,o,*,ready_hook=None):
    chosen={mk for _,mk in choices}
    need(len(chosen)==4 and complete<=chosen)
    eligible={mk for mk in complete if all(tested.get(k) in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k in refs[mk])}
    rows=defaultdict(list)
    for rk,(cls,indices) in sorted(hits.items()):
        if cls!="MeshRenderer":continue
        by_material=defaultdict(list)
        for i,mk in indices:
            if mk in eligible:by_material[mk].append(i)
        for mk,ii in by_material.items():rows[mk].append(((23,*rk),ii))
    rt,_=tx.prior.trace_targets(t,{rk for v in rows.values() for rk,_ in v})
    rev=defaultdict(set)
    for r in t["objects"]:
        try:
            sk=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            ptr=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[ptr].add(sk)
        except Exception:continue
    rt={k:v for k,v in rt.items() if rev[v]=={k}}
    ix=tx.resources.file_index(project,{p[0] for p in rt.values()})
    out=Counter(high_use_materials_considered=4,high_use_source_slots=sum(slots[k] for k in chosen),high_use_pixel_exact_materials=len(eligible))
    old_stream=source.stream;source.stream=lambda n:ready.scope.staged_stream(source,n)
    try:
        for i,(group,mk) in enumerate(choices):
            out[f"high_use_sample{i}_source_slots"]=slots[mk]
            out[f"high_use_sample{i}_pixel_exact"]=int(mk in eligible)
            if mk not in eligible:out["high_use_materials_not_pixel_admitted"]+=1;continue
            selected=pre.prior.select_renderers(rows[mk],rt,ix,source)
            out["high_use_scene_candidates"]+=len(selected)
            out[f"high_use_sample{i}_scene_candidates"]=len(selected)
            if not selected:out["high_use_materials_no_candidate"]+=1;continue
            outcomes=[]
            def packet(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptrs,k,project):
                state="classification_unproved"
                try:state=ready.hierarchy_state(ready.hierarchy.classify(orig,h,c))
                except Exception:pass
                alias_ok=all(len(rev[p])==1 and next(iter(rev[p]))[0]==cls for p,cls in ((rr,23),(ff,33),(mm,43)))
                good=ready.packet_ready(q,state) and alias_ok and len(matptrs)==1 and matptrs.get(k)==matptr[mk] and k==mk
                outcomes.append((state,good,alias_ok))
                if good and ready_hook is not None:ready_hook(i,mk,(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptrs))
            try:
                q=ready.scope.renderer_scope(source,t,mk,project,selected,{rk:rt[rk] for rk,_ in selected},matptr[mk],w,b,packet_hook=packet,expected_count=len(selected))
                m=q["fifth_material"]
                need(len(q["renderer_rows"])==len(selected) and len(outcomes)<=len(selected) and m["material_saved_values_and_texture_edges_exact"] and m["texture_top_exact"]==m["distinct_nonnull_textures"])
            except Exception:
                out["high_use_materials_graph_unproved"]+=1;out["high_use_graph_unproved_candidates"]+=len(selected);source.cache.clear();continue
            out["high_use_materials_graph_inspected"]+=1
            out["high_use_graph_inspected_candidates"]+=len(selected)
            out["high_use_mesh_missing_provider_memberships"]+=q["mesh_missing_provider_count"]
            for f in ("original_renderer_filter_mesh_graphs_exact","ordered_material_graphs_exact","mesh_geometry_exact","hierarchy_exact","reduced_scene_closure_exact"):
                out["high_use_"+f]+=q[f]
            out["high_use_hierarchy_unclassified_candidates"]+=len(selected)-len(outcomes)
            count=0
            for state,good,alias in outcomes:
                out["high_use_hierarchy_"+state]+=1;out["high_use_trace_alias_rejected_candidates"]+=not alias;count+=good
            out["high_use_packet_ready_candidates"]+=count;out["high_use_materials_with_ready_candidate"]+=count>0
            out[f"high_use_sample{i}_ready_candidates"]=count
            source.cache.clear()
    finally:source.stream=old_stream
    need(out["high_use_materials_not_pixel_admitted"]+out["high_use_materials_no_candidate"]+out["high_use_materials_graph_unproved"]+out["high_use_materials_graph_inspected"]==4)
    need(out["high_use_graph_unproved_candidates"]+out["high_use_graph_inspected_candidates"]==out["high_use_scene_candidates"]<=12)
    need(out["high_use_packet_ready_candidates"]<=out["high_use_mesh_geometry_exact"]<=out["high_use_graph_inspected_candidates"])
    for k in ("high_use_packet_ready_candidates","high_use_materials_with_ready_candidate","high_use_mesh_geometry_exact","high_use_scene_candidates","high_use_materials_graph_unproved","high_use_materials_no_candidate"):out[k]+=0
    need(not set(out)&set(o))
    o.update(out,high_use_scene_packet_materialized=False,high_use_signed_zero_only_requires_exact_matrices=True,high_use_scene_runtime_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def inspect(project,w,t,key,matches,hits,stats,details,progress):
            source=details["source"];known=details["known_ordered"];exact=details["exact"]
            slots=Counter(k for _,row in hits.values() for _,k in row)
            choices=pre.prior.choose(matches,exact,known,slots);need(len(choices)==4 and sum(slots[k] for _,k in choices)==12263)
            def run_contrast(*args):
                single.contrast(a,*args[:-1],extra,focus_plan=lambda *p:focus(choices,*p),admission_hook=lambda *p:inspect_scenes(choices,hits,*p))
            return audit.inspect(project,w,t,key,matches,hits,stats,details,progress,contrast_hook=run_contrast)
        captured.update(pre.census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["contrast_both_export_inventories_unchanged"] and extra["contrast_augmented_input_rehashed"] and extra["high_use_materials_considered"]==4)
        need(not set(extra)&set(captured)-{"phase"})
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_HIGH_USE_RESTORED_SCENE_READINESS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_only_required_providers_and_exact_target_scope(self):
        refs={1:{"a","b"},2:{"c"}}
        states={"a":("stream_not_in_export_input","p",2),"b":("stream_not_in_export_input","q",3),"c":("stream_not_in_export_input","r",4),"d":("stream_not_in_export_input","p",5)}
        phy={k:"no_registered_guid" for k in states}
        rec={"Raft_Data/p":("single",7),"Raft_Data/q":("single",5),"Raft_Data/r":("single",9)}
        self.assertEqual(provider_subset({1},refs,states,phy,[{"p","r"},{"q"}],rec),([{"p"},{"q"}],{"a","b","d"}))
        with self.assertRaises(ValueError):provider_subset({1},refs,states,phy,[{"p"},{"r"}],rec)
        with self.assertRaises(ValueError):provider_subset({1},refs,states,phy,[{"p"},{"p","q"}],rec)
    def test_scene_readiness_not_pixel_only(self):
        q={k:True for k in ("source_graph_exact","source_renderer_enabled","export_renderer_enabled","single_material_slot","ordered_material_edges_exact","mesh_geometry_exact","reduced_scene_closed")}
        q.update(mesh_geometry_fields=10,mesh_geometry_matched=10,source_submeshes=1)
        self.assertTrue(ready.packet_ready(q,"signed_zero_only"))
        self.assertFalse(ready.packet_ready(q,"nonzero_difference"))
        q["mesh_geometry_matched"]=9
        self.assertFalse(ready.packet_ready(q,"bit_exact"))

if __name__=="__main__":raise SystemExit(main())
