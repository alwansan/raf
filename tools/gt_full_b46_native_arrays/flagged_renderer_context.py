"""Source-only exact renderer context rejoin for the flagged cohort.
Do not infer actual runtime transform, active state, static batching or lighting.
Only aggregate source field and hierarchy coverage is published.
"""
import argparse,contextlib,gc,json,math,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_remaining_draw_stage as stage
from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as e
from tools.gt_original_light_hierarchy import audit as h
from tools.gt_remaining_scene_lighting.audit import kind

def matmul(a,b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)) for i in range(4))
IDENTITY=tuple(tuple(float(i==j) for j in range(4)) for i in range(4))
def trs(td):
    q=h.qnorm(h.vec(td.get("m_LocalRotation"),("x","y","z","w")))
    p=h.vec(td.get("m_LocalPosition"),("x","y","z"))
    s=h.vec(td.get("m_LocalScale"),("x","y","z"))
    columns=[h.rotate(q,tuple(float(i==j)*s[j] for i in range(3))) for j in range(3)]
    m=tuple(tuple(columns[j][i] for j in range(3))+(p[i],) for i in range(3))+((0.,0.,0.,1.),)
    return m,s

def world_context(chain):
    m=IDENTITY;scales=[]
    for _,_,td in reversed(chain):
        local,scale=trs(td);scales.append(scale);m=matmul(m,local)
        h.require(all(math.isfinite(v) for row in m for v in row),"composed_matrix_nonfinite")
    zero=any(0 in x for x in scales)
    negative=sum(v<0 for x in scales for v in x)
    return dict(zero_scale=zero,negative_scale=bool(negative),odd_negative_scale_parity=bool(negative%2),nonuniform_scale=any(max(x)-min(x)>1e-6 for x in scales))

def renderer_fields(t):
    c=Counter();en,_=h.flag(t.get("m_Enabled"))
    c["enabled_"+("yes" if en is True else "no" if en is False else "unknown")]+=1
    cast=t.get("m_CastShadows")
    c["cast_shadows_"+(str(cast) if type(cast) is int and 0<=cast<=3 else "unknown")]+=1
    receive,_=h.flag(t.get("m_ReceiveShadows"))
    c["receive_shadows_"+("yes" if receive is True else "no" if receive is False else "unknown")]+=1
    for field,label in (("m_LightmapIndex","baked"),("m_LightmapIndexDynamic","dynamic")):
        i=t.get(field)
        state="unassigned" if type(i) is int and i in (-1,65535) else "reserved" if type(i) is int and i==65534 else "assigned_index" if type(i) is int and 0<=i<65534 else "unknown"
        c[label+"_lightmap_"+state]+=1
    for field,label in (("m_LightmapTilingOffset","baked"),("m_LightmapTilingOffsetDynamic","dynamic")):
        try:h.vec(t.get(field),("x","y","z","w"));c[label+"_lightmap_transform_finite"]+=1
        except h.Unresolved:c[label+"_lightmap_transform_unproved"]+=1
    info=t.get("m_StaticBatchInfo")
    count=info.get("subMeshCount") if isinstance(info,dict) else None
    first=info.get("firstSubMesh") if isinstance(info,dict) else None
    state="unknown"
    if type(count) is int and type(first) is int and 0<=first<=65535 and 0<=count<=65535:
        state="recorded_submesh_batch" if count>0 else "zero_submesh_batch"
    c["static_batch_info_"+state]+=1
    root=t.get("m_StaticBatchRoot")
    c["static_batch_root_"+("null" if isinstance(root,dict) and type(root.get("m_PathID")) is int and root["m_PathID"]==0 else "nonnull" if isinstance(root,dict) and type(root.get("m_PathID")) is int else "unknown")]+=1
    return c

def original_renderers(root,known,pairs):
    import UnityPy
    mats={m for _,m in pairs};filters=defaultdict(list);pending=[]
    for owner in sorted(e.direct.OWNERS):
        rel="Raft_Data/"+owner;rec=known[rel];path=root/"Raft"/rel
        e.need(e.zip2.fingerprint(path)==(rec[1],rec[2]),"source_owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
        for obj in f.objects.values():
            k=obj.type.name
            if k=="MeshFilter":
                t=obj.read_typetree()
                if "m_GameObject" in t and "m_Mesh" in t:
                    go=e.resolve_pointer(owner,ext,t["m_GameObject"]);mesh=e.resolve_pointer(owner,ext,t["m_Mesh"])
                    if go is not None:filters[go].append(mesh)
                continue
            if not k.endswith("Renderer"):continue
            t=obj.read_typetree();rows=t.get("m_Materials")
            if not isinstance(rows,list):continue
            e.need(len(rows)<=4096,"renderer_slot_budget")
            matched=[(i,e.resolve_pointer(owner,ext,p)) for i,p in enumerate(rows)]
            matched=[(i,m) for i,m in matched if m in mats]
            if not matched:continue
            e.need(len(pending)<20000,"renderer_context_budget")
            minimal={k:t[k] for k in ("m_GameObject","m_Mesh") if k in t}
            pending.append((owner,obj.path_id,k,tuple(ext),minimal,len(rows),matched))
        del env,f;gc.collect()
    targets=defaultdict(dict);seen=set();slots=0
    for owner,pid,k,ext,t,n,matched in pending:
        _,mesh=e.mesh_for(k,t,owner,ext,filters)
        # Each exact flagged mesh record has one triangle submesh.
        exact=[(i,m) for i,m in matched if n==1 and i==0 and (mesh,m) in pairs]
        if not exact:continue
        e.need(len(exact)==1 and pid not in targets[owner],"renderer_slot_identity")
        i,m=exact[0];targets[owner][pid]=(mesh,m,k);seen.add((mesh,m));slots+=1
    e.need(seen==pairs and slots==630 and sum(map(len,targets.values()))==630,"prior_flagged_renderer_slot_rejoin")
    return targets

def context_census(root,known,targets):
    import UnityPy
    c=Counter();fields=Counter();owner_kinds=Counter();depths=Counter();failures=Counter();owners=Counter()
    for owner,rows in sorted(targets.items()):
        rel="Raft_Data/"+owner;rec=known[rel];path=root/"Raft"/rel
        e.need(e.zip2.fingerprint(path)==(rec[1],rec[2]),"context_owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals];g=h.Graph(f.objects.values())
        category="scene_level" if owner.startswith("level") and owner[5:].isdigit() else "shared_assets" if owner.startswith("sharedassets") else "other_serialized_owner"
        owners[category]+=1
        for pid,(mesh,mat,k) in sorted(rows.items()):
            e.need(pid in g.table and kind(g.table[pid])[0]==k,"renderer_object_identity")
            t=g.body(pid);saved=t["m_Materials"]
            e.need(len(saved)==1 and e.resolve_pointer(owner,ext,saved[0])==mat,"renderer_material_rejoin")
            c["renderers"]+=1;owner_kinds[category]+=1;fields.update(renderer_fields(t))
            try:
                go=h.local(t.get("m_GameObject"),g.table,{("GameObject",1)})
                components=g.ids(go)
                h.require(pid in components,"renderer_owner_component_mismatch")
                if k=="MeshRenderer":
                    mfs=[i for i in components if kind(g.table[i])==("MeshFilter",33)]
                    h.require(len(mfs)==1,"local_meshfilter_count")
                    ft=g.body(mfs[0])
                    h.require(h.local(ft.get("m_GameObject"),g.table,{("GameObject",1)})==go,"meshfilter_owner_component_mismatch")
                    h.require(e.resolve_pointer(owner,ext,ft["m_Mesh"])==mesh,"meshfilter_mesh_identity")
                elif k=="SkinnedMeshRenderer":
                    h.require(e.resolve_pointer(owner,ext,t["m_Mesh"])==mesh,"skinned_mesh_identity")
                else:raise h.Unresolved("unsupported_renderer_class")
                c["reciprocal_renderer_mesh_owner"]+=1
                chain=g.chain(g.transform_for(go),go)
                c["complete_transform_chain"]+=1;depths[str(len(chain)-1)]+=1
                enabled,_=h.flag(t.get("m_Enabled"))
                known_active=enabled is not None and all(x[0] is not None for x in chain)
                state="unknown" if not known_active else "active" if enabled and all(x[0] for x in chain) else "inactive"
                c["serialized_renderer_hierarchy_"+state]+=1
                try:
                    flags=world_context(chain);c["finite_composed_source_trs"]+=1
                    for name,val in flags.items():c[name+"_chains"]+=int(val)
                except h.Unresolved:failures["trs_unproved"]+=1
            except (h.Unresolved,ValueError,KeyError,TypeError):failures["local_hierarchy_or_component_unproved"]+=1
        del g,f,env;gc.collect()
    e.need(c["renderers"]==630 and sum(owner_kinds.values())==630 and sum(depths.values())==c["complete_transform_chain"] and c["finite_composed_source_trs"]+failures["trs_unproved"]==c["complete_transform_chain"],"renderer_context_partition")
    return dict(context_counts=dict(c),owner_counts=dict(owners),renderer_owner_kind_counts=dict(owner_kinds),renderer_field_counts=dict(fields),root_depth_histogram=dict(depths),unproved_context_counts=dict(failures))

def actual(a,out):
    inv={};out["phase"]="prior_exact_source_pairs";stage.inventory(a,inv)
    e.need(inv["phase"]=="complete" and inv["flagged_pairs"]==130 and inv["flagged_slots"]==630 and inv["source_unchanged"],"prior_source_pair_scope")
    p=a.private.resolve();root=p/"source-owners";known=e.zip2.manifest(a.zip2)
    plan=json.loads((p/"flagged-payload-plan.json").read_text())
    pairs={(tuple(x["mesh"]),tuple(x["material"])) for x in plan["selected"]+plan["remaining"]}
    e.need(plan["schema"]==3 and len(pairs)==130,"exact_pair_plan")
    out["phase"]="renderer_slot_identity";targets=original_renderers(root,known,pairs)
    out["phase"]="renderer_hierarchy_context";result=context_census(root,known,targets)
    e.need(e.direct.verify_staged(root,known)==819595355 and e.zip2.manifest(a.zip2)==known,"source_rehash")
    out.update(status="OBSERVED_FLAGGED_RENDERER_ORIGINAL_CONTEXT",phase="complete",source_unchanged=True,exact_source_pairs=130,exact_source_renderer_slots=630,provider_acquired=False,original_world_matrix_values_exported=False,original_runtime_transform_verified=False,original_scene_lighting_verified=False,export_guid_join_verified=False,**result)

class Controls(unittest.TestCase):
    def t(self,p=(0,0,0),s=(1,1,1)):
        return dict(m_LocalRotation=dict(zip("xyzw",(0,0,0,1))),m_LocalPosition=dict(zip("xyz",p)),m_LocalScale=dict(zip("xyz",s)))
    def test_trs_order(self):
        a,_=trs(self.t((1,2,3),(2,3,4)));b,_=trs(self.t((5,6,7)))
        self.assertEqual(tuple(row[3] for row in matmul(a,b)),(11.,20.,31.,1.))
    def test_negative_and_zero(self):
        self.assertEqual(world_context([(True,"bool",self.t(s=(-1,0,2)))]),dict(zero_scale=True,negative_scale=True,odd_negative_scale_parity=True,nonuniform_scale=True))
    def test_invalid_quaternion(self):
        t=self.t();t["m_LocalRotation"]["w"]=0
        with self.assertRaises(h.Unresolved):trs(t)
    def test_field_partition(self):
        c=renderer_fields(dict(m_Enabled=True,m_CastShadows=2,m_ReceiveShadows=False,m_LightmapIndex=65535,m_LightmapIndexDynamic=3,m_StaticBatchInfo=dict(firstSubMesh=0,subMeshCount=1),m_StaticBatchRoot=dict(m_PathID=0)))
        self.assertEqual(c["enabled_yes"],1);self.assertEqual(c["cast_shadows_2"],1);self.assertEqual(c["receive_shadows_no"],1);self.assertEqual(c["baked_lightmap_unassigned"],1);self.assertEqual(c["dynamic_lightmap_assigned_index"],1);self.assertEqual(c["static_batch_info_recorded_submesh_batch"],1);self.assertEqual(c["static_batch_root_null"],1)

def main():
    p=argparse.ArgumentParser()
    for k in ("zip2","private","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE_FLAGGED_RENDERER_CONTEXT",phase="start",original_payload_exported=False,original_identifiers_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"renderer-context.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_RENDERER_CONTEXT "+json.dumps(out,sort_keys=True));return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
