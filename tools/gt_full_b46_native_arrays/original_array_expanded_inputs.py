"""Bounded original material/mesh draw candidate input closure.

Select one exact mesh/material representative per source shader when possible.
Authenticate only explicitly referenced stream providers; no invented mesh,
texture, shader keyword state or unsupported format. Private plan and raw
buffers are ephemeral; publish count-only receipts, not source identities.
"""
import argparse,contextlib,gc,hashlib,json,math,os,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_verify_original_mesh_export as geo
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.w1_probe_original_shader_links import resolve_pointer
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import original_array_draw_input_census as base
from tools.gt_full_b46_native_arrays import original_array_gpu_source as arrays
from tools.gt_top_engine_cohort_payload import mip_census as mips
from tools.gt_top_resource_closure import prestage
need=direct.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
MAX_PROVIDER=3*1024**3
MAX_RAW=256*1024**2
TEXTURES=base.TEXTURES
property_counts=base.property_counts
material_keywords=base.material_keywords
relation_counts=base.relation_counts
mesh_for=base.mesh_for
def read_renderers(source,known,index,selected,shader_info,capture,group_evidence):
    import UnityPy
    counters=Counter();props=Counter();routes=Counter();keyword_states=Counter();renderers=[];filters=defaultdict(list);selected_seen=set()
    for owner in sorted(direct.OWNERS):
        rel="Raft_Data/"+owner;rec=known[rel];path=source/"Raft"/rel
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
        for obj in f.objects.values():
            key=(owner,obj.path_id);kind=obj.type.name
            if key in selected:
                need(kind=="Material" and key not in selected_seen,"selected_material_identity");selected_seen.add(key)
                tree=obj.read_typetree();shader=resolve_pointer(owner,ext,tree["m_Shader"])
                need(shader==selected[key],"selected_shader_pointer")
                parsed,packet=shader_info[shader]
                p=property_counts(tree,parsed,index,owner,ext);props.update(p)
                state,k,invalid=material_keywords(tree);keyword_states[state]+=1;keyword_states["invalid_keyword_occurrences"]+=len(invalid)
                routes.update(relation_counts(k,packet,set(parsed["m_KeywordNames"])))
                continue
            if kind=="MeshFilter":
                tree=obj.read_typetree()
                if "m_GameObject" in tree and "m_Mesh" in tree:
                    go=resolve_pointer(owner,ext,tree["m_GameObject"]);mesh=resolve_pointer(owner,ext,tree["m_Mesh"])
                    if go is not None:filters[go].append(mesh)
                counters["mesh_filters_scanned"]+=1
                continue
            if not kind.endswith("Renderer"):continue
            tree=obj.read_typetree();counters["renderer_objects_scanned"]+=1
            rows=tree.get("m_Materials")
            if not isinstance(rows,list):
                counters["renderer_without_material_list"]+=1;continue
            need(len(rows)<=4096,"renderer_slot_budget")
            matched=[]
            for i,p in enumerate(rows):
                target=resolve_pointer(owner,ext,p)
                if target in selected:matched.append((i,target))
            if not matched:continue
            need(len(renderers)<20000,"selected_renderer_budget")
            # Retain only a compact private pointer packet, never names or mesh bytes.
            minimal={k:tree[k] for k in ("m_GameObject","m_Mesh","m_Enabled") if k in tree}
            renderers.append((kind,owner,ext,minimal,len(rows),matched))
        del f,env;gc.collect()
    need(selected_seen==set(selected) and props["array_edges"]==28,"source_material_scope")
    meshes=set();rendered_materials=set();joins=[]
    for kind,owner,ext,tree,n,matched in renderers:
        counters["selected_renderers"]+=1;counters["selected_slots"]+=len(matched)
        counters["selected_mesh_renderer" if kind=="MeshRenderer" else "selected_skinned_renderer" if kind=="SkinnedMeshRenderer" else "selected_other_renderer"]+=1
        enabled=tree.get("m_Enabled");counters["selected_enabled" if enabled in (True,1) else "selected_disabled" if enabled in (False,0) else "selected_enabled_unknown"]+=1
        state,mesh=mesh_for(kind,tree,owner,ext,filters);counters[state]+=1
        rendered_materials.update(target for _,target in matched)
        if mesh is None:label="null_or_unresolved_mesh"
        elif mesh[0] not in index:label="mesh_owner_unstaged"
        elif index[mesh[0]].get(mesh[1])!="Mesh":label="mesh_type_unproved"
        else:label="typed_mesh";meshes.add(mesh);joins.append((mesh,n,matched))
        counters[label+"_renderers"]+=1;counters[label+"_slots"]+=len(matched)
        for _,target in matched:
            g=group_evidence[selected[target]];g["direct_slots"]+=1
            g["mesh_renderer_slots" if kind=="MeshRenderer" else "skinned_renderer_slots" if kind=="SkinnedMeshRenderer" else "other_renderer_slots"]+=1
            g[label+"_slots"]+=1
    need(len(meshes)<=1024,"typed_mesh_budget")
    mesh_counts={};out=Counter()
    for owner in sorted({k[0] for k in meshes}):
        env=UnityPy.load(str(source/"Raft"/("Raft_Data/"+owner)));f=env.file
        for key in sorted(k for k in meshes if k[0]==owner):
            obj=f.objects.get(key[1]);need(obj is not None and obj.type.name=="Mesh","typed_mesh_identity")
            tree=obj.read_typetree(check_read=False);subs=tree.get("m_SubMeshes")
            if type(subs) is list and 0<len(subs)<=4096:
                mesh_counts[key]=len(subs);out["mesh_submesh_tables_verified"]+=1
                out["submeshes"]+=len(subs)
            else:out["mesh_submesh_tables_unproved"]+=1
        del f,env;gc.collect()
    direct_materials=set()
    for mesh,n,matched in joins:
        size=mesh_counts.get(mesh)
        if size is None:label="submesh_count_unproved"
        elif size!=n:label="material_submesh_count_differs"
        else:
            label="exact_material_submesh_count"
            need(all(0<=i<size for i,_ in matched),"submesh_slot_index")
            direct_materials.update(t for _,t in matched)
        out[label+"_renderers"]+=1;out[label+"_slots"]+=len(matched)
    out.update(distinct_typed_meshes=len(meshes),distinct_renderer_materials=len(rendered_materials),distinct_exact_submesh_materials=len(direct_materials))
    capture.extend((mesh,target) for mesh,n,matched in joins if mesh_counts.get(mesh)==n for _,target in matched)
    return dict(renderer_counts=dict(counters),mesh_counts=dict(out),material_property_counts=dict(props),material_keyword_states=dict(keyword_states),material_pass_candidate_counts=dict(routes))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin():
    p=json.loads((BASE/"original-array-draw-input-census-actual-47412687978.json").read_text());q=p["observed"]
    need(p["actual_run"]==47412687978 and p["conclusion"]=="success" and q["renderer_counts"]["typed_mesh_slots"]==825 and q["mesh_counts"]["distinct_typed_meshes"]==180,"prior_scope")
def objects(root,known,keys,index):
    import UnityPy
    for owner in sorted({k[0] for k in keys}):
        rel="Raft_Data/"+owner;path=root/"Raft"/rel;rec=known[rel]
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
        for key in sorted(k for k in keys if k[0]==owner):
            obj=f.objects.get(key[1]);need(obj is not None and obj.type.name==index[owner][key[1]],"object_identity")
            yield key,obj.read_typetree(check_read=False),ext
        del f,env;gc.collect()
def provider(known,name,off,size):
    if not name:return None
    rel=prestage.exact_rel(name);rec=known.get(rel)
    need(rec is not None and 0<size<=pixels.MAX_PAYLOAD and 0<=off and off+size<=rec[1],"stream_extent")
    return rel
def strict_mesh_record(t,known):
    vd=t["m_VertexData"];n=vd["m_VertexCount"];ch=vd["m_Channels"];subs=t["m_SubMeshes"];fmt=t["m_IndexFormat"]
    need(type(n) is int and 0<n<=2000000 and type(ch) is list and 0<len(ch)<=14 and len(subs)==1 and fmt in (0,1),"mesh_layout")
    # Require exact single-stream, noncompressed, triangle mesh source.
    channels=[tuple(c[k] for k in geo.CHANNEL_FIELDS) for c in ch]
    need(all(all(type(x) is int for x in c) and 0<=c[0]<=3 and 0<=c[1]<=255 and 0<=c[2]<=11 and 0<=c[3]<=4 for c in channels),"mesh_channels")
    active=[(i,*c) for i,c in enumerate(channels) if c[3]]
    need(active and active[0][0]==0 and active[0][3]==0 and active[0][4]==3 and {c[1] for c in active}=={0},"mesh_position_stream")
    need(all(type(v.get("m_NumItems")) is int and v["m_NumItems"]==0 for v in t["m_CompressedMesh"].values() if isinstance(v,dict)),"mesh_compressed")
    idx=geo.source_byte_array(t["m_IndexBuffer"]);inline=geo.source_byte_array(vd["m_DataSize"])
    name,off,size=geo.source_stream_descriptor(t["m_StreamData"]);rel=provider(known,name,off,size)
    vb=size if rel else len(inline)
    need(0<vb<=pixels.MAX_PAYLOAD and vb%n==0 and 0<len(idx)<=pixels.MAX_PAYLOAD,"mesh_buffer_extent")
    stride=vb//n;fmt_sizes=(4,2,1,1,2,2,1,1,2,2,4,4)
    end=0
    for _,_,offset,form,dim in active:
        need(offset>=end and offset+fmt_sizes[form]*dim<=stride,"mesh_channel_extent")
        end=offset+fmt_sizes[form]*dim
    sub=tuple(subs[0][k] for k in geo.SUBMESH_FIELDS);first,count,topology,base_v,first_v,vcount=sub
    unit=2 if fmt==0 else 4
    need(all(type(x) is int and x>=0 for x in sub) and topology==0 and count>0 and count%3==0 and first%unit==0 and first+count*unit<=len(idx) and first_v+vcount<=n,"mesh_submesh_extent")
    return dict(kind="mesh",provider=rel,offset=off,bytes=vb,indexBytes=len(idx),indexSha=sha(idx),inlineSha=sha(inline) if inline else None,vertices=n,stride=stride,channels=channels,submesh=sub,indexFormat=fmt)
# Source candidate layout only. Verify all stream offsets/strides against
# the independent installed UnityPy helper, then require exact source
# lengths and zero alignment padding. Runtime upload still unobserved.
WIDTHS=(4,2,1,1,2,2,1,1,2,2,4,4)
OLD_REASONS=frozenset(("mesh_layout","mesh_channels","mesh_position_stream","mesh_compressed","mesh_buffer_extent","mesh_channel_extent","mesh_submesh_extent","stream_extent","invalid_original_mesh_stream_descriptor","invalid_original_mesh_stream_name","invalid_original_mesh_byte_array","oversized_original_mesh_payload"))
NEW_REASONS=frozenset(("expanded_shape","expanded_channel","expanded_position","expanded_compressed","expanded_bone_data","expanded_empty_stream","expanded_noncontiguous_attributes","expanded_stream_extent","expanded_submesh_extent","expanded_index_format","expanded_schema","expanded_vertex_storage","expanded_helper_disagrees"))
def reason(e,allow):
    return str(e) if type(e) is ValueError and str(e) in allow else "schema_or_other"
def channel_diagnostic(ch):
    """Fixed categories only; never export actual attribute values or alter admission."""
    flags=set()
    if not isinstance(ch,(list,tuple)) or not ch:return {"invalid_channel_table"}
    for row in ch:
        if not isinstance(row,(list,tuple)) or len(row)!=4 or any(type(x) is not int for x in row):
            flags.add("invalid_channel_row");continue
        stream,offset,form,dim=row
        if not 0<=stream<=3:flags.add("stream_outside_contract")
        if not 0<=offset<=255:flags.add("offset_outside_contract")
        if not 0<=form<=11:flags.add("format_outside_contract")
        if not 0<=dim<=4:
            if 5<=dim<=255 and 1<=(dim&15)<=4:flags.add("dimension_high_bits_valid_low_nibble")
            elif 5<=dim<=255 and (dim&15)==0:flags.add("dimension_high_bits_zero_low_nibble")
            else:flags.add("dimension_other_invalid")
    if flags=={"dimension_high_bits_valid_low_nibble"}:
        flags.add("only_high_dimension_bits")
    return flags or {"no_channel_contract_violation"}
def stream_layout(ch,n,vb):
    need(type(n) is int and 0<n<=2000000 and type(vb) is int and 0<vb<=pixels.MAX_PAYLOAD,"expanded_shape")
    active=[(i,*c) for i,c in enumerate(ch) if c[3]]
    need(active and active[0]==(0,0,0,0,3),"expanded_position")
    by=defaultdict(list)
    for _,s,o,f,d in active:
        need(0<=s<=3 and 0<=o<=255 and 0<=f<=11 and 1<=d<=4,"expanded_channel")
        by[s].append((o,o+WIDTHS[f]*d))
    need(set(by)==set(range(max(by)+1)),"expanded_empty_stream")
    result=[];cursor=0
    for s in sorted(by):
        stride=0
        for lo,hi in sorted(by[s]):
            need(lo==stride and hi>lo,"expanded_noncontiguous_attributes")
            stride=hi
        need(stride>0 and stride<=256,"expanded_channel")
        if s:cursor=(cursor+15)&~15
        size=n*stride;result.append(dict(stream=s,offset=cursor,stride=stride,bytes=size));cursor+=size
    need(vb in (cursor,(cursor+15)&~15),"expanded_stream_extent")
    return result
def independent_streams(ch,n):
    from types import SimpleNamespace
    from importlib.metadata import version
    from UnityPy.helpers.MeshHelper import MeshHandler
    # UnityPy==1.23.0 (published source commit
    # 7b887a07afacf0a6cb910603df0bab3e890f3932) exposes MeshHandler.
    # Do not silently substitute the class from a newer release.
    need(version("UnityPy")=="1.23.0","expanded_schema")
    helper=MeshHandler(None,version=(2021,3,45,0))
    rows=helper.get_streams([SimpleNamespace(stream=s,offset=o,format=f,dimension=d) for s,o,f,d in ch],n)
    return [(r.offset,r.stride) for r in rows if r.stride]
def masked_dimension_channels(ch,n):
    need(channel_diagnostic(ch)=={"dimension_high_bits_valid_low_nibble","only_high_dimension_bits"},"masked_channel_contract")
    masked=[(s,o,f,d&15) for s,o,f,d in ch]
    need(independent_streams(ch,n)==independent_streams(masked,n),"masked_helper_disagrees")
    return masked

def expanded_record(t,known,*,diagnostic_mask=False):
    vd=t["m_VertexData"];n=vd["m_VertexCount"];ch=vd["m_Channels"];subs=t["m_SubMeshes"];fmt=t["m_IndexFormat"]
    need(type(n) is int and 0<n<=2000000 and type(ch) is list and 0<len(ch)<=14 and type(subs) is list and len(subs)==1,"expanded_shape")
    need(type(fmt) is int and fmt in (0,1),"expanded_index_format")
    channels=[tuple(c[k] for k in geo.CHANNEL_FIELDS) for c in ch]
    layout_channels=masked_dimension_channels(channels,n) if diagnostic_mask else channels
    need(all(all(type(x) is int for x in c) and 0<=c[0]<=3 and 0<=c[1]<=255 and 0<=c[2]<=11 and 0<=c[3]<=4 for c in layout_channels),"expanded_channel")
    cm=t["m_CompressedMesh"]
    need(t.get("m_MeshCompression",0)==0 and type(cm) is dict and cm.get("m_UVInfo")==0 and all(v.get("m_NumItems")==0 and v.get("m_Data") in (None,[],b"","") for v in cm.values() if isinstance(v,dict)),"expanded_compressed")
    need(not t["m_BindPose"] and not t["m_BoneNameHashes"] and not t["m_VariableBoneCountWeights"]["m_Data"],"expanded_bone_data")
    idx=geo.source_byte_array(t["m_IndexBuffer"]);inline=geo.source_byte_array(vd["m_DataSize"])
    name,off,size=geo.source_stream_descriptor(t["m_StreamData"]);rel=provider(known,name,off,size)
    vb=size if rel else len(inline)
    need(0<len(idx)<=pixels.MAX_PAYLOAD and (not inline or not rel or len(inline)==size),"expanded_vertex_storage")
    streams=stream_layout(layout_channels,n,vb)
    need(independent_streams(channels,n)==[(x["offset"],x["stride"]) for x in streams],"expanded_helper_disagrees")
    sub=tuple(subs[0][k] for k in geo.SUBMESH_FIELDS);first,count,topology,base_v,first_v,vcount=sub;unit=2 if fmt==0 else 4
    need(all(type(x) is int and x>=0 for x in sub) and topology==0 and count>0 and count%3==0 and first%unit==0 and first+count*unit<=len(idx) and first_v+vcount<=n,"expanded_submesh_extent")
    rec=dict(kind="mesh",provider=rel,offset=off,bytes=vb,indexBytes=len(idx),indexSha=sha(idx),inlineSha=sha(inline) if inline else None,vertices=n,streams=streams,channels=channels,submesh=sub,indexFormat=fmt,expanded=True)
    if diagnostic_mask:
        rec.update(masked_dimension_diagnostic=True,layout_channels=layout_channels,dimension_flag_semantics_verified=False)
    return rec
def mesh_record(t,known):
    try:return strict_mesh_record(t,known)
    except (ValueError,KeyError,TypeError):return expanded_record(t,known)
def texture_record(t,kind,known):
    if kind=="Texture2DArray":
        q,raw=arrays.source_record(t,known)
        return dict(kind=kind,provider=q["provider"],offset=q["offset"],bytes=q["rawBytes"],inlineSha=sha(raw) if raw else None,mips=q["mips"],layers=q["depth"],format=q["format"])
    need(kind=="Texture2D","texture_class")
    w,h,n,f=(t[k] for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
    need(t.get("m_MipsStripped",0) in (0,None) and t.get("m_ImageCount")==1 and t.get("m_TextureDimension")==2,"texture_shape")
    levels=mips.layout(w,h,n,f);size=sum(x[3] for x in levels)
    need(t.get("m_CompleteImageSize")==size and 0<size<=pixels.MAX_PAYLOAD,"texture_chain_extent")
    inline=geo.source_byte_array(t["image data"])
    stream=t.get("m_StreamData") or dict(path="",offset=0,size=0)
    name=prestage.stream_name(stream.get("path"),stream.get("offset"),stream.get("size"))
    rel=provider(known,name,stream["offset"],stream["size"])
    need((not inline and stream["size"]==size) if rel else len(inline)==size,"texture_storage")
    return dict(kind=kind,provider=rel,offset=stream["offset"],bytes=size,inlineSha=sha(inline) if inline else None,mips=n,layers=1,format=f)
def choose(candidates,known):
    # Greedy deterministic one per shader, minimizing added provider bytes.
    # Report unselected shader groups, not an inferred complete cohort.
    selected=[];providers=set();raw_keys=set();raw_bytes=0
    for shader in sorted({c["shader"] for c in candidates}):
        choices=[]
        for c in candidates:
            if c["shader"]!=shader:continue
            additional=set(c["providers"])-providers
            cost=sum(known[x][1] for x in additional)
            extra=sum(n for k,n in c["raw"] if k not in raw_keys)
            if sum(known[x][1] for x in providers)+cost<=MAX_PROVIDER and raw_bytes+extra<=MAX_RAW:
                choices.append((cost,extra,c["mesh"],c["material"],c))
        if not choices:continue
        cost,extra,_,_,c=min(choices,key=lambda x:x[:4]);selected.append(c);providers.update(c["providers"]);raw_keys.update(k for k,n in c["raw"]);raw_bytes+=extra
    return selected,providers,raw_bytes
def masked_layout_signature(rec):
    # Include original flags as well as index format; never collapse unknown
    # flags into one equivalence class merely because the strides match.
    return (tuple(tuple(x) for x in rec["channels"]),rec["indexFormat"])

def select_masked_meshes(records,known,providers,raw_bytes):
    chosen=[];covered=set();providers=set(providers)
    while len(chosen)<4:
        ranked=[]
        for key,rec in records.items():
            sig=masked_layout_signature(rec)
            if sig in covered:continue
            rel=rec["provider"];extra=known[rel][1] if rel and rel not in providers else 0
            size=rec["bytes"]+rec["indexBytes"]
            if sum(known[x][1] for x in providers)+extra>MAX_PROVIDER or raw_bytes+size>MAX_RAW:continue
            if rel and rel not in providers and len(providers)>=32:continue
            ranked.append((extra,size,key,sig,rel))
        if not ranked:break
        _,size,key,sig,rel=min(ranked,key=lambda x:x[:3])
        chosen.append(key);covered.add(sig);raw_bytes+=size
        if rel:providers.add(rel)
    return chosen,providers,raw_bytes

def select_remaining_meshes(records,known,prior_keys):
    # Reproducible bounded greedy selection. The prior representatives are
    # excluded by exact source object identity, not by a layout approximation.
    need(set(prior_keys)<=set(records),"prior_sample_identity")
    remaining={k:v for k,v in records.items() if k not in prior_keys}
    chosen=[];providers=set();raw_bytes=0;provider_bytes=0
    while remaining:
        ranked=[]
        for key,rec in remaining.items():
            rel=rec["provider"];extra=known[rel][1] if rel and rel not in providers else 0
            size=rec["bytes"]+rec["indexBytes"]
            if provider_bytes+extra>MAX_PROVIDER or raw_bytes+size>MAX_RAW:continue
            if rel and rel not in providers and len(providers)>=32:continue
            ranked.append((extra,size,key,rel))
        if not ranked:break
        extra,size,key,rel=min(ranked,key=lambda x:x[:3])
        chosen.append(key);del remaining[key];raw_bytes+=size;provider_bytes+=extra
        if rel:providers.add(rel)
    return chosen,providers,raw_bytes,len(remaining)

def verified_mesh_ranges(path,pin,ranges):
    """Capture bounded exact ranges in the SAME sequential hash read.
    Overlapping ranges count independently toward the aggregate budget.
    """
    need(type(pin) is tuple and len(pin)==2 and type(pin[0]) is int and 0<pin[0]<=pixels.MAX_BYTES and type(pin[1]) is str and re.fullmatch("[0-9a-f]{64}",pin[1]),"batch_provider_pin")
    need(0<len(ranges)<=127 and len({k for k,_,_ in ranges})==len(ranges),"batch_range_count")
    need(all(type(off) is int and type(size) is int and 0<=off and 0<size<=pixels.MAX_PAYLOAD and off+size<=pin[0] for _,off,size in ranges),"batch_range_extent")
    need(sum(size for _,_,size in ranges)<=MAX_RAW,"batch_range_budget")
    stream,size=pixels.regular_open(path)
    h=hashlib.sha256();pos=0;chunks={k:bytearray() for k,_,_ in ranges}
    with stream:
        need(size==pin[0],"batch_provider_size")
        while pos<size:
            block=stream.read(min(pixels.CHUNK,size-pos))
            need(bool(block),"batch_provider_truncated")
            h.update(block);end=pos+len(block)
            for k,off,length in ranges:
                lo,hi=max(pos,off),min(end,off+length)
                if lo<hi:chunks[k].extend(block[lo-pos:hi-pos])
            pos=end
        need(not stream.read(1) and pos==pin[0] and h.hexdigest()==pin[1],"batch_provider_sha")
    need(all(len(chunks[k])==n for k,_,n in ranges),"batch_range_capture")
    return chunks

def inventory(a,out):
    pin()
    diagnosis=json.loads((BASE/"original-array-channel-diagnostic-actual-47424312825.json").read_text())
    dq=diagnosis["observed"]
    need(diagnosis["actual_run"]==47424312825 and diagnosis["conclusion"]=="success" and dq["channel_rejection_categories"]=={"dimension_high_bits_valid_low_nibble":130,"only_high_dimension_bits":130} and dq["helper_masked_stream_matches"]==130 and dq["helper_masked_stream_mismatches"]==0,"prior_channel_diagnosis")
    prior=json.loads((BASE/"original-array-texture-effect-actual-47419423989.json").read_text())
    need(prior["actual_run"]==47419423989 and prior["conclusion"]=="success" and prior["observed"]["baseline_and_restoration_verified"] and prior["observed"]["source_pixel_categories"]["chromaticPixels"]==5174,"prior_color")
    p=a.private.resolve();root=p/"source-owners";known=zip2.manifest(a.zip2)
    need(not root.exists(),"private_root")
    out["phase"]="source_owners";z=zip2.stage(a.zip2,root,["Raft_Data/"+n for n in direct.OWNERS],byte_budget=zip2.MAX_BYTES)
    need(z["files_selected"]==82 and z["original_bytes_verified"]==819595355,"owner_scope")
    out["phase"]="source_joins";cohort,codes=abi.load_cohort(root,known)
    index,materials,objects_count,ar=direct.scan_owners(root,known);cnt,edges=direct.partition(index,materials);groups,states=direct.shader_scope(index,edges)
    need(objects_count==1209137 and len(materials)==1556 and ar==9 and len(edges)==28 and not states and set(groups)==set(cohort),"source_scope")
    mat={e[0]:e[3] for e in edges};need(len(mat)==24,"material_scope")
    info={};shader_ord={k:i for i,k in enumerate(sorted(cohort))}
    for k,(parsed,table,rows,pairs,consumers,npass,nsub) in cohort.items():
        pl,orphan,passes=abi.layout_records(parsed,rows,pairs);packet,_=keyword_routes(parsed,pl,orphan,passes);info[k]=(parsed,packet)
    del codes,cohort;gc.collect()
    capture=[];group_evidence=defaultdict(Counter);q=read_renderers(root,known,index,mat,info,capture,group_evidence)
    need(len(capture)==825 and len({m for m,t in capture})==180 and len({t for m,t in capture})==19,"renderer_scope")
    pairs=sorted(set(capture));need(len(pairs)<=825,"mesh_material_pairs")
    out["phase"]="source_descriptors";materials_info={};texture_keys=set();mesh_infos={};counts=Counter();strict_meshes=set();strict_failures=Counter();expanded_failures=Counter();mesh_failure_by_key={};channel_diagnostics=Counter();channel_diagnosed=0;helper_masked_matches=0;helper_masked_mismatches=0;masked_infos={};masked_failures=Counter()
    for key,t,ext in objects(root,known,{v for _,v in pairs},index):
        saved=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);state,k,invalid=material_keywords(t)
        parsed,packet=info[mat[key]];props={v["m_Name"]:v for v in parsed["m_PropInfo"]["m_Props"]}
        targets=set();unsupported=False
        for name,((fid,pid),uv) in saved.items():
            target=resolve_pointer(key[0],ext,{"m_FileID":fid,"m_PathID":pid})
            if uv is None or name not in props or props[name]["m_Type"]!=4:unsupported=True
            if target is None:continue
            if target[0] not in index or index[target[0]].get(target[1]) not in ("Texture2D","Texture2DArray"):unsupported=True;continue
            targets.add(target)
        texture_keys.update(targets)
        routes=relation_counts(k,packet,set(parsed["m_KeywordNames"]))
        # Exact empty saved projection candidates are diagnostic only, not runtime admission.
        route_count=routes["exact_paired_keyword_set"]
        materials_info[key]=dict(targets=targets,eligible=not unsupported and k is not None and route_count>0,exact_routes=route_count)
        counts["materials_descriptor_eligible" if materials_info[key]["eligible"] else "materials_descriptor_unproved"]+=1
    for key,t,ext in objects(root,known,{m for m,_ in pairs},index):
        try:
            mesh_infos[key]=strict_mesh_record(t,known);strict_meshes.add(key);counts["strict_meshes"]+=1;continue
        except (ValueError,KeyError,TypeError) as e:
            why=reason(e,OLD_REASONS);strict_failures[why]+=1
        try:
            mesh_infos[key]=expanded_record(t,known);counts["expanded_meshes"]+=1
        except (ValueError,KeyError,TypeError) as e:
            why=reason(e,NEW_REASONS|OLD_REASONS);expanded_failures[why]+=1;mesh_failure_by_key[key]=why;counts["remaining_meshes"]+=1
            if why=="expanded_channel":
                vd=t["m_VertexData"];ch=[tuple(c[k] for k in geo.CHANNEL_FIELDS) for c in vd["m_Channels"]]
                flags=channel_diagnostic(ch);channel_diagnostics.update(flags);channel_diagnosed+=1
                if "only_high_dimension_bits" in flags:
                    # Pinned MeshHandler masks the low nibble in stride math.
                    # This does NOT authenticate flag semantics or admit a mesh.
                    masked=[(s,o,f,d&15) for s,o,f,d in ch]
                    if independent_streams(ch,vd["m_VertexCount"])==independent_streams(masked,vd["m_VertexCount"]):
                        helper_masked_matches+=1
                        try:masked_infos[key]=expanded_record(t,known,diagnostic_mask=True)
                        except (ValueError,KeyError,TypeError) as exc:
                            masked_failures[reason(exc,NEW_REASONS|OLD_REASONS|{"masked_channel_contract","masked_helper_disagrees"})]+=1
                    else:helper_masked_mismatches+=1
    need(len(strict_meshes)==50 and sum(strict_failures.values())==130 and len(mesh_infos)+sum(expanded_failures.values())==180,"retained_mesh_scope")
    tex={}
    for key,t,ext in objects(root,known,texture_keys,index):
        try:tex[key]=texture_record(t,index[key[0]][key[1]],known);counts["texture_descriptor_eligible"]+=1
        except (ValueError,KeyError,TypeError):counts["texture_descriptor_unproved"]+=1
    cand=[]
    for mesh,material in pairs:
        mi=materials_info[material]
        if mesh not in mesh_infos or not mi["eligible"] or not mi["targets"]<=set(tex):continue
        targets=sorted(mi["targets"]);records=[(mesh,mesh_infos[mesh])]+[(k,tex[k]) for k in targets]
        cand.append(dict(shader=shader_ord[mat[material]],mesh=mesh,material=material,targets=targets,exact_routes=mi["exact_routes"],providers=sorted({r["provider"] for k,r in records if r["provider"]}),raw=[(k,r["bytes"]+r.get("indexBytes",0)) for k,r in records]))
    strict_cand=[x for x in cand if x["mesh"] in strict_meshes]
    strict_selected,_,_=choose(strict_cand,known)
    need(len(strict_cand)==51 and len(strict_selected)==1 and len(strict_selected[0]["targets"])==4,"retained_candidate_scope")
    prior_shader=strict_selected[0]["shader"];prior_targets=strict_selected[0]["targets"]
    need(len([k for k in prior_targets if tex[k]["kind"]=="Texture2DArray"])==1,"prior_array_scope")
    arr_index=next(i for i,k in enumerate(prior_targets) if tex[k]["kind"]=="Texture2DArray")
    # Only new shader groups are acquired for payload verification.
    selected,providers,raw_bytes=choose([x for x in cand if x["shader"]!=prior_shader],known)
    need(len(providers)<=32 and len(selected)<=4,"bounded_selection")
    group_rows=[]
    for k in range(5):
        mats={m for m,s in mat.items() if shader_ord[s]==k}
        grp=[(m,t) for m,t in pairs if t in mats]
        slots=sum(t in mats for m,t in capture)
        failures=Counter(mesh_failure_by_key[m] for m in {m for m,t in grp} if m in mesh_failure_by_key)
        group_rows.append(dict(group=k,prior_draw_group=k==prior_shader,materials=len(mats),typed_renderer_slots=slots,typed_materials=len({t for m,t in grp}),typed_meshes=len({m for m,t in grp}),strict_meshes=len({m for m,t in grp if m in strict_meshes}),expanded_meshes=len({m for m,t in grp if m in mesh_infos and m not in strict_meshes}),remaining_mesh_reasons=dict(failures),eligible_pairs=sum(x["shader"]==k for x in cand),selected=any(x["shader"]==k for x in selected)))
    need(channel_diagnosed==expanded_failures["expanded_channel"] and helper_masked_matches+helper_masked_mismatches==channel_diagnostics["only_high_dimension_bits"],"channel_diagnostic_coverage")
    need(sum(g["direct_slots"] for g in group_evidence.values())==q["renderer_counts"]["selected_slots"],"renderer_group_coverage")
    for shader,k in shader_ord.items():
        group_rows[k]["direct_renderer_slot_evidence"]=dict(group_evidence[shader])
        group_rows[k]["direct_renderer_slots"]=group_evidence[shader]["direct_slots"]
    out.update(channel_rejection_meshes=channel_diagnosed,channel_rejection_categories=dict(channel_diagnostics),helper_masked_stream_matches=helper_masked_matches,helper_masked_stream_mismatches=helper_masked_mismatches,channel_admission_relaxed=False,strict_failure_reasons=dict(strict_failures),expanded_failure_reasons=dict(expanded_failures),shader_groups=group_rows,prior_draw_array_texture_index=arr_index,prior_draw_array_rgb_response=prior["observed"]["texture_groups"][arr_index]["rgb_changed_views"]>0,stream_layout_runtime_verified=False)
    need(channel_diagnosed==130 and helper_masked_matches==130 and helper_masked_mismatches==0 and len(masked_infos)+sum(masked_failures.values())==130,"retained_channel_diagnosis")
    need(not selected,"prior_direct_group_scope")
    # Rejoin the prior deterministic sample selection and its aggregate receipt.
    prior_payload=json.loads((BASE/"original-array-flagged-mesh-payload-actual-47425924054.json").read_text())
    old=prior_payload["observed"];old_final=prior_payload["finalize"]
    need(prior_payload["actual_run"]==47425924054 and prior_payload["conclusion"]=="success" and old_final["masked_verified_meshes"]==3 and old_final["source_unchanged"],"prior_payload_receipt")
    old_keys,old_providers,old_bytes=select_masked_meshes(masked_infos,known,set(),0)
    need(len(masked_infos)==130 and not masked_failures and len({masked_layout_signature(v) for v in masked_infos.values()})==3 and len(old_keys)==old["masked_selected_meshes"]==3 and len(old_providers)==old["provider_count"] and sum(known[x][1] for x in old_providers)==old["provider_bytes"] and old_bytes==old["selected_payload_bytes"]==41964,"prior_sample_rejoin")
    unity_representatives=getattr(a,"unity_representatives",False)
    if unity_representatives:
        masked_selected,providers,raw_bytes,budget_excluded=old_keys,old_providers,old_bytes,0
        out.update(unity_representatives=True,prior_samples_replayed_for_new_editor_import=True)
    else:
        masked_selected,providers,raw_bytes,budget_excluded=select_remaining_meshes(masked_infos,known,old_keys)
        need(len(masked_selected)+budget_excluded==127 and not set(masked_selected)&set(old_keys),"remaining_cohort_scope")
        out.update(prior_sample_meshes=3,remaining_cohort_meshes=127,remaining_budget_excluded=budget_excluded,prior_samples_replayed=False)
    out.update(masked_descriptor_candidates=len(masked_infos),masked_descriptor_rejections=dict(masked_failures),masked_layout_signatures=len({masked_layout_signature(v) for v in masked_infos.values()}),masked_selected_meshes=len(masked_selected),masked_dimension_flags_semantics_verified=False)
    records={k:masked_infos[k] for k in masked_selected}
    for c in selected:
        records[c["mesh"]]=mesh_infos[c["mesh"]]
        for t in c["targets"]:records[t]=tex[t]
    plan=dict(schema=5 if unity_representatives else 4,selected=selected,prior_sample_meshes=3,budget_excluded=budget_excluded,masked_meshes=masked_selected,records=[dict(key=list(k),**r) for k,r in sorted(records.items())],providers=sorted(providers))
    (p/"candidate-plan.json").write_text(json.dumps(plan,sort_keys=True,separators=(",",":")))
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
    need(all(re.fullmatch(r"Raft_Data/[A-Za-z0-9_.-]+\.(resS|resource)",x) for x in providers),"provider_checkout_scope")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as f:
        f.write("has_providers="+("true" if providers else "false")+"\n")
        if providers:
            f.write("sparse<<GT_PROVIDER_END\n/RAFT_FILE_MANIFEST.tsv\n")
            for rel in sorted(providers):f.write("/Raft/"+rel+"\n")
            f.write("GT_PROVIDER_END\n")
    out.update(status="INVENTORIED_EXPANDED_ORIGINAL_ARRAY_DRAW_CANDIDATES",phase="complete",source_unchanged=True,descriptor_counts=dict(counts),source_mesh_material_pairs=len(pairs),source_texture_targets=len(texture_keys),eligible_pairs=len(cand),shader_groups_with_eligible_pairs=len({c["shader"] for c in cand}),selected_shader_groups=len(selected),selected_meshes=len({c["mesh"] for c in selected}),selected_materials=len({c["material"] for c in selected}),selected_textures=len({t for c in selected for t in c["targets"]}),selected_exact_diagnostic_routes=sum(c["exact_routes"] for c in selected),provider_count=len(providers),provider_bytes=sum(known[x][1] for x in providers),selected_payload_bytes=raw_bytes)
def finalize(a,out):
    pin();p=a.private.resolve();root=p/"source-owners";known=zip2.manifest(a.zip2)
    plan=json.loads((p/"candidate-plan.json").read_text());need(plan["schema"]==4 and not plan["selected"] and plan["prior_sample_meshes"]==3 and 0<=len(plan["masked_meshes"])<=127 and len(plan["masked_meshes"])+plan["budget_excluded"]==127,"private_plan")
    provider_keys=plan["providers"];proot=p/"source-providers";need(len(provider_keys)<=32,"provider_budget")
    out["phase"]="provider_stage"
    if provider_keys:
        need(zip2.manifest(a.providers)==known,"provider_manifest")
        z=zip2.stage(a.providers,proot,provider_keys,byte_budget=MAX_PROVIDER);need(z["files_selected"]==len(provider_keys),"provider_scope")
    rows={tuple(r["key"]):{k:v for k,v in r.items() if k!="key"} for r in plan["records"]};need(len(rows)==len(plan["records"]) and len(rows)<=256,"record_count")
    # Re-read exact source objects after provider checkout, not staged descriptors alone.
    index=defaultdict(dict)
    for k,r in rows.items():index[k[0]][k[1]]="Mesh" if r["kind"]=="mesh" else r["kind"]
    masked_keys={tuple(k) for k in plan["masked_meshes"]};need(len(masked_keys)==len(plan["masked_meshes"]) and masked_keys==set(rows) and all(v.get("masked_dimension_diagnostic") for v in rows.values()),"masked_plan_coverage")
    need(sum(v["bytes"]+v["indexBytes"] for v in rows.values())<=MAX_RAW,"cohort_payload_budget")
    provider_ranges=defaultdict(list)
    for k,v in rows.items():
        if v["provider"]:provider_ranges[v["provider"]].append((k,v["offset"],v["bytes"]))
    need(set(provider_ranges)==set(provider_keys),"cohort_provider_scope")
    captured={}
    for rel,ranges in provider_ranges.items():
        rec=known[rel]
        captured.update(verified_mesh_ranges(proot/"Raft"/rel,(rec[1],rec[2]),ranges))
    counts=Counter();verified=set()
    out["phase"]="candidate_payloads"
    for key,t,ext in objects(root,known,set(rows),index):
        r=rows[key];kind=r["kind"]
        now=expanded_record(t,known,diagnostic_mask=True) if key in masked_keys else mesh_record(t,known) if kind=="mesh" else texture_record(t,kind,known)
        need(json.loads(json.dumps(now))==r,"descriptor_rejoin")
        if kind=="mesh":inline=geo.source_byte_array(t["m_VertexData"]["m_DataSize"])
        else:inline=geo.source_byte_array(t.get("m_ImageData",t.get("image data")) or b"")
        if r["provider"]:
            raw=captured.pop(key)
            need(not inline or kind=="mesh" and raw==inline,"inline_stream_conflict")
        else:raw=inline;need(sha(raw)==r["inlineSha"],"inline_identity")
        need(len(raw)==r["bytes"],"raw_extent")
        if kind=="mesh":
            ix=geo.source_byte_array(t["m_IndexBuffer"]);need(sha(ix)==r["indexSha"],"index_identity")
            g=geo.geometry(t,raw,ix);need(g["vertex_count"]==r["vertices"] and g["vertex_buffer"][0]==len(raw) and g["index_buffer"][0]==len(ix) and g["vertex_channels"]==tuple(tuple(c) for c in r["channels"]),"geometry_identity")
            first,count,top,bv,fv,vc=r["submesh"];unit=2 if r["indexFormat"]==0 else 4
            # Actual index values, no clamping or reinterpretation.
            import struct
            codes=struct.iter_unpack("<H" if unit==2 else "<I",ix[first:first+count*unit])
            need(all(fv<=v[0]+bv<fv+vc and v[0]+bv<r["vertices"] for v in codes),"index_range")
            if r.get("expanded"):
                streams=r["streams"];cursor=0
                for st in streams:
                    need(st["offset"]>=cursor and st["offset"]-cursor<16 and all(v==0 for v in raw[cursor:st["offset"]]),"expanded_interstream_padding")
                    piece=raw[st["offset"]:st["offset"]+st["bytes"]];need(len(piece)==st["bytes"] and len(piece)==st["stride"]*r["vertices"],"expanded_stream_bytes")
                    cursor=st["offset"]+len(piece);counts["expanded_streams"]+=1;counts["expanded_stream_payload_bytes"]+=len(piece)
                need(len(raw)-cursor<16 and all(v==0 for v in raw[cursor:]),"expanded_trailing_padding")
                counts["expanded_mesh_payloads"]+=1
            if key in masked_keys:counts["masked_mesh_payloads"]+=1
            counts["mesh_payloads"]+=1;counts["mesh_vertex_bytes"]+=len(raw);counts["mesh_index_bytes"]+=len(ix);counts["mesh_vertices"]+=r["vertices"];counts["mesh_triangle_indices"]+=count
        else:
            counts["texture_payloads"]+=1;counts["texture_bytes"]+=len(raw);counts["texture_mip_extents"]+=r["mips"]*r["layers"];counts["array_payloads" if kind=="Texture2DArray" else "texture2d_payloads"]+=1
        verified.add(key)
    need(verified==set(rows) and not captured,"payload_coverage")
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    for rel in provider_keys:need(zip2.fingerprint(proot/"Raft"/rel)==(known[rel][1],known[rel][2]),"provider_rehash")
    n=sum(all(tuple(k) in verified for k in [c["mesh"],*c["targets"]]) for c in plan["selected"])
    need(n==len(plan["selected"]) and counts["masked_mesh_payloads"]==len(masked_keys),"selected_coverage")
    out.update(status="OBSERVED_EXPANDED_ORIGINAL_ARRAY_DRAW_CANDIDATE_INPUTS",phase="complete",source_unchanged=True,selected_shader_groups=len(plan["selected"]),selected_complete_payload_groups=n,verified_payload_counts=dict(counts),masked_selected_meshes=len(masked_keys),masked_verified_meshes=counts["masked_mesh_payloads"],prior_sample_meshes=3,remaining_budget_excluded=plan["budget_excluded"],cumulative_masked_payload_meshes=3+counts["masked_mesh_payloads"],full_masked_cohort_payload_verified=3+counts["masked_mesh_payloads"]==130,prior_samples_replayed=False,masked_dimension_flags_semantics_verified=False,channel_admission_relaxed=False,provider_count=len(provider_keys),original_shader_math_drawn=False,engine_route_verified=False)
class Controls(unittest.TestCase):
    def test_stream_alignment(self):
        ch=[(0,0,0,3),(1,0,0,3)]
        self.assertEqual(stream_layout(ch,3,84),[dict(stream=0,offset=0,stride=12,bytes=36),dict(stream=1,offset=48,stride=12,bytes=36)])
        self.assertEqual(stream_layout(ch,3,96)[1]["offset"],48)
        self.assertEqual(independent_streams(ch,3),[(0,12),(48,12)])
        with self.assertRaises(ValueError):stream_layout(ch,3,85)
    def test_independent_stream_format_matrix(self):
        # Verify component widths and 16-byte stream offsets against the
        # actual pinned package on independent authored layouts, including
        # nonfloat vertex attributes and varied vertex counts.
        for n in (1,3,7,16):
            for fmt,width in enumerate(WIDTHS):
                for dim in (1,2,3,4):
                    ch=[(0,0,0,3),(1,0,fmt,dim)]
                    start=(n*12+15)&~15
                    expected=[(0,12),(start,width*dim)]
                    self.assertEqual(independent_streams(ch,n),expected)
                    self.assertEqual([(r["offset"],r["stride"]) for r in stream_layout(ch,n,start+n*width*dim)],expected)
    def test_channel_diagnostic_high_bits(self):
        self.assertEqual(channel_diagnostic([(0,0,0,3),(1,0,2,0x14)]),{"dimension_high_bits_valid_low_nibble","only_high_dimension_bits"})
        self.assertEqual(independent_streams([(0,0,0,3),(1,0,2,0x14)],3),independent_streams([(0,0,0,3),(1,0,2,4)],3))
    def test_channel_diagnostic_mixed(self):
        self.assertEqual(channel_diagnostic([(4,256,12,0x14)]),{"stream_outside_contract","offset_outside_contract","format_outside_contract","dimension_high_bits_valid_low_nibble"})
    def test_channel_diagnostic_zero_and_invalid(self):
        self.assertEqual(channel_diagnostic([(0,0,0,0x10),(0,0,0,5),(0,0,0,True)]),{"dimension_high_bits_zero_low_nibble","dimension_other_invalid","invalid_channel_row"})
        self.assertEqual(channel_diagnostic([(0,0,0,3)]),{"no_channel_contract_violation"})
        self.assertEqual(channel_diagnostic([]),{"invalid_channel_table"})
    def test_masked_geometry_preserves_raw_flags(self):
        raw=[(0,0,0,3),(1,0,2,0x14)]
        masked=masked_dimension_channels(raw,3)
        self.assertEqual(raw[1][-1],0x14)
        self.assertEqual(masked,[(0,0,0,3),(1,0,2,4)])
        self.assertEqual(stream_layout(masked,3,60),[dict(stream=0,offset=0,stride=12,bytes=36),dict(stream=1,offset=48,stride=4,bytes=12)])
    def test_masked_geometry_rejects_other_violations(self):
        for ch in ([(0,0,0,3)],[(0,0,0,0x10)],[(4,0,0,0x14)],[(0,0,12,0x14)],[(0,0,0,0x15)]):
            with self.assertRaises(ValueError):masked_dimension_channels(ch,3)
    def test_masked_mesh_selection(self):
        a=dict(channels=[(0,0,0,0x13)],indexFormat=0,provider=None,bytes=36,indexBytes=6)
        b=dict(a,provider="x")
        c=dict(a,channels=[(0,0,0,0x23)])
        selected,providers,size=select_masked_meshes({("a",1):b,("a",2):a,("a",3):c},{"x":("plain",MAX_PROVIDER+1,"x")},set(),0)
        self.assertEqual(selected,[("a",2),("a",3)])
        self.assertEqual(providers,set())
        self.assertEqual(size,84)
        self.assertEqual(select_masked_meshes({("a",2):a},{},set(),MAX_RAW)[0],[])
    def test_remaining_mesh_selection(self):
        a=dict(provider=None,bytes=36,indexBytes=6)
        b=dict(a,provider="x")
        c=dict(a,provider="y")
        records={("a",1):a,("a",2):a,("a",3):b,("a",4):b,("a",5):c}
        known={"x":("plain",10,"x"),"y":("plain",MAX_PROVIDER,"y")}
        keys,providers,size,excluded=select_remaining_meshes(records,known,{("a",1)})
        self.assertEqual(keys,[("a",2),("a",3),("a",4)])
        self.assertEqual((providers,size,excluded),({"x"},126,1))
        with self.assertRaises(ValueError):select_remaining_meshes(records,known,{("missing",1)})
    def test_batched_exact_ranges(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as d:
            p=Path(d)/"provider";raw=b"0123456789";p.write_bytes(raw)
            with patch.object(pixels,"CHUNK",3):
                got=verified_mesh_ranges(p,(len(raw),sha(raw)),[("a",1,5),("b",4,4),("c",9,1)])
            self.assertEqual(got,{"a":b"12345","b":b"4567","c":b"9"})
            with self.assertRaises(ValueError):verified_mesh_ranges(p,(len(raw),"0"*64),[("a",1,5)])
            with self.assertRaises(ValueError):verified_mesh_ranges(p,(len(raw),sha(raw)),[("a",9,2)])
            with self.assertRaises(ValueError):verified_mesh_ranges(p,(len(raw),sha(raw)),[("a",1,2),("a",2,2)])
    def test_stream_gap(self):
        with self.assertRaises(ValueError):stream_layout([(0,0,0,3),(1,4,0,3)],3,96)
        with self.assertRaises(ValueError):stream_layout([(0,0,0,3),(2,0,0,3)],3,84)
    def test_choose(self):
        a=dict(shader=0,mesh=("a",1),material=("a",2),providers=["x"],raw=[(("a",1),4)])
        b=dict(shader=0,mesh=("a",3),material=("a",2),providers=[],raw=[(("a",3),8)])
        c=dict(shader=1,mesh=("a",3),material=("a",4),providers=[],raw=[(("a",3),8)])
        q,p,n=choose([a,b,c],{"x":("plain",100,"x")});self.assertEqual(q,[b,c]);self.assertEqual(n,8);self.assertEqual(p,set())
    def test_provider_extent(self):
        with self.assertRaises(ValueError):provider({"Raft_Data/a.resS":("plain",4,"x")},"a.resS",3,2)
    def test_mesh_missing(self):
        with self.assertRaises((KeyError,ValueError)):mesh_record({}, {})
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("inventory","finalize"))
    for k in ("zip2","private","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--providers",type=Path);p.add_argument("--unity-representatives",action="store_true");a=p.parse_args()
    need(not a.unity_representatives or a.mode=="inventory","representatives_inventory_only")
    out=dict(status="INCONCLUSIVE_EXPANDED_ORIGINAL_ARRAY_DRAW_CANDIDATE_INPUTS",phase="start",original_payload_exported=False,original_material_values_exported=False,original_mesh_identifiers_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/("candidate-"+a.mode+".log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            (inventory if a.mode=="inventory" else finalize)(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_EXPANDED_ORIGINAL_ARRAY_DRAW_CANDIDATE_INPUTS "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
