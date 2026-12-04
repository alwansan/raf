"""Private source-derived single-slot renderer graph replay.
No original scene, transforms, LOD, rendering, multi-material substitution,
or full original serialization admission.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_native_bundle as native
from tools.white_mesh_batch.bundle_material_refs import signed_pptr,exact_local

def mesh_history():
    from tools.white_mesh_batch.wm01_direct_mesh_bundle import material_history
    from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate
    material_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47393227751.json").read_text());o=a["observation"]
    direct.need(a["run"]==47393227751 and a["job"]==145251835863 and a["head"]=="54b8460af59afc522e4fb3e8fbf8b22b30407e8d" and a["conclusion"]=="success" and a["authored_controls"]==22 and a["artifact"]["id"]==15872182421
        and o["status"]=="OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_MESH_BUNDLE" and o["source_derived_mesh_geometry_bundle_verified"] is True
        and o["source_mesh_rows_observed"]==o["source_mesh_normalized_geometry_exact"]==o["source_mesh_raw_vertex_bytes_exact"]==o["source_mesh_raw_index_bytes_exact"]==o["source_mesh_bounds_exact"]==15
        and o["source_mesh_raw_channel_rows_exact"]==5 and o["source_mesh_readable_diagnostic_rows"]==15 and all(x["accepted_normalized_geometry"] is True for x in o["source_mesh_observations"])
        and o["source_derived_material_bundle_verified"] is True and o["source_material_rows_exact"]==5 and o["native_texture_rows_exact"]==12
        and all(o[k] is False for k in ("same_export_identity_verified","full_original_mesh_serialization_exact","source_mesh_readability_equivalence_verified","source_renderer_binding_verified","android_runtime_draw_verified","game_runtime","XAPK")),"direct_binding_history")
    stage_gate(a["stage"],"47393227751-1")

def graph_pairs(rows,materials,meshes,mesh_rows):
    direct.need(len(materials)==5 and len(meshes)==len(mesh_rows)==15,"direct_binding_graph")
    pairs=Counter();deferred=0;seen=set()
    for x in rows:
        identity=(x["scene"],x["renderer"],x["material_slot"])
        direct.need(identity not in seen,"direct_binding_graph");seen.add(identity)
        m=tuple(x["material"]);mesh=tuple(x["mesh"]);refs=x["material_refs"]
        direct.need(m in materials and mesh in meshes and type(x["material_slot"]) is int and 0<=x["material_slot"]<len(refs)
            and tuple(refs[x["material_slot"]])==m,"direct_binding_graph")
        if len(refs)!=1:
            deferred+=1;continue
        mi,ma=meshes.index(mesh),materials.index(m)
        direct.need(len(mesh_rows[mi]["submeshes"])==1,"direct_binding_graph")
        pairs[mi,ma]+=1
    direct.need(sum(pairs.values())==1771 and deferred==1 and len({ma for _,ma in pairs})==4 and 0<len(pairs)<=75,"direct_binding_graph")
    return [dict(mesh=mi,material=ma,source_instances=count) for (mi,ma),count in sorted(pairs.items())]

def packet_gate(q,run,candidate_sha):
    rows=q["bindings"]
    direct.need(q["run_id"]==run and q["candidate_sha256"]==candidate_sha and 0<len(rows)<=75
        and all(type(x["mesh"]) is int and 0<=x["mesh"]<15 and type(x["material"]) is int and 0<=x["material"]<5
            and type(x["source_instances"]) is int and x["source_instances"]>0 for x in rows)
        and sum(x["source_instances"] for x in rows)==1771 and len({x["material"] for x in rows})==4
        and [(x["mesh"],x["material"]) for x in rows]==sorted({(x["mesh"],x["material"]) for x in rows}),"direct_binding_packet")

def stage_bindings(q,rows,materials,meshes,run,out):
    p=Path("gt-rank2-bundle-project")
    mesh=json.loads((q/"direct-mesh/input.json").read_text())
    bindings=graph_pairs(rows,materials,meshes,mesh["meshes"])
    packet=dict(run_id=run,candidate_sha256=native.sha(q/"candidate.shader"),bindings=bindings)
    packet_gate(packet,run,packet["candidate_sha256"]);(q/"direct-mesh/bindings.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    path=p/"Assets/Editor/Rank2BundleShaderValidation.cs";s=path.read_text()
    old="var meshPaths=DirectSourceMeshes.Stage(privateRoot,result.runId,result.candidateSha256);"
    direct.need(s.count(old)==1,"direct_binding_packet")
    s=s.replace(old,old+"\n                var bindingPaths=DirectSourceBindings.Stage(privateRoot,result.runId,result.candidateSha256,meshPaths,materialPaths);")
    old=".Concat(meshPaths).ToArray()";direct.need(s.count(old)==1,"direct_binding_packet")
    s=s.replace(old,".Concat(meshPaths).Concat(bindingPaths).ToArray()")
    old='.Concat(Enumerable.Range(0,15).Select(i=>"wm01_mesh"+i)).ToArray()';direct.need(s.count(old)==1,"direct_binding_packet")
    s=s.replace(old,'.Concat(Enumerable.Range(0,15).Select(i=>"wm01_mesh"+i)).Concat(Enumerable.Range(0,bindingPaths.Length).Select(i=>"wm01_binding"+i)).ToArray()')
    path.write_text(s);(p/"Assets/Editor/DirectSourceBindings.cs").write_bytes(Path(__file__).with_name("Wm01DirectSourceBindings.cs").read_bytes())
    out.update(source_binding_stage_ready=True,source_binding_pair_count=len(bindings),source_binding_instances_covered=1771,source_binding_multi_instances_deferred=1,
        source_binding_distinct_meshes=len({x["mesh"] for x in bindings}),source_binding_distinct_materials=4)

def component(owner,pointer):
    fid,pid=signed_pptr(pointer)
    obj=owner.assets_file.objects.get(pid)
    direct.need(fid==0 and pid!=0 and obj is not None and obj.assets_file is owner.assets_file,"direct_binding_component")
    return obj

def verify_bindings(a,stage,out,assets):
    q=a.bundle_private/"direct-mesh";packet=json.loads((q/"bindings.json").read_text());rows=packet["bindings"]
    packet_gate(packet,a.run_id,native.sha(a.bundle_private/"candidate.shader"))
    direct.need(stage["source_binding_stage_ready"] is True and stage["source_binding_pair_count"]==len(rows)
        and stage["source_binding_instances_covered"]==1771 and stage["source_binding_multi_instances_deferred"]==1,"direct_binding_stage")
    checks=[];out["source_binding_observations"]=checks
    for i,x in enumerate(rows):
        go=assets[f"wm01_binding{i}"];t=go.read_typetree();cs={}
        for c in t["m_Component"]:
            obj=component(go,c["component"]);typ=obj.type.name
            direct.need(typ not in cs,"direct_binding_component");cs[typ]=obj
        direct.need(set(cs)=={"Transform","MeshFilter","MeshRenderer"},"direct_binding_component")
        tr=cs["Transform"];f=cs["MeshFilter"];r=cs["MeshRenderer"]
        td=tr.read_typetree();fd=f.read_typetree();rd=r.read_typetree()
        attached=all(exact_local(obj,signed_pptr(d["m_GameObject"]),go) for obj,d in ((tr,td),(f,fd),(r,rd)))
        mesh=assets[f"wm01_mesh{x['mesh']}"];mat=assets[f"wm01_material{x['material']}"]
        me=exact_local(f,signed_pptr(fd["m_Mesh"]),mesh)
        ma=len(rd["m_Materials"])==1 and exact_local(r,signed_pptr(rd["m_Materials"][0]),mat)
        sh=exact_local(mat,signed_pptr(mat.read_typetree()["m_Shader"]),assets["wm01_shader"])
        inactive=t["m_IsActive"]==False;disabled=rd["m_Enabled"]==False
        checks.append(dict(ordinal=i,source_instances=x["source_instances"],components_exact=attached,mesh_edge_exact=me,material_edge_exact=ma,shader_edge_exact=sh,
            diagnostic_inactive=inactive,diagnostic_renderer_disabled=disabled,accepted=attached and me and ma and sh and inactive and disabled))
    out.update(source_binding_pairs_observed=len(checks),source_binding_pairs_exact=sum(x["accepted"] for x in checks),
        source_binding_instances_covered=sum(x["source_instances"] for x in checks if x["accepted"]),source_binding_multi_instances_deferred=1,
        source_scene_transform_equivalence_verified=False,source_scene_renderer_state_equivalence_verified=False)
    direct.need(len(checks)==len(rows) and all(x["accepted"] for x in checks),"direct_binding_drift")
    out["source_derived_single_slot_binding_bundle_verified"]=True

def binding_history():
    mesh_history()
    from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate
    a=json.loads(Path("clients/WHITE_MESH/actual-47395294814.json").read_text());o=a["observation"];s=a["stage"]
    direct.need(a["run"]==47395294814 and a["job"]==145259109795 and a["head"]=="5e4158fbaba5d5287b18fdeb39daab52a92833e5" and a["conclusion"]=="success" and a["authored_controls"]==24 and a["artifact"]["id"]==15872299600
        and o["status"]=="OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_BINDING_BUNDLE" and o["source_derived_single_slot_binding_bundle_verified"] is True
        and o["source_binding_pairs_exact"]==o["source_binding_pairs_observed"]==s["source_binding_pair_count"]==17
        and o["source_binding_instances_covered"]==1771 and o["source_binding_multi_instances_deferred"]==1
        and s["source_binding_distinct_meshes"]==14 and s["source_binding_distinct_materials"]==4
        and len(o["source_binding_observations"])==17 and all(x["accepted"] is True for x in o["source_binding_observations"])
        and o["source_mesh_normalized_geometry_exact"]==15 and o["source_material_rows_exact"]==5 and o["native_texture_rows_exact"]==12
        and all(o[k] is False for k in ("same_export_identity_verified","source_scene_transform_equivalence_verified","source_scene_renderer_state_equivalence_verified","android_runtime_draw_verified","game_runtime","XAPK")),"direct_raster_history")
    stage_gate(s,"47395294814-1")
