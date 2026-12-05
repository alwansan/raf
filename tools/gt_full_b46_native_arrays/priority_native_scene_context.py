"""Authenticated priority scene context, not a runtime or visual proof.

Rejoin the exact 5883 priority native slots, then compare reciprocal
source/export hierarchy on renderer/filter anchors without inferring an
ancestor trace. Record original serialized lighting context independently.
Only aggregate counts are published; do not repair any scene in this gate.
"""
import argparse,contextlib,gc,itertools,json,math,unittest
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


def finite_number(v):
    return type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e20

def mask_bits(v):
    if type(v) is dict:
        if set(v)!={"m_Bits"}:return None
        v=v["m_Bits"]
    return v&0xffffffff if type(v) is int and -(1<<31)<=v<(1<<32) else None

def layer_relation(layer,masks,unknown):
    if type(layer) is not int or not 0<=layer<=31:return "source_layer_unproved"
    if any(m is not None and m&(1<<layer) for m in masks):return "known_local_point_mask_includes"
    if unknown or any(m is None for m in masks):return "local_point_mask_unproved"
    return "known_local_point_mask_excludes" if masks else "no_serialized_active_local_point"

def point_position(chain,p=(0.,0.,0.)):
    # Mathematical composition of local TRS, not a runtime world transform.
    for _,_,t in chain:
        q=h.qnorm(h.vec(t.get("m_LocalRotation"),"xyzw"))
        sc=h.vec(t.get("m_LocalScale"),"xyz")
        pos=h.vec(t.get("m_LocalPosition"),"xyz")
        v=h.rotate(q,tuple(a*b for a,b in zip(sc,p)))
        p=tuple(a+b for a,b in zip(pos,v))
        h.require(all(finite_number(a) for a in p),"point_world_position_nonfinite")
    return p

def field_number(t,k):
    if k not in t:return "absent"
    return "finite_nonnegative" if finite_number(t[k]) and t[k]>=0 else "unproved"

def field_color(t,k):
    if k not in t:return "absent"
    v=t[k]
    return "finite_rgba" if type(v) is dict and all(finite_number(v.get(c)) for c in "rgba") else "unproved"

def ambient_fields(t):
    c=Counter()
    mode=t.get("m_AmbientMode")
    c["ambient_mode_"+(str(mode) if type(mode) is int and mode in (0,1,3) else "unproved")]+=1
    c["ambient_intensity_"+field_number(t,"m_AmbientIntensity")]+=1
    for k,label in (("m_AmbientSkyColor","sky"),("m_AmbientEquatorColor","equator"),("m_AmbientGroundColor","ground"),("m_AmbientLight","legacy")):
        c["ambient_"+label+"_"+field_color(t,k)]+=1
    return c

def provider_context(graph):
    # Per-owner association only. No cross-owner or runtime-created light inferred.
    c=Counter();masks=[];unknown=False;points=[]
    for i,obj in graph.table.items():
        k=kind(obj)
        if k==("RenderSettings",104):
            c["render_settings_headers"]+=1
            try:c.update(ambient_fields(graph.body(i)))
            except (h.Unresolved,ValueError,KeyError,TypeError):c["render_settings_body_unproved"]+=1
        if k!=("Light",108):continue
        try:
            t=graph.body(i)
            go=h.local(t["m_GameObject"],graph.table,{("GameObject",1)})
            h.require(i in graph.ids(go),"point_owner_membership")
            chain=graph.chain(graph.transform_for(go),go)
            enabled,_=h.flag(t.get("m_Enabled"))
            if enabled is None or any(row[0] is None for row in chain):
                unknown=True;c["light_activation_unproved"]+=1;continue
            if not enabled or not all(row[0] for row in chain):
                c["inactive_lights"]+=1;continue
            typ=t.get("m_Type")
            if type(typ) is not int:
                unknown=True;c["active_type_unproved"]+=1;continue
            if typ!=2:
                c["active_nonpoint_lights"]+=1;continue
            c["active_local_point_lights"]+=1
            m=mask_bits(t.get("m_CullingMask"));masks.append(m)
            c["point_mask_known" if m is not None else "point_mask_unproved"]+=1
            c["point_color_"+field_color(t,"m_Color")]+=1
            c["point_intensity_"+field_number(t,"m_Intensity")]+=1
            c["point_range_"+field_number(t,"m_Range")]+=1
            position=None
            try:position=point_position(chain);c["point_position_math_composed"]+=1
            except (h.Unresolved,ValueError,KeyError,TypeError,OverflowError):c["point_position_unproved"]+=1
            radius=t.get("m_Range") if field_number(t,"m_Range")=="finite_nonnegative" else None
            points.append((m,position,radius))
        except (h.Unresolved,ValueError,KeyError,TypeError,IndexError,OverflowError):
            unknown=True;c["light_owner_or_activation_unproved"]+=1
    return c,masks,unknown,points

def provider_prior():
    r=json.loads((BASE/"priority-native-scene-context-actual-47532902215.json").read_text())
    o=r["observed"]
    need(r["actual_run"]==47532902215 and r["job_conclusion"]=="success"
         and o["source_native_graphs_exact"]==5883 and o["source_owner_count"]==2
         and o["source_lighting_counts"]["light_active_type_point"]==1
         and o["source_lighting_context"]["source_owners_with_active_directional"]==0
         and o["original_scene_lighting_verified"] is False,"priority_scene_provider_prior")


def range_prior():
    r=json.loads((BASE/"priority-native-light-provider-actual-47535695809.json").read_text())
    o=r["observed"]
    need(r["actual_run"]==47535695809 and r["job_conclusion"]=="success"
         and o["source_native_graphs_exact"]==5883
         and o["source_point_layer_relation_counts"]=={"known_local_point_mask_includes":5506,"no_serialized_active_local_point":377}
         and o["source_light_provider_counts"]["point_position_math_composed"]==1
         and o["source_light_provider_counts"]["point_range_finite_nonnegative"]==1
         and o["original_scene_lighting_verified"] is False,"priority_scene_range_prior")

def world_bounds(bounds,chain):
    # Serialized whole-mesh bounds, not a live renderer.bounds or proof that
    # the source vertices are enclosed. Transform all eight corners; do not
    # apply only a local translation or ignore parent rotation/scale.
    h.require(type(bounds) is dict,"range_bounds_schema")
    center=h.vec(bounds.get("m_Center"),"xyz")
    extent=h.vec(bounds.get("m_Extent"),"xyz")
    h.require(all(x>=0 for x in extent),"range_negative_extent")
    corners=[point_position(chain,tuple(c+e*k for c,e,k in zip(center,extent,signs))) for signs in itertools.product((-1,1),repeat=3)]
    return tuple(min(p[i] for p in corners) for i in range(3)),tuple(max(p[i] for p in corners) for i in range(3))

def sphere_box(position,radius,box):
    low,high=box
    h.require(len(position)==len(low)==len(high)==3 and finite_number(radius) and radius>=0 and all(finite_number(v) for v in (*position,*low,*high)) and all(a<=b for a,b in zip(low,high)),"range_box_schema")
    nearest=math.hypot(*(max(a-p,0.,p-b) for p,a,b in zip(position,low,high)))
    farthest=math.hypot(*(max(abs(p-a),abs(p-b)) for p,a,b in zip(position,low,high)))
    # Conservative numerical band; near-boundary rows stay unproved.
    eps=1e-6*max(1.,radius,*(abs(v) for v in (*position,*low,*high)))
    if nearest>radius+eps:return "serialized_world_aabb_outside_range"
    if farthest<radius-eps:return "serialized_world_aabb_inside_range"
    if nearest<radius-eps:return "serialized_world_aabb_intersects_or_contains_light"
    return "serialized_world_aabb_range_boundary_unproved"

def point_range_relation(layer,points,unknown,box):
    eligible=[(p,r) for m,p,r in points if m is not None and m&(1<<layer)]
    if unknown or any(m is None for m,_,_ in points):return "point_provider_unproved"
    if not eligible:return "no_eligible_serialized_local_point"
    if len(eligible)!=1:return "multiple_eligible_points_unproved"
    p,r=eligible[0]
    if p is None or r is None:return "point_position_or_range_unproved"
    if box is None:return "source_mesh_bounds_or_transform_unproved"
    return sphere_box(p,r,box)

def validate_partition(counts,total):
    need(sum(counts[k] for k in STATES)==total,"priority_scene_partition")

def run(a,out):
    import UnityPy
    prior();provider_prior();range_prior()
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
    rbygo={};fbygo=defaultdict(list);rsource={};fsource={}
    for k,t,ext in payload.source_trees(root,known,rkeys|fkeys):
        if t is None:continue
        go=resolve_pointer(k[1],ext,t["m_GameObject"])
        if go is None:continue
        if k[0]==23:rbygo[k]=go;rsource[k]=(t,ext)
        elif k[0]==33:fbygo[go].append(k);fsource[k]=(t,ext)
    fedge={tuple(e['origin']):e for e in plan['origin_edges'] if e['origin'][0]==33}
    relevant={fk for rk in rkeys if rk in rbygo for fk in fbygo[rbygo[rk]] if fk in fedge and fk in fsource}
    meshkeys={tuple(fedge[fk]['target']) for fk in relevant}
    bounds={}
    for mk,t,_ in payload.source_trees(root,known,meshkeys):
        if t is not None:bounds[mk]=t.get('m_LocalAABB')
    nmap,bad,alias=link.target_maps(((rt,{23,33}),),rkeys|fkeys)
    ownersets=defaultdict(list)
    for e in edges:ownersets[tuple(e["origin"])[1]].append(e)
    counts=Counter();source_fields=Counter();lighting=Counter();source_nodes=set();jobs=defaultdict(list);light_context=Counter();providers_c=Counter();layer_c=Counter();range_c=Counter()
    for owner,es in sorted(ownersets.items()):
        rel="Raft_Data/"+owner
        need(rel in known and zip2.fingerprint(root/rel)==(known[rel][1],known[rel][2]),"priority_scene_owner")
        env=UnityPy.load(str(root/rel));graph=h.Graph(env.file.objects.values())
        lights=source_lighting(graph);lighting.update(lights)
        pc,masks,unknown,points=provider_context(graph);providers_c.update(pc)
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
                layer=before[0][1]["layer"]
                lr=layer_relation(layer,masks,unknown)
                layer_c[lr]+=1
            except (h.Unresolved,ValueError,KeyError,TypeError,IndexError,OverflowError):
                counts["source_hierarchy_unproved"]+=1;layer_c["source_hierarchy_unproved"]+=1;range_c["source_hierarchy_unproved"]+=1;continue
            box=None
            if lr=="known_local_point_mask_includes":
                try:
                    mk=tuple(fedge[fk]["target"]);ft,ext=fsource[fk]
                    need(mk[0]==43 and resolve_pointer(fk[1],ext,ft["m_Mesh"])==mk[1:],"priority_scene_range_mesh_pointer")
                    go=h.local(rsource[rk][0]["m_GameObject"],graph.table,{("GameObject",1)})
                    box=world_bounds(bounds[mk],graph.chain(graph.transform_for(go),go))
                except (h.Unresolved,ValueError,KeyError,TypeError,IndexError,OverflowError):box=None
            range_c[point_range_relation(layer,points,unknown,box)]+=1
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
    need(sum(layer_c.values())==5883,"priority_scene_provider_partition")
    need(sum(range_c.values())==5883,"priority_scene_range_partition")
    need(providers_c["active_local_point_lights"]==lighting["light_active_type_point"],"priority_scene_provider_population")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"priority_scene_source_rehash")
    out.update(status="OBSERVED_PRIORITY_NATIVE_SCENE_CONTEXT",phase="complete",source_unchanged=True,priority_slots=5883,priority_materials=3,source_native_graphs_exact=5883,exact_geometry_witnesses=3,source_owner_count=len(ownersets),source_unique_hierarchy_nodes=len(source_nodes),mapped_relative_hierarchy_nodes=len(forward),actual_scene_files=sum(file_kinds.values()),actual_file_kinds=dict(file_kinds),slot_context_counts=dict(counts),unique_node_field_counts=dict(fields),trs_drift_classification=dict(drift),source_renderer_fields=dict(source_fields),source_lighting_counts=dict(lighting),source_lighting_context=dict(light_context),source_light_provider_counts=dict(providers_c),source_point_layer_relation_counts=dict(layer_c),source_point_serialized_bounds_range_counts=dict(range_c),source_mesh_bounds_requested=len(meshkeys),source_mesh_bounds_field_present=sum(v is not None for v in bounds.values()),source_point_range_runtime_influence_verified=False,serialized_mesh_bounds_vertex_containment_verified=False,source_point_layer_influence_verified=False,source_ambient_runtime_binding_verified=False,source_point_world_position_runtime_verified=False,all_priority_relative_chains_exact=counts["exact_relative_chain"]==5883,direct_ancestor_trace_verified=False,original_scene_lighting_verified=False,original_runtime_keyword_route_verified=False)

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
    def test_mask_bits(self):
        self.assertEqual(mask_bits({"m_Bits":-1}),0xffffffff)
        self.assertEqual(mask_bits(1<<31),1<<31)
        for v in (True,1.0,{"m_Bits":1,"extra":0},1<<32,None):self.assertIsNone(mask_bits(v))
    def test_layer_relation(self):
        self.assertEqual(layer_relation(31,[1<<31],False),"known_local_point_mask_includes")
        self.assertEqual(layer_relation(2,[1],False),"known_local_point_mask_excludes")
        self.assertEqual(layer_relation(2,[None],False),"local_point_mask_unproved")
        self.assertEqual(layer_relation(2,[],True),"local_point_mask_unproved")
        self.assertEqual(layer_relation(2,[],False),"no_serialized_active_local_point")
        self.assertEqual(layer_relation(True,[1],False),"source_layer_unproved")
    def test_ambient_fields(self):
        c=ambient_fields({"m_AmbientMode":3,"m_AmbientIntensity":1.0,"m_AmbientSkyColor":{"r":1,"g":0,"b":0,"a":1}})
        self.assertEqual(c["ambient_mode_3"],1)
        self.assertEqual(c["ambient_intensity_finite_nonnegative"],1)
        self.assertEqual(c["ambient_sky_finite_rgba"],1)
        self.assertEqual(c["ambient_equator_absent"],1)
        self.assertEqual(field_color({"x":{"r":1,"g":0,"b":float("nan"),"a":1}},"x"),"unproved")
        self.assertEqual(field_number({"x":True},"x"),"unproved")
    def test_point_position(self):
        def t(x,scale):return {"m_LocalPosition":{"x":x,"y":0,"z":0},"m_LocalRotation":{"x":0,"y":0,"z":0,"w":1},"m_LocalScale":{"x":scale,"y":1,"z":1}}
        self.assertEqual(point_position([(True,"bool",t(2,1)),(True,"bool",t(10,3))]),(16.,0.,0.))
    def test_provider_prior(self):provider_prior()
    def test_range_prior(self):range_prior()
    def test_world_bounds(self):
        t={"m_LocalPosition":{"x":5,"y":0,"z":0},"m_LocalRotation":{"x":0,"y":0,"z":0,"w":1},"m_LocalScale":{"x":-2,"y":1,"z":1}}
        b={"m_Center":{"x":1,"y":0,"z":0},"m_Extent":{"x":2,"y":1,"z":1}}
        self.assertEqual(world_bounds(b,[(True,"bool",t)]),((-1.,-1.,-1.),(7.,1.,1.)))
        b["m_Extent"]["x"]=-1
        with self.assertRaises(h.Unresolved):world_bounds(b,[(True,"bool",t)])
    def test_sphere_box(self):
        b=((2.,-1.,-1.),(3.,1.,1.))
        self.assertEqual(sphere_box((0.,0.,0.),1.,b),"serialized_world_aabb_outside_range")
        self.assertEqual(sphere_box((0.,0.,0.),10.,b),"serialized_world_aabb_inside_range")
        self.assertEqual(sphere_box((0.,0.,0.),2.5,b),"serialized_world_aabb_intersects_or_contains_light")
        self.assertEqual(sphere_box((0.,0.,0.),2.,b),"serialized_world_aabb_range_boundary_unproved")
    def test_range_unknown(self):
        self.assertEqual(point_range_relation(0,[],False,None),"no_eligible_serialized_local_point")
        self.assertEqual(point_range_relation(0,[(None,None,None)],False,None),"point_provider_unproved")
        self.assertEqual(point_range_relation(0,[(1,(0.,0.,0.),2.)],False,None),"source_mesh_bounds_or_transform_unproved")
        self.assertEqual(point_range_relation(0,[(1,None,2.)],False,None),"point_position_or_range_unproved")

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
