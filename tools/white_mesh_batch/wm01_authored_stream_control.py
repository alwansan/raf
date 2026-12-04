"""Independent authored large mesh serialized and actual GPU boundary.
No original content. A large inline mesh is not a streamed-mesh proof.
"""
import hashlib,json,struct
from pathlib import Path
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
N=32766
def sha(x):return hashlib.sha256(x).hexdigest()
def expected_geometry():
    v=b"".join(struct.pack("<5f",i%128,(i//128)%128,i%7,i%2,(i//2)%2) for i in range(N))
    ix=struct.pack("<"+"H"*N,*range(N))
    return dict(vertex_count=N,vertex_stride=20,vertex_bytes=len(v),index_bytes=len(ix),index_format=0,
        vertex_sha256=sha(v),index_sha256=sha(ix),
        attributes=[dict(attribute=0,stream=0,offset=0,format=0,dimension=3),dict(attribute=4,stream=0,offset=12,format=0,dimension=2)],
        submeshes=[dict(index_start=0,index_count=N,topology=0,base_vertex=0,first_vertex=0,vertex_count=N)])
def inspect_serialized(tree,read_stream):
    e=expected_geometry();v=tree["m_VertexData"];s=tree["m_StreamData"]
    size=s["size"];off=s["offset"];path=s["path"]
    assert type(size) is int and 0<=size<=1024**2 and type(off) is int and off>=0 and type(path) is str
    raw=bytes(v["m_DataSize"]);index=bytes(tree["m_IndexBuffer"])
    streamed=size>0
    if streamed:
        assert path
        data=bytes(read_stream(path,off,size))
        assert len(data)==size and (not raw or raw==data)
        raw=data
    else:assert off==0 and not path
    # Keep the serialized channel flags exact; no dimension normalization here.
    attrs=[dict(attribute=i,**{k:a[k] for k in ("stream","offset","format","dimension")})
           for i,a in enumerate(v["m_Channels"]) if a["dimension"]!=0]
    sub=[dict(index_start=x["firstByte"]//2,index_count=x["indexCount"],topology=x["topology"],base_vertex=x["baseVertex"],first_vertex=x["firstVertex"],vertex_count=x["vertexCount"]) for x in tree["m_SubMeshes"]]
    assert all(x["firstByte"]%2==0 for x in tree["m_SubMeshes"])
    assert type(v["m_VertexCount"]) is int and v["m_VertexCount"]>0 and len(raw)%v["m_VertexCount"]==0
    g=dict(vertex_count=v["m_VertexCount"],vertex_stride=len(raw)//v["m_VertexCount"],vertex_bytes=len(raw),vertex_sha256=sha(raw),index_bytes=len(index),index_sha256=sha(index),index_format=tree["m_IndexFormat"],attributes=attrs,submeshes=sub)
    exact=strict_equal(g,e) and tree.get("m_IsReadable") is False
    half=b"".join(struct.pack("<3f2e",i%128,(i//128)%128,i%7,i%2,(i//2)%2) for i in range(N))
    half_attrs=[dict(attribute=0,stream=0,offset=0,format=0,dimension=3),
                dict(attribute=4,stream=0,offset=12,format=1,dimension=2)]
    half_uv_exact=tree.get("m_IsReadable") is False and g["vertex_count"]==N and g["vertex_stride"]==16 and strict_equal(attrs,half_attrs) and raw==half and strict_equal(sub,e["submeshes"]) and g["index_format"]==e["index_format"] and g["index_sha256"]==e["index_sha256"]
    obs=dict(authored_large_serialized_exact=exact,authored_large_streamed=streamed,authored_large_stream_bytes=size,
        authored_large_serialized_stride=g["vertex_stride"],authored_large_serialized_attributes=attrs,
        authored_large_serialized_vertex_bytes=len(raw),authored_large_serialized_index_bytes=len(index),
        authored_large_serialized_index_source_exact=g["index_sha256"]==e["index_sha256"] and g["index_format"]==e["index_format"],
        authored_large_serialized_submeshes_source_exact=strict_equal(sub,e["submeshes"]),
        authored_large_serialized_half_uv_exact=half_uv_exact,original_assets_loaded=False)
    return obs,g,raw,index
def serialized_observation(tree,read_stream):
    return inspect_serialized(tree,read_stream)[0]
def serialized_bundle(path,private=False):
    import UnityPy
    from UnityPy.helpers.ResourceReader import get_resource_data
    assert path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=1024**2
    env=UnityPy.load(path.read_bytes());owners=[o for o in env.objects if o.type.name=="AssetBundle"];assert len(owners)==1
    owner=owners[0];rows=owner.read_typetree()["m_Container"];assets={}
    for row in rows:
        if isinstance(row,(list,tuple)):k,info=row
        elif set(row)=={"first","second"}:k,info=row["first"],row["second"]
        else:k,info=row["m_First"],row["m_Second"]
        assert k.casefold() not in assets
        pp=info["asset"];assert pp["m_FileID"]==0 and pp["m_PathID"]!=0
        obj=owner.assets_file.objects[pp["m_PathID"]]
        assert obj.type.name=="Mesh" and obj.assets_file is owner.assets_file
        assets[k.casefold()]=obj
    assert set(assets)=={"wm01_authored_readable","wm01_authored_unreadable","wm01_authored_large"} and len({x.path_id for x in assets.values()})==3
    obj=assets["wm01_authored_large"];tree=obj.read_typetree(check_read=False)
    result=inspect_serialized(tree,lambda name,offset,size:get_resource_data(name,obj.assets_file,offset,size))
    return result if private else result[0]
def runtime_observation(r,serialized=None):
    from tools.white_mesh_batch.wm01_transport_control import gpu_failure
    loaded=json.loads(r["authored_loaded_mesh_json"]);q=json.loads(loaded.get("stream_helper_json") or "{}")
    assert type(q) is dict
    allowed={"get_handle","handle_check","extent_invalid","extent_smaller","extent_larger","extent_exact","index_range","request","wait","readback_status","copy","length","hash","complete"}
    stages={k:q.get(k) if type(q.get(k)) is str and q[k] in allowed else "unknown" for k in ("vertex_read_stage","index_read_stage")}
    failures={k:gpu_failure(q.get(k)) for k in ("failure_category","vertex_failure_category","index_failure_category")}
    e=expected_geometry();g=q.get("geometry")
    binding=type(q.get("material_ordinal")) is int and q["material_ordinal"]==2 and q.get("readable") is False and all(q.get(k) is True for k in ("single_stream","mesh_material_binding_exact","default_buffer_targets"))
    vertex=type(g) is dict and q.get("vertex_read") is True and all(strict_equal(g.get(k),e[k]) for k in ("vertex_bytes","vertex_sha256"))
    index=type(g) is dict and q.get("index_read") is True and all(strict_equal(g.get(k),e[k]) for k in ("index_bytes","index_sha256"))
    exact=binding and vertex and index and strict_equal(g,e) and q.get("phase")=="complete" and all(x=="complete" for x in stages.values()) and not any(failures.values()) and all(q.get(k) is True for k in ("vertex_released","index_released"))
    meta=("vertex_count","vertex_stride","index_format","attributes","submeshes")
    serialized_meta=type(g) is dict and serialized is not None and all(strict_equal(g.get(k),serialized[k]) for k in meta)
    serialized_gpu=serialized_meta and binding and q.get("vertex_read") is True and q.get("index_read") is True and strict_equal(g,serialized) and q.get("phase")=="complete" and all(x=="complete" for x in stages.values()) and not any(failures.values()) and all(q.get(k) is True for k in ("vertex_released","index_released"))
    return dict(authored_large_runtime_serialized_metadata_exact=serialized_meta,authored_large_gpu_serialized_exact=serialized_gpu,authored_large_gpu_exact=exact,authored_large_vertex_exact=vertex,authored_large_index_exact=index,authored_large_binding_exact=binding,authored_large_read_stages=stages,authored_large_failure_categories=failures,game_runtime=False)

def range_observation(r,vertex,index,key="stream_range_json"):
    """Read status and exact byte hashes vs actual serialized fixture, not source format."""
    from tools.white_mesh_batch.wm01_transport_control import gpu_failure
    loaded=json.loads(r["authored_loaded_mesh_json"]);q=json.loads(loaded.get(key) or "{}")
    raw=b"".join(struct.pack("<I",0x12345678^i) for i in range(len(vertex)//4))
    expected={"vertex":vertex,"index":index,"raw_control":raw}
    safe=[];complete=True
    rows=q.get("buffers") if type(q) is dict else None
    if type(rows) is not list or len(rows)!=3:return dict(authored_large_range_measurement_complete=False,authored_large_range_rows=safe)
    for row,(label,data) in zip(rows,expected.items(),strict=True):
        if type(row) is not dict or row.get("label")!=label or not 4096<=len(data)<=1024**2 or len(data)%4:
            complete=False;break
        trials=row.get("trials")
        entry=dict(label=label,extent_exact=strict_equal(row.get("extent"),len(data)),released=row.get("released") is True,failure_category=gpu_failure(row.get("failure_category")),trials=[])
        safe.append(entry)
        if type(trials) is not list or len(trials)!=4:complete=False;continue
        complete=complete and entry["extent_exact"] and entry["released"] and not entry["failure_category"]
        for t,(name,offset,size) in zip(trials,(("head4",0,4),("head4096",0,4096),("tail4",len(data)-4,4),("full",0,len(data))),strict=True):
            if type(t) is not dict:complete=False;break
            shape=strict_equal([t.get("label"),t.get("offset"),t.get("bytes")],[name,offset,size])
            status=t.get("status_observed") is True and type(t.get("done")) is bool and type(t.get("has_error")) is bool
            failure=gpu_failure(t.get("failure_category"));phase=t.get("phase")
            consistent=status and ((t["done"] and not t["has_error"] and phase=="complete" and type(t.get("read_bytes")) is int and t["read_bytes"]==size) or ((not t["done"] or t["has_error"]) and phase=="status"))
            exact=shape and consistent and not failure and t["done"] and not t["has_error"] and t.get("sha256")==sha(data[offset:offset+size])
            complete=complete and shape and consistent and not failure
            entry["trials"].append(dict(label=name,offset=offset,bytes=size,status_observed=status,done=t.get("done") is True,has_error=t.get("has_error") is True,bytes_exact=exact,failure_category=failure))
    return dict(authored_large_range_measurement_complete=bool(complete),authored_large_range_rows=safe)

def warmup_observation(r,path):
    from tools.white_mesh_batch.wm01_transport_control import gpu_failure
    loaded=json.loads(r["authored_loaded_mesh_json"]);q=json.loads(loaded.get("stream_warmup_json") or "{}")
    extent=256*64*4
    rows=q.get("frames") if type(q) is dict else None
    complete=type(rows) is list and len(rows)==4 and q.get("phase")=="complete" and not q.get("failure_category") and all(q.get(k) is True for k in ("bindings_exact","restored","targets_released"))
    raw=path.read_bytes() if path.is_file() and not path.is_symlink() and path.stat().st_size==4*extent else b""
    frames=[raw[i*extent:(i+1)*extent] for i in range(4)] if len(raw)==4*extent else []
    counts=[];exact=False
    if frames and complete:
        exact=True
        for f,row,label in zip(frames,rows,("empty0","draw","repeat","empty1"),strict=True):
            count=sum(any(f[i:i+3]) for i in range(0,len(f),4));counts.append(count)
            exact=exact and type(row) is dict and strict_equal([row.get("label"),row.get("bytes"),row.get("sha256"),row.get("nonblack")],[label,extent,sha(f),count])
    black=bytes((0,0,0,255))*(256*64)
    empty=bool(exact and frames[0]==black and frames[3]==black)
    repeat=bool(exact and frames[1]==frames[2])
    visible=bool(empty and repeat and counts[1]>0)
    return dict(authored_large_warmup_capture_exact=bool(exact),authored_large_warmup_empty_exact=empty,authored_large_warmup_repeat_exact=repeat,authored_large_warmup_nonblack_pixels=counts,authored_large_warmup_visible=visible,authored_large_warmup_failure=gpu_failure(q.get("failure_category")),original_renderer_draw_verified=False,game_runtime=False)
