#!/usr/bin/env python3
"""Rejoin the exact rank17 original scene renderer to its source geometry.
Source-only: no inferred mesh/transform/slot identity, no exported GUID or runtime claim."""
import argparse,contextlib,json,subprocess
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_seventeenth_weighted_residual_property_join as prop
from scripts import gt_verify_original_mesh_export as geo

BASE,need=prop.BASE,prop.need
src=prop.seventeenth
dep=src.dep
PROPERTY=BASE/"p05-seventeenth-weighted-residual-property-join-actual-49203569357.json"
STACK=BASE/"p05-rank17-texture-stack-persistence-actual-49413066171.json"
MESH_KINDS=("MeshRenderer","SkinnedMeshRenderer")
STATES=("unsupported_renderer_class","renderer_pointer_unresolved","gameobject_unresolved","meshfilter_absent_or_ambiguous","mesh_pointer_unresolved","mesh_object_missing_or_wrong_type","mesh_geometry_unsupported","mesh_geometry_verified")
def previous():
    prop.previous()
    r=json.loads(PROPERTY.read_text());s=json.loads(STACK.read_text());q=r["observed"];v=s["observed"]
    for receipt,run,head in ((r,49203569357,"b146eccf09d841226fab72afb8f633a17643da87"),(s,49413066171,"996756a8d8c06e809debba7c112bda036216c073")):
        need(receipt["run"]==run and receipt["head"]==head and receipt["conclusion"]=="success" and receipt["actual_observed"] and receipt["independent_aggregate_pass"] and receipt["cleanup_pass"] and receipt["artifact_api_and_upload_log_digest_agree"],"prior_receipt")
    need(q["exact_prior_candidate_replay"] and q["source_scene_slots"]==1 and q["source_all_owner_slots"]==18 and q["selected_source_materials"]==2 and sorted((x["scene_slots"],x["all_owner_slots"],x["saved_family_counts"]["float"],x["declared_texture_saved_bound"]) for x in q["anonymous_material_observations"])==[(0,15,21,2),(1,3,34,5)],"prior_property_scope")
    need(s["strict_stack_gate_pass"] and v["source_texture_stack_persistence_verified"] and v["all_source_saved_property_families_restored"] and v["source_serialized_keywords_restored"] and v["source_invalid_keywords_persisted"]==4 and v["saved_numeric_entries"]==59 and v["bound_slots"]==7 and v["rows"][0]["saved_float_entries"]==34 and v["rows"][0]["bound_slots"]==5 and v["rows"][1]["saved_float_entries"]==21 and v["rows"][1]["bound_slots"]==2 and not v["original_material_binding_verified"],"prior_stack_scope")
    return q
def selected_slots(cap):
    out=[]
    for key,(kind,slots,state) in cap["renderers"].items():
        if slots is None:continue
        for i,ptr in enumerate(slots):
            m,code=src.fan.material_target(key[0],ptr,cap["tables"],cap["materials"],cap["extra"])
            if code=="original_material" and cap["shader_of"].get(m)==cap["target"]:
                out.append((key,kind,i,len(slots),m))
    scenes=[x for x in out if x[0][0] in src.SCENES]
    need(len(out)==18 and len(scenes)==1 and len({x[4] for x in out})==2,"scene_slot_replay")
    selected=scenes[0]
    need(sum(x[4]==selected[4] for x in out)==3,"scene_material_weight")
    return selected
def flag(value):
    return bool(value) if type(value) in (bool,int) and value in (0,1) else None
def checked_env(root,pins,owner):
    import UnityPy
    path=root/owner
    need("Raft_Data/"+owner in pins and dep.zip2.fingerprint(path)==pins["Raft_Data/"+owner][1:],"owner_pin")
    return UnityPy.load(str(path))
def local_pointer(tree,key,objects,kind):
    try:f,p=dep.typed_pointer(tree[key])
    except (ValueError,TypeError,KeyError):return None
    obj=objects.get(p)
    return p if f==0 and obj is not None and obj.type.name==kind else None
def component_refs(tree,objects):
    out=[]
    v=tree.get("m_Component")
    if type(v) is not list or len(v)>4096:return None
    for item in v:
        try:f,p=dep.typed_pointer(item["component"])
        except (ValueError,KeyError,TypeError):return None
        if f!=0 or p not in objects:return None
        out.append(p)
    return out if len(out)==len(set(out)) else None
def ancestry(go,objects):
    # Only follow exact local Transform/GameObject membership and m_Father.
    # A missing/external/cyclic link is not treated as an active root.
    result=dict(ancestry_state="unresolved",ancestry_gameobjects=0,active_count=0,inactive_count=0,unknown_active_count=0,serialized_hierarchy_active=None)
    seen=set();current=go;expected_transform=None
    while len(seen)<256:
        obj=objects.get(current)
        if current in seen:
            result["ancestry_state"]="cycle";break
        if obj is None or obj.type.name!="GameObject":break
        g=obj.read_typetree(check_read=False);refs=component_refs(g,objects)
        if refs is None:break
        transforms=[p for p in refs if objects[p].type.name in ("Transform","RectTransform")]
        if len(transforms)!=1 or (expected_transform is not None and transforms[0]!=expected_transform):break
        t=objects[transforms[0]].read_typetree(check_read=False)
        if local_pointer(t,"m_GameObject",objects,"GameObject")!=current:break
        seen.add(current);result["ancestry_gameobjects"]+=1
        v=flag(g.get("m_IsActive"))
        result["active_count" if v is True else "inactive_count" if v is False else "unknown_active_count"]+=1
        try:f,p=dep.typed_pointer(t["m_Father"])
        except (ValueError,KeyError,TypeError):break
        if f==0 and p==0:
            result["ancestry_state"]="root_reached"
            result["serialized_hierarchy_active"]=False if result["inactive_count"] else True if not result["unknown_active_count"] else None
            break
        if f!=0 or p==0 or p not in objects or objects[p].type.name not in ("Transform","RectTransform"):break
        parent=objects[p].read_typetree(check_read=False)
        current=local_pointer(parent,"m_GameObject",objects,"GameObject")
        if current is None:break
        expected_transform=p
    else:result["ancestry_state"]="depth_budget"
    return result
def source_mesh(a,root,pins,tree):
    name,offset,size=geo.source_stream_descriptor(tree["m_StreamData"])
    if size:
        rel="Raft_Data/"+name
        need(rel in pins and offset+size<=pins[rel][1],"mesh_stream_extent")
        patterns=["/RAFT_FILE_MANIFEST.tsv","/Raft/"+rel+("/*" if pins[rel][0]=="split" else "")]
        cp=subprocess.run(["git","-C",str(a.checkout),"sparse-checkout","set","--no-cone","--",*patterns],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
        need(cp.returncode==0,"mesh_stream_checkout")
        st=dep.zip2.stage(a.checkout,a.work/"rank17-mesh-stream",[rel],byte_budget=2*1024**3)
        need(st["files_selected"]==1 and st["original_bytes_verified"]==pins[rel][1] and st["file_sha256_and_size_verified"],"mesh_stream_stage")
        payload_root=a.work/"rank17-mesh-stream/Raft/Raft_Data"
    else:payload_root=root
    observed=set()
    g=geo.source_geometry(tree,payload_root,pins,observed)
    need(len(observed)==int(bool(size)),"mesh_stream_replay")
    vc=g["vertex_count"];rows=g["submesh_ranges"];ic=g["index_buffer"][0];fmt=g["index_format"]
    need(type(vc) is int and 0<=vc<=10000000 and fmt in (0,1) and type(ic) is int and ic>=0 and 0<=len(rows)<=4096,"mesh_population")
    width=2 if fmt==0 else 4
    need(ic%width==0,"index_buffer_extent")
    ranges=[]
    for row in rows:
        first,count,topology,base,first_vertex,vertex_count=row
        need(all(type(x) is int for x in row) and min(row)>=0 and first%width==0 and first+count*width<=ic and first_vertex+vertex_count<=vc,"submesh_extent")
        ranges.append(dict(index_count=count,topology=topology,vertex_count=vertex_count))
    channels=g["vertex_channels"]
    need(len(channels)<=32 and all(len(x)==4 and all(type(y) is int and y>=0 for y in x) for x in channels),"vertex_channels")
    return dict(vertex_count=vc,index_count_buffer=ic//width,index_width_bytes=width,vertex_payload_bytes=g["vertex_buffer"][0],
                submesh_count=len(rows),submeshes=ranges,vertex_channel_count=len(channels),
                populated_vertex_channel_count=sum(x[3]>0 for x in channels),
                bind_pose_count=len(g["bind_pose_matrices"]),streamed_vertex_payload=bool(size),streamed_vertex_range_bytes=size,
                source_buffer_sha256_computed=True,source_stream_file_sha256_verified=bool(size),source_submesh_extents_verified=True)
def actual(a):
    expected=previous();cap={}
    weight,select=src.source_weights,src.select_target
    wanted=src.previous()["anonymous_priority"][16]
    def weights(renderers,tables,materials,extra,shader_of,rows):
        q=weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return q
    def target(*args):
        k=select(*args)
        if args[0]==wanted:
            if "target" in cap:need(cap["target"]==k,"target_replay")
            cap["target"]=k
        return k
    with patch.object(src,"source_weights",side_effect=weights),patch.object(src,"select_target",side_effect=target):
        q=prop.actual(a)
    need(q==expected and "target" in cap,"property_replay")
    (owner,pid),kind,slot,total,mat=selected_slots(cap)
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    row=dict(renderer_class=kind,material_slot_ordinal=slot,renderer_material_slots=total,renderer_enabled=None,
             gameobject_active=None,gameobject_component_rejoin=False,ancestry=None,meshfilter_rejoin=False,mesh_pointer_resolved=False,
             mesh_geometry=None,material_slot_submesh_index_exists=False,single_slot_single_submesh=False)
    state="unsupported_renderer_class"
    if kind in MESH_KINDS:
        env=checked_env(root,pins,owner);objs=env.file.objects
        ro=objs.get(pid)
        need(ro is not None and ro.type.name==kind,"renderer_identity")
        r=ro.read_typetree(check_read=False)
        need(len(r["m_Materials"])==total and src.fan.material_target(owner,r["m_Materials"][slot],cap["tables"],cap["materials"],cap["extra"])==(mat,"original_material"),"renderer_slot_replay")
        row["renderer_enabled"]=flag(r.get("m_Enabled"))
        go=local_pointer(r,"m_GameObject",objs,"GameObject")
        state="gameobject_unresolved"
        if go is not None:
            g=objs[go].read_typetree(check_read=False);row["gameobject_active"]=flag(g.get("m_IsActive"));row["ancestry"]=ancestry(go,objs)
            components=g.get("m_Component")
            refs=[]
            if type(components) is list and len(components)<=4096:
                for v in components:
                    if type(v) is dict and "component" in v:
                        try:f,p=dep.typed_pointer(v["component"])
                        except (ValueError,TypeError,KeyError):continue
                        if f==0 and p in objs:refs.append(p)
            row["gameobject_component_rejoin"]=refs.count(pid)==1
            m=r;state="meshfilter_absent_or_ambiguous"
            if kind=="MeshRenderer":
                fs=[]
                for p in refs:
                    if objs[p].type.name=="MeshFilter":
                        t=objs[p].read_typetree(check_read=False)
                        if local_pointer(t,"m_GameObject",objs,"GameObject")==go:fs.append(t)
                row["meshfilter_rejoin"]=len(fs)==1
                m=fs[0] if len(fs)==1 else None
            if m is not None and row["gameobject_component_rejoin"]:
                state="mesh_pointer_unresolved"
                try:mk,_=dep.resolve(owner,dep.typed_pointer(m["m_Mesh"]),cap["tables"])
                except (ValueError,TypeError,KeyError):mk=None
                if mk is not None and mk[0] in cap["tables"]:
                    row["mesh_pointer_resolved"]=True;state="mesh_object_missing_or_wrong_type"
                    menv=env if mk[0]==owner else checked_env(root,pins,mk[0])
                    obj=menv.file.objects.get(mk[1])
                    if obj is not None and obj.type.name=="Mesh":
                        # Source geometry is exact or not admitted. Keep the
                        # authentic renderer/slot evidence if a known decode fails.
                        try:geom=source_mesh(a,root,pins,obj.read_typetree(check_read=False))
                        except (ValueError,KeyError,TypeError,IndexError,OverflowError):state="mesh_geometry_unsupported"
                        else:
                            state="mesh_geometry_verified";row["mesh_geometry"]=geom
                            row["material_slot_submesh_index_exists"]=slot<geom["submesh_count"]
                            row["single_slot_single_submesh"]=total==geom["submesh_count"]==1
                    need(dep.zip2.fingerprint(root/mk[0])==pins["Raft_Data/"+mk[0]][1:],"mesh_owner_changed")
        need(dep.zip2.fingerprint(root/owner)==pins["Raft_Data/"+owner][1:],"renderer_owner_changed")
    need(state in STATES,"state")
    return dict(status="OBSERVED_P05_RANK17_SCENE_GEOMETRY_SOURCE",prior_property_run=49203569357,
                prior_stack_persistence_run=49413066171,exact_property_replay=True,
                source_scene_material_slots=1,source_all_owner_material_slots=18,source_materials=2,scene_material_all_owner_slots=3,scene_material_persistence_ordinal=0,
                source_renderer_material_rejoin=True,source_renderer_row=row,geometry_state=state,
                original_source_geometry_verified=state=="mesh_geometry_verified",
                serialized_active_static_mesh_candidate=bool(state=="mesh_geometry_verified" and kind=="MeshRenderer" and row["renderer_enabled"] is True and row["ancestry"] is not None and row["ancestry"]["serialized_hierarchy_active"] is True and row["single_slot_single_submesh"]),
                source_object_identifiers_published=False,
                source_payloads_published=False,source_only=True,source_world_transform_verified=False,
                original_export_guid_verified=False,original_variant_execution_verified=False,unity_executed=False,
                production=False,game=False,device=False,XAPK=False)
def selftest():
    previous();prop.selftest()
    need(flag(0) is False and flag(1) is True and flag(True) is True and flag("1") is None and flag(2) is None,"flag_fixture")
    need(geo.source_stream_descriptor(dict(path="",offset=0,size=0))==("",0,0),"stream_fixture")
    try:geo.source_stream_descriptor(dict(path="../wrong.resS",offset=0,size=1))
    except ValueError:pass
    else:raise AssertionError("unsafe provider admitted")
    from types import SimpleNamespace
    class Obj:
        def __init__(self,kind,tree):self.type=SimpleNamespace(name=kind);self.tree=tree
        def read_typetree(self,**kwargs):return self.tree
    def ptr(p):return dict(m_FileID=0,m_PathID=p)
    def go(active,p):return Obj("GameObject",dict(m_IsActive=active,m_Component=[dict(component=ptr(p))]))
    def tr(g,f):return Obj("Transform",dict(m_GameObject=ptr(g),m_Father=ptr(f)))
    o={1:go(True,2),2:tr(1,4),3:go(False,4),4:tr(3,0)}
    x=ancestry(1,o);need(x["ancestry_state"]=="root_reached" and x["ancestry_gameobjects"]==2 and x["inactive_count"]==1 and x["serialized_hierarchy_active"] is False,"ancestor_fixture")
    o[3]=go(True,4);need(ancestry(1,o)["serialized_hierarchy_active"] is True,"active_fixture")
    o[4]=tr(3,2);need(ancestry(1,o)["ancestry_state"]=="cycle" and ancestry(1,o)["serialized_hierarchy_active"] is None,"cycle_fixture")
    o[4]=tr(3,99);need(ancestry(1,o)["ancestry_state"]=="unresolved" and ancestry(1,o)["serialized_hierarchy_active"] is None,"unresolved_fixture")
    print("GT_P05_RANK17_SCENE_GEOMETRY_SOURCE_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out))
             and not any(x.exists() for x in (a.work,a.project,a.out)),"paths")
        with (a.out.parent/"gt-p05-rank17-scene-geometry-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK17_SCENE_GEOMETRY_SOURCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"prior_receipt","prior_property_scope","prior_stack_scope","scene_slot_replay","scene_material_weight","target_replay","property_replay","owner_pin","renderer_identity","renderer_slot_replay","mesh_owner_changed","renderer_owner_changed","state","paths"}
        print("GT_P05_RANK17_SCENE_GEOMETRY_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
