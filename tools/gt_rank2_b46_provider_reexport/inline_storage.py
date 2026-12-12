"""Diagnose zero-stream source array actual inline vector versus declared size; conditional meta-only transaction."""
import argparse, contextlib, json, re
from collections import Counter,defaultdict
from pathlib import Path
from PIL import Image,ImageOps
from scripts import verify_exported_material_texture_links as reg
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_bc3_array_layout as bc
from scripts import gt_compare_original_bc3_to_flipbook_pixels as array_pixels
from scripts import gt_validate_bc3_array_slice_order as frames
from scripts.gt_validate_texture2darray_flipbook import png_dimensions
from tools.gt_rank2_b46_provider_reexport import audit as prev,residual as res
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_top_resource_closure import prestage
from tools.gt_rank2_b46_missing_guid import census

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-residual-texture-parity-actual-49026723864.json")
GRID_PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-array-grid-transaction-actual-49027810686.json")
INLINE_PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-empty-array-geometry-actual-49028814790.json")
PRIOR_EXPORT=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-provider-reexport-actual-49023829701.json")
MAX_TOTAL=128*1024**2
MAX_PIXELS=64*1024**2
def need(ok,code):prev.need(ok,code)
def grid(w,h,depth,iw,ih):
    need(all(type(v) is int and v>0 for v in (w,h,depth,iw,ih)) and depth<=2048,"grid_dimensions")
    need(iw*ih<=MAX_PIXELS and iw%w==0 and ih%h==0,"grid_alignment")
    cols,rows=iw//w,ih//h
    need(rows*cols==depth,"grid_full_depth")
    return rows,cols
def rewrite(raw,guid,rows,cols):
    # Byte-exact localized decimal-token edits, independent of line endings.
    need(reg.meta_identity(raw.decode("utf-8-sig").replace("\r\n","\n"))==(guid,False),"grid_guid")
    need(len(re.findall(rb"(?m)^[ \t]+textureShape:[ \t]*4[ \t]*\r?$",raw))==1,"grid_shape")
    out=raw
    for key,value in ((b"flipbookRows",rows),(b"flipbookColumns",cols)):
        pattern=rb"(?m)^([ \t]+"+key+rb":[ \t]*)([0-9]+)([ \t]*\r?)$"
        hits=list(re.finditer(pattern,out));need(len(hits)==1,"grid_field")
        m=hits[0];out=out[:m.start(2)]+str(value).encode()+out[m.end(2):]
    need(reg.meta_identity(out.decode("utf-8-sig").replace("\r\n","\n"))==(guid,False),"grid_guid")
    return out

def external(project,idx):
    refs=defaultdict(list);states={}
    for p,_,folder in idx.values():
        if folder or p.suffix.lower()!=".mat":continue
        rel=p.relative_to(project).as_posix()
        docs,_=reg.material_docs(reg.read(p))
        for di,doc in enumerate(docs):
            for si,(fid,guid,kind) in enumerate(reg.texenv(doc)):
                if fid<=0 or guid is None or guid==reg.ZERO or guid in reg.BUILTIN:continue
                need(guid in idx and not idx[guid][2],"grid_external_missing")
                k=(guid,fid)
                if k not in states:states[k]=res.result(idx[guid][0],idx[guid][1],fid)
                refs[k].append((rel,di,si,(fid,guid,kind)))
    bad={k for k,v in states.items() if v!="pass"}
    return refs,states,bad

def exact_array_source(obj,src):
    t=obj.read_typetree(check_read=False)
    w,h,d,m,f=[t.get(k) for k in ("m_Width","m_Height","m_Depth","m_MipCount","m_Format")]
    if f is None:f=t.get("m_TextureFormat")
    need(all(type(v) is int and v>0 for v in (w,h,d,m,f)),"grid_source_fields")
    length=bc.array_payload_bytes(w,h,d,m,f)
    stream=t.get("m_StreamData")
    need(type(stream) is dict,"grid_source_stream")
    size,off=stream.get("size"),stream.get("offset")
    need(type(size) is int and size>=0 and type(off) is int and off>=0,"grid_stream_extent")
    if size==0:
        # Zero source payload is not permission to synthesize an array.
        return None
    need(size==length and 0<size<=MAX_TOTAL,"grid_source_extent")
    name=prestage.stream_name(stream.get("path"),off,size)
    need(bool(name),"grid_source_name")
    rel=prestage.exact_rel(name);pin=src.records.get(rel)
    need(pin is not None and off+size<=pin[1],"grid_source_pin")
    return dict(width=w,height=h,depth=d,source_mipmap_count=m,source_format_enum=f),rel,off,size

def match_layers(raw,meta,atlas,unity):
    w,h,d,m=(meta[k] for k in ("width","height","depth","source_mipmap_count"))
    rows,cols=grid(w,h,d,*atlas.size)
    need(len(unity)==d,"grid_decoder_population")
    # Require a consistent orientation for all layers, independently for
    # source DDS, UnityPy and actual atlas. No layer permutation or RGB tolerance.
    u_options={0,1};p_options={0,1};matched=0
    for layer in range(d):
        off,n=array_pixels.mip_range(w,h,d,m,layer,0,"slice_major")
        decoded=array_pixels.dds_bc3(raw[off:off+n],w,h)
        u=unity[layer].convert("RGBA");need(u.size==(w,h),"grid_unity_dimensions")
        x,y=(layer%cols)*w,(layer//cols)*h
        tile=atlas.crop((x,y,x+w,y+h)).convert("RGBA")
        direct=decoded.tobytes();flipped=ImageOps.flip(decoded).tobytes()
        um={i for i,v in enumerate((direct,flipped)) if u.tobytes()==v}
        pm={i for i,v in enumerate((direct,flipped)) if tile.tobytes()==v}
        if um and pm:matched+=1
        u_options&=um;p_options&=pm
    return rows,cols,matched,bool(u_options and p_options)

def zero_descriptor(tree,native):
    # Require a real empty original, not a missing provider or unrecognized data.
    stream=tree.get("m_StreamData")
    need(type(stream) is dict and type(stream.get("size")) is int and stream["size"]==0,"zero_stream")
    w,h,d,m,f=[tree.get(k) for k in ("m_Width","m_Height","m_Depth","m_MipCount","m_Format")]
    if f is None:f=tree.get("m_TextureFormat")
    need(all(type(v) is int and v>0 for v in (w,h,d,m,f)) and d==2,"zero_depth")
    bc.array_payload_bytes(w,h,d,m,f)
    need(all(getattr(native,k,None)==v for k,v in zip(("m_Width","m_Height","m_Depth","m_MipCount","m_Format"),(w,h,d,m,f))),"zero_native_shape")
    inline=getattr(native,"image_data",None);data_size=getattr(native,"m_DataSize",None)
    need(type(inline) in (bytes,bytearray,list,tuple) and len(inline)==0 and type(data_size) is int and data_size==0,"zero_native_inline")
    for k in ("m_ImageData","image data","image_data"):
        if k in tree:
            raw=tree[k];need(type(raw) in (bytes,bytearray,list,tuple) and len(raw)==0,"zero_typetree_inline")
    if "m_DataSize" in tree:need(type(tree["m_DataSize"]) is int and tree["m_DataSize"]==0,"zero_typetree_size")
    return w,h,d,m,f

INLINE_KEYS=("m_ImageData","image data","image_data")
def vector(v):
    # A bounded explicit byte vector, not truthiness of a declaration.
    if type(v) in (bytes,bytearray):
        return ("bytes",len(v),bytes(v) if len(v)<=MAX_TOTAL else None)
    if type(v) is memoryview and v.ndim==1 and v.itemsize==1:
        return ("byte_view",v.nbytes,v.tobytes() if v.nbytes<=MAX_TOTAL else None)
    if type(v) in (tuple,list):
        if len(v)<=MAX_TOTAL and all(type(x) is int and 0<=x<=255 for x in v):
            return ("byte_sequence",len(v),bytes(v))
        return ("unsupported_sequence",len(v),None)
    if v is None:return ("none",None,None)
    return ("unsupported",None,None)

def integer_state(v):
    if type(v) is int and 0<=v<=2**63-1:return ("integer",v)
    return ("none" if v is None else "unsupported",None)

def diagnose_inline(tree,native,full_read,details):
    # Safe report is limited to schema labels, dimensions/counts and lengths;
    # never emit raw source vectors, names, paths, or exception values.
    w,h,d,m,f=[tree.get(k) for k in ("m_Width","m_Height","m_Depth","m_MipCount","m_Format")]
    if f is None:f=tree.get("m_TextureFormat")
    need(all(type(v) is int and v>0 for v in (w,h,d,m,f)) and d==2,"zero_depth")
    extent=bc.array_payload_bytes(w,h,d,m,f)
    need(extent<=MAX_TOTAL,"zero_inline_extent")
    s=tree.get("m_StreamData")
    need(type(s) is dict and type(s.get("size")) is int and s["size"]==0,"zero_stream")
    nk,nlen,nraw=vector(getattr(native,"image_data",None))
    ns=getattr(native,"m_StreamData",None)
    nsk,nsv=integer_state(getattr(ns,"size",None))
    dk,dv=integer_state(getattr(native,"m_DataSize",None))
    tk,tv=integer_state(tree.get("m_DataSize"))
    fields={k:vector(tree[k]) for k in INLINE_KEYS if k in tree}
    details.update(complete_typetree_read=full_read,source_width=w,source_height=h,source_logical_layers=d,
                   source_declared_mips=m,source_format_enum=f,source_expected_if_populated_bytes=extent,
                   source_stream_bytes=0,native_stream_size_kind=nsk,native_stream_bytes=nsv,
                   native_inline_kind=nk,native_inline_length=nlen,native_inline_attribute_present=hasattr(native,"image_data"),
                   native_declared_size_kind=dk,native_declared_size=dv,typetree_declared_size_present="m_DataSize" in tree,
                   typetree_declared_size_kind=tk,typetree_declared_size=tv,
                   typetree_inline_fields={k:dict(kind=v[0],length=v[1]) for k,v in fields.items()},
                   inline_vector_agreement=False,storage_class="unproved")
    need(full_read,"zero_complete_typetree")
    need(all(getattr(native,k,None)==v for k,v in zip(("m_Width","m_Height","m_Depth","m_MipCount","m_Format"),(w,h,d,m,f))),"zero_native_shape")
    need(nsv==0,"zero_native_stream")
    need(dk=="integer" and dv in (0,extent),"zero_declared_extent")
    need(tk=="integer" and tv==dv,"zero_declared_size_join")
    # Exactly one explicit serialized vector is required. A missing vector
    # or a native None alone never establishes zero original pixels.
    need(len(fields)==1,"zero_explicit_vector")
    _,tlen,traw=next(iter(fields.values()))
    need(traw is not None and tlen in (0,extent),"zero_vector_extent")
    if tlen==0:
        need(hasattr(native,"image_data") and (nraw==b"" or nk=="none"),"zero_vector_conflict")
        details.update(inline_vector_agreement=True,storage_class="explicit_empty_vector",
                       native_empty_verified=True)
        return w,h,d,m,f,b""
    need(nraw is not None and nlen==extent and nraw==traw and dv==extent,"zero_vector_conflict")
    details.update(inline_vector_agreement=True,storage_class="complete_inline_vector")
    return w,h,d,m,f,traw

def existing_atlas(target,w,h,d):
    iw,ih=png_dimensions(target)
    rows,cols=grid(w,h,d,iw,ih)
    need(0<target.stat().st_size<=MAX_TOTAL,"zero_atlas_extent")
    with Image.open(target) as im:
        need(im.format=="PNG" and im.size==(iw,ih) and getattr(im,"n_frames",1)==1,"zero_atlas_container")
        rgba=im.convert("RGBA");rgba.load();ext=rgba.getextrema()
    return rows,cols,("all_rgba_zero" if all(x==(0,0) for x in ext) else "uniform" if all(lo==hi for lo,hi in ext) else "nonuniform")

def consumer_shape(src,material_keys):
    # Count exact source shader links; keep original identifiers private.
    shader_keys=set();slots=0;unresolved=0
    for key in sorted(material_keys):
        tree=src.obj(key,"Material").read_typetree()
        try:
            ptr=tree["m_Shader"];target=src.resolve(key[0],ptr)
            need(target is not None,"zero_shader")
            src.obj(target,"Shader");shader_keys.add(target);slots+=1
        except Exception:unresolved+=1
    return dict(distinct_materials=len(material_keys),materials_with_source_shader=slots,materials_with_unresolved_shader=unresolved,distinct_source_shaders=len(shader_keys))

def selftest():
    assert grid(4,4,4,8,8)==(2,2)
    for args in ((4,4,3,8,8),(4,4,4,7,8),(0,4,4,8,8)):
        try:grid(*args)
        except ValueError:pass
        else:raise AssertionError("invalid grid accepted")
    guid="ab"*16
    raw=("fileFormatVersion: 2\r\nguid: "+guid+"\r\nTextureImporter:\r\n  textureShape: 4\r\n  flipbookRows: 0\r\n  flipbookColumns: 0\r\n  userData: untouched\r\n").encode()
    assert rewrite(raw,guid,2,3)==raw.replace(b"Rows: 0",b"Rows: 2").replace(b"Columns: 0",b"Columns: 3")
    for bad in (raw.replace(b"textureShape: 4",b"textureShape: 1"),raw+b"  flipbookRows: 0\r\n",raw.replace(guid.encode(),b"cd"*16)):
        try:rewrite(bad,guid,2,3)
        except ValueError:pass
        else:raise AssertionError("invalid meta accepted")
    import struct
    red=bytes([255,0])+bytes(6)+struct.pack("<HHI",0xf800,0,0)
    green=bytes([255,0])+bytes(6)+struct.pack("<HHI",0x07e0,0,0)
    a=Image.new("RGBA",(8,4));a.paste((255,0,0,255),(0,0,4,4));a.paste((0,255,0,255),(4,0,8,4))
    u=[a.crop((0,0,4,4)),a.crop((4,0,8,4))]
    m=dict(width=4,height=4,depth=2,source_mipmap_count=1,source_format_enum=100)
    assert match_layers(red+green,m,a,u)==(1,2,2,True)
    a.putpixel((0,0),(0,0,0,255))
    assert match_layers(red+green,m,a,u)==(1,2,1,False)
    print("GT_B46_ARRAY_GRID_AUTHORED_CONTROLS_PASS=10")
    from types import SimpleNamespace
    z=dict(m_Width=4,m_Height=4,m_Depth=2,m_MipCount=1,m_Format=100,m_StreamData=dict(size=0),m_DataSize=0)
    native=SimpleNamespace(m_Width=4,m_Height=4,m_Depth=2,m_MipCount=1,m_Format=100,m_DataSize=0,image_data=b"")
    assert zero_descriptor(z,native)==(4,4,2,1,100)
    for t in (dict(z,m_ImageData=b"x"),dict(z,m_StreamData={"size":16}),dict(z,m_Depth=3),dict(z,m_DataSize=8)):
        try:zero_descriptor(t,native)
        except ValueError:pass
        else:raise AssertionError("nonempty source admitted")
    for attr,value in (("image_data",b"x"),("m_DataSize",8),("m_Depth",3)):
        bad=SimpleNamespace(**vars(native));setattr(bad,attr,value)
        try:zero_descriptor(z,bad)
        except ValueError:pass
        else:raise AssertionError("native source mismatch admitted")
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/"fixture.png";Image.new("RGBA",(8,4)).save(f)
        assert existing_atlas(f,4,4,2)==(1,2,"all_rgba_zero")
        Image.new("RGBA",(8,4),(3,5,7,255)).save(f)
        assert existing_atlas(f,4,4,2)==(1,2,"uniform")
        im=Image.new("RGBA",(8,4));im.putpixel((0,0),(1,2,3,4));im.save(f)
        assert existing_atlas(f,4,4,2)==(1,2,"nonuniform")
    print("GT_B46_EMPTY_ARRAY_AUTHORED_CONTROLS_PASS=11")
    native.m_StreamData=SimpleNamespace(size=0)
    base=dict(z,m_DataSize=32)
    native.m_DataSize=32
    # Two 4x4 BC3 slices have 32 declared bytes; a zero vector is distinct.
    detail={}
    assert diagnose_inline(dict(base,**{"image data":b""}),native,True,detail)[-1]==b""
    assert detail["native_declared_size"]==32 and detail["native_inline_length"]==0 and detail["storage_class"]=="explicit_empty_vector"
    native.image_data=None
    assert diagnose_inline(dict(base,**{"image data":[]}),native,True,{})[-1]==b""
    for t,full in ((base,True),(dict(base,**{"image data":b""}),False),(dict(base,m_ImageData=b"",**{"image data":b""}),True),
                   (dict(base,m_DataSize=31,**{"image data":b""}),True),(dict(base,**{"image data":b"x"}),True)):
        try:diagnose_inline(t,native,full,{})
        except ValueError:pass
        else:raise AssertionError("unsupported empty vector admitted")
    native.image_data=bytes(range(32))
    details={}
    assert diagnose_inline(dict(base,**{"image data":bytes(range(32))}),native,True,details)[-1]==bytes(range(32))
    assert details["storage_class"]=="complete_inline_vector"
    for t in (dict(base,**{"image data":bytes(32)}),dict(base,**{"image data":b""})):
        try:diagnose_inline(t,native,True,{})
        except ValueError:pass
        else:raise AssertionError("conflicting native vector admitted")
    assert vector(memoryview(b""))==("byte_view",0,b"")
    assert vector([0,256])[2] is None
    print("GT_B46_INLINE_STORAGE_AUTHORED_CONTROLS_PASS=13")

def run(a,out):
    p=json.loads(PRIOR.read_text());q=json.loads(PRIOR_EXPORT.read_text());o=json.loads(a.reexport_report.read_text())
    r=p["observed"]
    need(p["run"]==49026723864 and p["artifact_digest_locally_verified"] and p["independent_aggregate_pass"]
         and prev.canonical(r)==p["canonical_observed_json_digest"]
         and q["run"]==49023829701 and o==q["observed"] and prev.canonical(o)==q["canonical_observed_json_digest"],"grid_prior_replay")
    project=a.work/"after"/"ExportedProject";idx=prev.index(project)
    need(not census.census(project,set()) and res.guard_reason(project)=="reference_target_not_verified_texture","grid_baseline_guard")
    refs,states,bad=external(project,idx)
    need(len(refs)==r["global_external_distinct_targets"]==1425 and sum(map(len,refs.values()))==2121
         and len(bad)==5 and sum(len(refs[k]) for k in bad)==24
         and all(states[k]=="reference_target_not_verified_texture" for k in bad),"grid_baseline_partition")
    ap,ag,am=old.trace_indexes(old.load(a.work/"w1.json"),old.load(a.work/"b02.json"))
    src=old.probe.Source(a);cache={};classified=Counter();outcomes=Counter();joined=0;plans=[];total=0;layers=0;zero=[]
    out["phase"]="join_failed_source_targets"
    for guid,fid in sorted(bad):
        target,meta,folder=idx[guid];records=refs[(guid,fid)]
        rows={ptr[2] for _,_,_,ptr in records}
        need(len(rows)==1,"grid_pointer_kind")
        ptr=(fid,guid,next(iter(rows)));tr=ap.get(ptr,[])
        if len(tr)!=1 or not tr[0]["exportable"]:
            classified["unjoined"]+=1;outcomes["unjoined_trace"]+=1;continue
        cls=tr[0]["class_id"];key=old.row_source(tr[0])
        need(cls in reg.CLASSES,"grid_class")
        classified["|".join(res.shape(target,meta,fid,cls))]+=1
        exact=0
        for rel,di,si,pointer in records:
            try:
                if rel not in cache:cache[rel]=old.material_slots(project,rel)
                if pointer==ptr and old.prove_slot(src,am,cache[rel][di],si,tr[0],ptr):exact+=1
            except Exception:pass
        joined+=exact
        if exact!=len(records):outcomes["unjoined_material_edge"]+=1;continue
        if cls!=187 or target.suffix.lower()!=".png" or fid!=18700000 or res.enum(meta,"textureShape",range(5))!=4:
            outcomes["unsupported_target_kind"]+=1;continue
        obj=src.obj(key,"Texture2DArray")
        try:descriptor=exact_array_source(obj,src)
        except (ValueError,TypeError):outcomes["unproved_source_descriptor"]+=1;continue
        if descriptor is None:
            outcomes["zero_source_payload"]+=1
            material_keys=set()
            for rel,di,si,pointer in records:
                fid0,guid0,_=cache[rel][di]
                mr=am.get((fid0,guid0),[])
                need(len(mr)==1,"zero_material_trace")
                material_keys.add(old.row_source(mr[0]))
            zero.append((guid,fid,target,obj,len(records),material_keys))
            continue
        m,rel,off,size=descriptor;path=a.original/rel
        try:
            iw,ih=png_dimensions(target);grid(m["width"],m["height"],m["depth"],iw,ih)
        except (ValueError,OSError):outcomes["incomplete_atlas_geometry"]+=1;continue
        if not path.is_file() or path.is_symlink():outcomes["missing_source_provider"]+=1;continue
        if total+size>MAX_TOTAL:outcomes["source_capture_budget"]+=1;continue
        pin=src.records[rel];raw=pixels.verified_range(path,(pin[1],pin[2]),off,size);total+=size
        # Use the established slice-major source contract and independently
        # decode the same authenticated array with UnityPy.
        u=frames.decoded_original_frames(obj,raw,m)
        with Image.open(target) as im:
            need(im.format=="PNG" and im.size==(iw,ih),"grid_atlas_container")
            atlas=im.convert("RGBA")
        nr,nc,n,consistent=match_layers(raw,m,atlas,u);layers+=n
        if not consistent or n!=m["depth"]:outcomes["source_layer_pixel_mismatch"]+=1;continue
        mp=target.with_name(target.name+".meta");rawmeta=mp.read_bytes()
        try:new=rewrite(rawmeta,guid,nr,nc)
        except ValueError:outcomes["meta_field_unproved"]+=1;continue
        if new==rawmeta:outcomes["grid_already_correct"]+=1;continue
        need(len(new)<=reg.TEXT_LIMIT,"grid_meta_bound")
        plans.append((mp,rawmeta,new,guid,fid,target,len(records)));outcomes["admitted_grid_repair"]+=1
    need(sum(classified.values())==sum(outcomes.values())==5,"grid_target_partition")
    out.update(prior_exact=True,baseline_external_targets=len(refs),baseline_external_slots=sum(map(len,refs.values())),
        baseline_bad_targets=len(bad),baseline_bad_slots=sum(len(refs[k]) for k in bad),failed_target_classes=dict(classified),
        failed_target_outcomes=dict(outcomes),source_exact_failed_slots=joined,authenticated_source_bytes=total,
        exact_compared_source_layers=layers,planned_meta_edits=len(plans),planned_resolved_slots=sum(p[-1] for p in plans))
    need(len(zero)==1 and zero[0][4]==20,"zero_prior_population")
    out["phase"]="meta_only_transaction"
    before,dirs=res.snapshot(project);backup={}
    try:
        for mp,raw,new,guid,fid,target,n in plans:
            need(mp.read_bytes()==raw,"grid_original_meta_changed");backup[mp]=raw;mp.write_bytes(new)
            updated=reg.read(mp);need(reg.meta_identity(updated)==(guid,False) and reg.is_texture(target,updated,fid),"grid_target_repair")
        idx1=prev.index(project);ref1,st1,bad1=external(project,idx1);now,dirs1=res.snapshot(project)
        need(refs==ref1 and dirs==dirs1 and before.keys()==now.keys()
             and {p for p in before if before[p]!=now[p]}==set(backup),"grid_transaction_scope")
        need(bad1<=bad and len(bad-bad1)==len(plans) and not census.census(project,set()),"grid_failure_delta")
        try:guard=reg.audit(project);reason="pass"
        except reg.GuardError as exc:guard=None;reason=str(exc) if str(exc) in res.ERRORS else "other_guard_rejection"
        out.update(edited_meta_files=len(backup),resolved_targets=len(bad-bad1),resolved_slots=sum(len(refs[k]) for k in bad-bad1),
                   remaining_failed_targets=len(bad1),remaining_failed_slots=sum(len(refs[k]) for k in bad1),
                   missing_guids_after=0,b46_after=reason,b46_full_pass=guard is not None,full_guard_summary=guard,
                   other_files_exact=True,source_images_unchanged=True,material_pointers_unchanged=True)
        # Prove exact replay of previous populated-only arm before the new
        # structural experiment. Previous report included rollback; actual
        # rollback is verified below, not inferred by this comparison.
        prior=json.loads(GRID_PRIOR.read_text());reference=prior["observed"]
        need(prior["run"]==49027810686 and prior["artifact_digest_locally_verified"] and prior["independent_aggregate_pass"]
             and prev.canonical(reference)==prior["canonical_observed_json_digest"],"zero_prior_receipt")
        projection=dict(out,status="OBSERVED_B46_ARRAY_GRID_TRANSACTION",phase="complete",exact_full_rollback=True)
        need(projection==reference,"zero_populated_arm_drift")
        out["phase"]="zero_source_structure"
        guid,fid,target,obj,slotcount,material_keys=zero[0]
        need(bad1=={(guid,fid)} and slotcount==20,"zero_only_remaining_target")
        details=dict(native_empty_verified=False,geometry_verified=False,structural_meta_edited=False,
                     source_pixel_bytes=0,source_pixel_equivalence_verified=False,source_layers_with_pixel_proof=0,
                     runtime_initialization_verified=False,existing_png_unchanged=True,
                     source_consumer_shape=consumer_shape(src,material_keys))
        historical=json.loads(INLINE_PRIOR.read_text())
        h=historical["observed"]
        need(historical["run"]==49028814790 and historical["artifact_digest_locally_verified"] and historical["independent_aggregate_pass"]
             and prev.canonical(h)==historical["canonical_observed_json_digest"]
             and h["zero_source_structural_arm"]["safe_reason"]=="zero_native_inline"
             and details["source_consumer_shape"]==h["zero_source_structural_arm"]["source_consumer_shape"],"zero_inline_prior_receipt")
        mp=target.with_name(target.name+".meta")
        orig=mp.read_bytes();candidate=None
        native=obj.read()
        tree=obj.read_typetree(check_read=False)
        try:zero_descriptor(tree,native)
        except ValueError as exc:need(str(exc)=="zero_native_inline","zero_old_predicate_drift")
        else:raise ValueError("zero_old_predicate_drift")
        complete=False
        try:
            tree=obj.read_typetree(check_read=True);complete=True
        except Exception:
            # The unchecked tree may only be used for safe diagnostics.
            pass
        details["old_native_inline_rejection_replayed"]=True
        try:
            zw,zh,zd,zm,zf,raw=diagnose_inline(tree,native,complete,details)
            zr,zc,pattern=existing_atlas(target,zw,zh,zd)
            details.update(geometry_verified=True,existing_atlas_pixel_state=pattern)
            if raw:
                # Actual complete inline payload only; compare every layer
                # through both existing decoders before permitting a grid edit.
                m=dict(width=zw,height=zh,depth=zd,source_mipmap_count=zm,source_format_enum=zf)
                u=frames.decoded_original_frames(obj,raw,m)
                with Image.open(target) as im:atlas=im.convert("RGBA")
                nr,nc,n,consistent=match_layers(raw,m,atlas,u)
                details.update(source_pixel_bytes=len(raw),source_layers_with_pixel_proof=n)
                need(consistent and n==zd and (nr,nc)==(zr,zc),"zero_inline_layer_mismatch")
                details["source_pixel_equivalence_verified"]=True
            # No image bytes are rewritten in either arm.
            candidate=rewrite(orig,guid,zr,zc)
            need(candidate!=orig and len(candidate)<=reg.TEXT_LIMIT,"zero_grid_edit")
        except (ValueError,TypeError,AttributeError,OSError) as exc:
            details["admission"]="unproved_empty_geometry_or_meta"
            if re.fullmatch("zero_[a-z_]{1,80}",str(exc)):details["safe_reason"]=str(exc)
            candidate=None
        if candidate is not None:
            backup[mp]=orig;mp.write_bytes(candidate)
            updated=reg.read(mp);need(reg.meta_identity(updated)==(guid,False) and reg.is_texture(target,updated,fid),"zero_structural_target")
            details.update(structural_meta_edited=True,admission=("source_proven_empty_geometry_only" if details["native_empty_verified"] else "source_proven_complete_inline_pixels"))
        idx2=prev.index(project);ref2,st2,bad2=external(project,idx2);now2,dirs2=res.snapshot(project)
        need(ref2==refs and dirs2==dirs and now2.keys()==before.keys()
             and {p for p in before if before[p]!=now2[p]}==set(backup),"zero_transaction_scope")
        need(bad2<=bad1 and len(bad1-bad2)==int(candidate is not None) and not census.census(project,set()),"zero_guard_delta")
        try:final_guard=reg.audit(project);final_reason="pass"
        except reg.GuardError as exc:final_guard=None;final_reason=str(exc) if str(exc) in res.ERRORS else "other_guard_rejection"
        details.update(structurally_resolved_slots=sum(len(refs[k]) for k in bad1-bad2),remaining_failed_targets=len(bad2),
                       remaining_failed_slots=sum(len(refs[k]) for k in bad2),b46_after=final_reason,b46_structural_pass=final_guard is not None,
                       full_guard_summary=final_guard,all_non_meta_files_exact=True,material_pointers_unchanged=True)
        out["zero_source_structural_arm"]=details
        out["populated_only_prior_exact"]=True
    finally:
        for mp,raw in backup.items():mp.write_bytes(raw)
    restored,dirs2=res.snapshot(project)
    need(restored==before and dirs2==dirs and res.guard_reason(project)=="reference_target_not_verified_texture"
         and not census.census(project,set()),"grid_rollback")
    out.update(exact_full_rollback=True,status="OBSERVED_B46_ARRAY_INLINE_STORAGE_TRANSACTION",phase="complete")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true")
    for k in ("original","manifest","work","reexport-report","out"):ap.add_argument("--"+k,type=Path)
    a=ap.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission",**prev.FLAGS)
    try:
        with (a.out.parent/"gt-b46-inline-storage-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:
        s=str(e);out.update(failure_reason=s if re.fullmatch("(?:grid|zero)_[a-z_]{1,80}",s) else "private_failure",failure_type=type(e).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_INLINE_STORAGE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
