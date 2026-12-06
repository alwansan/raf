"""Source-only exact second-cohort scene-light metadata census.

Selection prefix is copied exactly from the admitted deterministic chooser
and checked against that file before any original acquisition. No stream,
export, scene import, light modification or GPU contribution claim.
"""
import argparse,contextlib,json,math,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_second_sample_cohort_payload as second
from tools.white_mesh_batch import wm01_original_scene_context as context
from tools.gt_original_light_hierarchy.audit import Graph,local,flag,vec,qnorm,rotation_chain
prior=second.prior;tx=second.tx;closure=second.closure;direct=second.direct
native=second.native;geo=second.geo;need=second.need
provider_admitted=second.provider_admitted;distinct_second=second.distinct_second
source_sample_chain=second.source_sample_chain
FIELDS=("m_Type","m_Color","m_Intensity","m_Range","m_SpotAngle","m_InnerSpotAngle",
    "m_CullingMask","m_RenderMode","m_Lightmapping","m_LightShadowCasterMode","m_Shadows",
    "m_BounceIntensity","m_ColorTemperature","m_UseColorTemperature","m_Cookie","m_RenderingLayerMask")
RENDER_FIELDS=("m_AmbientMode","m_AmbientSkyColor","m_AmbientEquatorColor","m_AmbientGroundColor",
    "m_AmbientIntensity","m_ReflectionIntensity","m_Sun","m_SkyboxMaterial","m_CustomReflection",
    "m_DefaultReflectionMode","m_DefaultReflectionResolution","m_ReflectionBounces","m_Fog",
    "m_FogColor","m_FogMode","m_FogDensity","m_IndirectSpecularColor","m_HaloStrength")
RENDERER_FIELDS=("m_Enabled","m_LightmapIndex","m_LightmapIndexDynamic","m_LightmapTilingOffset",
    "m_LightmapTilingOffsetDynamic","m_LightProbeUsage","m_ReflectionProbeUsage","m_ProbeAnchor",
    "m_RenderingLayerMask","m_CastShadows","m_ReceiveShadows")
def history():
    second.history();context.history()
    a=tx.load(Path("clients/WHITE_MESH/actual-47551036997.json"));q=a["observation"]
    need(a["run_id"]==47551036997 and a["conclusion"]=="success" and a["head_sha"]=="d74379318db2ca7f2a7ccebad608b455de60f1c7")
    need(q["selected_new_graphs"]==q["source_sample_hierarchy_admitted"]==4 and q["source_sample_hierarchy_depths"]=={"7":1,"9":3})
    b=tx.load(Path("clients/WHITE_MESH/actual-47586229523.json"));need(b["conclusion"]=="success" and b["head_sha"]=="fc64475a726cdab5bf3d7af4233225773e571d25")
    need([x["case_index"] for x in b["observation"]]==[0,3] and all(x["phase"]=="complete" and x["historical_aba_counters_exact"] is True and x["raster"]["repeat_and_light_rollback_exact"] is True for x in b["observation"]))
    need([x["raster"]["views"][1]["baseline_white_black"] for x in b["observation"]]==[12,9])
    s=Path(second.__file__).read_text();mine=Path(__file__).read_text()
    def selection(t,tail):
        i=t.index("\ndef capture(")+1;return t[i:t.index(tail,i)]
    need(selection(s,"    del g;gc.collect()")==selection(mine,"    # End exact selection prefix."))
    return q

def enum(v,allowed):
    return str(v) if type(v) is int and v in allowed else "unknown"

def finite(v):
    return type(v) in (int,float) and math.isfinite(v)

def mask(v):
    if isinstance(v,dict):v=v.get("m_Bits")
    return v&0xffffffff if type(v) is int and -(1<<31)<=v<=0xffffffff else None

def mask_state(v,layer):
    v=mask(v)
    return "unknown" if v is None else "included" if v&(1<<layer) else "excluded"

def finite_color(v):
    return isinstance(v,dict) and all(k in v and finite(v[k]) for k in ("r","g","b","a"))

def illumination(g,chosen,chains,owner,paths,file):
    from scripts.w1_probe_original_shader_links import resolve_pointer
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    def lookup(k):
        if k[0] not in paths:return "owner_unavailable",None
        o=file(k[0]).objects.get(k[1])
        return ("typed",o.type.name) if o is not None else ("object_unavailable",None)
    cases=[]
    for i,c in enumerate(chosen):
        rid=c["row"]["renderer"];r=g.body(rid);q=chains[rid]
        cases.append(dict(case_index=i,source_hierarchy_depth=len(q["chain"]),
            renderer_field_presence={k:k in r for k in RENDERER_FIELDS},
            renderer_pointer_census=context.classify_pointer_rows(context.pointers(r),owner,resolve,lookup),
            active_light_mask_counts=Counter(),active_directional_mask_counts=Counter()))
    counts=Counter();types=Counter();active_types=Counter();mapping=Counter();modes=Counter();shadow_types=Counter();present=Counter();settings=[]
    for i,obj in g.table.items():
        typ=obj.type.name
        if typ in ("RenderSettings","LightmapSettings","LightingSettings","LightProbes","ReflectionProbe"):
            if typ=="ReflectionProbe":
                counts["reflection_probe_headers"]+=1;continue
            try:
                r=g.body(i)
                item=dict(type=typ,decoded=True,pointers=context.classify_pointer_rows(context.pointers(r),owner,resolve,lookup))
                if typ=="RenderSettings":
                    item.update(field_presence={k:k in r for k in RENDER_FIELDS},ambient_mode=enum(r.get("m_AmbientMode"),{0,1,3,4}),ambient_intensity_finite=finite(r.get("m_AmbientIntensity")),
                        reflection_intensity_finite=finite(r.get("m_ReflectionIntensity")))
                settings.append(item)
            except Exception:settings.append(dict(type=typ,decoded=False))
        if typ!="Light":continue
        counts["light_headers"]+=1
        try:
            d=g.body(i);counts["light_decoded"]+=1
            go=local(d["m_GameObject"],g.table,{("GameObject",1)});need(i in g.ids(go))
            chain=g.chain(g.transform_for(go),go);enabled=flag(d.get("m_Enabled"))[0]
            need(enabled is not None and all(a is not None for a,_,_ in chain))
            active=enabled and all(a for a,_,_ in chain)
            counts["complete_hierarchy"]+=1;counts["serialized_active" if active else "serialized_inactive"]+=1
        except Exception:
            counts["activity_unproved"]+=1;continue
        t=enum(d.get("m_Type"),{0,1,2,3,4});types[t]+=1
        if not active:continue
        active_types[t]+=1
        mapping[enum(d.get("m_Lightmapping"),{1,2,4})]+=1
        modes[enum(d.get("m_RenderMode"),{0,1,2})]+=1
        sh=d.get("m_Shadows");shadow_types[enum(sh.get("m_Type") if isinstance(sh,dict) else None,{0,1,2})]+=1
        for k in FIELDS:present[k]+=k in d
        counts["active_color_finite"]+=finite_color(d.get("m_Color"))
        counts["active_intensity_finite"]+=finite(d.get("m_Intensity"))
        counts["active_intensity_positive"]+=finite(d.get("m_Intensity")) and d["m_Intensity"]>0
        counts["active_range_finite"]+=finite(d.get("m_Range"))
        try:
            trs=[(a,qnorm(vec(td.get("m_LocalRotation"),("x","y","z","w"))),vec(td.get("m_LocalPosition"),("x","y","z")),vec(td.get("m_LocalScale"),("x","y","z"))) for a,_,td in chain]
            rotation_chain(trs);counts["active_finite_trs_and_forward"]+=1
        except Exception:counts["active_trs_unproved"]+=1
        for j,c in enumerate(chosen):
            st=mask_state(d.get("m_CullingMask"),chains[c["row"]["renderer"]]["layer"])
            cases[j]["active_light_mask_counts"][st]+=1
            if t=="1":cases[j]["active_directional_mask_counts"][st]+=1
    need(counts["light_headers"]==107 and counts["serialized_active"]==106 and counts["serialized_inactive"]==1 and counts["activity_unproved"]==0)
    need(sum(types.values())==107 and sum(active_types.values())==106)
    for x in cases:
        need(sum(x["active_light_mask_counts"].values())==106 and sum(x["active_directional_mask_counts"].values())==active_types["1"])
    return dict(source_light_counts=dict(counts),all_light_type_enum_counts=dict(types),active_light_type_enum_counts=dict(active_types),
        active_lightmapping_enum_counts=dict(mapping),active_render_mode_enum_counts=dict(modes),active_shadow_type_enum_counts=dict(shadow_types),
        active_light_field_presence=dict(present),scene_settings=settings,cases=cases,
        runtime_contribution_verified=False,original_lighting_reproduced=False)

def capture(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    anchor=closure.select_multi(rows,materials);other=tx.shader_identity(paths,rows,materials,shader);key=(other["owner"],other["path_id"])
    keys=(shader,key)
    out["phase"]="source_nonanchor_sample_descriptors"
    mats,rs=prior.source_scope(paths,keys,materials,out)
    anchor_mats={tuple(x) for x in anchor["material_refs"] if x is not None};anchor_mesh=tuple(anchor["mesh"])
    pairs={}
    for r in rs:
        if r["scene"]!=anchor["scene"] or r["renderer"]==anchor["renderer"] or len(r["refs"])!=1 or r["refs"][0] not in mats:continue
        k=r["refs"][0]
        if mats[k]["shader"]!=1 or k in anchor_mats or r["mesh"]==anchor_mesh:continue
        pair=(k,r["mesh"])
        if pair not in pairs or r["renderer"]<pairs[pair]["renderer"]:pairs[pair]=r
    out["source_new_single_slot_pairs_in_anchor_scene"]=len(pairs)
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    def obj(k,typ):
        o=file(k[0]).objects.get(k[1]);need(o is not None and o.type.name==typ);return o
    # Bounded descriptor work; spread material identities before repeats.
    ordered=sorted(pairs)
    first=[];rest=[];seen=set()
    for p in ordered:
        (first if p[0] not in seen else rest).append(p);seen.add(p[0])
    examined=(first+rest)[:128]
    issues=Counter();items=[];texture_cache={};mesh_cache={}
    for mk,mesh in examined:
        r=pairs[(mk,mesh)]
        try:
            if mesh not in mesh_cache:
                mt=obj(mesh,"Mesh").read_typetree(check_read=False)
                q=direct.mesh_observation(mt,records)
                need(q["submeshes"]==1 and q["out_of_vertex_range_indices"]==0 and q["vertex_count"]<=direct.MAX_VERTICES and q["triangles"]<=direct.MAX_TRIANGLES)
                name,off,size=geo.source_stream_descriptor(mt["m_StreamData"])
                mesh_cache[mesh]=(name if size else None,q["vertex_extent"])
            name,mesh_bytes=mesh_cache[mesh]
        except Exception:issues["mesh_descriptor_unadmitted"]+=1;continue
        providers={name} if name else set();targets=mats[mk]["textures"]
        try:
            need(0<len(targets)<=8)
            for k in sorted(targets):
                if k not in texture_cache:
                    n,off,size,desc=native.descriptor(obj(k,"Texture2D").read_typetree(check_read=False))
                    need("Raft_Data/"+n in records and 0<=off and off+size<=records["Raft_Data/"+n][1])
                    texture_cache[k]=(n,size,desc)
                providers.add(texture_cache[k][0])
        except Exception:issues["texture_descriptor_unadmitted"]+=1;continue
        if not provider_admitted(providers,records):issues["provider_budget_unadmitted"]+=1;continue
        items.append(dict(row=r,material=mk,mesh=mesh,textures=targets,providers=providers,mesh_bytes=mesh_bytes))
    first,old_providers,chosen,providers,remaining=distinct_second(items,records)
    old_targets={k for c in first for k in c["textures"]}
    old_mips=sum(texture_cache[k][2]["mips"] for k in old_targets)
    old_bytes=sum(texture_cache[k][1] for k in old_targets)
    old_provider_bytes=sum(records["Raft_Data/"+n][1] for n in old_providers)
    # Historical aggregate commitments verify deterministic reproduction,
    # not independent original identity disclosure. Exact identities stay private.
    need(len(pairs)==571 and len(examined)==len(items)==128 and len(old_targets)==13 and old_mips==135 and old_bytes==10879256 and len(old_providers)==2 and old_provider_bytes==312860000)
    targets={k for c in chosen for k in c["textures"]}
    out.update(first_cohort_selection_reproduced=True,first_cohort_excluded_materials=4,first_cohort_excluded_meshes=4,remaining_descriptor_pairs=remaining,second_material_overlap_with_first=0,second_mesh_overlap_with_first=0,second_texture_overlap_with_first=len(targets&old_targets))
    out.update(source_descriptor_pairs_examined=len(examined),source_descriptor_pairs_admitted=len(items),source_descriptor_rejections=dict(issues),selected_new_graphs=len(chosen),selected_new_materials=len({c["material"] for c in chosen}),selected_new_meshes=len({c["mesh"] for c in chosen}),selected_new_textures=len(targets),selected_source_texture_mips=sum(texture_cache[k][2]["mips"] for k in targets),selected_source_texture_bytes=sum(texture_cache[k][1] for k in targets),selected_provider_count=len(providers),selected_provider_bytes=sum(records["Raft_Data/"+n][1] for n in providers))
    need(len(chosen)==4 and provider_admitted(providers,records) and out["selected_source_texture_bytes"]<=128*1024**2)
    out["phase"]="new_sample_source_hierarchy"
    g=Graph(list(file(anchor["scene"]).objects.values()))
    chains={};depths=Counter();failures=Counter()
    for c in chosen:
        r=c["row"]
        try:
            chain=source_sample_chain(g,r["renderer"],r["filter"])
            chains[r["renderer"]]=chain;depths[str(len(chain["chain"]))]+=1
        except Exception as e:
            failures[type(e).__name__]+=1
    out.update(source_sample_hierarchy_depths=dict(depths),source_sample_hierarchy_admitted=len(chains),source_sample_hierarchy_failure_types=dict(failures))
    need(len(chains)==len(chosen))
    # End exact selection prefix.
    old=history()
    keys=("selected_new_graphs","selected_new_materials","selected_new_meshes","selected_new_textures",
          "selected_source_texture_mips","selected_source_texture_bytes","selected_provider_count","selected_provider_bytes",
          "second_material_overlap_with_first","second_mesh_overlap_with_first","second_texture_overlap_with_first",
          "source_sample_hierarchy_depths","source_sample_hierarchy_admitted")
    need(all(out[k]==old[k] for k in keys))
    out["phase"]="original_light_context"
    out["light_context"]=illumination(g,chosen,chains,anchor["scene"],paths,file)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,white_mesh_repair_verified=False,
        original_lighting_reproduced=False,original_payload_exported=False,XAPK=False)
    try:
        history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            private={"status":"INCONCLUSIVE"}
            direct.run(cfg,private,multi_geometry_hook=lambda *args:capture(*args[:-1],o))
            need(private["source_owners_rehashed"] is True and len(o["light_context"]["cases"])==4)
        o.update(status="OBSERVED_SECOND_COHORT_ORIGINAL_LIGHT_CONTEXT",phase="complete",source_owners_rehashed=True,stream_payloads_acquired=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SECOND_COHORT_LIGHT_CONTEXT "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history_and_exact_selection_prefix(self):history()
    def test_masks(self):
        self.assertEqual(mask_state({"m_Bits":-1},31),"included")
        self.assertEqual(mask_state(4,2),"included")
        self.assertEqual(mask_state(4,3),"excluded")
        self.assertEqual(mask_state(True,0),"unknown")
        self.assertEqual(mask_state(1<<32,0),"unknown")
    def test_schema(self):
        self.assertEqual(enum(1,{0,1,2}),"1");self.assertEqual(enum(True,{0,1,2}),"unknown")
        self.assertTrue(finite_color(dict(r=1,g=0,b=.5,a=1)))
        self.assertFalse(finite_color(dict(r=float("nan"),g=0,b=0,a=1)))

if __name__=="__main__":raise SystemExit(main())
