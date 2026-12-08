"""Verify new pixel-exact material scene graphs before Android trial.
Re-identify the four previously measured materials in the same private export.
At most three enabled single-slot scene candidates per material; distinguish
bit-exact and signed-zero-only hierarchy with exact matrices, not tolerance
relaxation. No asset edits, new providers, shader install or runtime claim.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_cohort_material_texture_preflight as preflight
from tools.white_mesh_batch import wm01_preserved_consumer_hierarchy_gap as hierarchy
from tools.white_mesh_batch import wm01_preserved_consumer_scene_import as baseline

prior=preflight.prior;census=prior.census;scope=prior.scope;tx=prior.tx;need=tx.need;load=tx.load

def history():
    preflight.history()
    p=load(Path("clients/WHITE_MESH/actual-48136778860.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48136778860,147727324994,"f5db47ad59d1956a9400c2431a0474598284c699","success",56))
    need(q["status"]=="OBSERVED_BOUNDED_COHORT_MATERIAL_TEXTURE_PREFLIGHT" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["screen_new_materials"],q["screen_texture_trace_rows_present"],q["screen_unique_texture_physical_texture_meta_missing"],q["screen_materials_preflight_ready"],q["screen_pixel_materials_all_exact"],q["screen_pixel_texture_memberships_exact"],q["screen_pixel_exact_source_slots"])==(356,1027,886,47,4,12,398))
    need(q["screen_game_installation_admitted"] is q["screen_new_providers_acquired"] is False)

def hierarchy_state(r):
    if baseline.zero_only(r):
        return "bit_exact" if r["strict_hierarchy_exact"] else "signed_zero_only"
    if r["world_matrix"] is None:return "inactive_or_unmeasured"
    if not r["depth_exact"] or not r["active_hierarchy_exact"] or not r["layer_exact"]:return "hierarchy_or_layer_mismatch"
    return "nonzero_difference"

def packet_ready(q,state):
    return state in ("bit_exact","signed_zero_only") and all(q.get(k) is True for k in ("source_graph_exact","source_renderer_enabled","export_renderer_enabled","single_material_slot","ordered_material_edges_exact","mesh_geometry_exact","reduced_scene_closed")) and q.get("mesh_geometry_fields")==q.get("mesh_geometry_matched")==10 and q.get("source_submeshes")==1

def inspect(project,w,t,key,matches,hits,stats,details,progress,*,ready_packet_hook=None):
    history()
    admitted=[]
    screen=preflight.inspect(project,w,t,key,matches,hits,stats,details,progress,pixel_ready_hook=admitted.extend)
    need((screen["screen_materials_preflight_ready"],screen["screen_pixel_materials_all_exact"],screen["screen_pixel_texture_memberships_exact"],screen["screen_pixel_exact_source_slots"])==(47,4,12,398))
    need(len(admitted)==len({mk for _,mk,_ in admitted})==4)
    source=details["source"];exact=details["exact"];rt=details["mesh_traces"]
    selected_keys={mk for _,mk,_ in admitted}
    out=Counter()
    progress["phase"]="new_pixel_exact_scene_lineage"
    rev=defaultdict(set)
    for r in t["objects"]:
        try:
            sk=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            ptr=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[ptr].add(sk)
        except Exception:continue
    rows=defaultdict(list)
    for rk,(cls,slots) in sorted(hits.items()):
        if cls!="MeshRenderer":continue
        sk=(23,*rk);target=rt.get(sk)
        if target is None or rev[target]!={sk}:continue
        groups=defaultdict(list)
        for i,mk in slots:
            if mk in selected_keys:groups[mk].append(i)
        for mk,indices in groups.items():rows[mk].append((sk,indices))
    ix=tx.resources.file_index(project,{rt[rk][0] for v in rows.values() for rk,_ in v})
    b=load(tx.ROOT/"b02.json");need(b["export_instance"]==w["export_instance"]==t["export_instance"])
    old_stream=source.stream;source.stream=lambda n:scope.staged_stream(source,n)
    try:
        for i,(group,mk,material) in enumerate(admitted):
            progress.update(phase="new_pixel_exact_scene_graphs",new_scene_materials_completed=i,new_scene_ready_candidates=out["new_scene_packet_ready_candidates"])
            need(material["material_saved_values_and_texture_edges_exact"] and material["texture_top_exact"]==material["distinct_nonnull_textures"])
            selected=prior.select_renderers(rows[mk],rt,ix,source)
            out["new_scene_materials_considered"]+=1
            out["new_scene_renderer_candidates"]+=len(selected)
            out[f"new_scene_sample{i}_renderer_candidates"]=len(selected)
            if not selected:out["new_scene_materials_no_candidate"]+=1;continue
            outcomes=[]
            def packet(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr,k,project):
                state="classification_unproved"
                try:state=hierarchy_state(hierarchy.classify(orig,h,c))
                except Exception:pass
                # Require one exact physical Material and independent physical
                # trace uniqueness for the renderer/filter/mesh targets.
                alias_ok=all(len(rev[p])==1 and next(iter(rev[p]))[0]==cls for p,cls in ((rr,23),(ff,33),(mm,43)))
                good=packet_ready(q,state) and alias_ok and len(matptr)==1 and matptr.get(k)==exact[mk] and k==mk
                outcomes.append((state,good,alias_ok))
                if good and ready_packet_hook is not None:ready_packet_hook(i,group,mk,material,q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr,project)
            try:
                q=scope.renderer_scope(source,t,mk,project,selected,{rk:rt[rk] for rk,_ in selected},exact[mk],w,b,packet_hook=packet,expected_count=len(selected))
            except Exception:
                out["new_scene_materials_graph_unproved"]+=1
                out["new_scene_graph_unproved_candidates"]+=len(selected)
                source.cache.clear();continue
            need(len(q["renderer_rows"])==len(selected) and len(outcomes)<=len(selected))
            m=q["fifth_material"];need(m["material_saved_values_and_texture_edges_exact"] and m["texture_top_exact"]==m["distinct_nonnull_textures"])
            out["new_scene_materials_graph_inspected"]+=1
            out["new_scene_graph_inspected_candidates"]+=len(selected)
            for f in ("original_renderer_filter_mesh_graphs_exact","ordered_material_graphs_exact","mesh_geometry_exact","hierarchy_exact","reduced_scene_closure_exact"):
                out["new_scene_"+f]+=q[f]
            out["new_scene_hierarchy_unclassified_candidates"]+=len(selected)-len(outcomes)
            ready=0
            for state,good,alias_ok in outcomes:
                out["new_scene_hierarchy_"+state]+=1
                out["new_scene_trace_alias_rejected_candidates"]+=not alias_ok
                ready+=good
            out["new_scene_packet_ready_candidates"]+=ready
            out["new_scene_materials_with_ready_candidate"]+=ready>0
            out[f"new_scene_sample{i}_ready_candidates"]=ready
            source.cache.clear()
    finally:source.stream=old_stream
    need(out["new_scene_materials_considered"]==4)
    need(out["new_scene_materials_graph_inspected"]+out["new_scene_materials_graph_unproved"]+out["new_scene_materials_no_candidate"]==4)
    need(out["new_scene_graph_inspected_candidates"]+out["new_scene_graph_unproved_candidates"]==out["new_scene_renderer_candidates"]<=12)
    need(out["new_scene_packet_ready_candidates"]<=out["new_scene_mesh_geometry_exact"]<=out["new_scene_graph_inspected_candidates"])
    for k in ("new_scene_materials_with_ready_candidate","new_scene_packet_ready_candidates","new_scene_mesh_geometry_exact","new_scene_hierarchy_exact","new_scene_hierarchy_bit_exact","new_scene_hierarchy_signed_zero_only","new_scene_hierarchy_nonzero_difference","new_scene_hierarchy_unclassified_candidates","new_scene_materials_graph_unproved","new_scene_materials_no_candidate"):out[k]+=0
    need(not set(screen)&set(out))
    return dict(screen,**out,new_scene_signed_zero_only_gate_exact_matrices=True,new_scene_packet_materialized=False,new_scene_runtime_verified=False,new_scene_readiness_only=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,full_game_fanout_verified=False,production_admitted=False,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);captured.update(census.observe(src,chosen,result,inspect));result["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True and captured["new_scene_readiness_only"])
        result.update(captured,status="OBSERVED_BOUNDED_PIXEL_EXACT_COHORT_SCENE_READINESS",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_PIXEL_EXACT_COHORT_SCENE_READINESS "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_signed_zero_not_numeric_tolerance(self):
        r=dict(depth_exact=True,active_hierarchy_exact=True,layer_exact=True,all_local_matrices_within_prior_tolerance=True,vector_classes={"position":{"signed_zero_only":1}},levels=[dict(local_matrix_max_absolute_error=0)],world_matrix=dict(exact_components=16,max_absolute_error=0),strict_hierarchy_exact=False)
        self.assertEqual(hierarchy_state(r),"signed_zero_only")
        r["world_matrix"]["max_absolute_error"]=1e-8
        self.assertEqual(hierarchy_state(r),"nonzero_difference")
    def test_packet_geometry_and_closure_gate(self):
        q={k:True for k in ("source_graph_exact","source_renderer_enabled","export_renderer_enabled","single_material_slot","ordered_material_edges_exact","mesh_geometry_exact","reduced_scene_closed")}
        q.update(mesh_geometry_fields=10,mesh_geometry_matched=10,source_submeshes=1)
        self.assertTrue(packet_ready(q,"signed_zero_only"));self.assertFalse(packet_ready(q,"nonzero_difference"))
        q["source_submeshes"]=2;self.assertFalse(packet_ready(q,"bit_exact"))

if __name__=="__main__":raise SystemExit(main())
