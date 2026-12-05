"""Independent source-only WM01 cohort and Mesh43 index/stream observation.
Never assert source/export identity from population agreement. Original paths,
IDs, shader bytes, mesh bytes and stream offsets stay runner-private.
"""
import argparse,contextlib,gc,json,math,shutil,struct,subprocess,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace

TOPOLOGY=(4,33,8,58)
MAX_GROUPS=64
MAX_TOPOLOGY_MATCHES=8
MAX_PAYLOAD=64*1024**2
PASS="OBSERVED_WM01_INDEPENDENT_SOURCE_COHORT"
VERTEX_PASS="OBSERVED_WM01_INDEPENDENT_SOURCE_VERTEX_BYTES"
TEXTURE_PASS="OBSERVED_WM01_INDEPENDENT_SOURCE_TEXTURE_CHAINS"
SHADER_PASS="OBSERVED_WM01_INDEPENDENT_SOURCE_SHADER_RECOVERY"
SHADER_STAGE="PREPARED_WM01_INDEPENDENT_SOURCE_ANDROID_SHADER_BUNDLE"
MULTI_PASS="OBSERVED_WM01_DEFERRED_MULTI_MATERIAL_SOURCE_CLOSURE"
MULTI_PAYLOAD_PASS="OBSERVED_WM01_DEFERRED_MULTI_MATERIAL_TEXTURE_CHAINS_AND_ROUTE_CENSUS"
MULTI_PROGRAM_PASS="OBSERVED_WM01_ADDITIONAL_SHADER_NATIVE_STAGE_TRANSLATION"
MULTI_PARAMETER_PASS="OBSERVED_WM01_ADDITIONAL_SHADER_PARAMETER_BINDING_CENSUS"
MAX_STREAM_TOTAL=2*1024**3
MAX_VERTICES=500000
MAX_TRIANGLES=1000000
def need(ok,code):
    if not ok:raise ValueError(code)

def index_observation(n,fmt,raw,ranges):
    need(type(n) is int and n>0 and type(fmt) is int and fmt in (0,1) and type(raw) is bytes and 0<len(raw)<=MAX_PAYLOAD,"source_index_schema")
    width=(2,4)[fmt];need(len(raw)%width==0 and type(ranges) in (tuple,list) and 0<len(ranges)<=64,"source_index_extent")
    checked=degenerate=invalid=0;intervals=[]
    for row in ranges:
        need(type(row) in (list,tuple) and len(row)==6 and all(type(x) is int for x in row),"source_index_schema")
        first,count,topology,base,first_vertex,vertices=row
        need(topology==0 and count>0 and count%3==0 and first>=0 and first%width==0 and first+width*count<=len(raw) and base>=0 and first_vertex>=0 and vertices>0 and first_vertex+vertices<=n,"source_index_extent")
        intervals.append((first,first+width*count))
        # Read the original index byte sequence; PC little-endian hypothesis.
        # Do not repack, remap, remove degenerate triangles, or infer visibility.
        f=struct.Struct("<HHH" if width==2 else "<III")
        for a,b,c in f.iter_unpack(memoryview(raw)[first:first+width*count]):
            checked+=1;degenerate+=len({a,b,c})!=3
            invalid+=sum(base+x>=n for x in (a,b,c))
    intervals.sort();need(all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:])),"source_index_overlap")
    return dict(submeshes=len(ranges),triangles=checked,repeated_index_triangles=degenerate,out_of_vertex_range_indices=invalid)

def mesh_observation(tree,records):
    from scripts import gt_verify_original_mesh_export as geo
    v=tree["m_VertexData"];n=v["m_VertexCount"];index=geo.source_byte_array(tree["m_IndexBuffer"])
    raw=geo.source_byte_array(v["m_DataSize"]);name,off,size=geo.source_stream_descriptor(tree["m_StreamData"])
    need(type(n) is int and n>0 and (len(raw)>0 or size>0),"source_mesh_extent")
    if size:
        rec=records.get("Raft_Data/"+name)
        need(rec is not None and 0<size<=MAX_PAYLOAD and off+size<=rec[1],"source_stream_extent")
    extent=size or len(raw)
    need(extent<=MAX_PAYLOAD,"source_mesh_extent")
    ranges=[tuple(x[k] for k in ("firstByte","indexCount","topology","baseVertex","firstVertex","vertexCount")) for x in tree["m_SubMeshes"]]
    a=index_observation(n,tree["m_IndexFormat"],index,ranges)
    channels=v["m_Channels"]
    need(type(channels) is list and 0<len(channels)<=32 and all(type(x.get(k)) is int and 0<=x[k]<=255 for x in channels for k in ("stream","offset","format","dimension")),"source_channel_schema")
    active=[x for x in channels if x["dimension"]!=0]
    return dict(**a,vertex_count=n,vertex_extent=extent,stream_reference=bool(size),stream_bytes_read=False,
        stream_manifest_extent_valid=True,inline_bytes_read=bool(raw),active_channels=len(active),active_streams=len({x["stream"] for x in active}),
        high_nibble_dimensions=sum(x["dimension"]>=16 for x in active),vertex_extent_divisible=extent%n==0)

def history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47378826078.json").read_text());o=a["observation"]
    need(a["run"]==47378826078 and a["job"]==145201064478 and a["head"]=="4a033ec01cc52a96caa3872eb6903a207d62c522" and a["conclusion"]=="success" and a["artifact"]["id"]==15861139193 and a["authored_controls"]==4
        and o["status"]==PASS and o["all_selected_serialized_owners_authenticated"] is True and o["source_owners_rehashed"] is True
        and o["matching_active_graph_populations"]==1 and o["meshes_observed"]==15 and o["meshes_with_stream_reference"]==10
        and o["mesh_index_triangles"]==59531 and o["mesh_out_of_vertex_range_indices"]==o["mesh_repeated_index_triangles"]==0
        and o["mesh_ordered_slot_submesh_count_exact"]==15 and o["mesh_stream_bytes_acquired"]==0
        and all(o[k] is False for k in ("same_export_identity_verified","original_payload_exported","game_runtime","XAPK")),"source_cohort_history")

def vertex_observation(n,channels,raw,fmt,indices,ranges):
    """Read-only PC little-endian, single-stream float32-position hypothesis.
    High-nibble channel dimensions are considered only as a layout hypothesis.
    No source byte is changed. Unsupported layouts remain unobserved.
    """
    q=dict(position_layout_supported=False,position_vertices_examined=0,position_nonfinite=0,position_zero_vertices=0,
        geometric_triangles_examined=0,zero_cross_product_triangles=0,uv0_layout_supported=False,uv0_vertices_examined=0,
        uv0_nonfinite=0,uv0_constant=False,low_nibble_layout_hypothesis=False)
    if not (type(n) is int and 0<n<=MAX_VERTICES and type(raw) is bytes and 0<len(raw)<=MAX_PAYLOAD and len(raw)%n==0):return q
    stride=len(raw)//n
    if not (0<stride<=2048 and type(channels) is list and 1<=len(channels)<=32):return q
    widths=(4,2,1,1,2,2,1,1,2,2,4,4);intervals=[]
    for c in channels:
        if type(c) is not dict or not all(type(c.get(k)) is int and 0<=c[k]<=255 for k in ("stream","offset","format","dimension")):return q
        d=c["dimension"]
        if d==0:continue
        d=d%16
        if not (c["stream"]==0 and 1<=d<=4 and c["format"]<len(widths) and c["offset"]+d*widths[c["format"]]<=stride):return q
        intervals.append((c["offset"],c["offset"]+d*widths[c["format"]]))
    intervals.sort()
    if any(a[1]>b[0] for a,b in zip(intervals,intervals[1:])):return q
    q["low_nibble_layout_hypothesis"]=any(c["dimension"]>=16 for c in channels)
    p=channels[0]
    if p["format"]!=0 or p["dimension"]!=3:return q
    q["position_layout_supported"]=True
    points=[struct.unpack_from("<fff",raw,i*stride+p["offset"]) for i in range(n)]
    valid=[all(math.isfinite(x) for x in v) for v in points]
    q.update(position_vertices_examined=n,position_nonfinite=n-sum(valid),position_zero_vertices=sum(v==(0.,0.,0.) for v in points))
    ix=index_observation(n,fmt,indices,ranges)
    if ix["out_of_vertex_range_indices"]==0 and ix["triangles"]<=MAX_TRIANGLES:
        width=(2,4)[fmt];f=struct.Struct("<HHH" if width==2 else "<III")
        for first,count,_,base,_,_ in ranges:
            for a,b,c in f.iter_unpack(memoryview(indices)[first:first+count*width]):
                a+=base;b+=base;c+=base
                if not(valid[a] and valid[b] and valid[c]):continue
                x,y,z=points[a],points[b],points[c]
                u=tuple(b-a for a,b in zip(x,y));v=tuple(b-a for a,b in zip(x,z))
                cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
                q["geometric_triangles_examined"]+=1;q["zero_cross_product_triangles"]+=cross==(0.,0.,0.)
    if len(channels)>4:
        uv=channels[4];d=uv["dimension"]%16
        if uv["format"] in (0,1) and 2<=d<=4:
            f=struct.Struct("<ff" if uv["format"]==0 else "<ee")
            q["uv0_layout_supported"]=True
            first=f.unpack_from(raw,uv["offset"]);constant=True;bad=0
            for i in range(n):
                p=f.unpack_from(raw,i*stride+uv["offset"])
                bad+=not all(math.isfinite(x) for x in p);constant&=p==first
            q.update(uv0_vertices_examined=n,uv0_nonfinite=bad,uv0_constant=constant and bad==0)
    return q

def acquire_streams(a,root,records,names,out):
    from scripts import gt_zip2_payloads as zip2
    rels=["Raft_Data/"+n for n in sorted(names)]
    need(0<len(rels)<=15 and all(r in records for r in rels),"source_stream_population")
    total=sum(records[r][1] for r in rels)
    out.update(stream_providers_planned=len(rels),stream_provider_bytes_planned=total)
    need(0<total<=MAX_STREAM_TOTAL and shutil.disk_usage(root).free>=2*total+3*1024**3,"source_stream_budget")
    patterns=["/Raft/"+r+("/*" if records[r][0]=="split" else "") for r in rels]
    destination=root/"streams"
    try:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",*patterns],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
        need(cp.returncode==0,"source_stream_sparse_stage")
        result=zip2.stage(a.manifest.parent,destination,rels,byte_budget=MAX_STREAM_TOTAL)
        need(result["files_selected"]==len(rels) and result["original_bytes_verified"]==total and result["file_sha256_and_size_verified"] and not result["git_lfs_used"],"source_stream_fingerprint")
    finally:
        cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
        need(cp.returncode==0,"source_stream_sparse_stage")
    out.update(stream_providers_authenticated=len(rels),stream_provider_bytes_authenticated=total)
    return destination/"Raft"/"Raft_Data"

def probe_vertex_bytes(a,root,paths,records,meshkeys,out):
    import UnityPy
    from scripts import gt_verify_original_mesh_export as geo
    from scripts.gt_zip2_payloads import fingerprint
    names=set()
    for key in meshkeys:
        env=UnityPy.load(str(paths[key[0]]));f=env.file
        obj=f.objects.get(key[1]);need(obj is not None and obj.type.name=="Mesh","source_mesh_type")
        tree=obj.read_typetree();name,off,size=geo.source_stream_descriptor(tree["m_StreamData"])
        if size:names.add(name)
        del tree,obj,f,env;gc.collect()
    out["phase"]="authenticate_bounded_stream_providers"
    stream_root=acquire_streams(a,root,records,names,out)
    out["phase"]="source_vertex_payload_and_geometry"
    measures=[];stream_bytes=inline_bytes=0;mesh_items=[];mesh_dir=None
    if a.mesh_bundle:
        mesh_dir=Path('gt-rank2-bundle-private/direct-mesh');need(mesh_dir.parent.is_dir() and not mesh_dir.exists(),'direct_mesh_fresh');mesh_dir.mkdir(mode=0o700)
        from tools.white_mesh_batch import wm01_direct_mesh_bundle as direct_mesh
    for key in meshkeys:
        env=UnityPy.load(str(paths[key[0]]));f=env.file
        obj=f.objects.get(key[1]);need(obj is not None and obj.type.name=="Mesh","source_mesh_type")
        tree=obj.read_typetree();v=tree["m_VertexData"];name,off,size=geo.source_stream_descriptor(tree["m_StreamData"])
        raw=geo.source_byte_array(v["m_DataSize"]);index=geo.source_byte_array(tree["m_IndexBuffer"])
        if size:
            # Hash complete provider and read the range in the SAME sequential pass.
            payload=geo.verified_range(stream_root/name,tuple(records["Raft_Data/"+name][1:]),off,size)
            need(not raw or raw==payload,"source_stream_inline_conflict")
            raw=payload;stream_bytes+=len(raw)
        else:inline_bytes+=len(raw)
        need(0<len(raw)<=MAX_PAYLOAD,"source_mesh_extent")
        ranges=[tuple(x[k] for k in ("firstByte","indexCount","topology","baseVertex","firstVertex","vertexCount")) for x in tree["m_SubMeshes"]]
        q=vertex_observation(v["m_VertexCount"],v["m_Channels"],raw,tree["m_IndexFormat"],index,ranges);measures.append(q)
        if mesh_dir is not None:mesh_items.append(direct_mesh.capture_mesh(mesh_dir,len(mesh_items),tree,raw,index))
        del raw,tree,obj,f,env;gc.collect()
    out.update(mesh_vertex_payloads_read=len(measures),mesh_stream_bytes_acquired=stream_bytes,mesh_inline_vertex_bytes_read=inline_bytes,
        meshes_position_layout_supported=sum(x["position_layout_supported"] for x in measures),
        position_vertices_examined=sum(x["position_vertices_examined"] for x in measures),position_nonfinite=sum(x["position_nonfinite"] for x in measures),
        position_zero_vertices=sum(x["position_zero_vertices"] for x in measures),geometric_triangles_examined=sum(x["geometric_triangles_examined"] for x in measures),
        zero_cross_product_triangles=sum(x["zero_cross_product_triangles"] for x in measures),
        meshes_uv0_layout_supported=sum(x["uv0_layout_supported"] for x in measures),uv0_vertices_examined=sum(x["uv0_vertices_examined"] for x in measures),
        uv0_nonfinite=sum(x["uv0_nonfinite"] for x in measures),meshes_constant_uv0=sum(x["uv0_constant"] for x in measures),
        meshes_low_nibble_layout_hypothesis=sum(x["low_nibble_layout_hypothesis"] for x in measures))
    need(all(fingerprint(stream_root/n)==tuple(records["Raft_Data/"+n][1:]) for n in names),"source_stream_rehash")
    out["stream_providers_rehashed"]=True
    if mesh_dir is not None:
        direct_mesh.stage_meshes(mesh_dir,mesh_items,a.shader_bundle_run_id,out)

def vertex_history():
    history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47380463297.json").read_text());o=a["observation"]
    need(a["run"]==47380463297 and a["job"]==145206860086 and a["head"]=="4890156b54b1544a84a446847956c3dc1749c62e" and a["conclusion"]=="success" and a["authored_controls"]==7 and a["artifact"]["id"]==15863743999
        and o["status"]==VERTEX_PASS and o["mesh_vertex_payloads_read"]==o["meshes_position_layout_supported"]==o["meshes_uv0_layout_supported"]==15
        and o["position_vertices_examined"]==o["uv0_vertices_examined"]==40108 and o["geometric_triangles_examined"]==59531
        and o["position_nonfinite"]==o["uv0_nonfinite"]==o["zero_cross_product_triangles"]==o["meshes_constant_uv0"]==0
        and o["stream_providers_authenticated"]==3 and o["stream_providers_rehashed"] is True and o["source_owners_rehashed"] is True
        and all(o[k] is False for k in ("same_export_identity_verified","original_payload_exported","game_runtime","XAPK")),"source_vertex_history")

def uv_observation(uv):
    need(type(uv) in (tuple,list) and len(uv)==4 and all(type(x) in (int,float) and math.isfinite(x) for x in uv),"source_material_uv")
    bits=tuple(struct.pack("<f",x) for x in uv)
    need(all(math.isfinite(struct.unpack("<f",b)[0]) for b in bits),"source_material_uv")
    return dict(identity=tuple(uv)==(1.,1.,0.,0.),zero_scale=uv[0]==0 or uv[1]==0,negative_scale=uv[0]<0 or uv[1]<0)

def texture_chain_observation(raw,levels,fmt):
    from tools.gt_top_engine_cohort_payload import mip_census as mip
    need(type(raw) is bytes and len(raw)==sum(x[3] for x in levels),"source_texture_chain_extent")
    q=mip.observe(raw,levels,fmt)
    w,h,off,size=levels[0];need(off==0,"source_texture_chain_extent")
    top=mip.decode_level(raw[:size],w,h,fmt)
    return dict(mips=q["mips"],decoded_mips=q["decoded_lower_mips"]+1,nonconstant_mips=q["nonconstant_lower_mips"]+int(top),top_nonconstant=top)

# Exact cumulative budget measured by the failed all-at-once plan. Keep the
# earlier 2 GiB cap per single provider, and never stage multiple providers.
TEXTURE_PROVIDER_COUNT=4
TEXTURE_PROVIDER_TOTAL=2480045424

def texture_budget_history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47382270996.json").read_text());o=a["observation"]
    need(a["run"]==47382270996 and a["job"]==145213258438 and a["head"]=="667c23c741f8bbab5241badff33c95eb531e59a5" and a["conclusion"]=="failure" and a["failed_step"]==5
         and a["authored_controls"]==10 and a["artifact"]["id"]==15862854450 and o["status"]=="INCONCLUSIVE"
         and o["phase"]=="authenticate_source_texture_providers" and o["failure_type"]=="ValueError"
         and o["stream_providers_planned"]==TEXTURE_PROVIDER_COUNT and o["stream_provider_bytes_planned"]==TEXTURE_PROVIDER_TOTAL
         and o["source_materials_observed"]==5 and o["source_distinct_texture_targets"]==12
         and o["source_texture_route_counts"]=={"bc1_color":5,"bc3_color":1,"bc3_normal":6}
         and o["source_texture_slot_census"]=={"declared_texture_property":45,"identity_uv":45,"negative_scale":0,"nonnull_declared_texture_property":29,"null_slots":16,"saved_slots":45,"typed_nonnull_slots":29,"zero_scale":0}
         and "stream_providers_authenticated" not in o and "source_mips_decoded" not in o
         and o["same_export_identity_verified"] is False and o["original_payload_exported"] is False,"source_texture_budget_history")

def texture_provider_plan(sizes):
    need(type(sizes) is list and len(sizes)==TEXTURE_PROVIDER_COUNT and all(type(x) is int and 0<x<=MAX_STREAM_TOTAL for x in sizes)
         and sum(sizes)==TEXTURE_PROVIDER_TOTAL,"source_texture_provider_budget")
    return dict(stream_providers_planned=len(sizes),stream_provider_bytes_planned=sum(sizes),stream_largest_provider_bytes=max(sizes),
        sequential_provider_staging=True)

def probe_textures(a,root,paths,records,shader,materials,out):
    import UnityPy
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.gt_zip2_payloads import fingerprint
    from tools.white_mesh_batch import active_scene_native_mip as native
    from tools.gt_top_engine_cohort_payload import mip_census as mip
    out["phase"]="source_material_texture_edges"
    cache={}
    def file(n):
        need(n in paths,"source_texture_owner")
        if n not in cache:cache[n]=UnityPy.load(str(paths[n])).file
        return cache[n]
    sf=file(shader[0]);obj=sf.objects.get(shader[1]);need(obj is not None and obj.type.name=="Shader","source_shader_type")
    props=obj.read_typetree()["m_ParsedForm"]["m_PropInfo"]["m_Props"]
    need(len(props)==16 and len({p["m_Name"] for p in props})==16,"source_shader_properties")
    declared={p["m_Name"]:p for p in props}
    targets=set();stats=Counter();used=set();source_material_rows=[]
    for key in sorted(materials):
        f=file(key[0]);mat=f.objects.get(key[1]);need(mat is not None and mat.type.name=="Material","source_material_type")
        t=mat.read_typetree();ext=[x.path for x in f.externals]
        need(resolve_pointer(key[0],ext,t["m_Shader"])==shader,"source_material_shader")
        slots=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
        if a.material_bundle:
            from tools.white_mesh_batch import wm01_direct_material_bundle as direct_material
            source_material_rows.append(direct_material.source_row(t,key[0],ext,slots))
        for name,((fid,pid),uv) in slots.items():
            stats["saved_slots"]+=1;v=uv_observation(uv)
            stats["identity_uv"]+=v["identity"];stats["zero_scale"]+=v["zero_scale"];stats["negative_scale"]+=v["negative_scale"]
            p=declared.get(name);stats["declared_texture_property"]+=p is not None and p.get("m_Type")==4
            if not pid:stats["null_slots"]+=1;continue
            k=resolve_pointer(key[0],ext,{"m_FileID":fid,"m_PathID":pid})
            need(k is not None and k[0] in paths,"source_texture_owner")
            target=file(k[0]).objects.get(k[1]);need(target is not None and target.type.name=="Texture2D","source_texture_type")
            stats["typed_nonnull_slots"]+=1;stats["nonnull_declared_texture_property"]+=p is not None and p.get("m_Type")==4
            targets.add(k);used.add(name)
    out.update(source_texture_slot_census=dict(stats),source_materials_observed=len(materials),source_distinct_texture_targets=len(targets),source_nonnull_property_names_count=len(used))
    need(len(materials)==5 and len(targets)==12 and stats["saved_slots"]==45 and stats["null_slots"]==16 and stats["typed_nonnull_slots"]==29,"source_texture_population")
    out["phase"]="source_texture_native_descriptor"
    requests=defaultdict(list);items={};routes=Counter();formats=Counter()
    for i,k in enumerate(sorted(targets)):
        t=file(k[0]).objects[k[1]].read_typetree(check_read=False)
        name,off,size,item=native.descriptor(t)
        rec=records.get("Raft_Data/"+name);need(rec is not None and off+size<=rec[1],"source_texture_stream_extent")
        requests[name].append((i,off,size));items[i]=item;routes[item["source_route"]]+=1;formats[str(item["format"])]+=1
    need(sum(n for req in requests.values() for _,_,n in req)<=128*1024**2,"source_texture_chain_budget")
    out.update(source_texture_route_counts=dict(routes),source_texture_format_counts=dict(formats))
    cache.clear();gc.collect()
    out["phase"]="authenticate_source_texture_providers"
    out.update(texture_provider_plan([records["Raft_Data/"+name][1] for name in sorted(requests)]))
    total=0;rows=[];authenticated=0;provider_bytes=0
    native_dir=None
    if a.native_bundle:
        native_dir=Path("gt-rank2-bundle-private/direct-native")
        need(native_dir.parent.is_dir() and not native_dir.exists(),"direct_native_fresh")
        native_dir.mkdir(mode=0o700)
    for name,req in sorted(requests.items()):
        out["phase"]="authenticate_source_texture_providers"
        # Per-provider sparse checkout, complete authenticated stage, same-read
        # digest and range capture, independent final rehash, immediate cleanup.
        # The provider's filenames and per-target hashes remain private.
        with tempfile.TemporaryDirectory(prefix="texture-provider-",dir=root) as d:
            progress={}
            stream_root=acquire_streams(a,Path(d),records,{name},progress)
            pin=tuple(records["Raft_Data/"+name][1:])
            need(progress["stream_providers_authenticated"]==1 and progress["stream_provider_bytes_authenticated"]==pin[0],"source_texture_provider_authentication")
            out["phase"]="source_texture_full_chain_decode"
            data=mip.capture(stream_root/name,pin,req)
            for i,_,size in req:
                raw=bytes(data.pop(i));item=items[i]
                need(len(raw)==size,"source_texture_chain_extent")
                levels=mip.layout(item["width"],item["height"],item["mips"],item["format"])
                rows.append(texture_chain_observation(raw,levels,item["format"]));total+=len(raw)
                if native_dir is not None:
                    from hashlib import sha256
                    item.update(raw_file=f"native{i}.raw",raw_sha256=sha256(raw).hexdigest(),raw_bytes=len(raw))
                    (native_dir/item["raw_file"]).write_bytes(raw)
            need(not data and fingerprint(stream_root/name)==pin,"source_stream_rehash")
            del raw,data
        authenticated+=1;provider_bytes+=pin[0]
        out.update(stream_providers_authenticated=authenticated,stream_provider_bytes_authenticated=provider_bytes,
            stream_providers_rehashed_count=authenticated,source_texture_chains_completed=len(rows))
    need(authenticated==TEXTURE_PROVIDER_COUNT and provider_bytes==TEXTURE_PROVIDER_TOTAL,"source_texture_provider_authentication")
    need(len(rows)==12,"source_texture_population")
    out.update(source_texture_chains_read=len(rows),source_texture_bytes_read=total,
        source_mips_observed=sum(x["mips"] for x in rows),source_mips_decoded=sum(x["decoded_mips"] for x in rows),
        source_nonconstant_mips=sum(x["nonconstant_mips"] for x in rows),source_nonconstant_top_mips=sum(x["top_nonconstant"] for x in rows),
        source_texture_sampler_descriptors_observed=len(items))
    out["stream_providers_rehashed"]=True
    if native_dir is not None:
        from tools.white_mesh_batch import wm01_direct_native_bundle as direct_native
        direct_native.stage_native(native_dir,items,a.shader_bundle_run_id,out)
        if a.material_bundle:
            direct_material.stage_materials(native_dir,source_material_rows,sorted(targets),a.shader_bundle_run_id,out)
            if a.binding_bundle:
                from tools.white_mesh_batch.wm01_direct_export_bridge import stage_keys
                stage_keys(native_dir,shader,sorted(materials),sorted(targets),a.shader_bundle_run_id)

def texture_history():
    vertex_history();texture_budget_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47384059034.json").read_text());o=a["observation"]
    need(a["run"]==47384059034 and a["job"]==145219562973 and a["head"]=="4c0411d88255944f4b030e47e68fe799558c3cb8" and a["conclusion"]=="success" and a["authored_controls"]==12 and a["artifact"]["id"]==15865486411
         and o["status"]==TEXTURE_PASS and o["source_texture_chains_read"]==o["source_texture_sampler_descriptors_observed"]==12
         and o["source_mips_decoded"]==o["source_mips_observed"]==134 and o["source_nonconstant_mips"]==106 and o["source_nonconstant_top_mips"]==11
         and o["source_texture_bytes_read"]==17476520 and o["stream_providers_authenticated"]==4 and o["stream_provider_bytes_authenticated"]==TEXTURE_PROVIDER_TOTAL
         and o["stream_providers_rehashed"] is True and o["source_owners_rehashed"] is True
         and all(o[k] is False for k in ("same_export_identity_verified","original_payload_exported","game_runtime","XAPK")),"source_texture_history")

def shader_recovery_gate(o):
    need(o["original_source_programs"]==58 and o["original_source_pairs"]==33 and o["original_source_orphan_vertex"]==8
         and o["source_property_count"]==16 and o["source_pass_modes_exact"] is True
         and o["source_translation_counts"]=={"attempted":58,"vulkan11_valid":58,"hlsl_recovered":58,"roundtrip_vulkan11_valid":58}
         and o["source_parameter_records"]["original_variant_stages_with_parameter_records"]==74
         and o["offline_source_entrypoints_compiled"]==66,"source_shader_recovery_gate")

def shader_history():
    texture_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47385861375.json").read_text());o=a["observation"]
    need(a["run"]==47385861375 and a["job"]==145225897992 and a["head"]=="33fcf44ed84137b185c2c912a2e472bf0f9a9b78" and a["conclusion"]=="success" and a["authored_controls"]==14 and a["artifact"]["id"]==15868206328
         and o["status"]==SHADER_PASS and o["source_shader_owner_rehashed"] is True and o["source_owners_rehashed"] is True
         and o["source_engine_route_contract_exact"] is True and o["source_candidate_four_passes_exact"] is True
         and o["source_shader_candidate_recovered"] is True and o["source_candidate_private_only"] is True
         and all(o[k] is False for k in ("same_export_identity_verified","original_payload_exported","android_shader_bundle_built","android_runtime_draw_verified","game_runtime","XAPK")),"source_shader_history")
    shader_recovery_gate(o)

def android_shader_history():
    shader_history()
    from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate,PASS as BUNDLE_PASS
    a=json.loads(Path("clients/WHITE_MESH/actual-47387594304.json").read_text());o=a["observation"]
    need(a["run"]==47387594304 and a["job"]==145232023556 and a["head"]=="4aaf046c05ef1570d781262a9ef78f809c1e56f7" and a["conclusion"]=="success" and a["authored_controls"]==16 and a["artifact"]["id"]==15867084374
         and o["status"]==BUNDLE_PASS and o["android_shader_bundle_verified"] is True and o["source_only_stage_gate_exact"] is True
         and o["registered_routes"]==33 and o["actual_imported_source_property_count"]==16 and o["errors"]==0 and o["used_keyword_flag_mismatches"]==0
         and o["vertex_routes_by_pass"]==o["fragment_routes_by_pass"]==[8,13,8,4] and o["vulkan_platform_only"] is True
         and o["editor_byte_commitments_verified"] is True and o["exact_compiled_serialized_route_sets_verified"] is True
         and all(o[k] is False for k in ("same_export_identity_verified","original_payload_exported","original_renderer_draw_verified","game_runtime","XAPK")),"source_android_shader_history")
    stage_gate(a["stage"],"47387594304-1")

def probe_shader(a,root,paths,records,shader,out):
    import UnityPy
    from scripts.gt_zip2_payloads import fingerprint
    from tools.white_mesh_batch import active_scene_distinct_shader as distinct
    from tools.gt_distinct_rank_android_bundle import audit as bundle
    from scripts.b49_shaderlab_pass_contract import pass_coverage
    from scripts.restore_builtin_shaders import exported_shader_identity
    out["phase"]="source_shader_owner_pin"
    path=paths[shader[0]];rec=records["Raft_Data/"+shader[0]]
    need(fingerprint(path)==tuple(rec[1:]),"source_shader_pin")
    env=UnityPy.load(str(path));obj=env.file.objects.get(shader[1])
    need(obj is not None and obj.type.name=="Shader","source_shader_type")
    tree=obj.read_typetree();parsed=tree["m_ParsedForm"]
    raw,source,engine,props=distinct.recover_source_candidate(tree,shader,rec,root/"recovered-shader",out)
    shader_recovery_gate(out)
    need(props==16 and source["owner"]==shader[0] and source["path_id"]==shader[1] and source["owner_sha256"]==rec[2]
         and exported_shader_identity(raw.decode("utf8"))==parsed["m_Name"]
         and pass_coverage(raw.decode("utf8"))["passes_with_complete_program"]==4,"source_shader_candidate")
    # Candidate remains runner-private, not an exported Unity asset or a
    # substitute for the earlier same-export admission.
    p=root/"source-candidate.shader";p.write_bytes(raw)
    need(p.read_bytes()==raw and fingerprint(path)==tuple(rec[1:]),"source_shader_pin")
    out.update(source_shader_owner_rehashed=True,source_engine_route_contract_exact=True,
        source_candidate_four_passes_exact=True,source_candidate_private_only=True,
        source_shader_candidate_recovered=True,android_shader_bundle_built=False,android_runtime_draw_verified=False)
    if a.shader_bundle_run_id:
        import re
        need(re.fullmatch(r"[0-9]+-[0-9]+",a.shader_bundle_run_id) is not None,"source_shader_bundle_run")
        cfg=SimpleNamespace(run_id=a.shader_bundle_run_id,bundle_private=Path("gt-rank2-bundle-private"),bundle_project=Path("gt-rank2-bundle-project"))
        distinct.stage_recovered_candidate(cfg,raw,source,engine,props,rec,out)
        out.update(source_shader_bundle_stage_ready=True,run_id=a.shader_bundle_run_id)
    del raw,tree,obj,env;gc.collect()

def run(a,out,*,multi_geometry_hook=None):
    if a.multi_unity_sample_run_id:
        from tools.white_mesh_batch.wm01_direct_multi_unity_sample import history as sample_history
        sample_history()
    elif a.multi_pinned_varyings:
        from tools.white_mesh_batch.wm01_direct_multi_pinned_varyings import history as pinned_history
        pinned_history()
    elif a.multi_pair_compose:
        from tools.white_mesh_batch.wm01_direct_multi_pair_compose import history as compose_history
        compose_history()
    elif a.multi_layout_fog_probe:
        from tools.white_mesh_batch.wm01_direct_multi_fog_probe import history as fog_history
        fog_history()
    elif a.multi_layout_import_run_id:
        from tools.white_mesh_batch.wm01_direct_multi_layout_import import history as multi_import_history
        multi_import_history()
    elif a.multi_layout_repair:
        from tools.white_mesh_batch.wm01_direct_multi_layout_repair import history as multi_repair_history
        multi_repair_history()
    elif a.multi_state_layout:
        from tools.white_mesh_batch.wm01_direct_multi_state_layout import history as multi_state_history
        multi_state_history()
    elif a.multi_route_layout:
        from tools.white_mesh_batch.wm01_direct_multi_route_layout import history as multi_route_history
        multi_route_history()
    elif a.multi_parameters:
        from tools.white_mesh_batch.wm01_direct_multi_parameters import history as multi_parameter_history
        multi_parameter_history()
    elif a.multi_programs:
        from tools.white_mesh_batch.wm01_direct_multi_programs import history as multi_program_history
        multi_program_history()
    elif a.multi_payload:
        from tools.white_mesh_batch.wm01_direct_multi_payload import history as multi_history
        multi_history()
    elif a.multi_probe:
        from tools.white_mesh_batch.wm01_direct_raster import raster_history
        raster_history()
    elif a.binding_bundle:
        from tools.white_mesh_batch.wm01_direct_binding_bundle import mesh_history
        mesh_history()
    elif a.mesh_bundle:
        from tools.white_mesh_batch.wm01_direct_mesh_bundle import material_history
        material_history()
    elif a.material_bundle:
        from tools.white_mesh_batch.wm01_direct_material_bundle import native_history
        native_history()
    elif a.native_bundle:android_shader_history()
    elif a.shader_bundle_run_id:shader_history()
    elif a.shader_probe:texture_history()
    elif a.texture_probe:vertex_history();texture_budget_history()
    elif a.vertex_probe:history()
    import UnityPy
    from scripts.gt_zip2_payloads import fingerprint
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.w1_recover_graphics_programs import decoded_platforms,records as program_records
    from scripts.t3_original_top_shader_dxbc_feasibility import summarize
    from tools.white_mesh_batch import all_owner_census as owners
    from tools.white_mesh_batch import active_scene_five_materials as cohort
    with tempfile.TemporaryDirectory(prefix="wm01-direct-source-",dir=a.out.parent) as temp:
        root=Path(temp);empty=root/"empty";empty.mkdir()
        cfg=SimpleNamespace(original=empty,manifest=a.manifest)
        out["phase"]="authenticate_serialized_owners"
        paths,records=owners.acquire(cfg,None,root,out)
        groups=defaultdict(set);stats=Counter()
        out["phase"]="source_material_shader_groups"
        for name,path in sorted(paths.items()):
            env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
            for pid,obj in f.objects.items():
                if obj.type.name!="Material":continue
                stats["materials"]+=1
                try:k=resolve_pointer(name,ext,obj.read_typetree(check_read=False)["m_Shader"])
                except Exception:stats["pointer_unproved"]+=1;continue
                if k is None:stats["null_shader"]+=1
                elif k[0] not in paths:stats["owner_unproved"]+=1
                else:groups[k].add((name,pid))
            del f,env;gc.collect()
        out["source_material_census"]=dict(stats)
        candidates=[(k,v) for k,v in groups.items() if len(v)==5]
        out["five_material_shader_groups"]=len(candidates)
        need(0<len(candidates)<=MAX_GROUPS,"source_candidate_budget")
        matches=[];unproved=0
        out["phase"]="source_shader_topology"
        for k,materials in sorted(candidates):
            env=UnityPy.load(str(paths[k[0]]));f=env.file
            try:
                obj=f.objects.get(k[1]);need(obj is not None and obj.type.name=="Shader","source_shader_type")
                tree=obj.read_typetree();p=tree["m_ParsedForm"]
                if len(p["m_PropInfo"]["m_Props"])!=16 or len(p["m_SubShaders"])!=1 or len(p["m_SubShaders"][0]["m_Passes"])!=4:continue
                tables=[program_records(data) for platform,data in decoded_platforms(tree) if platform==4]
                need(len(tables)==1,"source_shader_program_table")
                s=summarize(p,tables[0])
                t=(s["original_source_Shader48_pass_count"],s["matched_vertex_fragment_permutation_pairs"],s["unmatched_vertex_permutations"],s["distinct_original_linked_D3D11_programs"])
                if t==TOPOLOGY and s["unmatched_fragment_permutations"]==s["non_normal_passes_not_stage_linked"]==0:matches.append((k,materials))
            except Exception:unproved+=1
            finally:del f,env;gc.collect()
        out.update(topology_matching_groups=len(matches),candidate_shader_unproved=unproved)
        need(0<len(matches)<=MAX_TOPOLOGY_MATCHES,"source_topology_population")
        accepted=[];out["phase"]="source_active_graph_census"
        for shader,materials in matches:
            safe={}
            try:rows=cohort.collect_exact(paths,materials,safe)
            except ValueError as e:
                if str(e) in {"D_source_population_drift","D_no_exact_graph_for_material"}:continue
                raise
            accepted.append((materials,rows,safe,shader))
        out["matching_active_graph_populations"]=len(accepted)
        need(len(accepted)==1,"source_cohort_not_unique")
        materials,rows,safe,shader=accepted[0]
        out.update(safe);meshkeys=sorted({tuple(r["mesh"]) for r in rows})
        need(len(meshkeys)==15,"source_mesh_population")
        out["phase"]="source_mesh_index_and_stream_contract"
        measures=[]
        for key in meshkeys:
            env=UnityPy.load(str(paths[key[0]]));f=env.file
            obj=f.objects.get(key[1]);need(obj is not None and obj.type.name=="Mesh","source_mesh_type")
            q=mesh_observation(obj.read_typetree(),records)
            expected={len(r["material_refs"]) for r in rows if tuple(r["mesh"])==key}
            q["ordered_slot_submesh_count_exact"]=expected=={q["submeshes"]}
            measures.append(q);del obj,f,env;gc.collect()
        out.update(meshes_observed=len(measures),meshes_with_stream_reference=sum(x["stream_reference"] for x in measures),
            mesh_stream_bytes_acquired=0,mesh_index_triangles=sum(x["triangles"] for x in measures),
            mesh_repeated_index_triangles=sum(x["repeated_index_triangles"] for x in measures),
            mesh_out_of_vertex_range_indices=sum(x["out_of_vertex_range_indices"] for x in measures),
            mesh_ordered_slot_submesh_count_exact=sum(x["ordered_slot_submesh_count_exact"] for x in measures),
            mesh_high_nibble_dimension_rows=sum(x["high_nibble_dimensions"] for x in measures),
            mesh_stream_manifest_extents_valid=all(x["stream_manifest_extent_valid"] for x in measures))
        if a.multi_probe:
            from tools.white_mesh_batch.wm01_direct_multi_closure import observe
            observe(paths,records,rows,materials,shader,groups,out)
            if multi_geometry_hook is not None:multi_geometry_hook(a,root,paths,records,rows,materials,shader,out)
            if a.multi_state_layout or a.multi_layout_repair:
                from tools.white_mesh_batch.wm01_direct_multi_state_layout import probe
                probe(paths,records,rows,materials,shader,groups,out,repair=a.multi_layout_repair,import_run_id=a.multi_layout_import_run_id,fog_probe=a.multi_layout_fog_probe)
            if a.multi_draw_inputs:
                from tools.white_mesh_batch.wm01_direct_multi_draw_inputs import probe
                probe(a,root,paths,records,rows,materials,shader,out)
            if a.multi_payload:
                from tools.white_mesh_batch.wm01_direct_multi_payload import probe
                probe(a,root,paths,records,rows,materials,shader,out)
            if a.multi_programs:
                from tools.white_mesh_batch.wm01_direct_multi_programs import probe_programs
                probe_programs(root,paths,records,rows,materials,shader,out,parameter_probe=a.multi_parameters,route_layout=a.multi_route_layout,pair_compose=a.multi_pair_compose,pinned_varyings=a.multi_pinned_varyings,unity_sample_run_id=a.multi_unity_sample_run_id)
        elif a.vertex_probe:probe_vertex_bytes(a,root,paths,records,meshkeys,out)
        elif a.texture_probe:probe_textures(a,root,paths,records,shader,materials,out)
        elif a.shader_probe:
            probe_shader(a,root,paths,records,shader,out)
            if a.native_bundle:probe_textures(a,root,paths,records,shader,materials,out)
            if a.mesh_bundle:
                # Preserve separate aggregate provider accounting for texture and geometry passes.
                mesh_out={};probe_vertex_bytes(a,root,paths,records,meshkeys,mesh_out)
                out["source_mesh_stage"]=mesh_out
                if a.binding_bundle:
                    from tools.white_mesh_batch.wm01_direct_binding_bundle import stage_bindings
                    stage_bindings(Path("gt-rank2-bundle-private"),rows,sorted(materials),meshkeys,a.shader_bundle_run_id,out)
        out["phase"]="source_rehash"
        need(all(fingerprint(p)==tuple(records["Raft_Data/"+n][1:]) for n,p in paths.items()),"source_owner_rehash")
        out.update(source_owners_rehashed=True,status="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" if a.multi_unity_sample_run_id else "OBSERVED_WM01_ADDITIONAL_DRAW_INPUT_CENSUS" if a.multi_draw_inputs else "OBSERVED_WM01_ADDITIONAL_SHADER_PINNED_VARYING_CENSUS" if a.multi_pinned_varyings else "OBSERVED_WM01_ADDITIONAL_SHADER_PAIR_COMPOSITION_CENSUS" if a.multi_pair_compose else "PREPARED_WM01_ADDITIONAL_SHADER_LAYOUT_IMPORT_PROBE" if a.multi_layout_import_run_id else "OBSERVED_WM01_ADDITIONAL_SHADER_LAYOUT_REPAIR_CENSUS" if a.multi_layout_repair else "OBSERVED_WM01_ADDITIONAL_SHADER_STATE_LAYOUT_CENSUS" if a.multi_state_layout else "OBSERVED_WM01_ADDITIONAL_SHADER_ROUTE_LAYOUT_CENSUS" if a.multi_route_layout else MULTI_PARAMETER_PASS if a.multi_parameters else MULTI_PROGRAM_PASS if a.multi_programs else MULTI_PAYLOAD_PASS if a.multi_payload else MULTI_PASS if a.multi_probe else SHADER_STAGE if a.shader_bundle_run_id else SHADER_PASS if a.shader_probe else TEXTURE_PASS if a.texture_probe else VERTEX_PASS if a.vertex_probe else PASS,phase="complete")
def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);mode=p.add_mutually_exclusive_group();mode.add_argument("--vertex-probe",action="store_true");mode.add_argument("--texture-probe",action="store_true");mode.add_argument("--shader-probe",action="store_true");mode.add_argument("--multi-probe",action="store_true");p.add_argument("--multi-payload",action="store_true");p.add_argument("--multi-draw-inputs",action="store_true");p.add_argument("--multi-programs",action="store_true");p.add_argument("--multi-parameters",action="store_true");p.add_argument("--multi-route-layout",action="store_true");p.add_argument("--multi-pair-compose",action="store_true");p.add_argument("--multi-pinned-varyings",action="store_true");p.add_argument("--multi-unity-sample-run-id");p.add_argument("--multi-state-layout",action="store_true");p.add_argument("--multi-layout-repair",action="store_true");p.add_argument("--multi-layout-import-run-id");p.add_argument("--multi-layout-fog-probe",action="store_true");p.add_argument("--shader-bundle-run-id");p.add_argument("--native-bundle",action="store_true");p.add_argument("--material-bundle",action="store_true");p.add_argument("--mesh-bundle",action="store_true");p.add_argument("--binding-bundle",action="store_true");a=p.parse_args()
    if a.multi_unity_sample_run_id and (not a.multi_parameters or a.multi_pair_compose or a.multi_route_layout or a.multi_pinned_varyings):p.error("--multi-unity-sample-run-id requires --multi-parameters alone")
    if a.multi_pinned_varyings and not a.multi_pair_compose:p.error("--multi-pinned-varyings requires --multi-pair-compose")
    if a.multi_pair_compose and (not a.multi_parameters or a.multi_route_layout):p.error("--multi-pair-compose requires --multi-parameters without --multi-route-layout")
    if a.multi_layout_fog_probe and not a.multi_layout_import_run_id:p.error("--multi-layout-fog-probe requires --multi-layout-import-run-id")
    if a.multi_layout_import_run_id and not a.multi_layout_repair:p.error("--multi-layout-import-run-id requires --multi-layout-repair")
    if a.multi_layout_repair and a.multi_state_layout:p.error("layout modes are exclusive")
    if (a.multi_layout_repair or a.multi_state_layout) and (not a.multi_probe or a.multi_payload or a.multi_programs or a.multi_parameters or a.multi_route_layout):p.error("--multi-state-layout requires --multi-probe alone")
    if a.multi_route_layout and not a.multi_parameters:p.error("--multi-route-layout requires --multi-parameters")
    if a.multi_parameters and not a.multi_programs:p.error("--multi-parameters requires --multi-programs")
    if a.multi_programs and (not a.multi_probe or a.multi_payload):p.error("--multi-programs requires --multi-probe without --multi-payload")
    if a.multi_draw_inputs and (not a.multi_probe or a.multi_payload or a.multi_programs or a.multi_state_layout or a.multi_layout_repair):p.error("--multi-draw-inputs requires --multi-probe alone")
    if a.multi_payload and not a.multi_probe:p.error("--multi-payload requires --multi-probe")
    if a.binding_bundle and not a.mesh_bundle:p.error("--binding-bundle requires --mesh-bundle")
    if a.mesh_bundle and not a.material_bundle:p.error("--mesh-bundle requires --material-bundle")
    if a.material_bundle and not a.native_bundle:p.error("--material-bundle requires --native-bundle")
    if a.native_bundle and not a.shader_bundle_run_id:p.error("--native-bundle requires --shader-bundle-run-id")
    if a.shader_bundle_run_id and not a.shader_probe:p.error("--shader-bundle-run-id requires --shader-probe")
    out=dict(status="INCONCLUSIVE",phase="start",same_export_identity_verified=False,original_payload_exported=False,game_runtime=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as e:
        # Never report private exception strings, filenames or serialized IDs.
        safe={"multi_vertex_contract_history","multi_vertex_contract_schema","multi_draw_inputs_history","multi_draw_inputs_schema","multi_draw_inputs_mesh","multi_unity_material_population_history","multi_unity_material_route_history","multi_unity_material_route_schema","multi_unity_material_route_offline","multi_unity_shared_sampler_history","multi_unity_shared_sampler_schema","multi_unity_samplerless_history","multi_unity_samplerless_schema","multi_unity_tagged_binding_history","multi_unity_binding_calibration_history","multi_unity_binding_calibration_prepare","multi_unity_semantic_default_history","multi_unity_semantic_default_no_candidate","multi_unity_semantic_default_prepare","multi_unity_compiler_switch_history","multi_unity_compiler_switch_prepare","multi_unity_fragment_coordinate_no_exact_candidate","multi_unity_fragment_coordinate_prepare","multi_unity_fragment_coordinate_history","multi_unity_one_stage_prepare","multi_unity_one_stage_history","multi_unity_stage_guard_no_exact_candidate","multi_unity_stage_guard_history","multi_unity_coordinate_no_exact_candidate","multi_unity_coordinate_history","multi_unity_sample_history","multi_unity_sample_population","multi_unity_sample_stage","multi_pinned_varyings_history","multi_pinned_varyings_population","multi_pair_compose_history","multi_pair_compose_population","multi_pair_compose_schema","multi_fog_probe_history","multi_fog_probe_schema","multi_layout_import_history","multi_layout_import_stage","multi_layout_import_lod","multi_layout_repair_history","multi_layout_repair_schema","multi_layout_repair_population","multi_state_layout_history","multi_state_layout_identity","multi_state_layout_population","multi_route_layout_history","multi_route_layout_population","multi_route_layout_bound_stage","multi_route_layout_keyword","multi_parameter_history","multi_parameter_population","multi_parameter_bound_extent","multi_program_history","multi_program_identity","multi_program_topology","multi_program_schema","multi_program_budget","multi_program_parameter_index","multi_program_translation","multi_program_translation_incomplete","multi_payload_history","multi_payload_population","multi_payload_extent","multi_payload_provider","multi_route_schema","multi_route_counts","multi_population","multi_ordered_slots","multi_source_mesh","multi_history","direct_binding_graph","direct_binding_packet","direct_binding_history","direct_mesh_fresh","direct_mesh_layout","direct_mesh_extent","direct_mesh_packet","direct_mesh_bounds","direct_material_history","direct_material_packet","direct_material_source_schema","direct_native_history","source_android_shader_history","direct_native_fresh","direct_native_packet","source_shader_history","source_shader_bundle_run","fresh_bundle_stage","source_texture_history","source_shader_recovery_gate","source_shader_candidate","source_shader_pin","source_shader_type","source_translation_incomplete","source_topology","source_parameter_population","source_route_population","source_candidate_identity","candidate_pass_coverage","source_texture_budget_history","source_texture_provider_budget","source_texture_provider_authentication","source_stream_budget","source_stream_sparse_stage","source_stream_fingerprint","source_stream_rehash","source_texture_chain_extent","source_texture_chain_budget"}
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in safe else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_INDEPENDENT_SOURCE_COHORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==("PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" if a.multi_unity_sample_run_id else "OBSERVED_WM01_ADDITIONAL_DRAW_INPUT_CENSUS" if a.multi_draw_inputs else "OBSERVED_WM01_ADDITIONAL_SHADER_PINNED_VARYING_CENSUS" if a.multi_pinned_varyings else "OBSERVED_WM01_ADDITIONAL_SHADER_PAIR_COMPOSITION_CENSUS" if a.multi_pair_compose else "PREPARED_WM01_ADDITIONAL_SHADER_LAYOUT_IMPORT_PROBE" if a.multi_layout_import_run_id else "OBSERVED_WM01_ADDITIONAL_SHADER_LAYOUT_REPAIR_CENSUS" if a.multi_layout_repair else "OBSERVED_WM01_ADDITIONAL_SHADER_STATE_LAYOUT_CENSUS" if a.multi_state_layout else "OBSERVED_WM01_ADDITIONAL_SHADER_ROUTE_LAYOUT_CENSUS" if a.multi_route_layout else MULTI_PARAMETER_PASS if a.multi_parameters else MULTI_PROGRAM_PASS if a.multi_programs else MULTI_PAYLOAD_PASS if a.multi_payload else MULTI_PASS if a.multi_probe else SHADER_STAGE if a.shader_bundle_run_id else SHADER_PASS if a.shader_probe else TEXTURE_PASS if a.texture_probe else VERTEX_PASS if a.vertex_probe else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
