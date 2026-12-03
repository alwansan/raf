"""WM01: authenticated LARGE provider intervention in a disposable export.

A/B exporter traces are joined by original source keys and property names,
never by generated cross-export GUIDs. No production writes or Unity/player
claims. Publish aggregate counts only; plan/trace/logs remain private.
"""
import argparse
import contextlib
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_rank2_b46_missing_guid import census
from tools.gt_top_resource_closure import probe, prestage, texture_observation
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_engine_cohort_payload import mip_census as mip
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_zip2_payloads as zip2
from scripts import verify_exported_material_texture_links as registry

RECEIPT=Path("clients/WHITE_MESH/actual-47178747622.json")
MAX_TARGETS=64
MAX_BATCH_BYTES=128*1024**2
MAX_TOP_PIXELS=64*1024**2
MAX_LARGE_PROVIDER=1024**3
MAX_COHORT_TARGETS=283
MAX_COHORT_BYTES=2*1024**3
MAX_COHORT_TOP_PIXELS=1024**3
FAILED_RECEIPT=Path("clients/WHITE_MESH/actual-47180700388.json")
BASE="OBSERVED_B46_MISSING_SOURCE_PROVENANCE"
PRE="OBSERVED_WM01_LARGE_PROVIDER_ACQUIRED"
PASS="OBSERVED_WM01_LARGE_PROVIDER_EXPORT_REPAIR"
SAFE={"historical_receipt","zip2_head","baseline_population","baseline_guard","slot_trace",
      "source_slot_identity","duplicate_source_slot","missing_target_population","candidate_source_partition",
      "candidate_group_not_admitted","provider_pin","provider_local_drift","source_stage_changed",
      "capture_extent","source_chain","control_not_found","private_plan","control_drift",
      "selected_trace","selected_slot","selected_target","missing_delta","pixel_parity","source_stage_budget",
      "large_provider_history","large_provider_scope","large_cohort_extent","large_cohort_batch","batch_partition"}

def need(ok,code):
    if not ok: raise ValueError(code)

def history():
    r=json.loads(RECEIPT.read_text())
    q=r["actual"];p=r["independent_partition"]
    need(r["run"]==47178747622 and r["job"]==144511781068
         and r["head"]=="8529b32d57d685bf26dfa14ef6f4c9606d2b2a4b"
         and r["conclusion"]=="success" and r["cleanup_success"] is True
         and q["status"]==BASE and q["exact_source_linked_texture2d_candidates"]==283
         and q["baseline"]["missing_slots"]==563 and q["baseline"]["missing_distinct_guids"]==287
         and p["counts"]==q["candidate_rejection_first_failure_counts"]
         and p["counts"]["stream_local_availability"]==p["unavailable"]==283
         and sum(p["counts"].values())==283 and p["eligible"]==p["authenticated"]==0,
         "historical_receipt")
    old.history()
    h=json.loads(FAILED_RECEIPT.read_text()); q=h["prepare"]
    need(h["run"]==47180700388 and h["job"]==144518835977
         and h["head"]=="bfd24add56daac3358e91da8c6bdc19d8514c973"
         and h["conclusion"]=="failure" and h["export_A_completed"] is True
         and h["export_B_executed"] is False and h["cleanup_success"] is True
         and q["failure_reason"]=="candidate_group_not_admitted"
         and q["missing_provider_groups"]==1 and q["provider_cap_eligible_groups"]==0
         and q["exact_missing_texture2d_sources"]==283
         and q["full_cohort_admissible_groups"]==0 and q["baseline_missing_slots"]==563
         and h["additive_transaction_controls"]["tests_passed"]==8
         and h["additive_transaction_controls"]["conclusion"]=="success",
         "large_provider_history")
    return r

def indexes(a):
    w=old.load(a.w1); b=old.load(a.b02)
    ptr,guid,mats=old.trace_indexes(w,b)
    return w,ptr,guid,mats

def missing_slots(project,src,ptr,guid,mats):
    rows=census.census(project,set())
    slots=Counter();targets=defaultdict(set);cache={}
    for (rel,di,si,fid,g,k),n in sorted(rows.items()):
        p=(fid,g,k);label,r=old.category(p,ptr,guid)
        need(r is not None and r["exportable"] and n==1,"slot_trace")
        if rel not in cache:cache[rel]=old.material_slots(project,rel)
        doc=cache[rel][di]
        need(old.prove_slot(src,mats,doc,si,r,p),"source_slot_identity")
        m=old.row_source(mats[(doc[0],doc[1])][0])
        target=(r["class_id"],*old.row_source(r))
        key=(*m,doc[2][si][0],*target)
        need(key not in slots,"duplicate_source_slot")
        slots[key]=n;targets[target].add(p)
    need(sum(slots.values())==sum(rows.values()),"missing_target_population")
    return rows,slots,targets

def batches(rows):
    """Deterministic whole-cohort partition; original per-batch bounds remain."""
    need(0<len(rows)<=MAX_COHORT_TARGETS,"large_cohort_extent")
    need(len({tuple(r["key"]) for r in rows})==len(rows),"batch_partition")
    need(all(r["valid"] and type(r["n"]) is int and 0<r["n"]<=old.MAX_PAYLOAD
             and type(r["pixels"]) is int and 0<r["pixels"]<=pixels.MAX_PIXELS
             and type(r["offset"]) is int and r["offset"]>=0
             and r["offset"]+r["n"]<=r["provider_bytes"] for r in rows),"large_cohort_extent")
    need(sum(r["n"] for r in rows)<=MAX_COHORT_BYTES
         and sum(r["pixels"] for r in rows)<=MAX_COHORT_TOP_PIXELS,"large_cohort_extent")
    result=[];batch=[];byte_count=0;pixel_count=0
    for r in sorted(rows,key=lambda v:(v["offset"],tuple(v["key"]))):
        if batch and (len(batch)>=MAX_TARGETS or byte_count+r["n"]>MAX_BATCH_BYTES
                      or pixel_count+r["pixels"]>MAX_TOP_PIXELS):
            result.append(batch);batch=[];byte_count=pixel_count=0
        need(r["n"]<=MAX_BATCH_BYTES and r["pixels"]<=MAX_TOP_PIXELS,"large_cohort_batch")
        batch.append(r);byte_count+=r["n"];pixel_count+=r["pixels"]
    if batch:result.append(batch)
    need(sum(map(len,result))==len(rows),"batch_partition")
    return result

def choose(groups):
    need(len(groups)==1,"large_provider_scope")
    name,rows=next(iter(groups.items()))
    need(len(rows)==MAX_COHORT_TARGETS,"large_provider_scope")
    size=rows[0]["provider_bytes"]
    need(type(size) is int and old.MAX_PROVIDER<size<=MAX_LARGE_PROVIDER
         and all(r["provider_bytes"]==size for r in rows),"large_provider_scope")
    batches(rows)
    return name

def descriptor_groups(a,src,targets,slots):
    groups=defaultdict(list);pins=pixels.authenticated_provider_pins(a.manifest)
    for target in sorted(targets):
        if target[0]!=28:continue
        obj=src.obj(target[1:],"Texture2D");tree=obj.read_typetree(check_read=False)
        tex,name=closure.source_adapter(tree,obj)
        n=tree.get("m_CompleteImageSize")
        need(name is not None and type(n) is int and 0<n<=old.MAX_PAYLOAD
             and tex.m_TextureDimension==2 and tex.m_ImageCount==1
             and tree.get("m_MipsStripped",0) in (0,None),"candidate_source_partition")
        layout=mip.layout(tex.m_Width,tex.m_Height,tex.m_MipCount,tex.m_TextureFormat)
        need(sum(x[3] for x in layout)==n,"candidate_source_partition")
        rec=src.records.get(prestage.exact_rel(name))
        need(rec is not None and pins.get(name)==(rec[1],rec[2]),"provider_pin")
        p=a.original/"Raft_Data"/name
        need(not p.exists() and not p.is_symlink(),"provider_local_drift")
        count=sum(v for k,v in slots.items() if k[3:]==target)
        valid=(not tex.image_data and tex.m_StreamData.size==n
               and tex.m_StreamData.offset+n<=rec[1]
               and 0<tex.m_Width*tex.m_Height<=pixels.MAX_PIXELS
               and all(p[0]==2800000 and p[2] in (2,3) for p in targets[target]))
        groups[name].append(dict(key=target,n=n,offset=tex.m_StreamData.offset,
             pixels=tex.m_Width*tex.m_Height,provider_bytes=rec[1],slots=count,valid=valid))
    return groups,pins

def stage_inventory(a,src):
    root=a.original/"Raft_Data"
    result={}
    for p in sorted(root.iterdir()):
        need(p.is_file() and not p.is_symlink(),"source_stage_changed")
        rec=src.records.get(prestage.exact_rel(p.name))
        need(rec is not None and zip2.fingerprint(p)==(rec[1],rec[2]),"source_stage_changed")
        result[p.name]=[rec[1],rec[2]]
    return result

def control(a,w,missing):
    rows=[r for r in w["objects"] if r["class_id"]==28 and r["exportable"]]
    rows=[r for r in rows if old.row_pointer(r)[0]==2800000 and old.row_pointer(r)[2] in (2,3)
          and old.row_pointer(r) not in missing]
    idx=probe.file_index(a.project,{old.row_pointer(r)[1] for r in rows})
    for r in sorted(rows,key=lambda r:(old.row_source(r),old.row_pointer(r))):
        p=old.row_pointer(r)
        if p[1] not in idx:continue
        path,meta=idx[p[1]]
        if path.suffix.lower()==".png" and registry.is_texture(path,meta,p[0]):
            raw=pixels.bounded_snapshot(path,pixels.MAX_PAYLOAD)
            return dict(key=list(old.row_source(r)),png_sha=sha256(raw).hexdigest())
    raise ValueError("control_not_found")

def capture(a,src,name,pin,rows):
    raw=mip.capture(a.original/"Raft_Data"/name,tuple(pin),
                    [(i,r["offset"],r["n"]) for i,r in enumerate(rows)])
    results=[]
    for i,r in enumerate(rows):
        obj=src.obj(tuple(r["key"])[1:],"Texture2D")
        tree=obj.read_typetree(check_read=False);tex,s=closure.source_adapter(tree,obj)
        data=bytes(raw[i]);need(s==name and len(data)==r["n"],"capture_extent")
        obs=closure.source_mip_observation(tree,data)
        need(obs["status"]=="OBSERVED_BC_CHAIN" and obs["decoded_lower_mips"]==tex.m_MipCount-1,"source_chain")
        image=pixels.decode_payload(tex,data)
        need(image.size==(tex.m_Width,tex.m_Height),"source_chain")
        results.append((sha256(data).hexdigest(),obs["mips"],image,tree))
    return results

def prepare(a,out):
    hist=history()
    need(subprocess.check_output(["git","-C",str(a.manifest.parent),"rev-parse","HEAD"],text=True).strip()==old.ZIP2_SHA,"zip2_head")
    src=probe.Source(a);w,ptr,guid,mats=indexes(a)
    out["phase"]="exact_baseline_source_slots"
    rows,slots,targets=missing_slots(a.project,src,ptr,guid,mats)
    need(census.summary(rows,set())==hist["actual"]["baseline"],"baseline_population")
    try:registry.audit(a.project)
    except registry.GuardError as e:need(str(e)=="missing_texture_guid","baseline_guard")
    else:raise ValueError("baseline_guard")
    groups,pins=descriptor_groups(a,src,targets,slots)
    need(sum(len(v) for v in groups.values())==283,"candidate_source_partition")
    out.update(baseline_missing_targets=287,baseline_missing_slots=563,
               exact_missing_texture2d_sources=283,missing_provider_groups=len(groups),
               original_provider_cap_eligible_groups=sum(0<v[0]["provider_bytes"]<=old.MAX_PROVIDER for v in groups.values()),
               valid_range_targets=sum(r["valid"] for v in groups.values() for r in v),
               observed_provider_size_bytes=[v[0]["provider_bytes"] for v in groups.values()])
    name=choose(groups)
    need(name is not None,"candidate_group_not_admitted")
    batch=groups[name];selected={tuple(r["key"]) for r in batch}
    expected_removed=Counter({k:v for k,v in slots.items() if k[3:] in selected})
    need(sum(expected_removed.values())==sum(r["slots"] for r in batch),"candidate_source_partition")
    control_row=control(a,w,{p for x in targets.values() for p in x})
    before=stage_inventory(a,src)
    need(sum(v[0] for v in before.values())+pins[name][0]<=6*1024**3,"source_stage_budget")
    out.update(phase="one_exact_provider_acquisition",selected_targets=len(batch),
               selected_slots=sum(expected_removed.values()),selected_provider_bytes=pins[name][0],
               selected_payload_bytes=sum(r["n"] for r in batch))
    acq=prestage.Source(a);acq.acquire(name)
    need(acq.total==pins[name][0] and len(acq.staged)==1,"provider_pin")
    after=stage_inventory(a,src)
    need(after==dict(before,**{name:list(pins[name])}),"source_stage_changed")
    out["phase"]="authenticated_source_chain_capture"
    partitions=batches(batch);authenticated=0;source_mips=0
    for group in partitions:
        measured=capture(a,src,name,pins[name],group)
        for r,v in zip(group,measured,strict=True):r["digest"]=v[0];source_mips+=v[1];v[2].close()
        authenticated+=len(measured)
        del measured
        out.update(source_payloads_authenticated=authenticated,source_mips_observed=source_mips)
    need(authenticated==MAX_COHORT_TARGETS,"batch_partition")
    plan=dict(schema=1,provider=name,pin=list(pins[name]),batch=batch,
              baseline=[list(k)+[v] for k,v in sorted(slots.items())],
              source_stage=after,control=control_row)
    with a.plan.open("x") as f:json.dump(plan,f,sort_keys=True)
    out.update(status=PRE,phase="complete",source_payloads_authenticated=authenticated,
               source_mips_observed=source_mips,capture_batches=len(partitions),
               max_batch_targets=max(map(len,partitions)),max_batch_payload_bytes=max(sum(r["n"] for r in g) for g in partitions),
               max_batch_top_pixels=max(sum(r["pixels"] for r in g) for g in partitions),single_provider_added=True,
               preexisting_source_bytes_exact=True)

def verify(a,out):
    history()
    plan=json.loads(a.plan.read_text());need(plan["schema"]==1,"private_plan")
    src=probe.Source(a);w,ptr,guid,mats=indexes(a)
    need(stage_inventory(a,src)==plan["source_stage"],"source_stage_changed")
    baseline=Counter({tuple(r[:-1]):r[-1] for r in plan["baseline"]})
    chosen={tuple(r["key"]) for r in plan["batch"]}
    expected_removed=Counter({k:v for k,v in baseline.items() if k[3:] in chosen})
    out.update(phase="compare_missing_source_slots",selected_targets=len(chosen),
               expected_removed_slots=sum(expected_removed.values()))
    rows,missing,targets=missing_slots(a.project,src,ptr,guid,mats)
    restored=baseline-missing;new=missing-baseline
    out.update(remaining_missing_slots=sum(missing.values()),remaining_missing_targets=len({p for v in targets.values() for p in v}),
               restored_slots=sum(restored.values()),new_missing_slots=sum(new.values()),
               selected_still_missing_slots=sum((missing & expected_removed).values()),
               unexpected_restored_slots=sum((restored-expected_removed).values()),
               exact_expected_delta=missing==baseline-expected_removed)
    # Use same original identity keys, not generated cross-export GUIDs.
    tex_by_source=defaultdict(list);mat_by_source=defaultdict(list)
    for r in w["objects"]:
        if r["exportable"]:
            if r["class_id"]==28:tex_by_source[(28,*old.row_source(r))].append(r)
            if r["class_id"]==21:mat_by_source[old.row_source(r)].append(r)
    ctl=(28,*plan["control"]["key"])
    required_mats={k[:2] for k in expected_removed}
    need(all(len(tex_by_source[k])==1 for k in chosen|{ctl})
         and all(len(mat_by_source[k])==1 for k in required_mats),"selected_trace")
    tx={k:tex_by_source[k][0] for k in chosen|{ctl}}
    mt={k:mat_by_source[k][0] for k in required_mats}
    ix=probe.file_index(a.project,{old.row_pointer(r)[1] for r in (*tx.values(),*mt.values())})
    cp=old.row_pointer(tx[ctl])
    need(cp[1] in ix,"control_drift")
    cpath,cmeta=ix[cp[1]]
    need(cpath.suffix.lower()==".png" and registry.is_texture(cpath,cmeta,cp[0])
         and sha256(pixels.bounded_snapshot(cpath,pixels.MAX_PAYLOAD)).hexdigest()==plan["control"]["png_sha"],"control_drift")
    out["unaffected_existing_png_bytes_exact"]=True
    partitions=batches(plan["batch"])
    need(len(chosen)==MAX_COHORT_TARGETS and old.MAX_PROVIDER<plan["pin"][0]<=MAX_LARGE_PROVIDER,"large_provider_scope")
    out["phase"]="verify_exported_target_and_pixels"
    typed=0;raw_exact=0;normal_exact=0;coordinates=0;pixel_fail=0;authenticated=0
    for group in partitions:
        measured=capture(a,src,plan["provider"],plan["pin"],group)
        need(all(r["digest"]==v[0] for r,v in zip(group,measured,strict=True)),"source_chain")
        authenticated+=len(measured)
        for r,v in zip(group,measured,strict=True):
            t=tuple(r["key"]);p=old.row_pointer(tx[t])
            if p[1] not in ix or p[0]!=2800000 or p[2] not in (2,3):
                pixel_fail+=1;continue
            path,meta=ix[p[1]]
            if path.suffix.lower()!=".png" or not registry.is_texture(path,meta,p[0]):
                pixel_fail+=1;continue
            typed+=1
            exported=pixels.read_export_png(path);cmp=pixels.compare_pixels(v[2],exported)
            semantic=texture_observation.semantic_observation(v[3],v[2],exported,cmp)
            coordinates+=cmp["pixel_coordinates_compared"]
            if semantic["status"]=="RAW_MATCH":raw_exact+=1
            elif semantic["status"]=="SOURCE_DECLARED_UNPACK_MATCH":normal_exact+=1
            else:pixel_fail+=1
        for v in measured:v[2].close()
        del measured
        out.update(authenticated_source_recheck=authenticated,typed_png_targets=typed,
                   raw_rgba_exact_targets=raw_exact,source_declared_normal_exact_targets=normal_exact,
                   coordinate_comparisons=coordinates,pixel_or_target_failures=pixel_fail)
    out.update(typed_png_targets=typed,raw_rgba_exact_targets=raw_exact,
               source_declared_normal_exact_targets=normal_exact,coordinate_comparisons=coordinates,
               pixel_or_target_failures=pixel_fail,authenticated_source_recheck=authenticated,capture_batches=len(partitions))
    # Every originally affected Material property in B must independently
    # prove the same original source target and UV, not just have a GUID.
    proved=0;cache={}
    for k,n in sorted(expected_removed.items()):
        r=mt[k[:2]];mp=old.row_pointer(r);tp=old.row_pointer(tx[k[3:]])
        if mp[1] not in ix:continue
        path=ix[mp[1]][0]
        if path not in cache:cache[path]=old.material_slots(a.project,path.relative_to(a.project))
        docs=[d for d in cache[path] if d[:2]==mp[:2]]
        if len(docs)!=1:continue
        doc=docs[0];positions=[i for i,(prop,v) in enumerate(doc[2]) if prop==k[2]]
        if len(positions)==1 and old.prove_slot(src,mats,doc,positions[0],tx[k[3:]],tp):proved+=n
    out["exact_restored_material_source_slots"]=proved
    need(stage_inventory(a,src)==plan["source_stage"],"source_stage_changed")
    out["source_bytes_reverified"]=True
    need(missing==baseline-expected_removed,"missing_delta")
    need(proved==sum(expected_removed.values()),"selected_slot")
    need(authenticated==typed==raw_exact+normal_exact==len(chosen) and pixel_fail==0,"pixel_parity")
    out.update(status=PASS,phase="complete",source_provider_export_repair=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("prepare","verify"))
    for name in ("original","manifest","project","w1","b02","plan","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",source_provider_export_repair=False,
             production=False,unity_executed=False,android_device=False,XAPK=False,
             original_game_runtime_verified=False,original_payload_exported=False,
             original_identifiers_exported=False,full_b46_pass_asserted=False,
             guard_relaxed=False)
    try:
        with (a.out.parent/("wm01-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (prepare if a.mode=="prepare" else verify)(a,out)
    except Exception as exc:
        out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_LARGE_PROVIDER_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="prepare" else PASS) else 2

if __name__=="__main__":raise SystemExit(main())
