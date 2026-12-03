"""WM01 final inline class187 source-proven metadata repair.

Use the unchanged B46 target predicate and audit. Enumerate all rejected
external pointers, including targets which already existed before recovery.
Never edit materials, PNGs, sources, or the original guard. Apply only exact
source-linked class187 metadata fixes when every top layer independently matches.
All edits are private and rolled back. Unsupported targets remain rejected.
"""
import argparse
import contextlib
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from PIL import Image
from tools.white_mesh_batch import whole_export_meta_repair as prior
from tools.white_mesh_batch import array_flipbook_repair as four
from tools.white_mesh_batch import full_provider_closure as full
from tools.white_mesh_batch import large_provider_reexport as large
from tools.white_mesh_batch import additive_native as inventory
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_top_resource_closure import probe,texture_observation
from scripts import verify_exported_material_texture_links as reg
from scripts.gt_bc3_array_layout import array_payload_bytes
from scripts import gt_validate_bc3_array_slice_order as independent

RECEIPT=Path("clients/WHITE_MESH/actual-47187603199.json")
PASS="OBSERVED_WM01_FULL_B46_INLINE_ARRAY_REPAIR"
MAX_ARRAYS=5
MAX_INLINE_BYTES=128*1024**2
MAX_REJECTED_TARGETS=4096
SAFE=set(four.SAFE)|{"receipt_drift","registry_population","census_bound","census_drift",
    "guard_before","guard_after","repair_scope","repair_preimage","repair_rollback",
    "source_inventory","source_slot_unproved","four_array_replay_drift","target_collision",
    "inline_descriptor","inline_extent","inline_unsupported_format","inline_decoder_disagreement",
    "inline_source_owner_drift","inline_population","inline_no_source_order"}

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    prior.history()
    r=json.loads(RECEIPT.read_text());v=r["verify"];before=v["before"];after=v["after"]
    need(r["run"]==47187603199 and r["job"]==144543832407
         and r["head"]=="e9d89d49a77fa29d46e43ef12130d34042bb0953"
         and r["conclusion"]=="failure" and r["cleanup_success"] is True
         and before["rejected_targets"]==5 and before["rejected_slots"]==24
         and before["rejected_target_classes"]=={"187":5}
         and before["scanned_materials"]==731 and before["scanned_texture_slots"]==4263
         and after["rejected_targets"]==1 and after["rejected_slots"]==20
         and after["rejected_target_classes"]=={"187":1}
         and v["candidate_results"]=={"inline_source_unproved":1,"source_exact_meta_only":4}
         and v["candidate_slots"]=={"inline_source_unproved":20,"source_exact_meta_only":4}
         and v["source_top_layers_exact"]==28 and v["source_top_pixel_coordinates"]==29360128
         and v["exact_rejection_delta"] is True and v["exact_export_rollback"] is True
         and v["failure_reason"]=="guard_after"
         and v["full_b46_after_failure"]=="reference_target_not_verified_texture","receipt_drift")
    return r

def inline_payload(tree):
    """Only a single explicit, nonempty, byte-exact inline source payload."""
    sd=tree.get("m_StreamData")
    need(sd is None or (type(sd) is dict and sd.get("size")==0 and sd.get("offset")==0 and sd.get("path")==""),
         "inline_descriptor")
    values=[tree[k] for k in ("image data","m_ImageData") if k in tree]
    need(len(values)==1 and isinstance(values[0],(bytes,bytearray,list,tuple))
         and 0<len(values[0])<=MAX_INLINE_BYTES,"inline_descriptor")
    raw=bytes(values[0])
    if "m_DataSize" in tree:
        need(type(tree["m_DataSize"]) is int and tree["m_DataSize"]==len(raw),"inline_extent")
    return raw

def inline_frames(a,src,key,t,inline,out):
    # probe.Source.file authenticates the pristine serialized owner against
    # the immutable ZIP2 manifest before reading any source object.
    raw=inline_payload(t)
    need(len(raw)==inline,"inline_extent")
    source=texture_observation.array_source(t)
    sw,sh,d,m=(source[k] for k in ("width","height","depth","mipcount"))
    fmt=source["format_enum"]
    out.update(inline_source_bytes=len(raw),inline_source_width=sw,inline_source_height=sh,
               inline_source_depth=d,inline_source_mip_count=m,inline_source_format_enum=fmt)
    four.grid(sw,sh,d)
    need(fmt in (100,101),"inline_unsupported_format")
    extent=array_payload_bytes(sw,sh,d,m,fmt)
    out["inline_expected_bc3_bytes"]=extent
    need(extent==len(raw),"inline_extent")
    obj=src.obj(key[1:],"Texture2DArray")
    cfg=dict(width=sw,height=sh,depth=d,source_mipmap_count=m,source_format_enum=fmt)
    frames=independent.decoded_original_frames(obj,raw,cfg)
    try:
        modes=four.layer_modes(raw,frames,sw,sh,d,m)
        need(bool(modes),"inline_decoder_disagreement")
        need(any(layout=="slice_major" for layout,flip in modes),"inline_no_source_order")
        out.update(inline_independent_source_top_layers=d,inline_source_slice_major_consistent=True,
                   inline_source_layout_unambiguous=len({x[0] for x in modes})==1,
                   inline_source_decoder_orientation_candidates=len(modes))
        return source,frames,modes,sha256(raw).hexdigest()
    except BaseException:
        for frame in frames:frame.close()
        raise

def scan(project):
    """Exhaust the original registry target check without changing its predicate."""
    files,dirs=reg.physical_entries(project/"Assets")
    targets={}
    for path in sorted(files):
        if not path.name.lower().endswith(".meta"):continue
        need(path.name.endswith(".meta"),"registry_population")
        meta=reg.read(path);g,folder=reg.meta_identity(meta);p=path.with_name(path.name[:-5])
        need(g not in targets and g not in reg.RESERVED_META_GUIDS
             and ((p in dirs and folder) or (p in files and not folder and not p.name.lower().endswith(".meta"))),
             "registry_population")
        targets[g]=(p,meta,folder)
    mats=sorted(p for p in files if p.suffix.lower()==".mat")
    need(bool(mats),"registry_population")
    bad=defaultdict(list);checks={};counts=Counter()
    for path in mats:
        need(path.with_name(path.name+".meta") in files,"registry_population")
        docs,local=reg.material_docs(reg.read(path))
        counts["materials"]+=len(docs)
        for di,doc in enumerate(docs):
            for si,(fid,g,kind) in enumerate(reg.texenv(doc)):
                counts["slots"]+=1
                if fid==0:
                    need(g is None or (g==reg.ZERO and kind==0),"registry_population")
                    counts["null"]+=1;continue
                need(fid>0,"registry_population")
                if g is None or g==reg.ZERO:
                    need(kind in (None,0) and local.get(fid) in reg.CLASSES,"registry_population")
                    counts["embedded"]+=1;continue
                if g in reg.BUILTIN:
                    need(kind==0,"registry_population")
                    counts["builtin"]+=1;continue
                need(kind in (2,3),"registry_population")
                key=(fid,g,kind)
                if key not in checks:
                    if g not in targets:status="missing_guid"
                    elif targets[g][2]:status="folder"
                    else:
                        p,meta,_=targets[g]
                        try:status="accepted" if reg.is_texture(p,meta,fid) else "type_rejected"
                        except reg.GuardError:status="guard_rejected"
                    checks[key]=status
                status=checks[key];counts[status]+=1
                if status!="accepted":
                    bad[key].append((path,di,si))
                    need(len(bad)<=MAX_REJECTED_TARGETS,"census_bound")
    need(counts["slots"]==sum(counts[k] for k in ("null","embedded","builtin","accepted","missing_guid","folder","type_rejected","guard_rejected")),"census_drift")
    return bad,targets,checks,counts

def summary(bad,checks,counts,ptr,guid):
    classes=Counter();slots=Counter();types=Counter();labels=Counter()
    for p,refs in bad.items():
        label,row=old.category(p,ptr,guid)
        cls=str(row["class_id"]) if row is not None and row["class_id"] in reg.CLASSES else "unproved"
        classes[cls]+=1;slots[cls]+=len(refs);types[checks[p]]+=1;labels[label]+=1
    return dict(rejected_targets=len(bad),rejected_slots=sum(map(len,bad.values())),
                rejected_target_classes=dict(classes),rejected_slot_classes=dict(slots),
                rejected_predicates=dict(types),rejected_trace_categories=dict(labels),
                scanned_materials=counts["materials"],scanned_texture_slots=counts["slots"],
                accepted_external_slots=counts["accepted"])

def guard(project):
    try:return True,reg.audit(project)
    except reg.GuardError as e:
        safe={"reference_target_not_verified_texture","missing_texture_guid","oversized_asset",
              "unresolved_local_texture","invalid_external_texture_type"}
        return False,str(e) if str(e) in safe else "other_guard_rejection"

def source_exact(project,src,mats,row,p,refs,cache):
    for path,di,si in refs:
        try:
            if path not in cache:cache[path]=old.material_slots(project,path.relative_to(project))
            if not old.prove_slot(src,mats,cache[path][di],si,row,p):return False
        except Exception:return False
    return True

def candidate(a,src,p,record,refs,targets,trace_ptr,trace_guid,mats,cache,private,out):
    label,row=old.category(record,trace_ptr,trace_guid)
    if row is None or not row["exportable"]:return "trace_unproved",None
    if row["class_id"]!=187:return "non_array_class",None
    fid,g,kind=record
    if fid!=18700000 or g not in targets or targets[g][2]:return "target_identity",None
    path,meta,_=targets[g]
    if path.suffix.lower()!=".png":return "non_png_array",None
    if not source_exact(a.project,src,mats,row,record,refs,cache):return "source_slot_unproved",None
    key=(187,*old.row_source(row))
    try:t,name,inline=full.other_descriptor(a,src,key)
    except Exception:return "source_descriptor_unproved",None
    if name is None:
        if not inline:return "empty_source_no_pixels",None
        out["inline_exact_consumer_slots"]=len(refs)
        if len(refs)!=20:return "inline_population",None
        try:source,frames,modes,digest=inline_frames(a,src,key,t,inline,out)
        except Exception as exc:
            return str(exc) if str(exc) in SAFE else "inline_source_payload_or_decoder_unproved",None
    else:
        if not (a.original/"Raft_Data"/name).is_file():return "source_provider_unstaged",None
        try:source,frames,modes,digest=four.source_frames(a,src,key,dict(p,provider=name))
        except Exception:return "source_payload_or_decoder_unproved",None
    try:
        if not any(layout=="slice_major" for layout,flip in modes):return "source_order_unproved",None
        sw,sh,d=(source[x] for x in ("width","height","depth"))
        current=four.inferred_grid(path,sw,sh,d)
        if name is None:
            iw,ih=texture_observation.png_dimensions(path)
            out.update(inline_export_png_width=iw,inline_export_png_height=ih,
                       inline_export_contains_all_source_cells=current is not None)
        if current is None or not four.atlas_matches(path,frames,sw,sh,*current):
            return "source_top_pixels_not_exact",None
        if name is None:out["inline_existing_png_source_top_layers_exact"]=d
        c,r=current;mp=path.with_name(path.name+".meta")
        raw=four.corrected_meta(mp,g,c,r)
        corrected=raw.decode("utf-8-sig")
        if reg.meta_identity(corrected)!=(g,False) or not reg.is_texture(path,corrected,fid):
            return "corrected_meta_unadmitted",None
        return ("source_exact_inline_meta_only" if name is None else "source_exact_meta_only"),dict(key=key,path=mp,pointer=record,raw=raw,source=source,
                  source_digest=digest,provider=name,layers=d,pixels=sw*sh*d,consumers=len(refs),grid=(c,r))
    except Exception:return "meta_or_pixels_unproved",None
    finally:
        for frame in frames:frame.close()

def verify(a,out,on_admitted=None):
    history();p=json.loads(a.plan.read_text())
    src=probe.Source(a);w,ptr,guid,mats=large.indexes(a)
    need(p["schema"]==1 and large.stage_inventory(a,src)==p["source_stage"],"source_inventory")
    baseline=Counter({tuple(r[:-1]):r[-1] for r in p["baseline"]})
    source_targets={tuple(k) for k in p["targets"]}
    tex,other=full.partition(baseline,source_targets)
    need(len(other)==4 and all(k[0]==187 for k in other),"array_population")
    original_ok,original_result=guard(a.project)
    need(not original_ok and original_result=="reference_target_not_verified_texture","guard_before")
    out["full_b46_before_failure"]=original_result
    out["phase"]="whole_export_rejected_reference_census"
    bad,targets,checks,counts=scan(a.project)
    out["before"]=summary(bad,checks,counts,ptr,guid)
    need(counts["missing_guid"]==0 and len(bad)==5 and sum(map(len,bad.values()))==24
         and out["before"]["rejected_target_classes"]=={"187":5}
         and counts["materials"]==731 and counts["slots"]==4263,"census_drift")
    ctl=(28,*p["control"]["key"])
    tx,mt=full.unique_export(w,source_targets|{ctl},{k[:2] for k in baseline})
    ix=probe.file_index(a.project,{old.row_pointer(r)[1] for r in (*tx.values(),*mt.values())})
    cp=old.row_pointer(tx[ctl]);path,meta=ix[cp[1]]
    from scripts import gt_particle108_source_pixel_parity as pixels
    need(sha256(pixels.bounded_snapshot(path,pixels.MAX_PAYLOAD)).hexdigest()==p["control"]["png_sha"],"control_drift")
    need(four.slot_proof(a,src,mats,mt,tx,ix,baseline)==563,"array_source_slot")
    out["baseline_563_source_slots_verified"]=True
    before=inventory.inventory(a.project);files,dirs=before
    candidates=[];reasons=Counter();reason_slots=Counter();cache={}
    out["phase"]="source_authorized_meta_candidates"
    with tempfile.TemporaryDirectory(prefix="wm01-meta-private-",dir=a.out.parent) as private:
        root=Path(private)
        for record,refs in sorted(bad.items()):
            status,row=candidate(a,src,p,record,refs,targets,ptr,guid,mats,cache,root,out)
            reasons[status]+=1;reason_slots[status]+=len(refs)
            if row is not None:candidates.append(row)
            out.update(candidate_results=dict(reasons),candidate_slots=dict(reason_slots),
                       eligible_array_meta_targets=len(candidates))
        need(len(candidates)<=MAX_ARRAYS and len({x["key"] for x in candidates})==len(candidates)
             and len({x["path"] for x in candidates})==len(candidates),"repair_scope")
        selected={x["key"] for x in candidates}
        need(other<=selected,"four_array_replay_drift")
        extra=[x for x in candidates if x["key"] not in other]
        need(len(extra)<=1 and all(x["provider"] is None and x["consumers"]==20 for x in extra),"inline_population")
        out["inline_meta_targets_admitted"]=len(extra)
        original_four=[x for x in candidates if x["key"] in other]
        need(sum(x["layers"] for x in original_four)==28
             and sum(x["pixels"] for x in original_four)==29360128,"four_array_replay_drift")
        changes={}
        for i,row in enumerate(candidates):
            path=row["path"];rel=path.relative_to(a.project).as_posix()
            need(rel in files and rel not in changes,"target_collision")
            before_raw=path.read_bytes();need(sha256(before_raw).hexdigest()==files[rel][1],"repair_preimage")
            old_file=root/(str(i)+".old");old_file.write_bytes(before_raw)
            new_file=root/(str(i)+".new");new_file.write_bytes(row["raw"])
            changes[rel]=(path,old_file,new_file)
        out.update(phase="apply_meta_only",original_four_replayed=4,additional_array_meta_targets=len(candidates)-4,
                   source_top_layers_exact=sum(x["layers"] for x in candidates),
                   source_top_pixel_coordinates=sum(x["pixels"] for x in candidates))
        installed=[]
        try:
            for rel,(path,backup,new) in changes.items():
                need(sha256(path.read_bytes()).hexdigest()==files[rel][1],"repair_preimage")
                four.replace_exact(path,new);installed.append(rel)
            af,ad=inventory.inventory(a.project)
            need(ad==dirs and set(af)==set(files) and all(af[k]==v for k,v in files.items() if k not in changes)
                 and all(af[k][2]==files[k][2] for k in changes),"repair_scope")
            out["all_non_target_bytes_and_modes_unchanged"]=True
            out["changed_meta_files"]=sum(af[k]!=files[k] for k in changes)
            out["phase"]="whole_export_after_census"
            after_bad,_,after_checks,after_counts=scan(a.project)
            out["after"]=summary(after_bad,after_checks,after_counts,ptr,guid)
            planned={x["pointer"] for x in candidates}
            need(set(after_bad)==set(bad)-planned and all(after_bad[k]==bad[k] for k in after_bad),
                 "census_drift")
            out.update(exact_rejection_delta=True,removed_rejected_targets=len(planned),
                       removed_rejected_slots=sum(len(bad[k]) for k in planned),
                       no_new_rejected_targets=True)
            need(four.slot_proof(a,src,mats,mt,tx,ix,baseline)==563,"array_source_slot")
            out["exact_original_563_source_slots_after"]=True
            # Re-prove the additional 20 exact original source PPtrs and UVs
            # after the metadata intervention; Material bytes stayed exact.
            if extra:
                e=extra[0];p2=e["pointer"];_,tr=old.category(p2,ptr,guid)
                need(tr is not None and source_exact(a.project,src,mats,tr,p2,bad[p2],{}),"source_slot_unproved")
                out["inline_20_source_slots_after"]=True
            ok,result=guard(a.project);out["full_b46_after_pass"]=ok
            if ok:
                out.update(full_b46_material_files=result["material_files"],full_b46_texture_slots=result["texture_slots"],
                           full_b46_resolved_texture_refs=result["resolved_local_texture_refs"])
            else:out["full_b46_after_failure"]=result
            need(ok and not after_bad and len(candidates)==5 and len(extra)==1
                 and after_counts["accepted"]==2121 and after_counts["slots"]==4263,"guard_after")
            if on_admitted is not None:on_admitted(a,out,src,w,tx,tex,candidates,ix)
        finally:
            for rel in reversed(installed):
                path,backup,new=changes[rel];four.replace_exact(path,backup)
            need(inventory.inventory(a.project)==before,"repair_rollback")
            out["exact_export_rollback"]=True
        need(large.stage_inventory(a,src)==p["source_stage"],"source_inventory")
        out["source_bytes_reverified"]=True
    out.update(status=PASS,phase="complete",full_export_meta_repair_verified=True)

def main():
    p=argparse.ArgumentParser()
    for name in ("original","manifest","project","w1","b02","plan","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",full_export_meta_repair_verified=False,
             full_b46_after_pass=False,exact_export_rollback=False,source_lower_mips_in_export_verified=False,
             production=False,unity_executed=False,android_device=False,XAPK=False,
             original_game_runtime_verified=False,original_payload_exported=False,
             original_identifiers_exported=False,guard_relaxed=False)
    try:
        with (a.out.parent/"wm01-whole-meta-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            verify(a,out)
    except Exception as exc:
        out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_INLINE_META_REPAIR "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
