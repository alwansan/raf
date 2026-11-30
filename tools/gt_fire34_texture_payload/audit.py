"""Fire34 source payload only; no game draw or export."""
import argparse
from collections import Counter
from io import BytesIO
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import struct
from tools.gt_fire34_source_contract.audit import (source, EXPECTED_RANKS, verify_source, resolve_pointer,
    local_gameobject_name, hint_categories, normalize_texenvs, SHADER_OWNERS, fingerprint, select, need, pass_contract)
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_zip2_payloads as zip2
from tools.gt_top_resource_closure import sparse_checkout
STATUS="OBSERVED_FIRE34_ORIGINAL_STREAM_AND_ALPHA"
CAP=1024**3
# CAP still bounds full-provider staging. Only the sole larger provider in the
# immutable ZIP2 manifest is eligible for a separate sequential digest pass.
# No full reconstructed provider is written by that path.
MAX_SEQUENTIAL_HASH_BYTES=1779131136
MAX_TEXTURE_BYTES=64*1024**2
FORMATS={4:(0,None),10:(8,b"DXT1"),12:(16,b"DXT5")}

def select_target(root,manifest):
    import UnityPy
    ranks={};mats={}
    q=source.load_original(root,manifest,private_particle_slot_counts=ranks,private_particle_materials=mats)
    need(q["status"]==source.STATUS and q["six_original_scenes_sha_verified"] is True
         and q["original_particle_Shader48_ranked_material_slot_use_no_identity"]==EXPECTED_RANKS
         and set(ranks)==set(mats),"source_auth")
    inverse={}
    for shader,keys in mats.items():
        for m in keys:
            need(m not in inverse,"material_shader_alias");inverse[m]=shader
    rows=[]
    for scene,pin in source.SCENE_PINS.items():
        p=root/"Raft_Data"/scene;verify_source(p,pin)
        f=UnityPy.load(str(p)).file;byid={o.path_id:o for o in f.objects.values()};ext=[x.path for x in f.externals]
        for o in byid.values():
            if o.type.name!="ParticleSystemRenderer":continue
            d=o.read_typetree(check_read=False);slots=Counter()
            for ptr in d["m_Materials"]:
                m=resolve_pointer(scene,ext,ptr);s=inverse.get(m)
                if s is not None and ranks[s]==34:slots[s]+=1
            if slots:
                tags=hint_categories(local_gameobject_name(d,byid))
                rows.extend((s,(scene,o.path_id),n,tags) for s,n in slots.items())
    key=select(ranks,rows)
    files={}
    def file(owner):
        if owner not in files:
            need(owner in source.SHADER_OWNERS_SELECTED,"owner_not_pinned")
            p=root/"Raft_Data"/owner
            need(not p.is_symlink() and fingerprint(p)==SHADER_OWNERS[owner],"owner_sha")
            raw=pixels.verified_range(p,SHADER_OWNERS[owner],0,SHADER_OWNERS[owner][0])
            files[owner]=UnityPy.load(raw).file
        return files[owner]
    def obj(key,cls):
        o=file(key[0]).objects.get(key[1])
        need(o is not None and o.type.name==cls,"typed_source_identity")
        return o
    q=pass_contract(obj(key,"Shader").read_typetree()["m_ParsedForm"])
    need(q["pass_count"]==1 and q["classified_states"]==1 and
         q["classified_state_rows"][0]["original_pass_color_mask_shaderlab_channels"]=="RGB","source_pass_identity")
    need(len(mats[key])==1,"material_population")
    m=next(iter(mats[key]));d=obj(m,"Material").read_typetree()
    ext=[x.path for x in file(m[0]).externals]
    need(resolve_pointer(m[0],ext,d["m_Shader"])==key,"material_shader_identity")
    slots=normalize_texenvs(d["m_SavedProperties"]["m_TexEnvs"])
    need(len(slots)==1,"texture_slot_population")
    ptr,uv=next(iter(slots.values()))
    need(ptr[1]!=0 and uv is not None,"source_texture_link")
    target=resolve_pointer(m[0],ext,dict(m_FileID=ptr[0],m_PathID=ptr[1]))
    need(target is not None and target[0] in source.MATERIAL_OWNERS,"texture_owner")
    o=obj(target,"Texture2D")
    return o.read_typetree(),o.read()

def stream_request(tree,tex,records):
    s=tree.get("m_StreamData");need(type(s) is dict,"stream_descriptor")
    path,off,size=s.get("path"),s.get("offset"),s.get("size")
    need(type(path) is str and type(off) is int and type(size) is int and off>=0 and 0<size<=MAX_TEXTURE_BYTES,"stream_extent")
    parts=path.replace(chr(92),"/").split("/")
    need(all(p and p not in (".","..") for p in parts) and (len(parts)==1 or parts[0]=="archive:"),"stream_path_shape")
    name=parts[-1]
    need(re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:resS|resource)",name) is not None,"stream_basename")
    rel="Raft_Data/"+name
    need(rel in records,"stream_provider_not_pinned")
    kind,n,digest=records[rel]
    need(kind in ("plain","split") and type(n) is int and n>0 and
         type(digest) is str and re.fullmatch(r"[0-9a-f]{64}",digest) is not None,"provider_manifest_record")
    need(off+size<=n,"provider_extent")
    raw=tex.m_StreamData
    need((raw.path,raw.offset,raw.size)==(path,off,size) and
         type(tex.image_data) in (bytes,bytearray,memoryview) and not tex.image_data,"stream_reader_identity")
    need(n<=CAP or (kind=="split" and n==MAX_SEQUENTIAL_HASH_BYTES),"provider_hash_budget")
    return rel,(kind,n,digest),off,size

def verified_split_range(source_path,n,digest,off,size):
    """Read ordered original parts once; retain only the exact texture range.
    The range never leaves this function unless the WHOLE provider SHA matches.
    This is not a partial-provider authentication or a new source identity.
    """
    need(type(n) is int and 0<n<=MAX_SEQUENTIAL_HASH_BYTES and
         type(digest) is str and re.fullmatch(r"[0-9a-f]{64}",digest) is not None,
         "split_hash_budget_or_pin")
    need(type(off) is int and type(size) is int and off>=0 and
         0<size<=MAX_TEXTURE_BYTES and off+size<=n,"provider_extent")
    parts=zip2.source_parts(source_path,"split",n)
    h=sha256();out=bytearray();pos=0
    for i,path in enumerate(parts):
        expected=min(zip2.PART_SIZE,n-i*zip2.PART_SIZE)
        stream,actual=pixels.regular_open(path)
        with stream:
            need(actual==expected,"split_part_size_changed")
            remaining=expected
            while remaining:
                block=stream.read(min(zip2.READ_SIZE,remaining))
                need(bool(block),"split_part_truncated")
                h.update(block)
                end=pos+len(block)
                lo,hi=max(pos,off),min(end,off+size)
                if lo<hi:out.extend(block[lo-pos:hi-pos])
                pos=end;remaining-=len(block)
            need(not stream.read(1),"split_part_size_changed")
    need(pos==n and h.hexdigest()==digest,"split_provider_SHA_mismatch")
    need(len(out)==size,"payload_range_identity")
    return bytes(out)

def layout(w,h,mips,fmt):
    need(type(w) is int and type(h) is int and 0<w<=16384 and 0<h<=16384 and
         type(mips) is int and 1<=mips<=max(w,h).bit_length() and type(fmt) is int and fmt in FORMATS,"unsupported_mip_layout")
    block,_=FORMATS[fmt];rows=[];pos=0
    for i in range(mips):
        mw,mh=max(1,w>>i),max(1,h>>i)
        n=mw*mh*4 if block==0 else ((mw+3)//4)*((mh+3)//4)*block
        rows.append((mw,mh,pos,n));pos+=n
    need(pos<=MAX_TEXTURE_BYTES,"mip_budget")
    return rows

def alpha_metrics(img):
    img=img.convert("RGBA");total=img.width*img.height
    hist=img.getchannel("A").histogram()
    need(len(hist)==256 and sum(hist)==total,"alpha_accounting")
    hidden=sum(1 for r,g,b,a in img.getdata() if a==0 and (r or g or b))
    return dict(texels=total,alpha_zero=hist[0],alpha_partial=sum(hist[1:255]),alpha_opaque=hist[255],
                transparent_nonblack_rgb=hidden)

def decode_level(raw,w,h,fmt):
    from PIL import Image
    need(len(raw)==layout(w,h,1,fmt)[0][3],"mip_extent")
    if fmt==4:return Image.frombytes("RGBA",(w,h),raw)
    fourcc=FORMATS[fmt][1]
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,h,w,len(raw),0,1)+bytes(44)
            +struct.pack("<8I",32,4,int.from_bytes(fourcc,"little"),0,0,0,0,0)+struct.pack("<5I",0x1000,0,0,0,0))
    need(len(header)==128,"dds_header")
    with Image.open(BytesIO(header+raw)) as im:return im.convert("RGBA")

def run(a,out):
    tree,tex=select_target(a.original,a.manifest)
    records=zip2.manifest(a.manifest.parent);pins=pixels.authenticated_provider_pins(a.manifest)
    rel,(kind,n,digest),off,size=stream_request(tree,tex,records)
    need(pins.get(rel.split("/")[-1])==(n,digest),"manifest_pin_identity")
    oversize=n>CAP
    out.update(phase="provider_acquisition",source_material_links=1,source_texture_links=1,
               provider_bytes=n,provider_range_within_manifest=True,requested_texture_bytes=size,
               provider_exceeds_full_stage_budget=oversize,
               provider_acquisition_mode="ordered_split_same_read_sha_range" if oversize else "bounded_full_stage")
    if oversize:
        # One manifest-pinned split provider only. The sparse checkout holds
        # original parts, never an additional reconstructed copy.
        need(shutil.disk_usage(a.manifest.parent).free>=n+1024**3,"provider_disk_budget")
    else:
        need(shutil.disk_usage(a.original).free>=2*n+1024**3,"provider_disk_budget")
    sparse_checkout.select_provider(a.manifest.parent,rel,kind)
    if oversize:
        need(zip2.manifest(a.manifest.parent).get(rel)==(kind,n,digest),"manifest_pin_identity")
        raw=verified_split_range(a.manifest.parent/"Raft"/rel,n,digest,off,size)
    else:
        dest=a.original.parent/"gt-fire34-private-stream"
        zip2.stage(a.manifest.parent,dest,[rel],byte_budget=CAP)
        raw,mode=pixels.exact_payload(tex,dest/"Raft"/"Raft_Data",a.manifest)
        need(mode=="stream","payload_range_identity")
    need(len(raw)==size,"payload_range_identity")
    out.update(phase="decode_source",source_stream_provider_sha_verified=True,authenticated_payload_bytes=len(raw))
    fmt,w,h,mips=(tree[k] for k in ("m_TextureFormat","m_Width","m_Height","m_MipCount"))
    need(tree.get("m_TextureDimension")==2 and tree.get("m_ImageCount")==1 and
         tree.get("m_MipsStripped",0) in (None,0),"texture_shape")
    out.update(texture_format=fmt,declared_mips=mips,complete_image_size_matches=tree.get("m_CompleteImageSize")==len(raw))
    top=pixels.decode_payload(tex,raw)
    out.update(source_top_alpha_observed=True,top_alpha=alpha_metrics(top))
    if fmt not in FORMATS:out["mip_layout_status"]="unsupported_format"
    else:
        rows=layout(w,h,mips,fmt)
        if sum(row[3] for row in rows)!=len(raw):out["mip_layout_status"]="extent_mismatch"
        else:
            values=[dict(level=i,payload_bytes=n,**alpha_metrics(decode_level(raw[off:off+n],mw,mh,fmt)))
                    for i,(mw,mh,off,n) in enumerate(rows)]
            out.update(full_mip_chain_verified=True,mip_layout_status="complete",mip_alpha=values,
                       independent_top_alpha_counts_match=all(values[0][k]==out["top_alpha"][k] for k in out["top_alpha"]))
    out.update(status=STATUS,phase="complete")

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="source_join",source_stream_provider_sha_verified=False,
             source_top_alpha_observed=False,full_mip_chain_verified=False,original_identifiers_exported=False,
             original_payload_exported=False,same_export_verified=False,unity_gpu_verified=False,
             original_game_runtime_verified=False,black_fire_restored=False,production=False,android_device=False,XAPK=False)
    try:run(a,out)
    except Exception as e:
        safe={"stream_descriptor","stream_extent","stream_path_shape","stream_basename","stream_provider_not_pinned",
              "provider_manifest_record","provider_extent","provider_hash_budget","stream_reader_identity",
              "provider_disk_budget","manifest_pin_identity","split_hash_budget_or_pin","split_part_size_changed",
              "split_part_truncated","split_provider_SHA_mismatch","zip2_split_directory_missing",
              "zip2_split_parts_missing_duplicate_or_extra","zip2_split_part_size_mismatch",
              "symlinked_original_or_stage","hardlinked_original_or_stage","pixel_input_symlink",
              "pixel_input_not_single_regular_file","selected_dependency_sparse_checkout_cli_error",
              "selected_dependency_sparse_checkout_auth_error","selected_dependency_sparse_checkout_disk_error",
              "selected_dependency_sparse_checkout_fetch_error","selected_dependency_sparse_checkout_other_error",
              "texture_shape","source_pass_identity","material_population","texture_slot_population","source_texture_link",
              "texture_owner","payload_range_identity","unsupported_mip_layout","mip_budget","mip_extent"}
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "unclassified_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
