"""Source-only ambient dependency closure, not an ambient rendering replay.

Exact preceding ambient/spatial census must reproduce before inspection.
Read authenticated owner metadata only; no external texture streams, export,
Unity build or public original values, names, hashes or object identities.
"""
import argparse,contextlib,json,re,tempfile,unittest
from collections import Counter,deque
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_second_cohort_ambient_context as ambient
from scripts.w1_probe_original_shader_links import resolve_pointer

base=ambient.base
need=base.need
TYPES={"Material","Shader","Cubemap","Texture2D","Texture2DArray","RenderTexture","LightingSettings","LightingDataAsset","LightProbes","ReflectionProbe","Light"}
EXPAND={"Material","LightingSettings"}
TEXTURES={"Cubemap","Texture2D","Texture2DArray","RenderTexture"}
MAX_NODES=64
MAX_BODY=8*1024**2

def history():
    old,sp=ambient.history()
    r=base.tx.load(Path("clients/WHITE_MESH/actual-47598448277.json"))
    need(r["run_id"]==47598448277 and r["job_id"]==145920898461 and r["head_sha"]=="d011b0491e53e398e28ca4541989fa910cedddca")
    need(r["conclusion"]=="success" and r["authored_controls"]==4)
    q=r["observation"]
    need(q["status"]=="OBSERVED_SECOND_COHORT_AMBIENT_DEPENDENCY_CONTRACT" and q["historical_context_and_spatial_exact"] is q["source_owners_rehashed"] is True)
    c=q["ambient_context"]
    need(c["render_settings"]["enum_fields"]["m_AmbientMode"]=="1" and c["render_settings"]["trilight_colors_all_equal"] is False)
    need(c["lightmap_settings"]["serialized_lightmap_count"]==0 and len(c["cases"])==4)
    return old,sp,c

def color_space(v):
    return str(v) if type(v) is int and v in (0,1) else "unproved"

def color_contract(d):
    colors=[d.get(k) for k in ambient.COLORS[:3]]
    need(all(base.finite_color(c) for c in colors))
    vals=[c[k] for c in colors for k in ("r","g","b","a")]
    return dict(trilight_colors=3,finite_components=len(vals),negative_components=sum(x<0 for x in vals),
        above_one_components=sum(x>1 for x in vals),distinct_colors=len({tuple(c[k] for k in ("r","g","b","a")) for c in colors}),
        ambient_intensity_positive=base.finite(d.get("m_AmbientIntensity")) and d["m_AmbientIntensity"]>0,
        reflection_intensity_positive=base.finite(d.get("m_ReflectionIntensity")) and d["m_ReflectionIntensity"]>0)

def material_contract(d):
    props=d.get("m_SavedProperties")
    if not isinstance(props,dict):return {"schema":"unproved"}
    out={"schema":"observed"}
    for name in ("m_TexEnvs","m_Floats","m_Colors","m_Ints"):
        v=props.get(name)
        if v is None:out[name]={"state":"absent"};continue
        if not isinstance(v,list) or len(v)>4096:out[name]={"state":"unproved"};continue
        out[name]={"state":"observed","entries":len(v)}
    out["shader_pointer_present"]="m_Shader" in d
    return out

def texture_header(d):
    w,h,m=d.get("m_Width"),d.get("m_Height"),d.get("m_MipCount")
    good=lambda x:type(x) is int and x>0
    return dict(dimensions_positive=good(w) and good(h),square=good(w) and good(h) and w==h,
        mip_count_positive=good(m),texture_format_field=type(d.get("m_TextureFormat")) is int,
        texture_color_space=color_space(d.get("m_ColorSpace")),stream_descriptor_present=isinstance(d.get("m_StreamData"),dict))

def safe_read(obj):
    size=getattr(obj,"byte_size",None)
    if type(size) is not int or not 0<size<=MAX_BODY:return None,"body_size_unadmitted"
    try:
        d=obj.read_typetree(check_read=False)
        return (d,"decoded") if isinstance(d,dict) else (None,"body_schema_unadmitted")
    except Exception:return None,"body_decode_unproved"

def audit(g,chosen,chains,owner,paths,file,records,previous):
    need(ambient.audit(g,chosen,chains,owner,paths,file,records)==previous)
    def unique(typ):
        ids=[i for i,o in g.table.items() if o.type.name==typ];need(len(ids)==1)
        return g.body(ids[0])
    rs=unique("RenderSettings");lm=unique("LightmapSettings")
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    def lookup(k):
        if k[0] not in paths:return "owner_unavailable",None
        obj=file(k[0]).objects.get(k[1])
        return ("typed",obj.type.name) if obj is not None else ("object_unavailable",None)
    def edge(n,p):
        try:k=resolve(n,p)
        except Exception:return None,"invalid"
        if k is None:return None,"null"
        s,t=lookup(k)
        if s=="typed":return k,"typed_"+(t if t in TYPES else "other")
        return k,ambient.pointer_status(p,n,resolve,lookup,records,set())
    root_counts=Counter();nested_counts=Counter();body_states=Counter();queue=deque();seen=set()
    role_states={}
    for label,d in (("render",rs),("lightmap",lm)):
        for p in base.context.pointers(d):
            k,s=edge(owner,p);root_counts[s]+=1
            if k is not None and s.startswith("typed_"):queue.append((k,0))
    for label,d,key in (("skybox",rs,"m_SkyboxMaterial"),("lighting",lm,"m_LightingSettings"),
                        ("reflection",rs,"m_CustomReflection"),("sun",rs,"m_Sun"),("spot_cookie",rs,"m_SpotCookie")):
        role_states[label]=edge(owner,d.get(key))[1] if key in d else "absent"
    need(role_states["skybox"]=="typed_Material" and role_states["lighting"]=="typed_LightingSettings")
    material=[];textures=[];typed=Counter();material_shader=Counter()
    while queue:
        k,depth=queue.popleft()
        if k in seen:continue
        seen.add(k);need(len(seen)<=MAX_NODES)
        s,t=lookup(k);need(s=="typed")
        typed[t if t in TYPES else "other"]+=1
        if t not in EXPAND|TEXTURES:continue
        obj=file(k[0]).objects[k[1]]
        d,state=safe_read(obj);body_states[t+":"+state]+=1
        if d is None:continue
        if t in TEXTURES:
            textures.append({"type":t,**texture_header(d)});continue
        if t=="Material":
            material.append(material_contract(d))
            material_shader[edge(k[0],d.get("m_Shader"))[1] if "m_Shader" in d else "absent"]+=1
        for p in base.context.pointers(d):
            child,status=edge(k[0],p);nested_counts[status]+=1
            if child is not None and status.startswith("typed_"):
                if depth<2:queue.append((child,depth+1))
                elif child not in seen:body_states["depth_unadmitted"]+=1
    # Only acquired/authenticated owners are searched, never assume these are
    # all original project owners or infer project color space from a texture.
    need(len(paths)<=128)
    player=Counter()
    for n in sorted(paths):
        for obj in file(n).objects.values():
            if obj.type.name!="PlayerSettings":continue
            player["headers"]+=1;need(player["headers"]<=8)
            d,state=safe_read(obj);player[state]+=1
            if d is not None:
                for field in ("m_ActiveColorSpace","m_ColorSpace"):
                    player[field+":"+(color_space(d[field]) if field in d else "absent")]+=1
    return dict(trilight_source_contract=color_contract(rs),direct_roles=role_states,
        direct_edge_counts=dict(root_counts),nested_edge_counts=dict(nested_counts),
        distinct_typed_targets=dict(typed),bounded_body_states=dict(body_states),
        material_saved_property_headers=material,material_shader_edges=dict(material_shader),
        texture_descriptor_headers=textures,acquired_owner_player_settings=dict(player),
        acquired_owner_count=len(paths),reflection_probe_scene_headers=sum(o.type.name=="ReflectionProbe" for o in g.table.values()),
        original_skybox_shader_payload_verified=False,reflection_texture_payload_verified=False,
        original_player_color_space_runtime_verified=False,original_ambient_rendered=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_payload_exported=False,
        original_lighting_reproduced=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        old,sp,previous=history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
        original=base.illumination
        def hook(*args):
            records=args[3]
            def observe(g,chosen,chains,owner,paths,file):
                q=original(g,chosen,chains,owner,paths,file)
                need(q==old and ambient.spatial.spatial(g,chosen,chains,owner,paths,file)==sp)
                o["phase"]="ambient_closure";o["historical_context_and_spatial_exact"]=True
                o["closure"]=audit(g,chosen,chains,owner,paths,file,records,previous)
                o["historical_ambient_exact"]=True
                return q
            base.illumination=observe
            try:base.capture(*args[:-1],{})
            finally:base.illumination=original
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            private={"status":"INCONCLUSIVE"};base.direct.run(cfg,private,multi_geometry_hook=hook)
            need(private["source_owners_rehashed"] is True and o["historical_ambient_exact"] is True)
        o.update(status="OBSERVED_SECOND_COHORT_AMBIENT_CLOSURE",phase="complete",source_owners_rehashed=True,stream_payloads_acquired=False)
    except Exception as e:
        o.pop("closure",None);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_AMBIENT_CLOSURE "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_color(self):
        c=dict(r=.1,g=.2,b=.3,a=1);d={k:dict(c) for k in ambient.COLORS[:3]}
        d[ambient.COLORS[0]]["r"]=1.25
        d.update(m_AmbientIntensity=1,m_ReflectionIntensity=1)
        q=color_contract(d);self.assertEqual(q["distinct_colors"],2);self.assertEqual(q["above_one_components"],1)
        self.assertEqual(q["finite_components"],12)
    def test_material(self):
        q=material_contract({"m_SavedProperties":{"m_TexEnvs":[1,2],"m_Floats":[]}})
        self.assertEqual(q["m_TexEnvs"]["entries"],2);self.assertEqual(q["m_Ints"]["state"],"absent")
        self.assertEqual(material_contract({})["schema"],"unproved")
    def test_texture(self):
        self.assertTrue(texture_header({"m_Width":4,"m_Height":4,"m_MipCount":3})["square"])
        self.assertFalse(texture_header({"m_Width":True,"m_Height":1})["dimensions_positive"])
        self.assertEqual(color_space(True),"unproved");self.assertEqual(color_space(1),"1")
    def test_read_bounds(self):
        self.assertEqual(safe_read(SimpleNamespace(byte_size=MAX_BODY+1))[1],"body_size_unadmitted")
        self.assertEqual(safe_read(SimpleNamespace(byte_size=1,read_typetree=lambda **kw: {"a":1}))[1],"decoded")

if __name__=="__main__":raise SystemExit(main())
