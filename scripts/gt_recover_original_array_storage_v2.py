#!/usr/bin/env python3
"""P03 opt-in source-only recovery: all original array storage, streamed or inline.

No exporter GUIDs guessed; source identities only in a runner-private stage.
No change to the legacy production recovery / Unity import pipeline.
"""
import argparse,contextlib,gc,hashlib,json,re,shutil,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from PIL import ImageOps
from scripts import gt_zip2_payloads as zip2
from scripts.gt_stage_serialized_owners import OWNERS
from scripts import gt_bc3_array_layout as bc
from scripts.gt_recover_original_array_layers import safe_stream_basename
from scripts import gt_validate_bc3_array_slice_order as frames
from scripts import gt_compare_original_bc3_to_flipbook_pixels as arrays
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_top_engine_cohort_payload import mip_census as mip

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-array-inline-storage-actual-49029808895.json")
MAX_OWNERS=1024**3
MAX_PROVIDERS=4*1024**3
MAX_ARRAY_BYTES=128*1024**2
RESERVE=4*1024**3
VECTOR_KEYS=("image data","m_ImageData","image_data")

def need(ok,reason):
    if not ok:raise ValueError(reason)
def vec(value):
    if type(value) in (bytes,bytearray):
        need(len(value)<=MAX_ARRAY_BYTES,"array_vector_budget")
        return bytes(value)
    if type(value) is memoryview and value.ndim==1 and value.itemsize==1:
        need(value.nbytes<=MAX_ARRAY_BYTES,"array_vector_budget")
        return value.tobytes()
    if type(value) in (list,tuple):
        need(len(value)<=MAX_ARRAY_BYTES and all(type(v) is int and 0<=v<=255 for v in value),"array_vector_type")
        return bytes(value)
    raise ValueError("array_vector_type")

def descriptor(tree,native):
    w,h,d,m,f=[tree.get(k) for k in ("m_Width","m_Height","m_Depth","m_MipCount","m_Format")]
    if f is None:f=tree.get("m_TextureFormat")
    need(all(type(v) is int and v>0 for v in (w,h,d,m,f)),"array_shape")
    extent=bc.array_payload_bytes(w,h,d,m,f)
    need(extent<=MAX_ARRAY_BYTES,"array_extent")
    need(all(getattr(native,k,None)==v for k,v in zip(("m_Width","m_Height","m_Depth","m_MipCount","m_Format"),(w,h,d,m,f))),"array_native_shape")
    size=tree.get("m_DataSize");nsize=getattr(native,"m_DataSize",None)
    need(type(size) is int and type(nsize) is int and size==nsize and size in (0,extent),"array_declared_size")
    fields=[k for k in VECTOR_KEYS if k in tree]
    need(len(fields)==1,"array_explicit_vector")
    inline=vec(tree[fields[0]])
    need(hasattr(native,"image_data"),"array_native_vector")
    nraw=getattr(native,"image_data")
    if nraw is not None:nraw=vec(nraw)
    s=tree.get("m_StreamData");ns=getattr(native,"m_StreamData",None)
    need(type(s) is dict and type(s.get("size")) is int and type(s.get("offset")) is int
         and s["size"]>=0 and s["offset"]>=0 and type(s.get("path")) is str,"array_stream_descriptor")
    need(getattr(ns,"size",None)==s["size"] and getattr(ns,"offset",None)==s["offset"]
         and getattr(ns,"path",None)==s["path"],"array_native_stream")
    row=dict(width=w,height=h,depth=d,source_mipmap_count=m,source_format_enum=f,byte_length=extent)
    if s["size"]>0:
        need(s["size"]==extent and inline==b"" and nraw in (None,b""),"array_conflicting_storage")
        return dict(row,storage="stream",provider="Raft_Data/"+safe_stream_basename(s["path"]),offset=s["offset"]),None
    need(len(inline)==extent and nraw is not None and nraw==inline and size==extent,"array_inline_incomplete")
    return dict(row,storage="inline",provider=None,offset=None),inline

def sparse(root,rels,pins):
    patterns=["/RAFT_FILE_MANIFEST.tsv"]
    for rel in rels:
        need(re.fullmatch(r"Raft_Data/[A-Za-z0-9_.-]+",rel) is not None and rel.rsplit("/",1)[-1] not in (".","..")
             and rel in pins,"array_provider_selector")
        patterns.append("/Raft/"+rel+("/*" if pins[rel][0]=="split" else ""))
    cp=subprocess.run(["git","-C",str(root),"sparse-checkout","set","--no-cone","--",*patterns],
                      stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
    need(cp.returncode==0,"array_sparse_checkout")

def stage_raw(stage,i,identity,desc,raw):
    need(type(raw) in (bytes,bytearray) and len(raw)==desc["byte_length"],"array_stage_extent")
    name=f"array-{i:02d}.bc3"
    path=stage/name
    with path.open("xb") as f:f.write(raw)
    digest=hashlib.sha256(raw).hexdigest()
    need(zip2.fingerprint(path)==(len(raw),digest),"array_stage_digest")
    return dict(source_owner=identity[0],source_path_id=identity[1],relative_payload=name,
                sha256=digest,payload_bytes=len(raw),storage=desc["storage"],
                width=desc["width"],height=desc["height"],depth=desc["depth"],
                source_mipmap_count=desc["source_mipmap_count"],source_format_enum=desc["source_format_enum"])

def read_stage(stage,row):
    name=row["relative_payload"]
    need(type(name) is str and re.fullmatch(r"array-[0-9]{2}\.bc3",name) is not None,"array_stage_name")
    size=row["payload_bytes"]
    need(type(size) is int and 0<size<=MAX_ARRAY_BYTES,"array_stage_extent")
    raw=pixels.bounded_snapshot(stage/name,MAX_ARRAY_BYTES)
    need(len(raw)==size and hashlib.sha256(raw).hexdigest()==row["sha256"],"array_stage_digest")
    return raw

def compare_all(raw,row,obj):
    w,h,d,m=(row[k] for k in ("width","height","depth","source_mipmap_count"))
    need(len(raw)==bc.array_payload_bytes(w,h,d,m,row["source_format_enum"]),"array_compare_extent")
    native=frames.decoded_original_frames(obj,raw,row)
    need(len(native)==d,"array_frame_population")
    match={layout:0 for layout in arrays.LAYOUTS}
    orient={layout:{0,1} for layout in arrays.LAYOUTS}
    for layer in range(d):
        frame=native[layer].convert("RGBA")
        need(frame.size==(w,h),"array_frame_shape")
        expected=frame.tobytes()
        for layout in arrays.LAYOUTS:
            off,size=arrays.mip_range(w,h,d,m,layer,0,layout)
            im=arrays.dds_bc3(raw[off:off+size],w,h)
            options={i for i,v in enumerate((im.tobytes(),ImageOps.flip(im).tobytes())) if v==expected}
            if options:match[layout]+=1
            orient[layout]&=options
    need(match["slice_major"]==d and bool(orient["slice_major"]),"array_slice_order")
    # Compare exact independently decoded bytes for every BC3 subresource.
    # Both decoders receive the same bounded original range; this is CPU
    # format decoding, not source runtime mip indexing or Unity import proof.
    cursor=0;cnt=Counter()
    reader=obj.read().object_reader
    for layer in range(d):
        for level in range(m):
            off,n=arrays.mip_range(w,h,d,m,layer,level,"slice_major")
            mw,mh=max(1,w>>level),max(1,h>>level)
            need(off==cursor and off+n<=len(raw),"array_chain_partition")
            sub=raw[off:off+n];cursor+=n
            ref=arrays.dds_bc3(sub,mw,mh)
            adapter=SimpleNamespace(m_Width=mw,m_Height=mh,m_TextureDimension=2,m_ImageCount=1,
                m_MipCount=1,m_TextureFormat=12,m_MipsStripped=0,m_PlatformBlob=None,object_reader=reader)
            got=pixels.decode_payload(adapter,sub).convert("RGBA")
            need(got.size==ref.size,"array_mip_dimensions")
            same=got.tobytes()==ref.tobytes()
            flip=got.tobytes()==ImageOps.flip(ref).tobytes()
            need(same or flip,"array_mip_decoder_mismatch")
            cnt["mips"]+=1;cnt["pixels"]+=mw*mh
            cnt["raw_orientation" if same else "vertical_flip"]+=1
            if level:cnt["lower_mips"]+=1
    need(cursor==len(raw),"array_chain_partition")
    return dict(cnt,top_layers=d,mip_major_full_match=(match["mip_major"]==d and bool(orient["mip_major"])),
                slice_major_full_match=True)

def selftest():
    import tempfile,struct
    w=h=4;d=2;m=1;size=32
    z=dict(m_Width=w,m_Height=h,m_Depth=d,m_MipCount=m,m_Format=100,m_DataSize=size,
           m_StreamData=dict(size=0,offset=0,path=""),**{"image data":bytes(range(size))})
    n=SimpleNamespace(m_Width=w,m_Height=h,m_Depth=d,m_MipCount=m,m_Format=100,m_DataSize=size,
                      m_StreamData=SimpleNamespace(size=0,offset=0,path=""),image_data=bytes(range(size)))
    a,raw=descriptor(z,n);assert a["storage"]=="inline" and raw==bytes(range(size))
    for bad in (dict(z,**{"image data":b""}),dict(z,m_ImageData=b""),dict(z,m_DataSize=0),dict(z,**{"image data":bytes(size)})):
        try:descriptor(bad,n)
        except ValueError:pass
        else:raise AssertionError("invalid inline admitted")
    s=dict(z,m_StreamData=dict(size=size,offset=7,path="fixture.resS"),**{"image data":b""})
    n.m_StreamData=SimpleNamespace(size=size,offset=7,path="fixture.resS");n.image_data=b""
    b,r=descriptor(s,n);assert b["storage"]=="stream" and r is None and b["offset"]==7
    for bad in (dict(s,**{"image data":b"x"}),dict(s,m_StreamData=dict(size=16,offset=7,path="fixture.resS")),
                dict(s,m_StreamData=dict(size=size,offset=8,path="fixture.resS"))):
        try:descriptor(bad,n)
        except ValueError:pass
        else:raise AssertionError("conflicting stream admitted")
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);row=stage_raw(p,0,("fixture.assets",1),a,raw)
        assert read_stage(p,row)==raw
        (p/row["relative_payload"]).write_bytes(bytes(size))
        try:read_stage(p,row)
        except ValueError:pass
        else:raise AssertionError("corrupt staged bytes accepted")
        row["relative_payload"]="../escape"
        try:read_stage(p,row)
        except ValueError:pass
        else:raise AssertionError("path escape accepted")
    red=bytes([255,0])+bytes(6)+struct.pack("<HHI",0xf800,0,0)
    assert arrays.dds_bc3(red,4,4).getpixel((0,0))==(255,0,0,255)
    assert bc.array_payload_bytes(1024,1024,2,11,100)==2796256
    assert bc.array_payload_bytes(4,4,2,1,100)==32
    print("GT_P03_MIXED_STORAGE_CONTROLS_PASS=15")

def run(a,out):
    import UnityPy
    prior=json.loads(PRIOR.read_text());e=prior["observed"]["zero_source_structural_arm"]
    need(prior["run"]==49029808895 and prior["artifact_digest_locally_verified"] and prior["independent_aggregate_pass"]
         and hashlib.sha256(json.dumps(prior["observed"],sort_keys=True,separators=(",",":")).encode()).hexdigest()==prior["canonical_observed_json_digest"].removeprefix("sha256:")
         and e["storage_class"]=="complete_inline_vector" and e["source_pixel_bytes"]==2796256
         and e["source_layers_with_pixel_proof"]==2 and e["b46_structural_pass"],"array_prior_receipt")
    pins=zip2.manifest(a.zip2_checkout)
    rels=sorted("Raft_Data/"+o for o in OWNERS)
    owner_bytes=sum(pins[x][1] for x in rels)
    need(len(rels)==82 and owner_bytes==819595355 and owner_bytes<=MAX_OWNERS,"array_owner_budget")
    need(shutil.disk_usage(a.work.parent).free>=RESERVE+2*owner_bytes,"array_disk_reserve")
    a.work.mkdir(exist_ok=False);owners=a.work/"owners";streams=a.work/"streams";stage=a.work/"payloads";stage.mkdir()
    out["phase"]="authenticate_all_owners"
    sparse(a.zip2_checkout,rels,pins)
    st=zip2.stage(a.zip2_checkout,owners,rels,byte_budget=MAX_OWNERS)
    need(st["files_selected"]==82 and st["original_bytes_verified"]==owner_bytes,"array_owner_population")
    root=owners/"Raft/Raft_Data"
    desc={};inline={};seen=set();requests=defaultdict(list);objects=Counter()
    out["phase"]="complete_class187_source_storage"
    for rel in rels:
        file=owners/"Raft"/rel;owner=file.name
        need(zip2.fingerprint(file)==pins[rel][1:],"array_owner_pin")
        env=UnityPy.load(str(file));table=env.file.objects
        for pid,obj in table.items():
            if obj.type.name!="Texture2DArray":continue
            identity=(owner,pid)
            need(type(pid) is int and pid>0 and identity not in seen,"array_source_identity");seen.add(identity)
            t=obj.read_typetree(check_read=True);n=obj.read()
            d,raw=descriptor(t,n);desc[identity]=d;objects[d["storage"]]+=1
            if raw is not None:inline[identity]=raw
            else:
                provider=d["provider"];need(provider in pins and d["offset"]+d["byte_length"]<=pins[provider][1],"array_stream_pin")
                requests[provider].append(identity)
        del env,table;gc.collect()
    need(len(desc)==9 and objects=={"stream":8,"inline":1},"array_storage_population")
    totals=Counter();layer_counts=Counter()
    for d in desc.values():totals[d["storage"]]+=d["byte_length"];layer_counts[d["storage"]]+=d["depth"]
    need(totals=={"stream":69906400,"inline":2796256} and layer_counts=={"stream":50,"inline":2}
         and sum(totals.values())<=MAX_ARRAY_BYTES,"array_storage_exact_population")
    pbytes=sum(pins[p][1] for p in requests)
    need(0<pbytes<=MAX_PROVIDERS,"array_stream_budget")
    out.update(authenticated_owners=82,authenticated_owner_bytes=owner_bytes,storage_arrays=dict(objects),storage_layers=dict(layer_counts),
               storage_payload_bytes=dict(totals),selected_stream_providers=len(requests),selected_stream_provider_bytes=pbytes)
    ids=sorted(desc);tokens={k:i for i,k in enumerate(ids)};rows={}
    for key,raw in inline.items():rows[key]=stage_raw(stage,tokens[key],key,desc[key],raw)
    inline.clear()
    out["phase"]="same_read_stream_capture"
    for provider,keys in sorted(requests.items()):
        pin=pins[provider]
        need(shutil.disk_usage(a.work).free>=RESERVE+2*pin[1],"array_disk_reserve")
        sparse(a.zip2_checkout,[provider],pins)
        sr=zip2.stage(a.zip2_checkout,streams,[provider],byte_budget=MAX_PROVIDERS)
        need(sr["original_bytes_verified"]==pin[1],"array_stream_pin")
        payload=streams/"Raft"/provider
        raw=mip.capture(payload,pin[1:],[(tokens[k],desc[k]["offset"],desc[k]["byte_length"]) for k in keys])
        for key in keys:rows[key]=stage_raw(stage,tokens[key],key,desc[key],raw.pop(tokens[key]))
        need(zip2.fingerprint(payload)==pin[1:],"array_provider_changed")
        payload.unlink()
    need(len(rows)==9 and sum(r["payload_bytes"] for r in rows.values())==72702656,"array_stage_population")
    manifest=stage/"private-source-array-storage.json"
    with manifest.open("x") as f:json.dump(dict(schema="GT_PRIVATE_SOURCE_ARRAY_STORAGE_V2",arrays=[rows[k] for k in ids]),f,sort_keys=True)
    replay=json.loads(manifest.read_text())
    need(replay["schema"]=="GT_PRIVATE_SOURCE_ARRAY_STORAGE_V2" and replay["arrays"]==[rows[k] for k in ids],"array_manifest_roundtrip")
    out["phase"]="independent_full_source_mip_decode"
    stats=Counter();format_counts=Counter();order=Counter();storage_mips=Counter()
    for key,row in zip(ids,replay["arrays"]):
        file=root/key[0];rel="Raft_Data/"+key[0]
        need(zip2.fingerprint(file)==pins[rel][1:],"array_owner_pin")
        env=UnityPy.load(str(file));obj=env.file.objects[key[1]]
        need(obj.type.name=="Texture2DArray","array_source_identity")
        actual,inline_raw=descriptor(obj.read_typetree(check_read=True),obj.read())
        need(actual==desc[key],"array_descriptor_drift")
        raw=read_stage(stage,row)
        if inline_raw is not None:need(raw==inline_raw,"array_inline_stage_drift")
        result=compare_all(raw,row,obj)
        order["slice_major_exact"]+=int(result.pop("slice_major_full_match"))
        order["mip_major_exact"]+=int(result.pop("mip_major_full_match"))
        stats.update(result);storage_mips[row["storage"]]+=result["mips"]
        format_counts[str(row["source_format_enum"])]+=1
        del obj,env,raw,inline_raw;gc.collect()
    need(stats["top_layers"]==52 and stats["mips"]==572 and stats["lower_mips"]==520
         and order["slice_major_exact"]==9 and order["mip_major_exact"]<9
         and stats["raw_orientation"]+stats["vertical_flip"]==572,"array_decoder_population")
    out.update(status="OBSERVED_P03_MIXED_SOURCE_ARRAY_STORAGE",phase="complete",private_stage_arrays=9,
        private_stage_bytes=72702656,all_source_storage_authenticated=True,format_counts=dict(format_counts),
        source_slice_order=dict(order),subresources_by_storage=dict(storage_mips),decoder_counts=dict(stats),
        source_top_layer_decoder_parity=True,all_source_bc3_mip_decoder_parity=True,
        export_png_parity_verified_in_this_run=False,unity_import_verified=False,device_verified=False,
        original_payloads_published=False,original_identifiers_published=False,production=False,game=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("zip2-checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission")
    try:
        need(a.work.is_absolute() and a.out.is_absolute() and not a.out.is_relative_to(a.work)
             and not a.work.exists(),"array_private_root")
        with (a.out.parent/"gt-p03-storage-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as exc:
        s=str(exc);out.update(failure_reason=s if re.fullmatch("array_[a-z_]{1,80}",s) else "private_failure",failure_type=type(exc).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_MIXED_STORAGE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
