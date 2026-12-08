"""Bounded fifth original Spot contract, no Unity/guest or light payload export.

Admit only the same one owner, same 3 renderer graphs and exact historical
range partitions. Report scalar validity, enum classes, cookie pointer roles
and transform admissibility, never actual source values or identifiers.
"""
import argparse,json,math,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_fifth_source_spatial_dependencies as sp
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as recovery
from tools.gt_original_light_hierarchy.audit import local,flag,vec,qnorm,rotation_chain
from scripts.w1_probe_original_shader_links import resolve_pointer

context=sp.context;scope=sp.scope;tx=sp.tx;need=sp.need
def history():
    p=recovery.read(48043682345,recovery.AMBIENT)
    s=recovery.read(48048606990,recovery.SPATIAL)
    q=recovery.aggregate(p,s)
    c=json.loads(Path("clients/WHITE_MESH/actual-48058878769.json").read_text())
    need((c["run_id"],c["job_id"],c["head_sha"],c["conclusion"],c["successful_steps"],c["authored_controls"])==(48058878769,147451442512,"e0a833b881f1f6a47318cddf60c14e0741303b3d","success",7,21))
    need(c["source_free"] is True and c["artifact"]["log_and_api_metadata_agree"] is True and c["observation"]==q)
    return sp.history(),s["observation"]

def finite(v):return type(v) in (int,float) and math.isfinite(v)
def bounded(d,k,lo,hi,strict_lower=False):
    if k not in d:return "absent"
    v=d[k]
    if not finite(v):return "unproved"
    return "admitted" if ((lo<v) if strict_lower else (lo<=v)) and v<=hi else "outside_diagnostic_bound"
def enum(d,k,choices):
    if k not in d:return "absent"
    v=d[k];return str(v) if type(v) is int and v in choices else "unproved"
def boolean(d,k):
    if k not in d:return "absent"
    v=flag(d[k])[0];return ("true" if v else "false") if v is not None else "unproved"

def spot_contract(d,chain,owner,resolve,lookup,records,render):
    need(d["m_Type"]==0 and flag(d["m_Enabled"])[0] is True and chain and all(a is True for a,_,_ in chain))
    trs=[]
    for a,_,t in chain:
        trs.append((a,qnorm(vec(t["m_LocalRotation"],("x","y","z","w"))),vec(t["m_LocalPosition"],("x","y","z")),vec(t["m_LocalScale"],("x","y","z"))))
    rotation_chain(trs)
    matrix=sp.geometry.draw.world(chain)
    need(len(matrix)==16 and all(finite(x) for x in matrix))
    scale=dict(nonzero=all(all(x!=0 for x in s) for _,_,_,s in trs),positive=all(all(x>0 for x in s) for _,_,_,s in trs),
               all_unit=all(s==(1.,1.,1.) for _,_,_,s in trs),all_uniform=all(s[0]==s[1]==s[2] for _,_,_,s in trs))
    need(scale["nonzero"])
    scalar={k:bounded(d,k,lo,hi,strict) for k,lo,hi,strict in (("m_Intensity",0,1e6,True),("m_Range",0,1e6,True),("m_SpotAngle",0,179,True),("m_InnerSpotAngle",0,179,False),("m_BounceIntensity",0,1e6,False),("m_ColorTemperature",0,1e6,True),("m_CookieSize",0,1e6,True))}
    color=d.get("m_Color");color_ok=context.finite_color(color)
    color_nonnegative=color_ok and all(color[k]>=0 for k in ("r","g","b","a"))
    angles=scalar["m_SpotAngle"]==scalar["m_InnerSpotAngle"]=="admitted" and d["m_InnerSpotAngle"]<=d["m_SpotAngle"]
    shadow=d.get("m_Shadows");shadow=shadow if isinstance(shadow,dict) else {}
    sh={"type":enum(shadow,"m_Type",{0,1,2}),"resolution":enum(shadow,"m_Resolution",{-1,0,1,2,3}),
        "strength":bounded(shadow,"m_Strength",0,1),"bias":bounded(shadow,"m_Bias",0,1e3),"normal_bias":bounded(shadow,"m_NormalBias",0,1e3),
        "near_plane":bounded(shadow,"m_NearPlane",0,1e6)}
    def role(obj,k,types):
        return sp.dependencies.pointer_status(obj[k],owner,resolve,lookup,records,types) if k in obj else "absent"
    explicit=role(d,"m_Cookie",{"Texture2D"})
    default=role(render,"m_SpotCookie",{"Texture2D"})
    # Null per-light pointer does not prove there is no default cookie.
    cookie_payload_admitted=False
    return dict(source_active_reciprocal_hierarchy=True,source_world_transform_finite=True,source_forward_unit=True,
        scale=scale,scalar_bounds=scalar,color_finite=bool(color_ok),color_nonnegative=bool(color_nonnegative),inner_outer_angle_order_admitted=bool(angles),
        enums={k:enum(d,k,v) for k,v in (("m_RenderMode",{0,1,2}),("m_Lightmapping",{1,2,4}),("m_LightShadowCasterMode",{0,1,2}))},
        flags={k:boolean(d,k) for k in ("m_UseColorTemperature","m_UseBoundingSphereOverride","m_UseViewFrustumForShadowCasterCull")},
        culling_mask_present=type(d.get("m_CullingMask")) is int,rendering_layer_mask_present=type(d.get("m_RenderingLayerMask")) is int,
        shadow=sh,cookie=dict(explicit_light_pointer=explicit,scene_default_pointer=default,payload_admitted=cookie_payload_admitted,effective_runtime_cookie_verified=False),
        # Transform arithmetic and serialized metadata do not verify Unity readback,
        # attenuation, light routing, shadow geometry or default resource semantics.
        numeric_metadata_admitted=bool(color_nonnegative and angles and scalar["m_Intensity"]==scalar["m_Range"]=="admitted"),
        exact_spot_reproduction_admitted=False,runtime_attenuation_verified=False,shadow_casters_reproduced=False)

def observe(src,chosen,expected,previous):
    paths=context.staged_owners(src);file=context.restricted_file(src,paths);rows=[]
    def hook(G,go,d,ego,owner,export_owner,t,orig,h,c):
        need(owner in paths)
        rows.append(dict(sp.renderer_box(G,go,owner,orig,paths,file),case_index=len(rows),owner=owner,graph=G))
    r,q=context.observe(scope.observe,src,chosen,admitted_scene_count=sp.census.COUNT,hierarchy_hook=hook)
    need(dict(q,source_rehash_gate_passed=True)==expected)
    need(r["inventory_unchanged"] and r["original_renderer_filter_mesh_graphs_exact"]==r["mesh_geometry_exact"]==3)
    need([x["case_index"] for x in rows]==[0,1,2] and len({x["owner"] for x in rows})==1 and len({x["renderer"] for x in rows})==3)
    g=rows[0]["graph"];owner=rows[0]["owner"]
    need(all(x["graph"] is g for x in rows) and len(g.table)==sp.census.COUNT)
    lights=list(sp.light_rows(g));need(Counter(x["type"] for x in lights)==sp.TYPES)
    spatial=[sp.classify(x,lights) for x in rows];need(spatial==previous["cases"])
    # Require exactly one active spot by reciprocal hierarchy, not a name or guessed ID.
    selected=[]
    for j,o in g.table.items():
        if o.type.name!="Light":continue
        d=g.body(j)
        if d.get("m_Type")!=0:continue
        go=local(d["m_GameObject"],g.table,{("GameObject",1)});need(j in g.ids(go))
        chain=g.chain(g.transform_for(go),go);enabled=flag(d.get("m_Enabled"))[0]
        need(enabled is not None and all(a is not None for a,_,_ in chain))
        if enabled and all(a for a,_,_ in chain):selected.append((d,chain))
    need(len(selected)==1)
    settings=[i for i,o in g.table.items() if o.type.name=="RenderSettings"];need(len(settings)==1)
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    def lookup(k):
        if k[0] not in paths:return "owner_unavailable",None
        o=file(k[0]).objects.get(k[1]);return ("typed",o.type.name) if o is not None else ("object_unavailable",None)
    d,chain=selected[0];z=spot_contract(d,chain,owner,resolve,lookup,src.records,g.body(settings[0]))
    need(all(context.mask_state(d.get("m_CullingMask"),x["layer"])=="included" for x in rows))
    need(context.staged_owners(src)==paths)
    return dict(source_spatial_history_exact=True,source_light_census_history_exact=True,exact_renderer_graphs=3,active_spot_count=1,
        geometrically_excluded_case_indices=[0,1],possible_case_indices=[2],all_three_masks_included=True,
        additional_source_owners_acquired=False,additional_stream_providers_acquired=False,spot=z,
        original_lighting_reproduced=False,runtime_contribution_verified=False)

def stage(a,o):
    expected,previous=history();old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        b=old(cfg,src,chosen);o["phase"]="spot_contract"
        captured.update(observe(src,chosen,expected,previous));return b
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
    finally:tx.identity_plan=old
    need(rc==0 and captured["active_spot_count"]==1)
    o.update(captured,source_rehash_gate_passed=True,status="OBSERVED_FIFTH_SOURCE_SPOT_CONTRACT",phase="complete")

class Controls(unittest.TestCase):
    def fixture(self):
        d=dict(m_Type=0,m_Enabled=True,m_Intensity=2.,m_Range=10.,m_SpotAngle=60.,m_InnerSpotAngle=30.,m_Color=dict(r=1.,g=.5,b=.25,a=1.),m_Cookie={"m_FileID":0,"m_PathID":0},m_Shadows=dict(m_Type=2,m_Strength=1.,m_Bias=.05,m_NormalBias=.4,m_NearPlane=.1),m_RenderMode=2,m_Lightmapping=4,m_CullingMask=1,m_RenderingLayerMask=1)
        t=dict(m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalScale=dict(x=1.,y=1.,z=1.))
        render=dict(m_SpotCookie={"m_FileID":1,"m_PathID":1})
        return d,[(True,"bool",t)],render
    def evaluate(self,d,chain,render):
        return spot_contract(d,chain,"synthetic",lambda n,p:None if p["m_PathID"]==0 else ("unity default resources",1),lambda k:("owner_unavailable",None),{},render)
    def test_history(self):history()
    def test_cookie_and_shadows_are_not_parity(self):
        q=self.evaluate(*self.fixture())
        self.assertTrue(q["numeric_metadata_admitted"])
        self.assertEqual(q["cookie"]["explicit_light_pointer"],"null")
        self.assertEqual(q["cookie"]["scene_default_pointer"],"builtin_owner_unavailable")
        self.assertEqual(q["shadow"]["type"],"2")
        self.assertFalse(q["exact_spot_reproduction_admitted"])
    def test_invalid_parameters(self):
        d,c,r=self.fixture();d["m_InnerSpotAngle"]=80.;d["m_Range"]=float("nan")
        q=self.evaluate(d,c,r);self.assertFalse(q["numeric_metadata_admitted"])
        self.assertEqual(q["scalar_bounds"]["m_Range"],"unproved")
    def test_invalid_transform(self):
        d,c,r=self.fixture();c[0][2]["m_LocalScale"]["x"]=0
        with self.assertRaises(ValueError):self.evaluate(d,c,r)
    def test_nonuniform_scale_distinguished(self):
        d,c,r=self.fixture();c[0][2]["m_LocalScale"]["x"]=2
        q=self.evaluate(d,c,r);self.assertFalse(q["scale"]["all_uniform"]);self.assertFalse(q["exact_spot_reproduction_admitted"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage"));p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--run-id");p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,actual_unity_build=False,actual_guest=False,original_payload_exported=False,original_lighting_reproduced=False,production_modified=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_FIFTH_SOURCE_SPOT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_source_census=False)
    else:
        try:stage(a,o)
        except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_SOURCE_SPOT "+json.dumps(o,sort_keys=True))
    return 0 if (a.mode=="controls" and o["status"]=="AUTHORED_FIFTH_SOURCE_SPOT_CONTROLS") or (a.mode=="stage" and o["status"]=="OBSERVED_FIFTH_SOURCE_SPOT_CONTRACT" and o["phase"]=="complete") else 2
if __name__=="__main__":raise SystemExit(main())
