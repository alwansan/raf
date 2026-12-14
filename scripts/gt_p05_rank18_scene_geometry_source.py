#!/usr/bin/env python3
"""Rejoin the exact rank18 original scene renderer to its source geometry.
Source-only: no inferred mesh/transform/slot identity, no exported GUID or runtime claim."""
import argparse,contextlib,json,subprocess
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_material_metadata_source as meta
from scripts import gt_verify_original_mesh_export as geo

BASE,need=meta.BASE,meta.need
p18=meta.p18
src=p18.eighteenth
dep=src.dep
UNIFORM=BASE/"p05-rank18-rank20-numeric-uniform-probe-actual-49338454434.json"
STACK=BASE/"p05-rank18-rank20-texture-stack-persistence-actual-49338049817.json"
MESH_KINDS=("MeshRenderer","SkinnedMeshRenderer")
STATES=("unsupported_renderer_class","renderer_pointer_unresolved","gameobject_unresolved","meshfilter_absent_or_ambiguous","mesh_pointer_unresolved","mesh_object_missing_or_wrong_type","mesh_geometry_unsupported","mesh_geometry_verified")
def previous():
    expected=meta.previous()[18]
    r=json.loads(UNIFORM.read_text());s=json.loads(STACK.read_text());u=r["observed"];v=s["observed"]
    need(r["run"]==49338454434 and r["head"]=="26029407290fa98708446c3ee4119b7863c7f0c1" and r["conclusion"]=="success"
         and r["actual_observed"] and r["uniform_probe_gate_pass"] and r["independent_aggregate_pass"] and r["cleanup_pass"]
         and r["artifact_api_and_upload_log_digest_agree"] and u["diagnostic_clone_only"] and u["diagnostic_reference_uniform_match"]
         and u["diagnostic_clone_uniform_counts"]["authored_reference_bits_exact"]==21 and not u["original_shader_body_executed"]
         and not r["strict_material_gate_pass"],"uniform_receipt")
    need(s["run"]==49338049817 and s["head"]=="bcda840c6560e1371c6a42c27e6ecc3516a020f1" and s["conclusion"]=="success"
         and s["actual_observed"] and s["texture_stack_persistence_gate_pass"] and s["independent_aggregate_pass"] and s["cleanup_pass"]
         and s["artifact_api_and_upload_log_digest_agree"] and v["source_texture_stack_persistence_verified"]
         and v["source_raw_persistence_verified"] and not v["original_material_binding_verified"],"stack_receipt")
    return expected
def selected_slots(cap):
    out=[]
    for key,(kind,slots,state) in cap["renderers"].items():
        if slots is None:continue
        for i,ptr in enumerate(slots):
            m,code=src.fan.material_target(key[0],ptr,cap["tables"],cap["materials"],cap["extra"])
            if code=="original_material" and cap["shader_of"].get(m)==cap["target"]:
                out.append((key,kind,i,len(slots),m))
    need(len(out)==1 and out[0][0][0] in src.SCENES,"scene_slot_replay")
    return out[0]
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
def source_mesh(a,root,pins,tree):
    name,offset,size=geo.source_stream_descriptor(tree["m_StreamData"])
    if size:
        rel="Raft_Data/"+name
        need(rel in pins and offset+size<=pins[rel][1],"mesh_stream_extent")
        patterns=["/RAFT_FILE_MANIFEST.tsv","/Raft/"+rel+("/*" if pins[rel][0]=="split" else "")]
        cp=subprocess.run(["git","-C",str(a.checkout),"sparse-checkout","set","--no-cone","--",*patterns],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
        need(cp.returncode==0,"mesh_stream_checkout")
        st=dep.zip2.stage(a.checkout,a.work/"rank18-mesh-stream",[rel],byte_budget=2*1024**3)
        need(st["files_selected"]==1 and st["original_bytes_verified"]==pins[rel][1] and st["file_sha256_and_size_verified"],"mesh_stream_stage")
        payload_root=a.work/"rank18-mesh-stream/Raft/Raft_Data"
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
    wanted=src.previous()["anonymous_priority"][17]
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
        q=p18.actual(a)
    need(q==expected and "target" in cap,"property_replay")
    (owner,pid),kind,slot,total,mat=selected_slots(cap)
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    row=dict(renderer_class=kind,material_slot_ordinal=slot,renderer_material_slots=total,renderer_enabled=None,
             gameobject_active=None,gameobject_component_rejoin=False,meshfilter_rejoin=False,mesh_pointer_resolved=False,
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
            g=objs[go].read_typetree(check_read=False);row["gameobject_active"]=flag(g.get("m_IsActive"))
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
    return dict(status="OBSERVED_P05_RANK18_SCENE_GEOMETRY_SOURCE",prior_property_run=49220098803,
                prior_uniform_run=49338454434,prior_stack_persistence_run=49338049817,exact_property_replay=True,
                source_scene_material_slots=1,source_all_owner_material_slots=1,source_materials=1,
                source_renderer_material_rejoin=True,source_renderer_row=row,geometry_state=state,
                original_source_geometry_verified=state=="mesh_geometry_verified",source_object_identifiers_published=False,
                source_payloads_published=False,source_only=True,source_world_transform_verified=False,
                original_export_guid_verified=False,original_variant_execution_verified=False,unity_executed=False,
                production=False,game=False,device=False,XAPK=False)
def selftest():
    previous();meta.selftest()
    need(flag(0) is False and flag(1) is True and flag(True) is True and flag("1") is None and flag(2) is None,"flag_fixture")
    need(geo.source_stream_descriptor(dict(path="",offset=0,size=0))==("",0,0),"stream_fixture")
    try:geo.source_stream_descriptor(dict(path="../wrong.resS",offset=0,size=1))
    except ValueError:pass
    else:raise AssertionError("unsafe provider admitted")
    print("GT_P05_RANK18_SCENE_GEOMETRY_SOURCE_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out))
             and not any(x.exists() for x in (a.work,a.project,a.out)),"paths")
        with (a.out.parent/"gt-p05-rank18-rank20-metadata-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_SCENE_GEOMETRY_SOURCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"uniform_receipt","stack_receipt","scene_slot_replay","target_replay","property_replay","owner_pin","renderer_identity","renderer_slot_replay","mesh_owner_changed","renderer_owner_changed","state","paths"}
        print("GT_P05_RANK18_SCENE_GEOMETRY_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
