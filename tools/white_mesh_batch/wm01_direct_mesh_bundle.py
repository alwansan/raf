"""Independent source-derived readable mesh diagnostic; raw original bytes
are never rewritten in Python. Explicit low-nibble candidate is not full
original serialization, readability, skinning, scene or GPU draw equivalence.
"""
import hashlib,json,math,struct
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_native_bundle as native
from tools.white_mesh_batch.d_android_mesh_contract import WIDTH
from tools.white_mesh_batch.d_android_mesh_bundle_contract import observe_geometry,FIELDS,SUB
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal

def material_history():
    from tools.white_mesh_batch.wm01_direct_material_bundle import native_history
    from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate
    native_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47391293467.json").read_text());o=a["observation"]
    direct.need(a["run"]==47391293467 and a["job"]==145245057707 and a["head"]=="e27d753c14e648653f32f97675c50a2b95a01b3e" and a["conclusion"]=="success" and a["authored_controls"]==20 and a["artifact"]["id"]==15870996396
        and o["status"]=="OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_MATERIAL_BUNDLE" and o["source_derived_material_bundle_verified"] is True
        and o["source_material_rows_exact"]==5 and o["source_material_nonnull_edges_exact"]==29 and o["source_material_null_edges_exact"]==16 and o["source_material_uv_slots_exact"]==45
        and o["source_material_saved_numeric_and_keywords_exact"] is True and o["source_material_selected_scalar_state_exact"] is True
        and o["native_texture_rows_exact"]==12 and o["compressed_mip_levels_exact"]==134 and len(o["source_material_observations"])==5
        and all(x["accepted"] is True for x in o["source_material_observations"])
        and a["stage"]["source_material_numeric_counts"]=={"colors":22,"floats":124,"ints":0}
        and all(o[k] is False for k in ("same_export_identity_verified","full_original_material_serialization_exact","original_mesh_bundle_verified","android_runtime_draw_verified","game_runtime","XAPK")),"direct_material_history")
    stage_gate(a["stage"],"47391293467-1")

def bits(v):
    direct.need(type(v) in (int,float) and math.isfinite(v),"direct_mesh_bounds")
    return struct.unpack("<i",struct.pack("<f",v))[0]

def bounds(t):
    direct.need(type(t) is dict and {"m_Center","m_Extent"}<=set(t),"direct_mesh_bounds")
    return [bits(t[k][a]) for k in ("m_Center","m_Extent") for a in ("x","y","z")]

def layout(channels,n,length):
    direct.need(type(n) is int and n>0 and length>0 and length%n==0 and type(channels) is list and 0<len(channels)<=14,"direct_mesh_layout")
    stride=length//n;offset=0;attrs=[]
    for i,c in enumerate(channels):
        direct.need(type(c) in (tuple,list) and len(c)==4 and all(type(x) is int and 0<=x<=255 for x in c),"direct_mesh_layout")
        stream,off,fmt,dim=c
        if not dim:continue
        d=dim%16
        direct.need(stream==0 and fmt<len(WIDTH) and 1<=d<=4 and off==offset and WIDTH[fmt]*d%4==0,"direct_mesh_layout")
        attrs.append(dict(attribute=i,stream=stream,offset=off,format=fmt,dimension=d))
        offset+=WIDTH[fmt]*d
    direct.need(attrs and attrs[0]["attribute"]==0 and offset==stride,"direct_mesh_layout")
    return attrs,stride

def digest(raw):return hashlib.sha256(raw).hexdigest()

def capture_mesh(q,i,t,raw,index):
    v=t["m_VertexData"];n=v["m_VertexCount"];ch=[[x[k] for k in FIELDS] for x in v["m_Channels"]]
    attrs,stride=layout(ch,n,len(raw));fmt=t["m_IndexFormat"];width=(2,4)[fmt]
    ranges=[[s[k] for k in SUB] for s in t["m_SubMeshes"]]
    obs=direct.index_observation(n,fmt,index,ranges)
    direct.need(obs["out_of_vertex_range_indices"]==obs["repeated_index_triangles"]==0,"direct_mesh_extent")
    row=dict(vertex_count=n,vertex_stride=stride,vertex_bytes=len(raw),index_bytes=len(index),vertex_sha256=digest(raw),index_sha256=digest(index),
        vertex_file=f"mesh{i}.vertex",index_file=f"mesh{i}.index",source_channels=ch,attributes=attrs,index_format=fmt,
        source_bounds= bounds(t["m_LocalAABB"]),source_ranges=ranges,
        submeshes=[dict(index_start=x[0]//width,index_count=x[1],topology=x[2],base_vertex=x[3],first_vertex=x[4],vertex_count=x[5],bounds=bounds(s["localAABB"])) for x,s in zip(ranges,t["m_SubMeshes"],strict=True)])
    (q/row["vertex_file"]).write_bytes(raw);(q/row["index_file"]).write_bytes(index)
    return row

def packet_gate(q,run,candidate_sha):
    direct.need(q["run_id"]==run and q["candidate_sha256"]==candidate_sha and len(q["meshes"])==15,"direct_mesh_packet")
    rows=q["meshes"]
    direct.need(sum(x["vertex_count"] for x in rows)==40108 and sum(x["vertex_bytes"] for x in rows)==1315344
        and sum(s["index_count"] for x in rows for s in x["submeshes"])==178593,"direct_mesh_packet")
    for i,x in enumerate(rows):
        a,stride=layout(x["source_channels"],x["vertex_count"],x["vertex_bytes"])
        direct.need(a==x["attributes"] and stride==x["vertex_stride"] and x["vertex_file"]==f"mesh{i}.vertex" and x["index_file"]==f"mesh{i}.index"
            and x["index_format"] in (0,1) and 0<x["index_bytes"]<=64*1024**2 and len(x["source_bounds"])==6,"direct_mesh_packet")

def stage_meshes(q,rows,run,out):
    p=Path("gt-rank2-bundle-project")
    packet=dict(run_id=run,candidate_sha256=native.sha(q.parent/"candidate.shader"),meshes=rows)
    packet_gate(packet,run,packet["candidate_sha256"])
    direct.need(all(native.sha(q/x[k+"_file"])==x[k+"_sha256"] for x in rows for k in ("vertex","index")),"direct_mesh_packet")
    (q/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    path=p/"Assets/Editor/Rank2BundleShaderValidation.cs";s=path.read_text()
    old="var materialPaths=DirectSourceMaterials.Stage(privateRoot,result.runId,result.candidateSha256,shader,nativePaths);"
    direct.need(s.count(old)==1,"direct_mesh_packet")
    s=s.replace(old,old+"\n                var meshPaths=DirectSourceMeshes.Stage(privateRoot,result.runId,result.candidateSha256);")
    old=".Concat(materialPaths).ToArray()";direct.need(s.count(old)==1,"direct_mesh_packet")
    s=s.replace(old,".Concat(materialPaths).Concat(meshPaths).ToArray()")
    old='.Concat(Enumerable.Range(0,5).Select(i=>"wm01_material"+i)).ToArray()';direct.need(s.count(old)==1,"direct_mesh_packet")
    s=s.replace(old,'.Concat(Enumerable.Range(0,5).Select(i=>"wm01_material"+i)).Concat(Enumerable.Range(0,15).Select(i=>"wm01_mesh"+i)).ToArray()')
    path.write_text(s);(p/"Assets/Editor/DirectSourceMeshes.cs").write_bytes(Path(__file__).with_name("Wm01DirectSourceMeshes.cs").read_bytes())
    out.update(source_mesh_stage_ready=True,source_mesh_stage_rows=15,source_mesh_vertex_bytes=1315344,source_mesh_vertices=40108,
        source_mesh_index_bytes=sum(x["index_bytes"] for x in rows),source_mesh_raw_high_nibble_rows=sum(c[3]>=16 for x in rows for c in x["source_channels"]))

def compare(x,t,read_stream):
    g=observe_geometry(t,read_stream);ch=[list(c) for c in g["vertex_channels"]]
    try:a,stride=layout(ch,g["vertex_count"],g["vertex_buffer"][0]);layout_exact=a==x["attributes"] and stride==x["vertex_stride"]
    except ValueError:layout_exact=False
    b=bounds(t["m_LocalAABB"])==x["source_bounds"] and [bounds(s["localAABB"]) for s in t["m_SubMeshes"]]==[s["bounds"] for s in x["submeshes"]]
    return dict(vertex_count_exact=g["vertex_count"]==x["vertex_count"],vertex_bytes_exact=g["vertex_buffer"]==(x["vertex_bytes"],x["vertex_sha256"]),
        index_bytes_exact=g["index_buffer"]==(x["index_bytes"],x["index_sha256"]),index_format_exact=g["index_format"]==x["index_format"],
        raw_channel_rows_exact=ch==x["source_channels"],normalized_layout_exact=layout_exact,
        submesh_ranges_exact=[list(s) for s in g["submesh_ranges"]]==x["source_ranges"],bounds_exact=b)

def verify_meshes(a,stage,out,assets):
    q=a.bundle_private/"direct-mesh";packet=json.loads((q/"input.json").read_text())
    packet_gate(packet,a.run_id,native.sha(a.bundle_private/"candidate.shader"))
    st=stage["source_mesh_stage"]
    direct.need(st["source_mesh_stage_ready"] is True and st["stream_providers_rehashed"] is True and st["mesh_vertex_payloads_read"]==15
        and st["source_mesh_stage_rows"]==15,"direct_mesh_stage")
    rows=[];out["source_mesh_observations"]=rows
    for i,x in enumerate(packet["meshes"]):
        direct.need(all(native.sha(q/x[k+"_file"])==x[k+"_sha256"] for k in ("vertex","index")),"direct_mesh_packet")
        obj=assets[f"wm01_mesh{i}"];t=obj.read_typetree()
        # Readable diagnostic should be inline; if streamed, classify instead of guessing a provider.
        def stream_reader(path,offset,size):
            raise ValueError("direct_mesh_streamed_bundle")
        c=compare(x,t,stream_reader);ok=all(v for k,v in c.items() if k!="raw_channel_rows_exact")
        rows.append(dict(ordinal=i,**c,readable=t.get("m_IsReadable") is True,accepted_normalized_geometry=ok))
    out.update(source_mesh_rows_observed=len(rows),source_mesh_normalized_geometry_exact=sum(x["accepted_normalized_geometry"] for x in rows),
        source_mesh_raw_channel_rows_exact=sum(x["raw_channel_rows_exact"] for x in rows),
        source_mesh_raw_vertex_bytes_exact=sum(x["vertex_bytes_exact"] for x in rows),
        source_mesh_raw_index_bytes_exact=sum(x["index_bytes_exact"] for x in rows),
        source_mesh_bounds_exact=sum(x["bounds_exact"] for x in rows),
        source_mesh_readable_diagnostic_rows=sum(x["readable"] for x in rows),
        full_original_mesh_serialization_exact=False,source_mesh_readability_equivalence_verified=False,source_renderer_binding_verified=False)
    direct.need(len(rows)==15 and all(x["accepted_normalized_geometry"] for x in rows),"direct_mesh_geometry_drift")
    out["source_derived_mesh_geometry_bundle_verified"]=True
