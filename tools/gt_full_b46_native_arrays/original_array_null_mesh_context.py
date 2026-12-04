"""Exact source-only null mesh context. Aggregate evidence, not replacement advice."""
import argparse,contextlib,gc,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as d
from tools.gt_full_b46_native_arrays.original_array_expanded_inputs import BASE,need,zip2,resolve_pointer
from tools.gt_full_b46_native_arrays.flagged_renderer_context import renderer_fields
from tools.gt_original_light_hierarchy import audit as h
from tools.gt_remaining_scene_lighting.audit import kind

def pointer_state(owner,ext,p,index):
    if not isinstance(p,dict) or set(p)!={"m_FileID","m_PathID"}:return "unknown_schema",None
    fid,pid=p["m_FileID"],p["m_PathID"]
    if type(fid) is not int or type(pid) is not int or fid<0 or not -(1<<63)<=pid<(1<<63):return "unknown_schema",None
    if pid==0:return ("canonical_null" if fid==0 else "noncanonical_null"),None
    try:k=resolve_pointer(owner,ext,p)
    except ValueError:return "unresolved_external_index",None
    if k[0] not in index:return "unscoped_owner",None
    t=index[k[0]].get(k[1])
    if t=="Mesh":return "typed_mesh",k
    return ("missing_target" if t is None else "other_typed_target"),None

def embedded_mesh_refs(tree,owner,ext,index,budget=65536):
    # Only exact serialized PPtr schema; do not interpret names or opaque blobs.
    todo=[tree];counts=Counter();targets=set();visited=0
    while todo:
        item=todo.pop();visited+=1
        if visited>budget:return counts,targets,False
        if isinstance(item,dict):
            if set(item)=={"m_FileID","m_PathID"}:
                state,k=pointer_state(owner,ext,item,index)
                if state=="typed_mesh":counts[state]+=1;targets.add(k)
                elif state in ("unknown_schema","unresolved_external_index","unscoped_owner","missing_target"):counts["unproved_pointer"]+=1
                continue
            if len(todo)+len(item)>budget:return counts,targets,False
            todo.extend(item.values())
        elif isinstance(item,(list,tuple)):
            if len(todo)+len(item)>budget:return counts,targets,False
            todo.extend(item)
    return counts,targets,True

def rejoin(root,known,index,selected):
    import UnityPy
    filters=defaultdict(list);renderers=[];seen=set()
    for owner in sorted(d.OWNERS):
        rel="Raft_Data/"+owner;rec=known[rel];path=root/"Raft"/rel
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=tuple(x.path for x in f.externals)
        for obj in f.objects.values():
            k=obj.type.name
            if k=="MeshFilter":
                t=obj.read_typetree()
                if "m_GameObject" in t and "m_Mesh" in t:
                    go=resolve_pointer(owner,ext,t["m_GameObject"])
                    if go is not None:filters[go].append((owner,obj.path_id,t["m_Mesh"],ext))
                continue
            if not k.endswith("Renderer"):continue
            t=obj.read_typetree();rows=t.get("m_Materials")
            if not isinstance(rows,list):continue
            need(len(rows)<=4096,"slot_budget")
            matched=[resolve_pointer(owner,ext,p) for p in rows]
            matched=[m for m in matched if m in selected]
            if not matched:continue
            need(len(renderers)<20000 and k=="MeshRenderer" and len(matched)==1,"prior_renderer_scope")
            go=resolve_pointer(owner,ext,t["m_GameObject"]);key=(owner,obj.path_id)
            need(go is not None and key not in seen,"renderer_identity")
            seen.add(key);renderers.append((key,go,matched[0]))
        del f,env;gc.collect()
    need(len(renderers)==866,"prior_renderer_population")
    pending=defaultdict(dict);counts=Counter();typed=set()
    for key,go,mat in renderers:
        choices=filters.get(go,[])
        need(len(choices)==1,"prior_unique_meshfilter")
        fo,fp,p,ext=choices[0]
        state,target=pointer_state(fo,ext,p,index);counts[state]+=1
        if state=="typed_mesh":typed.add(target);continue
        pending[key[0]][key[1]]=(go,fo,fp,mat,state)
    need(counts["typed_mesh"]==825 and len(typed)==180 and sum(map(len,pending.values()))==41,"prior_null_mesh_partition")
    return pending,counts

def context(root,known,index,pending):
    import UnityPy
    c=Counter();fields=Counter();aux=Counter();refcounts=Counter();owners=Counter()
    for owner,rows in sorted(pending.items()):
        rel="Raft_Data/"+owner;rec=known[rel];path=root/"Raft"/rel
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"context_owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=tuple(x.path for x in f.externals);g=h.Graph(f.objects.values())
        for pid,(go,fo,fp,mat,state) in sorted(rows.items()):
            t=g.body(pid);need(kind(g.table[pid])==("MeshRenderer",23),"renderer_type")
            need(resolve_pointer(owner,ext,t["m_GameObject"])==go and sum(resolve_pointer(owner,ext,p)==mat for p in t["m_Materials"])==1,"renderer_material_rejoin")
            c["null_mesh_renderers"]+=1;fields.update(renderer_fields(t))
            for name,label in (("m_AdditionalVertexStreams","additional_vertex_stream"),("m_EnlightenVertexStream","enlighten_vertex_stream")):
                aux[label+"_"+pointer_state(owner,ext,t.get(name),index)[0]]+=1
            try:
                h.require(go[0]==fo==owner,"external_gameobject_or_filter")
                gid=h.local(t["m_GameObject"],g.table,{("GameObject",1)})
                ids=g.ids(gid)
                h.require(pid in ids and fp in ids and kind(g.table[fp])==("MeshFilter",33),"component_membership")
                ft=g.body(fp)
                h.require(h.local(ft["m_GameObject"],g.table,{("GameObject",1)})==gid,"meshfilter_reciprocal_owner")
                h.require(pointer_state(owner,ext,ft["m_Mesh"],index)[0]==state,"mesh_pointer_rejoin")
                c["reciprocal_renderer_meshfilter_owner"]+=1
                try:
                    chain=g.chain(g.transform_for(gid),gid);c["complete_hierarchy"]+=1
                    en,_=h.flag(t.get("m_Enabled"))
                    status="unknown" if en is None or any(x[0] is None for x in chain) else "active" if en and all(x[0] for x in chain) else "inactive"
                    c["serialized_hierarchy_"+status]+=1
                except (h.Unresolved,KeyError,TypeError):c["hierarchy_unproved"]+=1
                candidate_targets=set();coverage=True;others=0
                for i in ids:
                    if i in (pid,fp) or kind(g.table[i])[0] in ("Transform","RectTransform"):continue
                    others+=1;refcounts["other_components"]+=1
                    try:body=g.body(i)
                    except (h.Unresolved,KeyError,TypeError):refcounts["other_component_typetree_unproved"]+=1;coverage=False;continue
                    refs,targets,complete=embedded_mesh_refs(body,owner,ext,index)
                    refcounts.update(refs);candidate_targets.update(targets)
                    refcounts["other_component_scan_complete" if complete else "other_component_scan_budget_exceeded"]+=1
                    coverage=coverage and complete
                if candidate_targets:refcounts["renderers_with_other_component_mesh_refs"]+=1
                elif coverage:refcounts["renderers_without_other_component_mesh_refs_in_scanned_fields"]+=1
                else:refcounts["renderers_other_component_mesh_refs_unproved"]+=1
                refcounts["distinct_candidate_target_sum"]+=len(candidate_targets)
                if not others:refcounts["renderers_without_other_components"]+=1
            except (h.Unresolved,KeyError,TypeError,ValueError):c["reciprocal_context_unproved"]+=1
            owners["scene" if owner.startswith("level") and owner[5:].isdigit() else "asset"]+=1
        del g,f,env;gc.collect()
    need(c["null_mesh_renderers"]==41 and sum(owners.values())==41 and c["reciprocal_renderer_meshfilter_owner"]+c["reciprocal_context_unproved"]==41,"context_partition")
    return dict(context_counts=dict(c),renderer_fields=dict(fields),auxiliary_mesh_pointer_counts=dict(aux),other_component_mesh_reference_counts=dict(refcounts),renderer_owner_scope=dict(owners))

def actual(a,out):
    receipt=json.loads((BASE/"original-array-draw-input-census-actual-47412687978.json").read_text())
    prev=receipt["observed"]["renderer_counts"]
    need(receipt["actual_run"]==47412687978 and receipt["conclusion"]=="success" and prev["mesh_filter_unique"]==866 and prev["null_or_unresolved_mesh_slots"]==41 and prev["typed_mesh_slots"]==825,"prior_receipt")
    known=zip2.manifest(a.zip2);root=a.private.resolve()/"source-owners"
    out["phase"]="source_acquisition";z=zip2.stage(a.zip2,root,["Raft_Data/"+n for n in d.OWNERS],byte_budget=zip2.MAX_BYTES)
    need(z["files_selected"]==82 and z["original_bytes_verified"]==819595355,"source_acquisition")
    out["phase"]="material_scope";index,materials,objects,arrays=d.scan_owners(root,known)
    counts,edges=d.partition(index,materials);groups,states=d.shader_scope(index,edges)
    selected={x[0] for x in edges}
    need(objects==1209137 and len(materials)==1556 and arrays==9 and len(edges)==28 and len(selected)==24 and len(groups)==5 and not states,"material_scope")
    out["phase"]="exact_null_mesh_rejoin";pending,counts=rejoin(root,known,index,selected)
    out["phase"]="source_component_context";result=context(root,known,index,pending)
    need(d.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    out.update(status="OBSERVED_ORIGINAL_ARRAY_NULL_MESH_CONTEXT",phase="complete",source_unchanged=True,source_renderer_slots=866,typed_mesh_slots=825,unresolved_mesh_slots=41,mesh_pointer_states=dict(counts),source_replacement_mesh_selected=False,runtime_mesh_assignment_verified=False,provider_acquired=False,**result)

class Controls(unittest.TestCase):
    def test_null_pointer(self):
        self.assertEqual(pointer_state("a",[],dict(m_FileID=0,m_PathID=0),{}),("canonical_null",None))
        self.assertEqual(pointer_state("a",[],dict(m_FileID=1,m_PathID=0),{}),("noncanonical_null",None))
    def test_typed_pointer(self):
        self.assertEqual(pointer_state("a",[],dict(m_FileID=0,m_PathID=1),{"a":{1:"Mesh"}}),("typed_mesh",("a",1)))
        self.assertEqual(pointer_state("a",[],dict(m_FileID=0,m_PathID=1),{"a":{1:"Material"}}),("other_typed_target",None))
    def test_external(self):
        p=dict(m_FileID=1,m_PathID=1)
        self.assertEqual(pointer_state("a",["b"],p,{"b":{1:"Mesh"}}),("typed_mesh",("b",1)))
        self.assertEqual(pointer_state("a",[],p,{}),("unresolved_external_index",None))
    def test_nested_refs(self):
        x=dict(m_FileID=0,m_PathID=2);c,t,ok=embedded_mesh_refs({"a":[x,x]}, "a",[],{"a":{2:"Mesh"}})
        self.assertEqual((c["typed_mesh"],t,ok),(2,{("a",2)},True))
    def test_budget(self):
        self.assertFalse(embedded_mesh_refs(list(range(10)),"a",[],{},budget=4)[2])

def main():
    p=argparse.ArgumentParser()
    for k in ("zip2","private","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_NULL_MESH_CONTEXT",phase="start",original_payload_exported=False,original_identifiers_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"null-mesh-context.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_ORIGINAL_ARRAY_NULL_MESH_CONTEXT "+json.dumps(out,sort_keys=True));return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
