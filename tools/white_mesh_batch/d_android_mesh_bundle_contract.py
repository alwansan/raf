"""Pure serialized Mesh geometry admission; no UnityPy dependency in unit tests.
Observe the actual binary mesh independently; never repack to force a match.
"""
from hashlib import sha256
from tools.white_mesh_batch.d_android_mesh_contract import descriptor
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
from tools.white_mesh_batch.d_draw_slot_contract import need
FIELDS=("stream","offset","format","dimension")
SUB=("firstByte","indexCount","topology","baseVertex","firstVertex","vertexCount")
CAP=64*1024**2
def payload(x):
    need(type(x) in (bytes,bytearray,list,tuple) and 0<=len(x)<=CAP,"mesh_bundle_byte_extent")
    if type(x) in (list,tuple):
        need(all(type(v) is int and 0<=v<=255 for v in x),"mesh_bundle_byte_type")
    return bytes(x)
def observe(tree,read_stream):
    need(tree.get("m_IsReadable") is True,"mesh_bundle_not_readable")
    vertex=tree["m_VertexData"];raw=payload(vertex["m_DataSize"]);index=payload(tree["m_IndexBuffer"])
    stream=tree["m_StreamData"]
    off,size,path=stream["offset"],stream["size"],stream["path"]
    need(type(off) is int and type(size) is int and off>=0 and 0<=size<=CAP and type(path) is str,"mesh_bundle_stream_extent")
    if size:
        need(bool(path),"mesh_bundle_stream_extent")
        streamed=payload(read_stream(path,off,size))
        need(len(streamed)==size and (not raw or raw==streamed),"mesh_bundle_stream_drift")
        raw=streamed
    else:need(off==0 and not path,"mesh_bundle_stream_extent")
    g=dict(vertex_count=vertex["m_VertexCount"],vertex_channels=tuple(tuple(a[k] for k in FIELDS) for a in vertex["m_Channels"]),
        vertex_buffer=(len(raw),sha256(raw).hexdigest()),index_format=tree["m_IndexFormat"],
        index_buffer=(len(index),sha256(index).hexdigest()),submesh_ranges=tuple(tuple(a[k] for k in SUB) for a in tree["m_SubMeshes"]))
    # The only accepted layout is the source-admitted single material slot.
    # This placeholder is local to the descriptor shape, not an asset identity.
    return descriptor(g,g,[("shape",1)],[("shape",1)],0)
def exact(expected,tree,read_stream):
    observed=observe(tree,read_stream)
    need(strict_equal(expected,observed),"mesh_bundle_geometry_drift")
    return observed
