"""Source-free exact Android mesh/ordered material admission helper.

This describes geometry from previously authenticated source/export rows.
No source payload, Unity build, drawing, LOD or scene proof is supplied here.
"""
import re
from tools.white_mesh_batch.d_draw_slot_contract import plan,need
HEX=re.compile(r"[a-f0-9]{64}\Z")
# Unity VertexAttributeFormat byte widths (2021.3); unsupported layouts
# stay outside this single-stream diagnostic rather than being repacked.
WIDTH=(4,2,1,1,2,2,1,1,2,2,4,4)
def integer(x):return type(x) is int
def key(k):
    need(type(k) in (list,tuple) and len(k)==2 and type(k[0]) is str and bool(k[0]) and integer(k[1]) and k[1]!=0,"mesh_source_identity")
    return tuple(k)
def select_cases(materials,selected):
    need(type(materials) in (list,tuple) and len(materials)==5 and type(selected) is list and len(selected)==5,"mesh_case_population")
    ordered=sorted(key(k) for k in materials)
    need(len(set(ordered))==5,"mesh_case_population")
    seen=set();cases=[];deferred=0
    for q in selected:
        material=key(q["material"]);mesh=key(q["mesh"])
        refs=[key(k) for k in q["material_refs"]];slot=q["material_slot"]
        need(material in ordered and material not in seen and integer(slot) and 0<=slot<len(refs) and refs[slot]==material and refs.count(material)==1,"mesh_case_identity")
        seen.add(material)
        if len(refs)!=1:
            need(len(refs)==3 and len(set(refs))==3,"mesh_case_population")
            deferred+=1;continue
        cases.append(dict(material_ordinal=ordered.index(material),material=material,mesh=mesh,source=q))
    need(len(cases)==4 and deferred==1 and len({x["mesh"] for x in cases})==4,"mesh_case_population")
    return sorted(cases,key=lambda x:x["material_ordinal"])

def descriptor(source,exported,refs,export_refs,slot):
    # Caller separately compares all ten source/export geometry fields.
    # Here pin the GPU-facing geometry with no reordering or conversion.
    for name in ("vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges"):
        need(source[name]==exported[name],"mesh_descriptor_drift")
    n=source["vertex_count"];vb,vsha=source["vertex_buffer"];ib,isha=source["index_buffer"];fmt=source["index_format"]
    need(all(integer(v) and v>0 for v in (n,vb,ib)) and vb%n==0 and vb<=64*1024**2 and ib<=64*1024**2 and all(type(s) is str and HEX.fullmatch(s) for s in (vsha,isha)),"mesh_buffer_extent")
    stride=vb//n;need(0<stride<=2048,"mesh_buffer_extent")
    channels=source["vertex_channels"];need(type(channels) in (list,tuple) and 0<len(channels)<=14,"mesh_channel_layout")
    active=[];intervals=[]
    for attr,c in enumerate(channels):
        need(type(c) in (list,tuple) and len(c)==4 and all(integer(x) for x in c),"mesh_channel_layout")
        stream,offset,format,dimension=c
        if dimension==0:continue
        need(stream==0 and 0<=offset<stride and 0<=format<len(WIDTH) and 1<=dimension<=4 and offset+WIDTH[format]*dimension<=stride,"mesh_channel_layout")
        active.append(dict(attribute=attr,stream=stream,offset=offset,format=format,dimension=dimension))
        intervals.append((offset,offset+WIDTH[format]*dimension))
    need(active and active[0]["attribute"]==0,"mesh_channel_layout")
    intervals.sort()
    need(all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:])),"mesh_channel_overlap")
    p=plan(refs,export_refs,slot,source["submesh_ranges"],exported["submesh_ranges"],fmt,ib,n)
    need(p["slot_count"]==1,"mesh_single_material_scope")
    first,count,topology,base,fv,nv=p["submesh_ranges"][0]
    return dict(vertex_count=n,vertex_bytes=vb,vertex_sha256=vsha,vertex_stride=stride,
                index_bytes=ib,index_sha256=isha,index_format=fmt,attributes=active,
                submeshes=[dict(index_start=first//(2,4)[fmt],index_count=count,topology=topology,base_vertex=base,first_vertex=fv,vertex_count=nv)])

# Serialized evidence is deliberately independent of the narrower MeshData
# single-stream probe. Do not infer stream padding or normalize channel flags.
RUNTIME_LAYOUT_LIMITS={"mesh_channel_layout","mesh_channel_overlap","mesh_buffer_extent"}
def serialized_descriptor(source,exported,refs,export_refs,slot):
    for name in ("vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges"):
        need(source[name]==exported[name],"mesh_descriptor_drift")
    n=source["vertex_count"];vb,vsha=source["vertex_buffer"];ib,isha=source["index_buffer"];fmt=source["index_format"]
    need(all(integer(v) and v>0 for v in (n,vb,ib)) and vb<=64*1024**2 and ib<=64*1024**2 and all(type(s) is str and HEX.fullmatch(s) for s in (vsha,isha)),"mesh_buffer_extent")
    channels=source["vertex_channels"]
    need(type(channels) in (tuple,list) and 0<len(channels)<=32 and all(type(c) in (tuple,list) and len(c)==4 and all(integer(x) and 0<=x<=255 for x in c) for c in channels),"mesh_serialized_channel_shape")
    p=plan(refs,export_refs,slot,source["submesh_ranges"],exported["submesh_ranges"],fmt,ib,n)
    need(p["slot_count"]==1,"mesh_single_material_scope")
    return dict(vertex_count=n,vertex_bytes=vb,vertex_sha256=vsha,channels=[list(c) for c in channels],
                index_bytes=ib,index_sha256=isha,index_format=fmt,submesh_ranges=[list(s) for s in p["submesh_ranges"]])

def layout_diagnosis(g):
    # Counts only. Not a substitute for observing the source bytes or runtime.
    cs=g["channels"];active=[c for c in cs if c[3]!=0];streams={c[0] for c in active}
    n,vb=g["vertex_count"],g["vertex_bytes"]
    stride=vb//n if vb%n==0 else None
    bad_format=sum(c[2]>=len(WIDTH) for c in active)
    bad_dimension=sum(not 1<=c[3]<=4 for c in active)
    bad_extent=sum(c[1]+WIDTH[c[2]]*c[3]>stride for c in active if stride is not None and c[0]==0 and c[2]<len(WIDTH) and 1<=c[3]<=4)
    return dict(channel_count=len(cs),active_channel_count=len(active),active_stream_count=len(streams),
        nonzero_stream_channels=sum(c[0]!=0 for c in active),dimensions_outside_one_to_four=bad_dimension,
        formats_outside_known_widths=bad_format,single_stream_extent_violations=bad_extent,
        dimension_high_nibble_nonzero=sum(c[3]>=16 for c in active),dimension_low_nibble_in_one_to_four=sum(c[3]>=16 and 1<=c[3]%16<=4 for c in active),
        vertex_extent_divisible=vb%n==0,position_channel_active=bool(cs[0][3]))

def staged_mesh_rows(stage):
    rows=stage["rows"]
    need(type(rows) is list and len(rows)==4,"mesh_stage_population")
    ids=[r["material_ordinal"] for r in rows]
    need(all(integer(i) and 0<=i<5 for i in ids) and ids==sorted(set(ids)),"mesh_stage_population")
    for r in rows:
        g=r["serialized_descriptor"];s=r["descriptor"];reason=r["runtime_layout_limit"]
        need(type(g) is dict and ((type(s) is dict and reason is None) or (s is None and reason in RUNTIME_LAYOUT_LIMITS)),"mesh_stage_population")
    return rows

def readability(tree):
    """Tri-state, exact typed serialized flag. Never treat truthy text as true."""
    need(type(tree) is dict,"mesh_readability_schema")
    if "m_IsReadable" not in tree:return None
    value=tree["m_IsReadable"]
    need(type(value) is bool or (type(value) is int and value in (0,1)),"mesh_readability_schema")
    return bool(value)
