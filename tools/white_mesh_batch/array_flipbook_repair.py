"""Restore only four source-authentic class187 flipbooks in disposable B.

Reconstruct real top-mip cells from the authenticated original BC3 stream.
The independent UnityPy reader and Pillow BC3 decoder must agree on every
source cell and the cohort's slice order. Preserve original GUID and all
Material bytes. Full original B46 audit before/after; always roll back.
No claims about Unity import, source lower-mip survival, or game rendering.
"""
import argparse
import contextlib
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile

from PIL import Image, ImageOps
from tools.white_mesh_batch import full_provider_closure as full
from tools.white_mesh_batch import large_provider_reexport as large
from tools.white_mesh_batch import additive_native as transaction
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_rank2_b46_missing_guid import census
from tools.gt_top_resource_closure import probe, texture_observation
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import verify_exported_material_texture_links as registry
from scripts import gt_compare_original_bc3_to_flipbook_pixels as decoder
from scripts import gt_validate_bc3_array_slice_order as source_decoder
from scripts import gt_repair_array_flipbook_importers as importer
from scripts.gt_bc3_array_layout import array_payload_bytes

RECEIPT=Path("clients/WHITE_MESH/actual-47183983048.json")
PASS="OBSERVED_WM01_FOUR_ARRAY_FLIPBOOK_REPAIR"
MAX_PIXELS=64*1024**2
MAX_AXIS=16384
MAX_PAYLOAD=128*1024**2
SAFE=set(full.SAFE)|{"array_history","array_population","array_geometry","array_source_provider",
    "array_source_payload","array_decoder_disagreement","array_layout_unproved","array_orientation_unproved",
    "array_grid_unavailable","array_png_invalid","array_meta_invalid","array_target_identity",
    "array_preimage","array_source_slot","array_scope_drift","array_b46_before","array_b46_after",
    "array_target_after","array_rollback","array_source_inventory"}

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    full.history()
    r=json.loads(RECEIPT.read_text());a=r["prepare"];b=r["verify"]
    need(r["run"]==47183983048 and r["job"]==144530690801
         and r["head"]=="e53464f815364118b795f74d50d9c274abad40d0"
         and r["conclusion"]=="failure" and r["export_A_completed"] is True
         and r["export_B_completed"] is True and r["cleanup_success"] is True
         and a["source_provider_bytes"]==388054288 and a["non28_class_counts"]=={"187":4}
         and a["non28_same_provider"]==4 and a["non28_descriptor_unproved"]==0
         and b["exact_class28_source_slots"]==559 and b["exact_non28_source_slots"]==4
         and b["typed_class28_targets"]==283 and b["typed_non28_targets"]==0
         and b["non28_content_results"]=={"array_grid_incomplete":4}
         and b["remaining_missing_slots"]==b["new_missing_slots"]==0
         and b["full_b46_failure"]=="reference_target_not_verified_texture"
         and b["failure_reason"]=="physical_target_closure"
         and b["source_bytes_reverified"] is True and b["unaffected_existing_png_bytes_exact"] is True,
         "array_history")
    return r

def grid(w,h,d):
    need(all(type(x) is int and x>0 for x in (w,h,d))
         and d<=2048 and w*h*d<=MAX_PIXELS,"array_geometry")
    options=[]
    for c in range(1,d+1):
        if d%c:continue
        r=d//c
        if w*c<=MAX_AXIS and h*r<=MAX_AXIS:
            options.append((max(w*c,h*r),abs(w*c-h*r),c,r))
    need(bool(options),"array_grid_unavailable")
    _,_,c,r=min(options)
    return c,r

def image_bytes(img):
    return img.convert("RGBA").tobytes()

def layer_modes(raw,frames,w,h,d,m):
    """Return globally consistent layout/orientation pairs over ALL top cells."""
    need(isinstance(frames,(list,tuple)) and len(frames)==d
         and all(f.size==(w,h) for f in frames),"array_geometry")
    possible={(layout,flip) for layout in decoder.LAYOUTS for flip in (False,True)}
    for i,frame in enumerate(frames):
        want=image_bytes(frame)
        for layout in decoder.LAYOUTS:
            active=[flip for candidate,flip in possible if candidate==layout]
            if not active:continue
            off,n=decoder.mip_range(w,h,d,m,i,0,layout)
            need(off>=0 and n>0 and off+n<=len(raw),"array_source_payload")
            with decoder.dds_bc3(raw[off:off+n],w,h) as decoded:
                for flip in active:
                    if flip:
                        with ImageOps.flip(decoded) as transformed:got=image_bytes(transformed)
                    else:got=image_bytes(decoded)
                    if got!=want:possible.discard((layout,flip))
    return possible

def source_frames(a,src,key,plan):
    obj=src.obj(key[1:],"Texture2DArray")
    t,name,inline=full.other_descriptor(a,src,key)
    need(name==plan["provider"] and inline==0,"array_source_provider")
    sd=t["m_StreamData"];size=sd["size"]
    source=texture_observation.array_source(t)
    w,h,d,m=(source[k] for k in ("width","height","depth","mipcount"))
    grid(w,h,d)
    need(type(m) is int and 0<m<=max(w,h).bit_length()
         and source["format_enum"] in (100,101)
         and 0<size<=MAX_PAYLOAD
         and size==array_payload_bytes(w,h,d,m,source["format_enum"]),"array_source_payload")
    t2,raw=full.original_bytes(a,src,key)
    need(len(raw)==size,"array_source_payload")
    cfg=dict(width=w,height=h,depth=d,source_mipmap_count=m,
             source_format_enum=source["format_enum"])
    frames=source_decoder.decoded_original_frames(obj,raw,cfg)
    try:
        modes=layer_modes(raw,frames,w,h,d,m)
        need(bool(modes),"array_decoder_disagreement")
        return source,frames,modes,sha256(raw).hexdigest()
    except BaseException:
        for frame in frames:frame.close()
        raise

def inferred_grid(path,w,h,d):
    iw,ih=texture_observation.png_dimensions(path)
    if iw%w or ih%h:return None
    c,r=iw//w,ih//h
    return (c,r) if c*r==d else None

def atlas_matches(path,frames,w,h,c,r):
    need(c*r==len(frames) and w*h*c*r<=MAX_PIXELS,"array_geometry")
    with Image.open(path) as atlas:
        need(atlas.format=="PNG" and atlas.size==(w*c,h*r),"array_png_invalid")
        atlas.load()
        for i,frame in enumerate(frames):
            x,y=(i%c)*w,(i//c)*h
            with atlas.crop((x,y,x+w,y+h)) as cell:
                if image_bytes(cell)!=image_bytes(frame):return False
    return True

def write_atlas(path,frames,w,h,c,r):
    need(c*r==len(frames) and w*h*c*r<=MAX_PIXELS,"array_geometry")
    with Image.new("RGBA",(w*c,h*r)) as atlas:
        for i,frame in enumerate(frames):
            with frame.convert("RGBA") as layer:
                atlas.paste(layer,((i%c)*w,(i//c)*h))
        atlas.save(path,format="PNG",compress_level=3)
    need(atlas_matches(path,frames,w,h,c,r),"array_png_invalid")

def corrected_meta(path,guid,c,r):
    # Reuse the existing reviewed exact class187 TextureImporter edit. It
    # refuses ambiguous/missing shape and grid fields instead of inventing them.
    try:
        raw,_,_=importer.corrected_importer(path,guid,r,c)
    except Exception as exc:raise ValueError("array_meta_invalid") from exc
    return raw

def slot_proof(a,src,mats,mt,tx,ix,slots):
    cache={};proved=0
    for k,n in sorted(slots.items()):
        r=mt[k[:2]];mp=old.row_pointer(r);tp=old.row_pointer(tx[k[3:]])
        path=ix[mp[1]][0]
        if path not in cache:cache[path]=old.material_slots(a.project,path.relative_to(a.project))
        docs=[d for d in cache[path] if d[:2]==mp[:2]]
        need(len(docs)==1,"array_source_slot")
        doc=docs[0];positions=[i for i,(prop,v) in enumerate(doc[2]) if prop==k[2]]
        need(len(positions)==1 and old.prove_slot(src,mats,doc,positions[0],tx[k[3:]],tp),"array_source_slot")
        proved+=n
    return proved

def replace_exact(path,source):
    mode=path.stat().st_mode & 0o777
    fd,name=tempfile.mkstemp(prefix=".wm01-array-",dir=path.parent)
    tmp=Path(name)
    try:
        with os.fdopen(fd,"wb") as f,source.open("rb") as inp:
            for block in iter(lambda:inp.read(1024**2),b""):f.write(block)
        os.chmod(tmp,mode)
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def verify(a,out):
    history();p=json.loads(a.plan.read_text())
    src=probe.Source(a);w,ptr,guid,mats=large.indexes(a)
    need(p["schema"]==1 and large.stage_inventory(a,src)==p["source_stage"],"array_source_inventory")
    baseline=Counter({tuple(r[:-1]):r[-1] for r in p["baseline"]})
    targets={tuple(k) for k in p["targets"]};tex,other=full.partition(baseline,targets)
    need(len(other)==4 and all(k[0]==187 for k in other),"array_population")
    missing,_,_=large.missing_slots(a.project,src,ptr,guid,mats)
    need(not missing,"full_missing_delta")
    try:registry.audit(a.project)
    except registry.GuardError as exc:need(str(exc)=="reference_target_not_verified_texture","array_b46_before")
    else:raise ValueError("array_b46_before")
    out["full_b46_before_rejected"]=True
    ctl=(28,*p["control"]["key"])
    tx,mt=full.unique_export(w,targets|{ctl},{k[:2] for k in baseline})
    ix=probe.file_index(a.project,{old.row_pointer(r)[1] for r in (*tx.values(),*mt.values())})
    cp=old.row_pointer(tx[ctl]);control_path,control_meta=ix[cp[1]]
    need(full.type_exact(control_path,control_meta,28,cp[0],cp[2])
         and sha256(pixels.bounded_snapshot(control_path,pixels.MAX_PAYLOAD)).hexdigest()==p["control"]["png_sha"],"control_drift")
    out["unaffected_control_png_exact"]=True
    need(all((lambda pp:pp[1] in ix and full.type_exact(*ix[pp[1]],28,pp[0],pp[2]))(old.row_pointer(tx[k]))
             for k in tex),"physical_target_closure")
    need(slot_proof(a,src,mats,mt,tx,ix,baseline)==563,"array_source_slot")
    out.update(phase="prepare_source_authentic_four_arrays",exact_source_slots_before=563)
    before=transaction.inventory(a.project);files,dirs=before
    changes={};info=[];common={(layout,flip) for layout in decoder.LAYOUTS for flip in (False,True)}
    # Directory outside Assets; all private originals and plans are removed.
    with tempfile.TemporaryDirectory(prefix="wm01-array-private-",dir=a.out.parent) as private:
        root=Path(private)
        for i,key in enumerate(sorted(other)):
            fid,g,kind=old.row_pointer(tx[key])
            need(fid==18700000 and kind in (2,3) and g in ix,"array_target_identity")
            path,meta=ix[g];mp=path.with_name(path.name+".meta")
            need(path.suffix.lower()==".png" and registry.meta_identity(meta)==(g,False)
                 and not registry.is_texture(path,meta,fid),"array_target_identity")
            source,frames,modes,digest=source_frames(a,src,key,p)
            try:
                sw,sh,d,m=(source[x] for x in ("width","height","depth","mipcount"))
                common &= modes
                current=inferred_grid(path,sw,sh,d)
                reuse=bool(current and atlas_matches(path,frames,sw,sh,*current))
                c,r=current if reuse else grid(sw,sh,d)
                new_meta=root/(str(i)+".meta")
                new_meta.write_bytes(corrected_meta(mp,g,c,r))
                new_png=root/(str(i)+".png")
                if not reuse:write_atlas(new_png,frames,sw,sh,c,r)
                # Store only target-specific source-preimage files outside Assets.
                for dest,changed in ((mp,new_meta),*(([(path,new_png)] if not reuse else []))):
                    rel=dest.relative_to(a.project).as_posix()
                    need(rel in files and rel not in changes,"array_scope_drift")
                    backup=root/(str(len(changes))+".backup")
                    with dest.open("rb") as inp,backup.open("xb") as f:
                        for block in iter(lambda:inp.read(1024**2),b""):f.write(block)
                    need(sha256(backup.read_bytes()).hexdigest()==files[rel][1],"array_preimage")
                    changes[rel]=(dest,changed,backup)
                info.append(dict(key=key,path=path,guid=g,fid=fid,kind=kind,source=source,
                                 c=c,r=r,reuse=reuse,digest=digest))
                out.update(planned_array_targets=len(info),authenticated_source_payloads=len(info),
                           source_top_layers=sum(x["source"]["depth"] for x in info),
                           source_mip_levels=sum(x["source"]["mipcount"] for x in info),
                           source_payload_bytes=sum(x["source"]["stream_bytes"] for x in info))
            finally:
                for frame in frames:frame.close()
        layouts={x[0] for x in common}
        need(layouts=={"slice_major"},"array_layout_unproved")
        # Vertical orientation is allowed only when the independent decoders
        # agree for the whole cohort; symmetric content may admit both.
        need(bool(common),"array_orientation_unproved")
        need(len(info)==4 and 4<=len(changes)<=8,"array_population")
        out.update(phase="apply_four_array_transaction",source_slice_major_proven=True,
                   source_decoder_orientation_candidates=len(common),
                   meta_only_arrays=sum(x["reuse"] for x in info),
                   rebuilt_png_arrays=sum(not x["reuse"] for x in info))
        installed=[]
        try:
            for rel,(dest,changed,backup) in changes.items():
                need(sha256(dest.read_bytes()).hexdigest()==files[rel][1],"array_preimage")
                replace_exact(dest,changed);installed.append(rel)
            current_files,current_dirs=transaction.inventory(a.project)
            need(current_dirs==dirs and set(current_files)==set(files)
                 and all(current_files[k]==v for k,v in files.items() if k not in changes)
                 and all(current_files[k][2]==files[k][2] for k in changes),"array_scope_drift")
            out["non_target_assets_and_materials_unchanged"]=True
            out["changed_target_files"]=sum(current_files[k]!=files[k] for k in changes)
            out["phase"]="verify_repaired_array_layers"
            layers=0;coords=0;admitted=0
            for item in info:
                key=item["key"];path=item["path"];fid=item["fid"];g=item["guid"];kind=item["kind"]
                meta=registry.read(path.with_name(path.name+".meta"))
                need(registry.meta_identity(meta)==(g,False),"array_target_after")
                need(full.type_exact(path,meta,187,fid,kind),"array_target_after")
                obs=texture_observation.array_png_observation(item["source"],path,meta,fid,kind)
                need(obs["importer_grid_matches"],"array_target_after")
                source,frames,modes,digest=source_frames(a,src,key,p)
                try:
                    need(source==item["source"] and digest==item["digest"] and bool(modes&common),"array_source_payload")
                    sw,sh,d=(source[x] for x in ("width","height","depth"))
                    need(atlas_matches(path,frames,sw,sh,item["c"],item["r"]),"array_png_invalid")
                    layers+=d;coords+=sw*sh*d;admitted+=1
                    out.update(repaired_array_targets=admitted,source_top_layers_exact=layers,
                               source_top_pixel_coordinates=coords)
                finally:
                    for frame in frames:frame.close()
            need(admitted==4,"array_target_after")
            need(not census.census(a.project,set()),"full_missing_delta")
            need(slot_proof(a,src,mats,mt,tx,ix,baseline)==563,"array_source_slot")
            out.update(phase="unchanged_full_B46",exact_source_slots_after=563,remaining_missing_slots=0)
            try:
                b=registry.audit(a.project)
                out.update(full_b46_after_pass=b["export_texture_guid_target_integrity_verified"] is True,
                           full_b46_material_files=b["material_files"],full_b46_texture_slots=b["texture_slots"],
                           full_b46_resolved_texture_refs=b["resolved_local_texture_refs"])
            except registry.GuardError as exc:
                allowed={"reference_target_not_verified_texture","missing_texture_guid","oversized_asset",
                         "unresolved_local_texture","invalid_external_texture_type"}
                out["full_b46_after_failure"]=str(exc) if str(exc) in allowed else "other_guard_rejection"
            need(out.get("full_b46_after_pass") is True,"array_b46_after")
        finally:
            for rel in reversed(installed):
                dest,changed,backup=changes[rel]
                replace_exact(dest,backup)
            need(transaction.inventory(a.project)==before,"array_rollback")
            out["exact_export_rollback"]=True
        need(large.stage_inventory(a,src)==p["source_stage"],"array_source_inventory")
        out["source_bytes_reverified"]=True
    out.update(status=PASS,phase="complete",scoped_flipbook_top_mip_repair_verified=True)

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","plan","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",full_b46_before_rejected=False,full_b46_after_pass=False,
             scoped_flipbook_top_mip_repair_verified=False,source_lower_mips_in_export_verified=False,
             exact_export_rollback=False,production=False,unity_executed=False,android_device=False,XAPK=False,
             original_game_runtime_verified=False,original_payload_exported=False,original_identifiers_exported=False,
             guard_relaxed=False)
    try:
        with (a.out.parent/"wm01-array-repair-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            verify(a,out)
    except Exception as exc:
        out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_ARRAY_REPAIR "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
