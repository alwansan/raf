"""WM02 same augmented-export geometry, material and texture closure.

Only two already authenticated texture providers. Baseline source scope fixes
the 180 inline-geometry candidates, even if augmentation exposes more meshes.
No shader replacement, Unity import, runtime visibility or pixels claimed.
"""
import gc,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm02_candidate_geometry_gate as geom
from tools.white_mesh_batch import wm02_two_provider_resource_contrast as resources

base=geom.base;tx=geom.tx;need=geom.need;load=base.load
STATUS="OBSERVED_WM02_AUGMENTED_CANDIDATE_RESOURCE_GEOMETRY"

def history():
    geom.history()
    p=load(Path("clients/WHITE_MESH/actual-48313657057.json"));q=p["observation"];g=q["wm02_candidate_geometry_gate"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48313657057,148337165060,"ff47cc81168ec930ef323e207240ec232e9d3d00","success",16,4))
    need(p["cleanup_success"] and q["status"]==geom.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"] and q["wm02_candidate_geometry_measurement_complete"])
    need(g["mesh_results"]=={"strict_exact":14} and g["filter_edge_results"]=={"exact":180} and g["trace_keys_unique"]==g["trace_keys_requested"]==374)
    need((g["strict_joint_renderers"],g["strict_joint_distinct_pairs"],g["strict_joint_distinct_meshes"],g["strict_joint_distinct_materials"])==(180,14,14,8))
    need(not g["runtime_ready"] and not g["material_texture_closure_same_export"] and not g["actual_hierarchy_transform_exact"])
    a=load(Path("clients/WHITE_MESH/actual-48287151820.json"));s=a["observation"]
    need((a["run_id"],a["job_id"],a["head_sha"],a["conclusion"],a["successful_steps"])==
         (48287151820,148244775155,"2cddff5865f4aa16bb71410feecffa880ea041d9","success",16))
    need(a["cleanup_success"] and s["source_rehash_gate_passed"] and s["wm02_full_texture_closure_verified"] and s["wm02_both_export_inventories_unchanged"])
    need((s["wm02_restored_png_textures"],s["wm02_augmented_material_closed"],s["wm02_augmented_closed_source_slots"],s["wm02_exact_provider_scope_bytes"])==(41,16,16718,resources.TOTAL))
    return q,s

def check_closure(rows,refs,weights,complete,physical):
    need(len(rows)==16 and set(rows)==set(refs)==set(complete) and sum(weights[k] for k in rows)==16718)
    need(set(physical)==set().union(*refs.values()) and len(physical)==41 and all(v=="png_importer" for v in physical.values()))

def source_activity(source,ready):
    groups=defaultdict(list)
    for rk in ready:groups[rk[1]].append(rk[2])
    counts=Counter();depths=Counter();active_pairs=set()
    for owner,ids in sorted(groups.items()):
        f=source.file(owner);graph=base.Graph(list(f.objects.values()))
        for rid in sorted(ids):
            try:
                body=graph.body(rid);need(base.flag(body["m_Enabled"])[0] is True)
                go=base.local(body["m_GameObject"],graph.table,{("GameObject",1)})
                need(rid in graph.ids(go))
                chain=graph.chain(graph.transform_for(go),go)
                need(bool(chain) and all(v[0] is not None for v in chain))
                if all(v[0] for v in chain):
                    counts["active"]+=1;mk,_,mat=ready[(23,owner,rid)];active_pairs.add((mk,mat))
                else:counts["inactive"]+=1
                depths[len(chain)-1]+=1
            except Exception:counts["unproved"]+=1
        source.cache.pop(owner,None);del f,graph;gc.collect()
    need(sum(counts.values())==180 and sum(depths.values())==counts["active"]+counts["inactive"])
    return dict(active=counts["active"],inactive=counts["inactive"],unproved=counts["unproved"],
                active_distinct_pairs=len(active_pairs),active_distinct_materials=len({m for _,m in active_pairs}),
                active_distinct_meshes=len({m for m,_ in active_pairs}),
                source_hierarchy_depth_histogram={str(k):v for k,v in sorted(depths.items())},
                actual_export_hierarchy_parity=False,runtime_visibility=False)

def strict_candidate_gate(g):
    return (g["mesh_results"]=={"strict_exact":14} and g["filter_edge_results"]=={"exact":180}
            and g["trace_keys_requested"]==g["trace_keys_unique"]==374 and not g["geometry_drift_fields"]
            and g["strict_joint_renderers"]==180 and g["strict_joint_distinct_pairs"]==14
            and g["strict_joint_distinct_materials"]==8 and g["strict_joint_distinct_meshes"]==14
            and not g["zero_sign_only_joint_renderers"])

def observe(source,new_source,project,w,t,rows,refs,weights,complete,physical,o,*,packet_hook=None):
    prior,resource_history=history()
    check_closure(rows,refs,weights,complete,physical)
    for k in ("wm02_augmented_material_edges_exact","wm02_augmented_material_uv_exact","wm02_augmented_material_nonnull_exact",
              "wm02_augmented_material_null_exact","wm02_augmented_material_closed","wm02_augmented_closed_source_slots",
              "wm02_restored_png_textures","wm02_exact_provider_scope_bytes","wm02_augmented_trace_exact"):
        need(o[k]==resource_history[k])
    need(not o["wm02_augmented_trace_rejected"])
    # Deliberately use the baseline source for scope/descriptor classification.
    # Source input inventories and both exports are rehashed by the parent.
    folder=source.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    measured={};o["phase"]="wm02_augmented_same_source_renderer_census"
    hits,links=base.source_scan(source,staged,set(rows),{k:weights[k] for k in rows},measured)
    descriptors=base.describe_meshes(source,hits,links,measured)
    for k in ("source_matching_renderers","source_matching_slots","source_reciprocal_mesh_links","source_mesh_link_unproved",
              "source_distinct_mesh_identities","source_mesh_descriptor_storage_counts","source_mesh_descriptor_weighted_slots",
              "source_missing_mesh_provider_count","source_missing_mesh_provider_pinned_bytes"):
        need(measured[k]==prior[k])
    exact=base.exact_materials(w,rows)
    o["phase"]="wm02_augmented_exact_renderer_slot_projection"
    admitted=base.export_projection(project,t,hits,exact,measured)
    o["wm02_augmented_export_projection"]=measured["wm02_export_projection"]
    need(geom.projection_equivalent(measured["wm02_export_projection"],prior["wm02_export_projection"],augmented=True))
    ready=geom.candidates(hits,links,descriptors,admitted);mats={v[2] for v in ready.values()};meshes={v[0] for v in ready.values()}
    need(len(mats)==8 and len(meshes)==14 and mats<=complete)
    selected_textures=set().union(*(refs[k] for k in mats))
    need(selected_textures<=set(physical) and all(physical[k]=="png_importer" for k in selected_textures))
    for k in sorted(mats):need(source.obj(k,"Material").get_raw_data()==new_source.obj(k,"Material").get_raw_data())
    for k in sorted(meshes):need(source.obj(k,"Mesh").get_raw_data()==new_source.obj(k,"Mesh").get_raw_data())
    o["wm02_candidate_source_material_mesh_raw_identity_exact"]=True
    o["phase"]="wm02_augmented_exact_mesh_buffers_and_filter_edges"
    geom.observe(source,project,w,t,hits,links,descriptors,admitted,exact,measured,augmented=True)
    gate=measured["wm02_candidate_geometry_gate"]
    o["wm02_augmented_candidate_geometry_gate"]=gate
    need(strict_candidate_gate(gate))
    gate["material_texture_closure_same_export"]=True
    o["phase"]="wm02_candidate_source_hierarchy_activity"
    o["wm02_candidate_source_activity"]=source_activity(source,ready)
    o.update(wm02_same_export_material_geometry_joint_renderers=180,wm02_same_export_joint_distinct_pairs=14,
             wm02_same_export_joint_materials=8,wm02_same_export_joint_meshes=14,
             wm02_same_export_candidate_texture_count=len(selected_textures),
             wm02_same_export_candidate_texture_png_count=len(selected_textures),
             wm02_same_export_candidate_resource_geometry_exact=True,
             wm02_candidate_scope_expanded=False,wm02_candidate_shader_installed=False,
             wm02_candidate_runtime_ready=False,wm02_candidate_draw_verified=False)
    if packet_hook is not None:
        packet_hook(source,new_source,project,w,t,ready,exact,refs,weights,o)

class Controls(unittest.TestCase):
    def test_receipts(self):history()
    def test_augmentation_does_not_waive_slot_counts(self):
        a={"files_read":2,"yaml_bytes_read":12,"exact_slots":16718,"mismatched_slots":0}
        b=dict(a,files_read=3,yaml_bytes_read=20)
        self.assertTrue(geom.projection_equivalent(a,b,augmented=True))
        self.assertFalse(geom.projection_equivalent(a,b))
        self.assertFalse(geom.projection_equivalent(a,dict(b,mismatched_slots=1),augmented=True))
    def test_require_full_exact_texture_scope(self):
        rows=set(range(16));refs={k:({k} if k else set(range(41))) for k in rows}
        weights={k:1 for k in rows};weights[0]=16703
        png={k:"png_importer" for k in range(41)}
        check_closure(rows,refs,weights,rows,png)
        with self.assertRaises(ValueError):check_closure(rows,refs,weights,rows-{1},png)
        with self.assertRaises(ValueError):check_closure(rows,refs,weights,rows,png|{1:"other"})
    def test_strict_gate_rejects_partial_geometry(self):
        q=dict(mesh_results={"strict_exact":14},filter_edge_results={"exact":180},trace_keys_requested=374,trace_keys_unique=374,
               geometry_drift_fields={},strict_joint_renderers=180,strict_joint_distinct_pairs=14,
               strict_joint_distinct_materials=8,strict_joint_distinct_meshes=14,zero_sign_only_joint_renderers=0)
        self.assertTrue(strict_candidate_gate(q));self.assertFalse(strict_candidate_gate(dict(q,mesh_results={"strict_exact":13,"geometry_drift":1})))
        self.assertFalse(strict_candidate_gate(dict(q,strict_joint_renderers=179)))

if __name__=="__main__":
    history()
    raise SystemExit(resources.main(integrated_hook=observe,status=STATUS,marker="WM02_AUGMENTED_CANDIDATE_RESOURCE_GEOMETRY"))
