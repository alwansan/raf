"""Original ambient, reflection and baked-lighting source contract.

Identify exactly which serialized settings can be reproduced without
inventing dependencies. No source values, names, IDs or payloads published.
A finite color or typed pointer does not establish engine reconstruction.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_second_cohort_light_context as base
from tools.white_mesh_batch import wm01_second_cohort_light_spatial as spatial
from scripts.w1_probe_original_shader_links import resolve_pointer
need=base.need
COLORS=("m_AmbientSkyColor","m_AmbientEquatorColor","m_AmbientGroundColor","m_IndirectSpecularColor","m_FogColor")
SCALARS=("m_AmbientIntensity","m_ReflectionIntensity","m_FogDensity","m_LinearFogStart","m_LinearFogEnd","m_HaloStrength","m_FlareStrength","m_FlareFadeSpeed")
ROLES={"m_Sun":{"Light"},"m_SkyboxMaterial":{"Material"},"m_CustomReflection":{"Cubemap"},"m_SpotCookie":{"Texture2D"},"m_LightingDataAsset":{"LightingDataAsset"},"m_LightingSettings":{"LightingSettings"},"m_LightProbes":{"LightProbes"}}
LIGHTMAP_ROLES={"m_LightmapColor","m_LightmapDir","m_ShadowMask"}
BUILTINS={"unity default resources","unity_builtin_extra","unity editor resources","unity_builtin_default"}
ENUMS={"m_AmbientMode":{0,1,3,4},"m_DefaultReflectionMode":{0,1},"m_FogMode":{1,2,3},"m_LightmapsMode":{0,1}}
def history():
    old=spatial.history()
    a=base.tx.load(Path("clients/WHITE_MESH/actual-47596744586.json"));q=a["observation"]
    need(a["run_id"]==47596744586 and a["job_id"]==145915400192 and a["head_sha"]=="b968eddc94c33917ba72aaf64eebcd5d35296951" and a["conclusion"]=="success" and a["authored_controls"]==4)
    need(q["status"]=="OBSERVED_SERIALIZED_LIGHT_RANGE_BROAD_PHASE" and q["historical_light_context_exact"] is q["source_owners_rehashed"] is True)
    need([x["case_index"] for x in q["cases"]]==[0,3] and all(x["point_range_classes"]=={"outside_serialized_range":105} and x["spot_range_classes"]=={"outside_serialized_range":1} and x["counts"]=={"active_lights":106,"world_transform_admitted":106} for x in q["cases"]))
    return old,q["cases"]

def pointer_status(p,owner,resolve,lookup,records,expected):
    try:k=resolve(owner,p)
    except Exception:return "invalid"
    if k is None:return "null"
    status,typ=lookup(k)
    if status=="typed":return "typed_expected" if typ in expected else "typed_other"
    if status=="owner_unavailable":
        if k[0].casefold() in BUILTINS:return "builtin_owner_unavailable"
        if "Raft_Data/"+k[0] in records:return "manifest_owner_not_acquired"
        return "owner_not_in_manifest"
    return "object_unavailable" if status=="object_unavailable" else "unproved"

def field_status(v,kind):
    if kind=="color":return "finite" if base.finite_color(v) else "unproved"
    return "finite" if base.finite(v) else "unproved"

def scalar_status(d,k,kind):
    if k not in d:return "absent"
    return field_status(d[k],kind)

def shape4(v):
    return type(v) is dict and set(v)=={"x","y","z","w"} and all(base.finite(x) for x in v.values())

def lightmap_index(v,n):
    if type(v) is not int:return "unproved"
    # Unity serialized no-lightmap sentinel may be -1 or ushort 65535.
    if v in (-1,65535):return "none"
    if v in (-2,65534):return "special"
    if 0<=v<n:return "table_index_admitted"
    return "index_outside_table"

def setting_roles(d,owner,resolve,lookup,records):
    roles={};other=Counter()
    for k,v in d.items():
        if k in ROLES:
            roles[k]=pointer_status(v,owner,resolve,lookup,records,ROLES[k])
        elif type(v) is dict and set(v)=={"m_FileID","m_PathID"}:
            other[pointer_status(v,owner,resolve,lookup,records,set())]+=1
    return dict(known_roles=roles,other_direct_pointer_status_counts=dict(other))

def audit(g,chosen,chains,owner,paths,file,records):
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    def lookup(k):
        if k[0] not in paths:return "owner_unavailable",None
        obj=file(k[0]).objects.get(k[1])
        return ("typed",obj.type.name) if obj is not None else ("object_unavailable",None)
    def unique(typ):
        ids=[i for i,o in g.table.items() if o.type.name==typ];need(len(ids)==1)
        return g.body(ids[0])
    d=unique("RenderSettings");lm=unique("LightmapSettings")
    ambient=dict(color_fields={k:scalar_status(d,k,"color") for k in COLORS},scalar_fields={k:scalar_status(d,k,"scalar") for k in SCALARS},
        enum_fields={k:base.enum(d.get(k),v) for k,v in ENUMS.items() if k!="m_LightmapsMode"},
        fog_enabled=base.flag(d.get("m_Fog"))[0],pointer_roles=setting_roles(d,owner,resolve,lookup,records))
    need(ambient["enum_fields"]["m_AmbientMode"]=="1")
    colors=[d.get(k) for k in COLORS[:3]]
    ambient["all_three_trilight_colors_finite"]=all(base.finite_color(x) for x in colors)
    ambient["trilight_colors_all_equal"]=colors[0]==colors[1]==colors[2] if ambient["all_three_trilight_colors_finite"] else None
    ambient["ambient_intensity_positive"]=d["m_AmbientIntensity"]>0 if base.finite(d.get("m_AmbientIntensity")) else None
    ambient["reflection_intensity_positive"]=d["m_ReflectionIntensity"]>0 if base.finite(d.get("m_ReflectionIntensity")) else None
    lmaps=lm.get("m_Lightmaps");need(type(lmaps) is list and len(lmaps)<=4096)
    counts=Counter()
    for row in lmaps:
        need(type(row) is dict)
        for k in LIGHTMAP_ROLES:
            counts[k+":"+ (pointer_status(row[k],owner,resolve,lookup,records,{"Texture2D"}) if k in row else "absent")]+=1
    lighting=dict(serialized_lightmap_count=len(lmaps),lightmap_pointer_role_counts=dict(sorted(counts.items())),
        pointer_roles=setting_roles(lm,owner,resolve,lookup,records),lightmaps_mode=base.enum(lm.get("m_LightmapsMode"),ENUMS["m_LightmapsMode"]))
    cases=[]
    for i,c in enumerate(chosen):
        rid=c["row"]["renderer"];r=g.body(rid);need(rid in chains)
        cases.append(dict(case_index=i,
            static_lightmap_index_state=lightmap_index(r.get("m_LightmapIndex"),len(lmaps)),
            dynamic_lightmap_index_state=lightmap_index(r.get("m_LightmapIndexDynamic"),0),
            light_probe_usage=base.enum(r.get("m_LightProbeUsage"),{0,1,2,3,4}),
            reflection_probe_usage=base.enum(r.get("m_ReflectionProbeUsage"),{0,1,2,3}),
            cast_shadows=base.enum(r.get("m_CastShadows"),{0,1,2,3}),
            receive_shadows=base.flag(r.get("m_ReceiveShadows"))[0],
            static_lightmap_offset_finite=shape4(r.get("m_LightmapTilingOffset")),
            dynamic_lightmap_offset_finite=shape4(r.get("m_LightmapTilingOffsetDynamic")),
            probe_anchor=pointer_status(r.get("m_ProbeAnchor"),owner,resolve,lookup,records,{"Transform","RectTransform"}),
            probe_volume_override=pointer_status(r.get("m_LightProbeVolumeOverride"),owner,resolve,lookup,records,{"GameObject"})))
    return dict(render_settings=ambient,lightmap_settings=lighting,cases=cases,
        serialized_ambient_contract_observed=True,reflection_payload_verified=False,
        light_probe_sampling_verified=False,baked_lightmap_sampling_verified=False,original_runtime_lighting_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_payload_exported=False,
        original_lighting_reproduced=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        old,sp=history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
        original=base.illumination
        def hook(*args):
            records=args[3]
            def observe(g,chosen,chains,owner,paths,file):
                q=original(g,chosen,chains,owner,paths,file)
                need(q==old and spatial.spatial(g,chosen,chains,owner,paths,file)==sp)
                o["historical_context_and_spatial_exact"]=True;o["phase"]="ambient_settings"
                o["ambient_context"]=audit(g,chosen,chains,owner,paths,file,records)
                return q
            base.illumination=observe
            try:base.capture(*args[:-1],{})
            finally:base.illumination=original
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            private={"status":"INCONCLUSIVE"};base.direct.run(cfg,private,multi_geometry_hook=hook)
            need(private["source_owners_rehashed"] is True and len(o["ambient_context"]["cases"])==4)
        o.update(status="OBSERVED_SECOND_COHORT_AMBIENT_DEPENDENCY_CONTRACT",phase="complete",source_owners_rehashed=True,stream_payloads_acquired=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_AMBIENT_DEPENDENCY_CONTRACT "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_pointer_states(self):
        def resolve(o,p):return p
        def lookup(k):return ("typed","Material") if k[0]=="loaded" else ("owner_unavailable",None)
        def check(k):return pointer_status(k,"x",resolve,lookup,{"Raft_Data/present":1},{"Material"})
        self.assertEqual(check(None),"null");self.assertEqual(check(("loaded",1)),"typed_expected")
        self.assertEqual(check(("unity_builtin_extra",1)),"builtin_owner_unavailable")
        self.assertEqual(check(("present",1)),"manifest_owner_not_acquired")
        self.assertEqual(check(("missing",1)),"owner_not_in_manifest")
    def test_lightmap_index(self):
        self.assertEqual(lightmap_index(65535,0),"none");self.assertEqual(lightmap_index(-1,0),"none")
        self.assertEqual(lightmap_index(65534,2),"special");self.assertEqual(lightmap_index(1,2),"table_index_admitted")
        self.assertEqual(lightmap_index(2,2),"index_outside_table");self.assertEqual(lightmap_index(True,2),"unproved")
    def test_finite(self):
        self.assertTrue(shape4(dict(x=0,y=0,z=1,w=1)));self.assertFalse(shape4(dict(x=0,y=0,z=1,w=float("nan"))))
        self.assertEqual(scalar_status({},"m_AmbientIntensity","scalar"),"absent")
        self.assertEqual(scalar_status({"m_AmbientIntensity":float("inf")},"m_AmbientIntensity","scalar"),"unproved")

if __name__=="__main__":raise SystemExit(main())
