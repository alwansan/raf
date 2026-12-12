"""Same-export original array grid transaction. No production changes."""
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
    src=old.probe.Source(a);cache={};classified=Counter();outcomes=Counter();joined=0;plans=[];total=0;layers=0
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
        if descriptor is None:outcomes["zero_source_payload"]+=1;continue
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
    finally:
        for mp,raw in backup.items():mp.write_bytes(raw)
    restored,dirs2=res.snapshot(project)
    need(restored==before and dirs2==dirs and res.guard_reason(project)=="reference_target_not_verified_texture"
         and not census.census(project,set()),"grid_rollback")
    out.update(exact_full_rollback=True,status="OBSERVED_B46_ARRAY_GRID_TRANSACTION",phase="complete")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true")
    for k in ("original","manifest","work","reexport-report","out"):ap.add_argument("--"+k,type=Path)
    a=ap.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission",**prev.FLAGS)
    try:
        with (a.out.parent/"gt-b46-array-grid-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:
        s=str(e);out.update(failure_reason=s if re.fullmatch("grid_[a-z_]{1,80}",s) else "private_failure",failure_type=type(e).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_ARRAY_GRID "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
