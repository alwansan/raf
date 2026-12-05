"""Authenticate the real source scene anchor after full diagnostic route admission.
This is a source metadata/closure inventory, not a Unity export, runtime or repair.
Never emit source owner names, object IDs, coordinates, raw properties or payloads.
"""
import argparse,contextlib,json,math,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_full_route_capture as routes

MAX_NODES=250000
MAX_POINTERS=100000
TYPES={"GameObject","Transform","RectTransform","MeshFilter","MeshRenderer","Mesh","Material","Shader","Texture2D","Texture2DArray","Texture3D","Cubemap","CubemapArray","Light","LightmapSettings","RenderSettings","LightingSettings","LightingDataAsset","LightProbes","ReflectionProbe","Camera","LODGroup","MonoBehaviour","MonoScript","OcclusionCullingData","Terrain","TerrainData","Sprite","AnimationClip","Animator","Animation","AudioSource","RenderTexture"}
FIELDS=("m_Enabled","m_CastShadows","m_ReceiveShadows","m_LightmapIndex","m_LightmapIndexDynamic","m_LightmapTilingOffset","m_LightmapTilingOffsetDynamic","m_LightProbeUsage","m_ReflectionProbeUsage","m_ProbeAnchor","m_LightProbeVolumeOverride","m_StaticBatchInfo","m_StaticBatchRoot","m_RenderingLayerMask","m_SortingLayerID","m_SortingOrder","m_Materials","m_RayTracingMode","m_MotionVectors")
def need(ok):direct.need(ok,"scene_context_contract")
def history():
    routes.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47515658915.json").read_text());q=a["route"]
    need(a["run_id"]==47515658915 and a["job_id"]==145660510835 and a["head_sha"]=="73bf4a1faa53c32da88739345ae424c594e30a75" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_FULL_DIAGNOSTIC_MODULE_PAIRS" and q["observed_target_draws"]==36 and q["complete_contexts"]==q["fixed_exact_contexts"]==q["rollback_exact_contexts"]==12 and q["integrated_exact_contexts"]==q["integrated_unique_contexts"]==8 and q["isolated_full_exact_contexts"]==6 and q["layer_off_on_frames_exact"]==56 and q["both_clean_exit"] is True)
    need(q["original_game_runtime"] is False and q["original_scene_identity_verified"] is False and q["white_mesh_repair_verified"] is False)

def pointers(tree):
    stack=[tree];n=0;rows=[]
    while stack:
        node=stack.pop();n+=1;need(n<=MAX_NODES)
        if isinstance(node,dict):
            if "m_FileID" in node or "m_PathID" in node:
                need(set(node)=={"m_FileID","m_PathID"} and type(node["m_FileID"]) is int and type(node["m_PathID"]) is int)
                rows.append(node);need(len(rows)<=MAX_POINTERS);continue
            stack.extend(node.values())
        elif isinstance(node,(list,tuple)):
            stack.extend(node)
    return rows

def classify_pointer_rows(rows,owner,resolve,lookup):
    c=Counter();classes=Counter();unique=set()
    for p in rows:
        c["total"]+=1
        try:key=resolve(owner,p)
        except Exception:c["invalid_pointer"]+=1;continue
        if key is None:c["null"]+=1;continue
        unique.add(key);c["nonnull"]+=1;c["local" if key[0]==owner else "external"]+=1
        try:status,typ=lookup(key)
        except Exception:status,typ="unproved",None
        need(status in {"typed","owner_unavailable","object_unavailable","unproved"})
        c[status]+=1
        if status=="typed":classes[typ if typ in TYPES else "other"]+=1
    need(c["total"]==c["null"]+c["nonnull"]+c["invalid_pointer"] and c["nonnull"]==c["local"]+c["external"] and c["nonnull"]==sum(c[k] for k in ("typed","owner_unavailable","object_unavailable","unproved")))
    return dict(counts={k:c[k] for k in ("total","null","nonnull","local","external","typed","owner_unavailable","object_unavailable","unproved","invalid_pointer")},distinct_nonnull_targets=len(unique),typed_target_classes=dict(sorted(classes.items())))

def determinant(m):
    need(len(m)==16 and all(math.isfinite(x) for x in m))
    return m[0]*(m[5]*m[10]-m[6]*m[9])-m[1]*(m[4]*m[10]-m[6]*m[8])+m[2]*(m[4]*m[9]-m[5]*m[8])

def world_summary(m,depth):
    d=determinant(m);need(1<=depth<=256 and math.isfinite(d))
    return dict(chain_depth=depth,finite=True,nondegenerate=abs(d)>1e-12,mirrored=d<0,
                world_matrix_identity=all(abs(x-float(i%5==0))<=1e-7 for i,x in enumerate(m)))

def lod_hits(body,owner,rid,resolve):
    lods=body.get("m_LODs")
    if not isinstance(lods,list) or len(lods)>128:return None
    hits=[]
    for i,level in enumerate(lods):
        for p in pointers(level):
            try:k=resolve(owner,p)
            except Exception:return None
            if k==(owner,rid):hits.append(i)
    return hits

def capture(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from tools.gt_original_light_hierarchy.audit import Graph,local,flag,kind
    from tools.gt_distinct_rank_scene_draw import audit as draw
    from tools.gt_active_dummy_graphs import audit as active
    from tools.white_mesh_batch import active_scene_five_materials as cohort
    row=closure.select_multi(rows,materials);owner=row["scene"];rid=row["renderer"];fid=row["filter"]
    need(owner in paths and owner in cohort.owners.SCENES and len(row["material_refs"])==3)
    files={}
    def file(n):
        need(n in paths)
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    def lookup(k):
        if k[0] not in paths:return "owner_unavailable",None
        obj=file(k[0]).objects.get(k[1])
        return ("typed",obj.type.name) if obj is not None else ("object_unavailable",None)
    def obj(k,typ):
        status,actual=lookup(k);need(status=="typed" and actual==typ)
        return file(k[0]).objects[k[1]]
    src=SimpleNamespace(file=file,resolve=resolve,obj=obj)
    out["phase"]="exact_source_scene_anchor"
    refs=cohort.source_graph(src,row)
    need(len(refs)==3 and len(set(refs))==3 and None not in refs)
    f=file(owner);g=Graph(list(f.objects.values()))
    state,go=active.context(g,rid);need(state=="active")
    rd=g.body(rid);fd=g.body(fid);need(resolve(owner,fd["m_Mesh"])==tuple(row["mesh"]))
    need(obj(tuple(row["mesh"]),"Mesh").type.name=="Mesh")
    material_shaders=[resolve(k[0],obj(k,"Material").read_typetree(check_read=False)["m_Shader"]) for k in refs]
    need(material_shaders[0]==shader and material_shaders[1]==material_shaders[2]!=shader)
    for k in material_shaders:obj(k,"Shader")
    skeys=((23,owner,rid),(33,owner,fid),(21,*tuple(row["material"])),(43,*tuple(row["mesh"])))
    ctx=draw.source_context(file,skeys)
    w=world_summary(ctx["source_world"],ctx["source_chain_depth"])
    need(w["nondegenerate"])
    out.update(original_source_scene_anchor_exact=True,original_source_naturally_active=True,ordered_material_edges_exact=3,source_shader_objects=2,source_mesh_edge_exact=True,source_world=w,source_renderer_field_presence={k:k in rd for k in FIELDS})
    out["phase"]="scene_dependency_inventory"
    out["renderer_pointer_census"]=classify_pointer_rows(pointers(rd),owner,resolve,lookup)
    out["owner_component_census"]=dict(sorted(Counter(t if t in TYPES else "other" for t in (g.table[i].type.name for i in g.ids(go))).items()))
    scene_classes=Counter();settings={};lights=Counter();lod=Counter();members=[]
    for i,o in g.table.items():
        typ=o.type.name
        if typ not in ("Camera","Light","RenderSettings","LightmapSettings","LightingSettings","ReflectionProbe","LightProbes","LODGroup","OcclusionCullingData"):continue
        scene_classes[typ]+=1
        try:d=g.body(i)
        except Exception:
            if typ=="LODGroup":lod["unreadable"]+=1
            elif typ=="Light":lights["unreadable"]+=1
            elif typ in ("RenderSettings","LightmapSettings","LightingSettings","LightProbes","OcclusionCullingData"):settings.setdefault(typ,[]).append({"decoded":False})
            continue
        if typ=="LODGroup":
            hits=lod_hits(d,owner,rid,resolve)
            if hits is None:lod["unproved"]+=1;continue
            lod["decoded"]+=1
            if hits:
                lod["groups_referencing_renderer"]+=1;lod["renderer_memberships"]+=len(hits)
                members.append(dict(lod_count=len(d["m_LODs"]),member_ordinals=hits,enabled=flag(d.get("m_Enabled"))[0]))
        elif typ=="Light":
            try:
                light_go=local(d["m_GameObject"],g.table,{("GameObject",1)})
                need(i in g.ids(light_go))
                chain=g.chain(g.transform_for(light_go),light_go);enabled=flag(d.get("m_Enabled"))[0]
                if enabled is None or any(x[0] is None for x in chain):lights["activity_unproved"]+=1;continue
                if enabled and all(x[0] is True for x in chain):
                    lights["serialized_active"]+=1;mask=d.get("m_CullingMask")
                    if isinstance(mask,dict):mask=mask.get("m_Bits")
                    if type(mask) is int:
                        lights["active_culling_mask_known"]+=1
                        lights["active_includes_renderer_layer"]+=bool(mask&(1<<ctx["source_layer"]))
                else:lights["serialized_inactive"]+=1
            except Exception:lights["activity_unproved"]+=1
        elif typ in ("RenderSettings","LightmapSettings","LightingSettings","LightProbes","OcclusionCullingData"):
            q=classify_pointer_rows(pointers(d),owner,resolve,lookup)
            settings.setdefault(typ,[]).append(dict(decoded=True,pointers=q))
    need(sum(scene_classes.values())<=MAX_NODES and len(members)<=128)
    out.update(scene_context_object_counts=dict(sorted(scene_classes.items())),
               source_lod_membership_census=dict(sorted(lod.items())),source_lod_memberships=members,
               source_light_activity_census=dict(sorted(lights.items())),
               source_scene_settings_pointer_census=settings,
               source_scene_context_inventory_complete=True,
               original_scene_export_identity_verified=False,
               scene_dependency_closure_verified=False,
               original_scene_runnable=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_payload_exported=False,original_scene_identity_verified=False,XAPK=False)
    try:
        history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        cfg=SimpleNamespace(manifest=a.manifest,out=a.out,run_id=a.run_id,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            # Do not emit the general source census; this lane only publishes
            # the explicitly allowlisted scene context fields collected above.
            private={"status":"INCONCLUSIVE"}
            def hook(*args):
                capture(*args[:-1],o)
            direct.run(cfg,private,multi_geometry_hook=hook)
            need(private["source_owners_rehashed"] is True and o["original_source_scene_anchor_exact"] is True and o["source_scene_context_inventory_complete"] is True)
        o.update(status="OBSERVED_ORIGINAL_SOURCE_SCENE_CONTEXT",phase="complete",source_owners_rehashed=True,stream_payloads_acquired=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="scene_context_contract" if str(e)=="scene_context_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_ORIGINAL_SCENE_CONTEXT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_SOURCE_SCENE_CONTEXT" else 2

class Controls(unittest.TestCase):
    def test_nested(self):
        self.assertEqual(pointers({"a":[{"m_FileID":0,"m_PathID":2},{"b":{"m_FileID":1,"m_PathID":0}}]}),[{"m_FileID":1,"m_PathID":0},{"m_FileID":0,"m_PathID":2}])
    def test_malformed(self):
        with self.assertRaises(ValueError):pointers({"m_FileID":0,"m_PathID":"2"})
    def test_census(self):
        ps=[{"m_FileID":0,"m_PathID":0},{"m_FileID":0,"m_PathID":2},{"m_FileID":1,"m_PathID":3},{"m_FileID":1,"m_PathID":3}]
        def resolve(o,p):return None if p["m_PathID"]==0 else (o if p["m_FileID"]==0 else "external",p["m_PathID"])
        q=classify_pointer_rows(ps,"owner",resolve,lambda k:("typed","Material") if k[0]=="owner" else ("owner_unavailable",None))
        self.assertEqual(q["counts"]["nonnull"],3);self.assertEqual(q["distinct_nonnull_targets"],2);self.assertEqual(q["counts"]["owner_unavailable"],2);self.assertEqual(q["typed_target_classes"],{"Material":1})
    def test_world(self):
        m=[float(i%5==0) for i in range(16)];self.assertTrue(world_summary(m,1)["world_matrix_identity"]);m[0]=-1;self.assertTrue(world_summary(m,2)["mirrored"]);m[0]=0;self.assertFalse(world_summary(m,2)["nondegenerate"])
    def test_lod(self):
        resolve=lambda o,p:(o,p["m_PathID"])
        d={"m_LODs":[{"renderers":[{"renderer":{"m_FileID":0,"m_PathID":2}}]},{"renderers":[]}]}
        self.assertEqual(lod_hits(d,"owner",2,resolve),[0]);self.assertEqual(lod_hits(d,"owner",3,resolve),[])
    def test_history(self):history()
if __name__=="__main__":raise SystemExit(main())
