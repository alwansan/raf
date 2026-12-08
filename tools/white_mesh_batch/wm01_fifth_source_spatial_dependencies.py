"""Fifth original spatial light and serialized lighting dependency audit.

Reuse the exact three authenticated renderer graphs and same already-staged
owner inventory. Geometry is a broad phase on serialized mesh AABBs, not
proof of vertex extrema, actual illumination or runtime visibility.
No original positions, bounds, ranges, names, identifiers or payload output.
"""
import argparse,json,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_fifth_source_light_retry as census
from tools.white_mesh_batch import wm01_fifth_source_ambient as ambient
from tools.white_mesh_batch import wm01_second_cohort_light_spatial as geometry
from tools.white_mesh_batch import wm01_second_cohort_ambient_context as dependencies
from tools.gt_original_light_hierarchy.audit import local,kind,flag,vec,qnorm,rotation_chain

context=census.light;scope=census.scope;tx=census.tx
need=census.need
TYPES={0:1,2:105}
CASES=(0,1,2)
RANGE_POSSIBLE={"box_inside_serialized_range","intersects_serialized_range","boundary_uncertain"}

def history():
    expected=ambient.history()
    # Previous second-cohort spatial math was executed on different meshes.
    # It is methodological evidence only, never reuse those range counts.
    dependencies.history()
    return expected

def renderer_box(g,go,owner,orig,paths,file):
    from scripts.w1_probe_original_shader_links import resolve_pointer
    ids=g.ids(go)
    rr=[i for i in ids if kind(g.table[i])==("MeshRenderer",23)]
    ff=[i for i in ids if kind(g.table[i])==("MeshFilter",33)]
    need(len(rr)==len(ff)==1)
    rid,fid=rr[0],ff[0]
    need(all(local(g.body(i)["m_GameObject"],g.table,{("GameObject",1)})==go for i in (rid,fid)))
    need(flag(g.body(rid).get("m_Enabled"))[0] is True)
    key=resolve_pointer(owner,[x.path for x in file(owner).externals],g.body(fid)["m_Mesh"])
    need(key is not None and key[0] in paths)
    mesh=file(key[0]).objects.get(key[1]);need(mesh is not None and mesh.type.name=="Mesh")
    chain=g.chain(g.transform_for(go),go)
    need(scope.first.sample_chain_values(chain,g.body(go)["m_Layer"])==orig)
    c,e=geometry.bounds(mesh.read_typetree(check_read=False))
    c,e=geometry.world_box(geometry.draw.world(chain),c,e)
    return dict(renderer=rid,filter=fid,mesh=key,layer=orig["layer"],chain=orig,center=c,extent=e)

def light_rows(g):
    for j,o in g.table.items():
        if o.type.name!="Light":continue
        d=g.body(j);go=local(d["m_GameObject"],g.table,{("GameObject",1)});need(j in g.ids(go))
        chain=g.chain(g.transform_for(go),go);enabled=flag(d.get("m_Enabled"))[0]
        need(enabled is not None and all(a is not None for a,_,_ in chain))
        if not(enabled and all(a for a,_,_ in chain)):continue
        typ=d["m_Type"];need(type(typ) is int and typ in TYPES)
        try:
            m=geometry.draw.world(chain);p=geometry.finite3((m[3],m[7],m[11]))
            trs=[(a,qnorm(vec(td["m_LocalRotation"],("x","y","z","w"))),vec(td["m_LocalPosition"],("x","y","z")),vec(td["m_LocalScale"],("x","y","z"))) for a,_,td in chain]
            f=geometry.finite3(rotation_chain(trs))
        except Exception:p=f=None
        yield dict(type=typ,position=p,forward=f,range=d.get("m_Range"),angle=d.get("m_SpotAngle"),mask=d.get("m_CullingMask"))

def classify(box,lights):
    c,e=box["center"],box["extent"];counts=Counter();by_type={0:Counter(),2:Counter()};cones=Counter()
    for d in lights:
        counts["active_lights"]+=1;typ=d["type"];need(typ in TYPES)
        if context.mask_state(d["mask"],box["layer"])!="included":
            counts["mask_not_admitted"]+=1;continue
        if d["position"] is None or d["forward"] is None:
            counts["transform_unproved"]+=1;continue
        counts["world_transform_admitted"]+=1
        st=geometry.range_state(d["position"],c,e,d["range"]);by_type[typ][st]+=1
        if typ==0 and st in RANGE_POSSIBLE:
            try:cone=geometry.spot_state(d["position"],c,e,d["forward"],d["angle"])
            except Exception:cone="unknown_spot_transform"
            cones[cone]+=1
    need(counts["active_lights"]==sum(map(sum,(x.values() for x in by_type.values())))+counts["transform_unproved"]+counts["mask_not_admitted"])
    need(sum(cones.values())==sum(by_type[0][k] for k in RANGE_POSSIBLE))
    for k in ("active_lights","mask_not_admitted","transform_unproved","world_transform_admitted"):counts[k]+=0
    outside=sum(x["outside_serialized_range"] for x in by_type.values())
    excluded=outside+cones["outside_serialized_spot_cone"]
    return dict(case_index=box["case_index"],source_mesh_edge_exact=True,source_world_bounds_serialized_affine_enclosure=True,
        counts=dict(counts),point_range_classes=dict(by_type[2]),spot_range_classes=dict(by_type[0]),spot_cone_classes=dict(cones),
        outside_range_count=outside,geometrically_excluded_count=excluded,
        not_geometrically_excluded_count=counts["active_lights"]-excluded,
        all_active_lights_outside_serialized_range=counts["active_lights"]>0 and outside==counts["active_lights"])

def observe(src,chosen,expected):
    paths=context.staged_owners(src);file=context.restricted_file(src,paths);rows=[]
    def hook(G,go,d,ego,owner,export_owner,t,orig,h,c):
        need(owner in paths)
        box=renderer_box(G,go,owner,orig,paths,file)
        rows.append(dict(box,case_index=len(rows),owner=owner,graph=G))
    r,q=context.observe(scope.observe,src,chosen,admitted_scene_count=census.COUNT,hierarchy_hook=hook)
    need(dict(q,source_rehash_gate_passed=True)==expected)
    need(r["inventory_unchanged"] and r["original_renderer_filter_mesh_graphs_exact"]==r["mesh_geometry_exact"]==3)
    need([z["case_index"] for z in rows]==list(CASES) and len({z["renderer"] for z in rows})==3 and len({z["owner"] for z in rows})==1)
    g=rows[0]["graph"];owner=rows[0]["owner"];need(all(z["graph"] is g for z in rows) and len(g.table)==census.COUNT)
    lights=list(light_rows(g));need(Counter(z["type"] for z in lights)==TYPES)
    spatial=[classify(z,lights) for z in rows]
    need(all(z["counts"]["active_lights"]==106 for z in spatial))
    chosen=[dict(row=dict(renderer=z["renderer"])) for z in rows]
    chains={z["renderer"]:z["chain"] for z in rows}
    settings=dependencies.audit(g,chosen,chains,owner,paths,file,src.records)
    need([z["case_index"] for z in settings["cases"]]==list(CASES))
    need(context.staged_owners(src)==paths)
    return dict(cases=spatial,lighting_dependencies=settings,source_light_context_historical_exact=True,exact_renderer_graphs=3,
        additional_source_owners_acquired=False,additional_stream_providers_acquired=False,actual_vertex_bounds_verified=False,runtime_contribution_verified=False)

def stage(a,o):
    expected=history();old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        b=old(cfg,src,chosen);o["phase"]="spatial_and_dependencies"
        captured.update(observe(src,chosen,expected));return b
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
    finally:tx.identity_plan=old
    need(rc==0 and captured["exact_renderer_graphs"]==3)
    o.update(captured,source_rehash_gate_passed=True,status="OBSERVED_FIFTH_SOURCE_SPATIAL_AND_DEPENDENCIES",phase="complete")

class Controls(unittest.TestCase):
    def test_history(self):history()
    def box(self):return dict(case_index=0,layer=0,center=(0,0,0),extent=(1,1,1))
    def point(self,position=(10,0,0),r=2,mask=1):
        return dict(type=2,position=position,forward=(0,0,1),range=r,angle=None,mask=mask)
    def test_range_and_uncertainty(self):
        rows=[self.point(),self.point((0,0,0),3),self.point((10,0,0),9),self.point((10,0,0),0),self.point(None),self.point(mask=0)]
        q=classify(self.box(),rows)
        self.assertEqual(q["point_range_classes"],{"outside_serialized_range":1,"box_inside_serialized_range":1,"boundary_uncertain":1,"unknown_range":1})
        self.assertEqual(q["counts"]["transform_unproved"],1);self.assertEqual(q["counts"]["mask_not_admitted"],1)
        self.assertEqual(q["not_geometrically_excluded_count"],5);self.assertFalse(q["all_active_lights_outside_serialized_range"])
    def test_spot_exclusion_is_not_range_exclusion(self):
        spot=dict(self.point((0,0,10),20),type=0,angle=60)
        q=classify(self.box(),[spot])
        self.assertEqual(q["spot_range_classes"],{"box_inside_serialized_range":1})
        self.assertEqual(q["spot_cone_classes"]["outside_serialized_spot_cone"],1)
        self.assertEqual(q["outside_range_count"],0);self.assertEqual(q["geometrically_excluded_count"],1)
        self.assertFalse(q["all_active_lights_outside_serialized_range"])
        spot["forward"]=(0,0,-1);q=classify(self.box(),[spot])
        self.assertEqual(q["not_geometrically_excluded_count"],1)
    def test_all_outside_and_no_vacuous_success(self):
        q=classify(self.box(),[self.point()]*105+[dict(self.point(),type=0,angle=60)])
        self.assertTrue(q["all_active_lights_outside_serialized_range"])
        self.assertEqual(q["geometrically_excluded_count"],106)
        self.assertEqual(q["not_geometrically_excluded_count"],0)
        self.assertFalse(classify(self.box(),[])["all_active_lights_outside_serialized_range"])
    def test_affine_bound_and_dependency_sentinel(self):
        m=[0,-2,0,10,3,0,0,20,0,0,-4,30,0,0,0,1]
        self.assertEqual(geometry.world_box(m,(1,2,3),(2,3,4)),((6,23,18),(6,6,16)))
        self.assertEqual(dependencies.lightmap_index(65535,0),"none")
        self.assertEqual(dependencies.lightmap_index(0,0),"index_outside_table")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage"));p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--run-id");p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,original_lighting_reproduced=False,actual_unity_build=False,actual_guest=False,original_payload_exported=False,production_modified=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_FIFTH_SPATIAL_DEPENDENCY_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_source_census=False)
    else:
        try:stage(a,o)
        except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_SPATIAL_DEPENDENCIES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("AUTHORED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
