"""B46 residual typed-target census and bounded reversible ordinary PNG correction."""
import argparse,contextlib,hashlib,io,json,os,re,struct
from collections import Counter,defaultdict
from pathlib import Path
from PIL import Image,ImageOps
from tools.gt_rank2_b46_provider_reexport import audit as prev
from tools.gt_rank2_b46_provenance import audit as old
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import verify_exported_material_texture_links as reg
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_resource_closure import prestage
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_rank2_b46_missing_guid import census

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-provider-reexport-actual-49023829701.json")
MAX_TOTAL=512*1024**2
MAX_FIX_BYTES=128*1024**2
MAX_FIXES=38
ERRORS=("reference_target_not_verified_texture","missing_texture_guid","oversized_asset","invalid_utf8","unsafe_or_missing_asset","missing_serialized_texture_headers","malformed_serialized_texture_header","invalid_serialized_texture_object_id","duplicate_serialized_texture_object_id","large_native_texture2d_document")
CLASSES=(28,84,86,89,117,187,188)
def need(ok,code):prev.need(ok,code)
def guard_reason(project):
    try:reg.audit(project)
    except reg.GuardError as e:return str(e) if str(e) in ERRORS else "other_guard_rejection"
    return "pass"
def result(path,meta,fid):
    try:return "pass" if reg.is_texture(path,meta,fid) else "reference_target_not_verified_texture"
    except reg.GuardError as e:return str(e) if str(e) in ERRORS else "other_guard_rejection"
    except OSError:return "unreadable_target"
def enum(meta,key,allowed):
    h=re.findall(r"(?m)^[ \t]+"+re.escape(key)+r":[ \t]*(-?[0-9]+)[ \t]*$",meta)
    return int(h[0]) if len(h)==1 and int(h[0]) in allowed else -1
def shape(path,meta,fid,cls):
    ext=path.suffix.lower()
    kind=ext if ext in (".png",".asset",".cubemap",".rendertexture") else ("other_image" if ext in reg.IMAGES else "other")
    return (str(cls),kind,str(enum(meta,"textureShape",range(5))),"canonical_class_fileid" if fid==cls*100000 else "other_fileid")
def batches(rows):
    batch=[];size=0
    for r in rows:
        need(0<r[2]<=prev.MAX_CAPTURE,"residual_range_budget")
        if len(batch)==prev.MAX_RANGES or size+r[2]>prev.MAX_CAPTURE:
            yield batch;batch=[];size=0
        batch.append(r);size+=r[2]
    if batch:yield batch
def dds(raw,w,h,fmt):
    need(len(raw)==mip.layout(w,h,1,fmt)[0][3],"residual_dds_extent")
    fourcc=mip.FORMATS[fmt][1]
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,h,w,len(raw),0,1)+bytes(44)
            +struct.pack("<8I",32,4,int.from_bytes(fourcc,"little"),0,0,0,0,0)+struct.pack("<5I",0x1000,0,0,0,0))
    need(len(header)==128,"residual_dds_header")
    with Image.open(io.BytesIO(header+raw)) as img:return ImageOps.flip(img.convert("RGBA"))
def delta(source,exported):
    if source.size!=exported.size:return "dimension"
    a,b=source.convert("RGBA"),exported.convert("RGBA")
    if a.tobytes()==b.tobytes():return "exact"
    if a.tobytes()==ImageOps.flip(b).tobytes():return "vertical_flip"
    q=pixels.compare_pixels(a,b)
    if q["rgb_samples_equal"]:return "alpha_only"
    if q["alpha_samples_equal"]:return "rgb_only"
    return "rgb_and_alpha"
def repairable(tree,meta,mode,dual):
    return (mode not in ("exact","dimension","unproved") and dual
            and type(tree.get("m_LightmapFormat")) is int and tree["m_LightmapFormat"]==0
            and enum(meta,"textureType",range(13))==0 and enum(meta,"textureShape",range(5)) in (0,1)
            and tree.get("m_MipsStripped",0) in (0,None))
def digest(path):return zip2.fingerprint(path)
def snapshot(project):
    files,dirs=reg.physical_entries(project/"Assets")
    return {p:digest(p) for p in files},dirs
def selftest():
    a=Image.new("RGBA",(2,2));a.putdata([(1,2,3,4),(5,6,7,8),(9,10,11,12),(13,14,15,16)])
    assert delta(a,a)=="exact" and delta(a,ImageOps.flip(a))=="vertical_flip"
    b=a.copy();b.putpixel((0,0),(1,2,3,0));assert delta(a,b)=="alpha_only"
    b=a.copy();b.putpixel((0,0),(0,2,3,4));assert delta(a,b)=="rgb_only"
    b=a.copy();b.putpixel((0,0),(0,2,3,0));assert delta(a,b)=="rgb_and_alpha"
    assert delta(a,Image.new("RGBA",(1,1)))=="dimension"
    # Exact DDS header includes all five caps/reserved fields.
    red=struct.pack("<HHI",0xf800,0,0)
    green=struct.pack("<HHI",0x07e0,0,0)
    assert dds(red,4,4,10).getpixel((0,0))==(255,0,0,255)
    assert dds(bytes([127,0])+bytes(6)+red,4,4,12).getpixel((0,0))==(255,0,0,127)
    img=dds(red+green,4,8,10)
    assert img.getpixel((0,0))==(0,255,0,255) and img.getpixel((0,7))==(255,0,0,255)
    try:dds(red[:-1],4,4,10)
    except ValueError as e:assert str(e)=="residual_dds_extent"
    else:raise AssertionError("truncated DDS payload accepted")
    meta="TextureImporter:\n  textureType: 0\n  textureShape: 1\n"
    assert repairable({"m_LightmapFormat":0},meta,"rgb_only",True)
    assert not repairable({"m_LightmapFormat":3},meta,"rgb_only",True)
    assert not repairable({"m_LightmapFormat":0},meta,"rgb_only",False)
    assert not repairable({"m_LightmapFormat":0},meta+"  textureType: 0\n","rgb_only",True)
    assert not repairable({"m_LightmapFormat":0},meta,"dimension",True)
    assert [len(b) for b in batches([(i,1,8,0) for i in range(283)])]==[124,124,35]
    print("GT_B46_RESIDUAL_AUTHORED_CONTROLS_PASS=16")
def run(a,out):
    r=json.loads(PRIOR.read_text());q=json.loads(a.reexport_report.read_text())
    need(r["run"]==49023829701 and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"] and prev.canonical(q)==r["canonical_observed_json_digest"] and q==r["observed"],"residual_prior_replay")
    after=a.work/"after"/"ExportedProject"
    src=old.probe.Source(a)
    bp,bg,bm=old.trace_indexes(old.load(a.w1),old.load(a.b02))
    before=census.census(a.project,set());edge0=prev.missing_edges(a.project,before,bp,bm,src)
    _,candidates=old.classify(before,bp,bg,bm,a.project,src)
    need(len(candidates)==283 and sum(x[2] for x in candidates)==559,"residual_population")
    ap,ag,am=old.trace_indexes(old.load(a.work/"w1.json"),old.load(a.work/"b02.json"))
    idx=prev.index(after)
    need(not census.census(after,set()),"residual_missing_drift")
    target=defaultdict(list)
    for ptr,rr in ap.items():
        for t in rr:
            if t["exportable"]:target[(t["class_id"],old.row_source(t))].append(ptr)
    first=guard_reason(after);need(first not in ("pass","missing_texture_guid"),"residual_guard_drift")
    globalbad=Counter();globslots=0;cache={}
    for p,_,folder in idx.values():
        if folder or p.suffix.lower()!=".mat":continue
        docs,_=reg.material_docs(reg.read(p))
        for doc in docs:
            for fid,guid,kind in reg.texenv(doc):
                if fid<=0 or guid is None or guid==reg.ZERO or guid in reg.BUILTIN:continue
                globslots+=1
                need(guid in idx and not idx[guid][2],"residual_missing_external")
                k=(guid,fid)
                if k not in cache:cache[k]=result(idx[guid][0],idx[guid][1],fid)
                if cache[k]!="pass":globalbad[cache[k]]+=1
    other=Counter();other_slots=0
    for e,n in edge0.items():
        _,_,key,cls,_=e
        if cls==28:continue
        need(cls in CLASSES and len(target[(cls,key)])==1,"residual_other_target")
        fid,guid,kind=target[(cls,key)][0];p,meta,folder=idx[guid]
        need(not folder,"residual_other_folder")
        # Typed source object identity separately authenticated, no source bytes emitted.
        src.obj(key,reg.TEXTURE_ROOTS[cls])
        reason=result(p,meta,fid)
        other["|".join((*shape(p,meta,fid,cls),reason))]+=n;other_slots+=n
    need(other_slots==4 and all(k.endswith("|pass")==False for k in other),"residual_four_slots")
    out.update(prior_exact=True,baseline_missing_slots=563,after_missing_slots=0,
               full_b46_first_reason=first,global_external_slots=globslots,
               global_external_distinct_targets=len(cache),global_failed_external_slots=sum(globalbad.values()),
               global_failed_external_targets=sum(v!="pass" for v in cache.values()),global_failure_reasons=dict(globalbad),
               original_other_class_slots=other_slots,other_class_target_states=dict(other))
    out["phase"]="all_original_texture_chains"
    rows=[];data={};provider=set()
    for label,key,nslots in candidates:
        obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False);tex,name=closure.source_adapter(tree,obj)
        rel=prestage.exact_rel(name);rec=src.records[rel];n,off,layout=prev.descriptor(tex,tree,name,rec)
        rows.append((key,nslots,n,off));data[key]=(tree,tex,layout);provider.add(rel)
    need(len(provider)==1 and sum(x[2] for x in rows)<=MAX_TOTAL,"residual_total_budget")
    rel=next(iter(provider));rec=src.records[rel];path=a.original/rel
    need(rec[1]==388054288 and digest(path)==(rec[1],rec[2]),"residual_provider_identity")
    groups=Counter();modes=Counter();usage=Counter();dual_counts=Counter();old_modes=Counter();decoded=lower=0
    # Recreate historical selected subset independently using same bounded selection.
    _,chosen=prev.choose({rel:rows},src.records,prev.RESERVE+2*rec[1])
    selected={x[0] for x in chosen};need(len(selected)==124,"residual_old_selection")
    fixes=[];fix_size=0;repair_eligible=0;seen_paths=set();batch_count=0
    for batch in batches(sorted(rows)):
        batch_count+=1;raw=mip.capture(path,(rec[1],rec[2]),[(i,x[3],x[2]) for i,x in enumerate(batch)])
        for i,(key,nslots,n,off) in enumerate(batch):
            tree,tex,layout=data[key];payload=bytes(raw.pop(i))
            stats=mip.observe(payload,layout,tex.m_TextureFormat);lower+=stats["decoded_lower_mips"]
            source=pixels.decode_payload(tex,payload).convert("RGBA");decoded+=1
            independent=dds(payload[:layout[0][3]],tex.m_Width,tex.m_Height,tex.m_TextureFormat)
            dual=source.size==independent.size and source.tobytes()==independent.tobytes()
            dual_counts["exact" if dual else "different"]+=1
            t=target[(28,key)];need(len(t)==1,"residual_texture_target")
            fid,guid,kind=t[0];p,meta,folder=idx[guid]
            need(not folder and p not in seen_paths and result(p,meta,fid)=="pass","residual_texture_path")
            seen_paths.add(p)
            mode="unproved"
            if p.suffix.lower()==".png":
                try:exported=pixels.read_export_png(p);mode=delta(source,exported)
                except (ValueError,OSError):pass
            modes[mode]+=1
            if key in selected:old_modes[mode]+=1
            u=tree.get("m_LightmapFormat");u=u if type(u) is int and 0<=u<=11 else -1
            usage[str(u)]+=1
            groups["|".join((str(tex.m_TextureFormat),str(u),str(enum(meta,"textureType",range(13))),mode,"dual_exact" if dual else "dual_different"))]+=1
            if repairable(tree,meta,mode,dual):
                repair_eligible+=1
                buf=io.BytesIO();source.save(buf,format="PNG");new=buf.getvalue()
                size=p.stat().st_size
                if len(fixes)<MAX_FIXES and fix_size+len(new)+size<=MAX_FIX_BYTES:
                    fixes.append((p,new,source.tobytes(),source.size));fix_size+=len(new)+size
    need(decoded==283 and sum(modes.values())==283 and old_modes["exact"]==86 and sum(old_modes.values())==124 and old_modes["unproved"]==0,"residual_pixel_replay")
    need(digest(path)==(rec[1],rec[2]),"residual_provider_unchanged")
    out.update(texture_targets=283,source_payloads_authenticated=decoded,source_top_mips_decoded=decoded,source_lower_mips_decoded=lower,
               source_capture_bytes=sum(x[2] for x in rows),capture_batches=batch_count,pixel_modes=dict(modes),
               historical_selected_modes=dict(old_modes),dual_decoder_counts=dict(dual_counts),source_usage_counts=dict(usage),format_usage_importer_pixel_groups=dict(groups),
               ordinary_repair_eligible=repair_eligible,planned_reversible_png_corrections=len(fixes))
    out["phase"]="ordinary_png_transaction"
    # Exact snapshot of all physical Assets bytes and directory membership;
    # change only selected PNGs; never change metadata or Material pointers.
    before_hash,before_dirs=snapshot(after);backup={};corrected=0
    try:
        for p,new,rgba,size in fixes:
            backup[p]=p.read_bytes()
            p.write_bytes(new)
            img=pixels.read_export_png(p)
            need(img.size==size and img.tobytes()==rgba,"residual_corrected_rgba")
            corrected+=1
        new_hash,new_dirs=snapshot(after)
        need(before_dirs==new_dirs and before_hash.keys()==new_hash.keys()
             and {p for p in before_hash if before_hash[p]!=new_hash[p]}==set(backup),"residual_transaction_scope")
        need(not census.census(after,set()) and guard_reason(after)==first,"residual_guard_unchanged")
    finally:
        for p,raw in backup.items():p.write_bytes(raw)
    final_hash,final_dirs=snapshot(after)
    need(final_hash==before_hash and final_dirs==before_dirs and not census.census(after,set()) and guard_reason(after)==first,"residual_rollback")
    out.update(reversible_png_corrections=corrected,corrected_rgba_exact=corrected,protected_file_bytes_unchanged=True,exact_full_rollback=True,
               after_b46_result=first,original_provider_unchanged=True,status="OBSERVED_B46_RESIDUAL_TEXTURE_PARITY",phase="complete")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("original","manifest","project","w1","b02","work","reexport-report","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission",**prev.FLAGS)
    try:
        with (a.out.parent/"gt-b46-residual-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:
        s=str(e);out.update(failure_reason=s if re.fullmatch("residual_[a-z_]{1,80}",s) else "private_failure",failure_type=type(e).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_RESIDUAL "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
