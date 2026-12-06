"""Read-only original serialized mesh bounds and light range broad phase.
Reproduce exact second-cohort selection and admitted illumination inventory.
No stream acquisition, no runtime light attribution, no exact vertex-bounds
proof, no publication of positions/directions/ranges/object IDs.
"""
import argparse,contextlib,json,math,re,tempfile,unittest
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_second_cohort_light_context as base
from tools.gt_distinct_rank_scene_draw import audit as draw
from tools.gt_original_light_hierarchy.audit import local,flag,vec,qnorm,rotation_chain
from scripts.w1_probe_original_shader_links import resolve_pointer
need=base.need
TARGETS=(0,3)

def history():
    base.history()
    a=base.tx.load(Path("clients/WHITE_MESH/actual-47594096023.json"));q=a["observation"]
    need(a["run_id"]==47594096023 and a["job_id"]==145906949058 and a["head_sha"]=="abac0410b432bc78aaa6514f72495ac8b2e178d1" and a["conclusion"]=="success" and a["authored_controls"]==3)
    need(q["status"]=="OBSERVED_SECOND_COHORT_ORIGINAL_LIGHT_CONTEXT" and q["source_owners_rehashed"] is True and q["stream_payloads_acquired"] is False)
    c=q["light_context"]
    need(c["active_light_type_enum_counts"]=={"0":1,"2":105} and c["source_light_counts"]["serialized_active"]==106)
    need(len(c["cases"])==4 and all(x["active_light_mask_counts"]=={"included":106} for x in c["cases"]))
    return c

def finite3(v):
    need(type(v) in (tuple,list) and len(v)==3 and all(base.finite(x) and abs(x)<=1e12 for x in v))
    return tuple(float(x) for x in v)

def v3(d):
    need(type(d) is dict and all(k in d for k in ("x","y","z")))
    return finite3(tuple(d[k] for k in ("x","y","z")))

def world_box(m,center,extents):
    need(len(m)==16 and all(base.finite(x) for x in m) and m[12:]==[0,0,0,1])
    c=finite3(center);e=finite3(extents);need(all(x>=0 for x in e))
    # Exact affine enclosure of the serialized local axis-aligned box.
    wc=finite3(tuple(sum(m[4*i+j]*c[j] for j in range(3))+m[4*i+3] for i in range(3)))
    we=finite3(tuple(sum(abs(m[4*i+j])*e[j] for j in range(3)) for i in range(3)))
    need(max(we)>0)
    return wc,we

def bounds(tree):
    d=tree["m_LocalAABB"];need(type(d) is dict)
    # Unity serialized AABB uses m_Center/m_Extent. Refuse unknown schemas.
    c=v3(d["m_Center"]);e=v3(d["m_Extent"]);need(all(x>=0 for x in e) and max(e)>0)
    return c,e

def distance_interval(p,c,e):
    p,c,e=map(finite3,(p,c,e));need(all(x>=0 for x in e))
    delta=[abs(a-b) for a,b in zip(p,c)]
    return (math.hypot(*(max(0,d-x) for d,x in zip(delta,e))),
            math.hypot(*(d+x for d,x in zip(delta,e))))

def range_state(p,c,e,r):
    if not base.finite(r) or r<=0 or r>1e12:return "unknown_range"
    near,far=distance_interval(p,c,e)
    # Do not classify close floating boundaries as exclusions.
    eps=1e-5*max(1,r,near,far,*map(abs,p),*map(abs,c))
    if near>r+eps:return "outside_serialized_range"
    if far<r-eps:return "box_inside_serialized_range"
    if abs(near-r)<=eps or abs(far-r)<=eps:return "boundary_uncertain"
    return "intersects_serialized_range"

def spot_state(p,c,e,forward,angle):
    if not base.finite(angle) or not 0<angle<180:return "unknown_spot_angle"
    p,c,e,forward=map(finite3,(p,c,e,forward));need(abs(math.hypot(*forward)-1)<1e-6)
    # Enclosing sphere is a conservative relaxation of the transformed AABB.
    # Classification is geometric cone broad phase, not engine attenuation.
    r=math.hypot(*e);v=tuple(b-a for a,b in zip(p,c));d=math.hypot(*v)
    eps=1e-5*max(1,d,r,*map(abs,p),*map(abs,c))
    if d<=r+eps:return "cone_possible_or_origin_in_enclosure"
    theta=math.acos(max(-1,min(1,sum(a*b for a,b in zip(v,forward))/d)))
    alpha=math.asin(min(1,r/d));half=math.radians(angle/2)
    # Only robust positive angular separation permits exclusion.
    if theta-alpha>half+1e-4:return "outside_serialized_spot_cone"
    return "cone_possible_or_origin_in_enclosure"

def spatial(g,chosen,chains,owner,paths,file):
    cases=[]
    for i in TARGETS:
        row=chosen[i]["row"];rid=row["renderer"];fid=row["filter"];key=chosen[i]["mesh"]
        go=local(g.body(rid)["m_GameObject"],g.table,{("GameObject",1)})
        need(local(g.body(fid)["m_GameObject"],g.table,{("GameObject",1)})==go and rid in g.ids(go) and fid in g.ids(go))
        ref=resolve_pointer(owner,[x.path for x in file(owner).externals],g.body(fid)["m_Mesh"])
        need(ref==key and key[0] in paths)
        mesh=file(key[0]).objects.get(key[1]);need(mesh is not None and mesh.type.name=="Mesh")
        chain=g.chain(g.transform_for(go),go);need(len(chain)==len(chains[rid]["chain"]))
        center,extent=bounds(mesh.read_typetree(check_read=False))
        c,e=world_box(draw.world(chain),center,extent)
        layer=chains[rid]["layer"];need(g.body(go)["m_Layer"]==layer)
        cases.append((i,c,e,layer,Counter(),Counter(),Counter()))
    active=Counter()
    for j,obj in g.table.items():
        if obj.type.name!="Light":continue
        d=g.body(j);go=local(d["m_GameObject"],g.table,{("GameObject",1)});need(j in g.ids(go))
        chain=g.chain(g.transform_for(go),go);enabled=flag(d.get("m_Enabled"))[0]
        need(enabled is not None and all(a is not None for a,_,_ in chain))
        if not (enabled and all(a for a,_,_ in chain)):continue
        typ=d["m_Type"];need(type(typ) is int and typ in (0,2));active[typ]+=1
        try:
            m=draw.world(chain);p=finite3((m[3],m[7],m[11]))
            trs=[(a,qnorm(vec(td["m_LocalRotation"],("x","y","z","w"))),vec(td["m_LocalPosition"],("x","y","z")),vec(td["m_LocalScale"],("x","y","z"))) for a,_,td in chain]
            f=rotation_chain(trs)
            # No assumption of scale affecting Light.range. If world TRS
            # fails, leave the source light explicitly unresolved.
            valid=True
        except Exception:valid=False;p=f=None
        for i,c,e,layer,counts,point,spot in cases:
            counts["active_lights"]+=1
            if base.mask_state(d.get("m_CullingMask"),layer)!="included":
                counts["mask_not_admitted"]+=1;continue
            if not valid:
                counts["transform_unproved"]+=1;continue
            counts["world_transform_admitted"]+=1
            st=range_state(p,c,e,d.get("m_Range"))
            (point if typ==2 else spot)[st]+=1
            if typ==0 and st in ("box_inside_serialized_range","intersects_serialized_range","boundary_uncertain"):
                counts["spot_"+spot_state(p,c,e,f,d.get("m_SpotAngle"))]+=1
    need(active=={0:1,2:105})
    out=[]
    for i,c,e,layer,counts,point,spot in cases:
        need(counts["active_lights"]==106 and sum(point.values())+sum(spot.values())+counts["transform_unproved"]+counts["mask_not_admitted"]==106)
        out.append(dict(case_index=i,source_mesh_edge_exact=True,source_world_bounds_serialized_affine_enclosure=True,
            counts=dict(counts),point_range_classes=dict(point),spot_range_classes=dict(spot)))
    return out

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_lighting_reproduced=False,
        actual_vertex_bounds_verified=False,runtime_contribution_verified=False,original_payload_exported=False,XAPK=False)
    try:
        old=history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
        original=base.illumination
        def observe(g,chosen,chains,owner,paths,file):
            q=original(g,chosen,chains,owner,paths,file)
            need(q==old);o["historical_light_context_exact"]=True;o["phase"]="spatial"
            o["cases"]=spatial(g,chosen,chains,owner,paths,file)
            return q
        base.illumination=observe
        try:
            with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                private={"status":"INCONCLUSIVE"};receipt={}
                base.direct.run(cfg,private,multi_geometry_hook=lambda *args:base.capture(*args[:-1],receipt))
                need(private["source_owners_rehashed"] is True and len(o["cases"])==2 and o["historical_light_context_exact"] is True)
        finally:base.illumination=original
        o.update(status="OBSERVED_SERIALIZED_LIGHT_RANGE_BROAD_PHASE",phase="complete",source_owners_rehashed=True,stream_payloads_acquired=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_LIGHT_SPATIAL_CENSUS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_affine_enclosure(self):
        m=[0,-2,0,10,3,0,0,20,0,0,-4,30,0,0,0,1]
        self.assertEqual(world_box(m,(1,2,3),(2,3,4)),((6,23,18),(6,6,16)))
    def test_range(self):
        self.assertEqual(range_state((0,0,0),(10,0,0),(1,1,1),8),"outside_serialized_range")
        self.assertEqual(range_state((0,0,0),(0,0,0),(1,1,1),2),"box_inside_serialized_range")
        self.assertEqual(range_state((0,0,0),(10,0,0),(1,1,1),10),"intersects_serialized_range")
        self.assertEqual(range_state((0,0,0),(10,0,0),(1,1,1),9),"boundary_uncertain")
        self.assertEqual(range_state((0,0,0),(10,0,0),(1,1,1),0),"unknown_range")
    def test_spot(self):
        self.assertEqual(spot_state((0,0,0),(0,0,-10),(1,1,1),(0,0,1),60),"outside_serialized_spot_cone")
        self.assertEqual(spot_state((0,0,0),(0,0,10),(1,1,1),(0,0,1),60),"cone_possible_or_origin_in_enclosure")
        self.assertEqual(spot_state((0,0,0),(0,0,0),(1,1,1),(0,0,1),60),"cone_possible_or_origin_in_enclosure")
        self.assertEqual(spot_state((0,0,0),(0,0,10),(1,1,1),(0,0,1),180),"unknown_spot_angle")

if __name__=="__main__":raise SystemExit(main())
