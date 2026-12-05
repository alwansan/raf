"""Authenticated priority scene context, not a runtime or visual proof.

Rejoin the exact 5883 priority native slots, then compare reciprocal
source/export hierarchy on renderer/filter anchors without inferring an
ancestor trace. Record original serialized lighting context independently.
Only aggregate counts are published; do not repair any scene in this gate.
"""
import argparse,contextlib,gc,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_draw_geometry_join as geometry
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import flagged_export_scene_context as scene
from tools.gt_full_b46_native_arrays import flagged_renderer_context as context
from tools.gt_original_light_hierarchy import audit as h
from tools.gt_remaining_scene_lighting.audit import kind
from tools.gt_top_resource_closure import probe
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts import gt_zip2_payloads as zip2

BASE=geometry.BASE
need=geometry.need
STATES=("exact_relative_chain","node_field_drift","depth_drift","hierarchy_alias","native_hierarchy_unproved","source_hierarchy_unproved")

def prior():
    r=json.loads((BASE/"priority-native-lit-camera-texture-effects-actual-47529952593.json").read_text())
    q=r["observed"]
    need(r["actual_run"]==47529952593 and q["lit_texture_controls_complete"] is True and q["lit_texture_effect_states"]=={"different_authored_rgb_inputs_change_output":8,"not_visited":0} and q["full_wrapper_comparison_complete"] is True and q["original_scene_lighting_verified"] is False,"priority_scene_prior")

def choose_materials(edges,materials,bindings,keys):
    weights,sw,_=shader.consumer_weights(edges,materials,bindings,keys)
    targets=[k for k in keys if sw[k]==5883]
    need(len(targets)==1,"priority_scene_shader")
    result={m for m in materials if bindings[m]==targets[0]}
    need(len(result)==3 and sum(weights[m] for m in result)==5883,"priority_scene_materials")
    return result

def pair_filter(renderer_owner,filters):
    if len(filters)!=1:return None
    k=filters[0]
    return k if k[0]==33 and k[1]==renderer_owner else None

def source_lighting(graph):
    # Only source Light and RenderSettings, not assumed renderer-light influence.
    c=Counter()
    for i,obj in graph.table.items():
        k=kind(obj)
        if k==("RenderSettings",104):
            c["render_settings"]+=1
            try:
                t=graph.body(i)
                mode=t.get("m_AmbientMode")
                c["ambient_mode_known" if type(mode) is int and mode in (0,1,3) else "ambient_mode_unproved"]+=1
                sun=t.get("m_Sun")
                try:
                    x=h.local(sun,graph.table,{("Light",108)},True)
                    c["sun_null" if x is None else "sun_local_typed"]+=1
                except h.Unresolved:c["sun_unproved"]+=1
            except (h.Unresolved,ValueError,TypeError,KeyError):c["render_settings_unproved"]+=1
        if k!=("Light",108):continue
        c["light_headers"]+=1
        try:
            t=graph.body(i);go=h.local(t["m_GameObject"],graph.table,{("GameObject",1)})
            h.require(i in graph.ids(go),"priority_light_owner")
            chain=graph.chain(graph.transform_for(go),go)
            en,_=h.flag(t.get("m_Enabled"))
            state="unproved" if en is None or any(x[0] is None for x in chain) else "active" if en and all(x[0] for x in chain) else "inactive"
            c["light_"+state]+=1
            typ=t.get("m_Type")
            label={0:"spot",1:"directional",2:"point",3:"area",4:"disc"}.get(typ,"other") if type(typ) is int else "unproved"
            c["light_"+state+"_type_"+label]+=1
        except (h.Unresolved,ValueError,KeyError,TypeError,IndexError):c["light_unproved"]+=1
    need(c["light_headers"]==sum(c[k] for k in ("light_active","light_inactive","light_unproved")),"priority_scene_light_partition")
    return c

def validate_partition(counts,total):
    need(sum(counts[k] for k in STATES)==total,"priority_scene_partition")

def run(a,out):
    import UnityPy
    prior()
    out["phase"]="same_instance_exact_geometry"
    g={};geometry.run(a,g)
    need(g["phase"]=="complete" and g["source_native_graphs_exact"]==5883 and g["exact_geometry_material_witnesses"]==3 and g["source_unchanged"] is True,"priority_scene_geometry")
    p,known,plan,_,(owners,providers,extra,newowners,size)=link.read(a)
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text())
    need(rt["export_instance"]==mt["export_instance"]!=plan["baseline_export_instance"],"priority_scene_instance")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    bindings={}
    for k,t,ext in payload.source_trees(root,known,mats):
        need(t is not None,"priority_scene_material")
        s=resolve_pointer(k[1],ext,t["m_Shader"]);bindings[k]=(48,*s) if s else None
    need(set(bindings)==mats,"priority_scene_material")
    members=choose_materials(plan["origin_edges"],mats,bindings,keys)
    edges=[e for e in plan["origin_edges"] if tuple(e["target"]) in members]
    fkeys={tuple(e["origin"]) for e in plan["origin_edges"] if e["origin"][0]==33}
    rkeys={tuple(e["origin"]) for e in edges}
    need(len(edges)==5883 and len(fkeys)==17090,"priority_scene_edges")
    out["phase"]="source_hierarchy_and_lighting"
    rbygo={};fbygo=defaultdict(list);rsource={}
    for k,t,ext in payload.source_trees(root,known,rkeys|fkeys):
        if t is None:continue
        go=resolve_pointer(k[1],ext,t["m_GameObject"])
        if go is None:continue
        if k[0]==23:rbygo[k]=go;rsource[k]=(t,ext)
        elif k[0]==33:fbygo[go].append(k)
    nmap,bad,alias=link.target_maps(((rt,{23,33}),),rkeys|fkeys)
    ownersets=defaultdict(list)
    for e in edges:ownersets[tuple(e["origin"])[1]].append(e)
    counts=Counter();source_fields=Counter();lighting=Counter();source_nodes=set();jobs=defaultdict(list);light_context=Counter()
    for owner,es in sorted(ownersets.items()):
        rel="Raft_Data/"+owner
        need(rel in known and zip2.fingerprint(root/rel)==(known[rel][1],known[rel][2]),"priority_scene_owner")
        env=UnityPy.load(str(root/rel));graph=h.Graph(env.file.objects.values())
        lights=source_lighting(graph);lighting.update(lights)
        light_context["source_owners_with_active_directional"]+=int(lights["light_active_type_directional"]>0)
        light_context["slots_in_owners_with_active_directional"]+=len(es) if lights["light_active_type_directional"] else 0
        light_context["source_owners_with_typed_sun"]+=int(lights["sun_local_typed"]>0)
        for e in es:
            rk=tuple(e["origin"])
            try:
                need(rk in rsource and geometry.source_slot_state(rsource[rk][0],owner,rsource[rk][1],e),"priority_scene_slot")
                fk=pair_filter(owner,fbygo[rbygo[rk]])
                need(fk is not None,"priority_scene_filter")
                before=scene.source_chain(graph,owner,rk[2],fk[2],h)
                source_nodes.update(k for k,_ in before)
                counts["source_serialized_hierarchy_active_slots"]+=int(all(v["active"] for _,v in before))
                source_fields.update(context.renderer_fields(rsource[rk][0]))
            except (h.Unresolved,ValueError,KeyError,TypeError,IndexError,OverflowError):
                counts["source_hierarchy_unproved"]+=1;continue
            if any(k not in nmap or k in bad or k in alias for k in (rk,fk)) or nmap[rk][0]!=nmap[fk][0]:
                counts["native_hierarchy_unproved"]+=1;continue
            rg,rf=nmap[rk];_,ff=nmap[fk]
            jobs[rg].append((before,rf,ff))
        del graph,env;gc.collect()
    out["phase"]="same_instance_relative_scene_comparison"
    paths=probe.file_index(project,set(jobs))
    forward={};reverse={};fields=Counter();drift=Counter();file_kinds=Counter()
    for guid,rows in sorted(jobs.items()):
        try:
            path=paths[guid][0];native=scene.read_scene(path)
        except (ValueError,KeyError,TypeError,OverflowError,OSError,AttributeError):
            counts["native_hierarchy_unproved"]+=len(rows);continue
        suffix=path.suffix.lower();file_kinds[suffix if suffix in (".unity",".prefab",".asset") else "other"]+=1
        for before,rf,ff in rows:
            try:
                after=[((guid,k),v) for k,v in native.chain(rf,ff)]
                new={sk for sk,_ in before if sk not in forward}
                state,n=scene.compare_chains(before,after,forward,reverse)
                counts[state]+=1;fields.update(n)
                if state in ("exact_relative_chain","node_field_drift"):
                    for (sk,x),(_,y) in zip(before,after):
                        if sk in new:drift.update(scene.classify_trs(x,y))
                counts["export_serialized_hierarchy_active_slots"]+=int(all(v["active"] for _,v in after))
            except (ValueError,KeyError,TypeError,OverflowError,OSError,AttributeError):
                counts["native_hierarchy_unproved"]+=1
        del native;gc.collect()
    validate_partition(counts,5883)
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"priority_scene_source_rehash")
    out.update(status="OBSERVED_PRIORITY_NATIVE_SCENE_CONTEXT",phase="complete",source_unchanged=True,priority_slots=5883,priority_materials=3,source_native_graphs_exact=5883,exact_geometry_witnesses=3,source_owner_count=len(ownersets),source_unique_hierarchy_nodes=len(source_nodes),mapped_relative_hierarchy_nodes=len(forward),actual_scene_files=sum(file_kinds.values()),actual_file_kinds=dict(file_kinds),slot_context_counts=dict(counts),unique_node_field_counts=dict(fields),trs_drift_classification=dict(drift),source_renderer_fields=dict(source_fields),source_lighting_counts=dict(lighting),source_lighting_context=dict(light_context),all_priority_relative_chains_exact=counts["exact_relative_chain"]==5883,direct_ancestor_trace_verified=False,original_scene_lighting_verified=False,original_runtime_keyword_route_verified=False)

class Controls(unittest.TestCase):
    def test_filter_owner(self):
        self.assertEqual(pair_filter("s",[(33,"s",3)]),(33,"s",3))
        self.assertIsNone(pair_filter("s",[(33,"t",3)]))
        self.assertIsNone(pair_filter("s",[(33,"s",3),(33,"s",4)]))
    def test_partition(self):
        q=Counter(exact_relative_chain=1,source_hierarchy_unproved=1)
        validate_partition(q,2)
        with self.assertRaises(ValueError):validate_partition(q,3)
    def test_prior(self):prior()

def main():
    ap=argparse.ArgumentParser()
    for k in ("zip2","private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_SCENE_CONTEXT",phase="start",original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"priority-native-scene-context-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and ex.args[0].startswith("priority_scene_"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print("GT_PRIORITY_NATIVE_SCENE_CONTEXT "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
