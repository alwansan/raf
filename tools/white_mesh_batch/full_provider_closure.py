"""WM01 exact extra-four source closure and unchanged full B46 admission.

Prior real run already proved all 283 class28 top-mip pixels and 559 source
slots. This run reproduces the one-provider intervention, focuses on the four
other texture objects, verifies every original source property/physical target
again, and runs the *unmodified* full B46 audit. No Unity or Android claims.
"""
import argparse
import contextlib
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from tools.white_mesh_batch import large_provider_reexport as large
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_rank2_b46_missing_guid import census
from tools.gt_top_resource_closure import probe,prestage,texture_observation
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import verify_exported_material_texture_links as registry
from scripts import gt_compare_original_bc3_to_flipbook_pixels as arrays
from scripts.gt_bc3_array_layout import array_payload_bytes
from PIL import Image

RECEIPT=Path("clients/WHITE_MESH/actual-47182246063.json")
PROVIDER_BYTES=388054288
PRE="OBSERVED_WM01_EXACT_PROVIDER_RESTAGED"
PASS="OBSERVED_WM01_FULL_B46_SOURCE_REFERENCE_CLOSURE"
MAX_OTHER_PAYLOAD=128*1024**2
SAFE=set(large.SAFE)|{"actual_receipt","source_population","exact_provider_pin","missing_baseline",
    "non28_partition","full_missing_delta","source_slot_closure","physical_target_closure",
    "b46_full_guard","source_inventory","other_source_shape"}

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    large.history()
    r=json.loads(RECEIPT.read_text());a=r["prepare"];b=r["verify"]
    need(r["run"]==47182246063 and r["job"]==144524407930
         and r["head"]=="8ac2af30a406c5856e75be8edadc223e0df4cc30"
         and r["conclusion"]=="failure" and r["export_A_completed"] is True
         and r["export_B_completed"] is True and r["cleanup_success"] is True
         and a["selected_provider_bytes"]==PROVIDER_BYTES
         and a["source_payloads_authenticated"]==a["valid_range_targets"]==283
         and a["source_mips_observed"]==3018 and a["selected_slots"]==559
         and b["authenticated_source_recheck"]==b["typed_png_targets"]==283
         and b["raw_rgba_exact_targets"]==230 and b["source_declared_normal_exact_targets"]==53
         and b["exact_restored_material_source_slots"]==559
         and b["coordinate_comparisons"]==291377152 and b["pixel_or_target_failures"]==0
         and b["restored_slots"]==563 and b["unexpected_restored_slots"]==4
         and b["remaining_missing_slots"]==b["new_missing_slots"]==0
         and b["unaffected_existing_png_bytes_exact"] is True
         and b["source_bytes_reverified"] is True and b["failure_reason"]=="missing_delta",
         "actual_receipt")
    return r

def partition(slots,targets):
    other={k for k in targets if k[0]!=28}
    tex={k for k in targets if k[0]==28}
    need(len(tex)==283 and len(other)==4 and len(targets)==287
         and sum(slots.values())==563,"source_population")
    need(sum(n for k,n in slots.items() if k[3:] in tex)==559
         and sum(n for k,n in slots.items() if k[3:] in other)==4
         and all(k[0] in registry.CLASSES-{28} for k in other),"non28_partition")
    return tex,other

def other_descriptor(a,src,key):
    obj=src.obj(key[1:],registry.TEXTURE_ROOTS[key[0]])
    t=obj.read_typetree(check_read=False)
    sd=t.get("m_StreamData")
    raw=t.get("image data",t.get("m_ImageData",b""))
    need(isinstance(raw,(bytes,bytearray,list,tuple)),"other_source_shape")
    inline=len(raw)
    if sd is None:return t,None,inline
    need(type(sd) is dict,"other_source_shape")
    name=prestage.stream_name(sd.get("path"),sd.get("offset"),sd.get("size"))
    if name:
        rec=src.records.get(prestage.exact_rel(name))
        need(rec is not None and not inline and sd["offset"]+sd["size"]<=rec[1],"other_source_shape")
    return t,name,inline

def prepare(a,out):
    hist=history()
    need(subprocess.check_output(["git","-C",str(a.manifest.parent),"rev-parse","HEAD"],text=True).strip()==old.ZIP2_SHA,"zip2_head")
    src=probe.Source(a);w,ptr,guid,mats=large.indexes(a)
    rows,slots,targets=large.missing_slots(a.project,src,ptr,guid,mats)
    need(census.summary(rows,set())==dict(missing_distinct_guids=287,missing_distinct_typed_targets=287,
         missing_material_files=172,missing_slots=563,missing_selected_slots=0,missing_outside_selected_slots=563),"missing_baseline")
    tex,other=partition(slots,targets)
    groups,pins=large.descriptor_groups(a,src,targets,slots)
    name=large.choose(groups)
    need(pins[name][0]==PROVIDER_BYTES and {tuple(r["key"]) for r in groups[name]}==tex
         and sum(r["n"] for r in groups[name])==hist["prepare"]["selected_payload_bytes"],"exact_provider_pin")
    classes=Counter();same_provider=0;other_stream=0;inline=0;empty=0;unknown=0
    for k in sorted(other):
        classes[str(k[0])]+=1
        try:
            t,s,n=other_descriptor(a,src,k)
            if s==name:same_provider+=1
            elif s is not None:other_stream+=1
            elif n:inline+=1
            else:empty+=1
        except Exception:unknown+=1
    out.update(phase="restage_provider",original_class28_targets=283,
               original_non28_targets=4,non28_class_counts=dict(classes),
               non28_same_provider=same_provider,non28_other_provider=other_stream,
               non28_inline=inline,non28_no_stream_or_inline=empty,non28_descriptor_unproved=unknown)
    ctl=large.control(a,w,{p for x in targets.values() for p in x})
    before=large.stage_inventory(a,src)
    need(sum(v[0] for v in before.values())+PROVIDER_BYTES<=6*1024**3,"source_stage_budget")
    acq=prestage.Source(a);acq.acquire(name)
    need(acq.total==PROVIDER_BYTES and len(acq.staged)==1,"exact_provider_pin")
    after=large.stage_inventory(a,src)
    need(after==dict(before,**{name:list(pins[name])}),"source_inventory")
    plan=dict(schema=1,provider=name,pin=list(pins[name]),source_stage=after,control=ctl,
              baseline=[list(k)+[n] for k,n in sorted(slots.items())],
              targets=[list(k) for k in sorted(targets)])
    with a.plan.open("x") as f:json.dump(plan,f,sort_keys=True)
    out.update(status=PRE,phase="complete",single_provider_added=True,
               source_provider_bytes=PROVIDER_BYTES,preexisting_source_bytes_exact=True,
               source_class28_pixel_proof_reused_run=47182246063)

def unique_export(w,targets,material_keys):
    tx=defaultdict(list);mt=defaultdict(list)
    for r in w["objects"]:
        if not r["exportable"]:continue
        k=(r["class_id"],*old.row_source(r))
        if k in targets:tx[k].append(r)
        if r["class_id"]==21 and k[1:] in material_keys:mt[k[1:]].append(r)
    need(set(tx)==targets and set(mt)==material_keys and all(len(v)==1 for v in (*tx.values(),*mt.values())),
         "selected_trace")
    return {k:v[0] for k,v in tx.items()},{k:v[0] for k,v in mt.items()}

def type_exact(path,meta,cls,fid,kind):
    if kind not in (2,3):return False
    if not registry.is_texture(path,meta,fid):return False
    if path.suffix.lower() in registry.IMAGES:
        return (cls,fid) in ((28,2800000),(187,18700000))
    if path.suffix.lower() not in (".asset",".cubemap",".rendertexture"):return False
    try:probe.document(path,fid,cls)
    except Exception:return False
    return True

def original_bytes(a,src,key):
    t,name,n=other_descriptor(a,src,key)
    if name is not None:
        sd=t["m_StreamData"];rec=src.records[prestage.exact_rel(name)]
        need(0<sd["size"]<=MAX_OTHER_PAYLOAD,"other_source_shape")
        return t,pixels.verified_range(a.original/"Raft_Data"/name,(rec[1],rec[2]),sd["offset"],sd["size"])
    need(n<=MAX_OTHER_PAYLOAD,"other_source_shape")
    return t,bytes(t.get("image data",t.get("m_ImageData",b"")))

def compare_other(a,src,k,path,meta,fid,kind):
    # Independent payload proof when the export representation is supported.
    # A typed identity alone is never labelled pixel or raw equality.
    t,raw=original_bytes(a,src,k);cls=k[0]
    if not raw:return "source_empty_unproved"
    if cls==187 and path.suffix.lower()==".png":
        source=texture_observation.array_source(t)
        grid=texture_observation.array_png_observation(source,path,meta,fid,kind)
        if not grid["importer_grid_matches"]:return "array_grid_incomplete"
        w,h,d,m=(source[x] for x in ("width","height","depth","mipcount"))
        if len(raw)!=array_payload_bytes(w,h,d,m,source["format_enum"]):return "array_layout_unproved"
        if w*h*d>64*1024**2:return "array_pixel_budget"
        with Image.open(path) as atlas:
            candidates=[arrays.evaluate(raw,atlas,d,m,w,h,grid["flipbookColumns"],layout,
                                       sample_layers=range(d)) for layout in arrays.LAYOUTS]
        # Require exact whole-layer orientation consistency in at least one
        # candidate; ambiguous layout is separately reported, not claimed.
        exact=[r for r in candidates if r.get("exact_raw_orientation_match",0)==d
               or r.get("exact_vertical_flip_match",0)==d]
        if len(exact)==1:return "array_top_mip_layers_exact"
        return "array_layout_ambiguous" if len(exact)>1 else "array_pixel_mismatch"
    if path.suffix.lower() in (".asset",".cubemap",".rendertexture"):
        body=probe.document(path,fid,cls)
        hexdata=re.findall(r"(?m)^  _typelessdata: ([0-9a-fA-F]+)$",body)
        if len(hexdata)!=1 or len(hexdata[0])>2*MAX_OTHER_PAYLOAD:return "native_payload_unproved"
        if bytes.fromhex(hexdata[0])!=raw:return "native_payload_mismatch"
        # Native fields must also match original where represented.
        fields=("m_Width","m_Height","m_Depth","m_MipCount","m_Format","m_TextureFormat","m_ImageCount")
        compared=0
        for f in fields:
            if f not in t:continue
            hits=re.findall(r"(?m)^  "+f+r": (-?[0-9]+)$",body)
            if len(hits)!=1 or int(hits[0])!=t[f]:return "native_metadata_mismatch"
            compared+=1
        return "native_raw_and_metadata_exact" if compared>=3 else "native_metadata_unproved"
    return "unsupported_content_representation"

def verify(a,out):
    history();p=json.loads(a.plan.read_text())
    src=probe.Source(a);w,ptr,guid,mats=large.indexes(a)
    need(p["schema"]==1 and large.stage_inventory(a,src)==p["source_stage"],"source_inventory")
    baseline=Counter({tuple(r[:-1]):r[-1] for r in p["baseline"]})
    targets={tuple(k) for k in p["targets"]}
    tex,other=partition(baseline,targets)
    out.update(phase="full_b46_registry",previous_283_top_mip_pixel_proof_run=47182246063)
    rows,missing,_=large.missing_slots(a.project,src,ptr,guid,mats)
    out.update(remaining_missing_slots=sum(missing.values()),restored_slots=sum((baseline-missing).values()),
               new_missing_slots=sum((missing-baseline).values()))
    # Run the original whole-export guard even if a later source/type proof
    # fails. This is a separate observation and never changes the registry.
    try:
        b=registry.audit(a.project)
        out.update(full_b46_pass=b["export_texture_guid_target_integrity_verified"] is True,
                   full_b46_material_files=b["material_files"],full_b46_texture_slots=b["texture_slots"],
                   full_b46_resolved_texture_refs=b["resolved_local_texture_refs"])
    except registry.GuardError as exc:
        safe={"missing_texture_guid","reference_target_not_verified_texture","oversized_asset",
              "invalid_external_texture_type","unresolved_local_texture"}
        out.update(full_b46_pass=False,full_b46_failure=str(exc) if str(exc) in safe else "other_guard_rejection")
    ctl=(28,*p["control"]["key"]);tx,mt=unique_export(w,targets|{ctl},{k[:2] for k in baseline})
    ix=probe.file_index(a.project,{old.row_pointer(r)[1] for r in (*tx.values(),*mt.values())})
    cp=old.row_pointer(tx[ctl]);path,meta=ix[cp[1]]
    need(type_exact(path,meta,28,cp[0],cp[2]) and path.suffix.lower()==".png"
         and sha256(pixels.bounded_snapshot(path,pixels.MAX_PAYLOAD)).hexdigest()==p["control"]["png_sha"],"control_drift")
    out["unaffected_existing_png_bytes_exact"]=True
    typed=Counter();content=Counter();classes=Counter();checked=0
    for k in sorted(targets):
        r=tx[k];fid,g,kind=old.row_pointer(r)
        if k in other:classes[str(k[0])]+=1
        if g not in ix:
            if k in other:content["missing_target"]+=1
            continue
        path,meta=ix[g]
        try:ok=type_exact(path,meta,k[0],fid,kind)
        except Exception:ok=False
        if ok:typed[str(k[0])]+=1
        if k in other:
            try:status=compare_other(a,src,k,path,meta,fid,kind)
            except Exception:status="content_unproved"
            content[status]+=1
    out.update(phase="exact_source_slots",typed_class28_targets=typed["28"],
               typed_non28_targets=sum(v for k,v in typed.items() if k!="28"),
               non28_class_counts=dict(classes),non28_content_results=dict(content))
    proved=Counter();cache={}
    for k,n in sorted(baseline.items()):
        r=mt[k[:2]];mp=old.row_pointer(r);tp=old.row_pointer(tx[k[3:]])
        if mp[1] not in ix:continue
        path=ix[mp[1]][0]
        if path not in cache:cache[path]=old.material_slots(a.project,path.relative_to(a.project))
        docs=[d for d in cache[path] if d[:2]==mp[:2]]
        if len(docs)!=1:continue
        doc=docs[0];positions=[i for i,(prop,v) in enumerate(doc[2]) if prop==k[2]]
        if len(positions)==1 and old.prove_slot(src,mats,doc,positions[0],tx[k[3:]],tp):
            proved[str(k[3])]+=n
    out.update(exact_class28_source_slots=proved["28"],
               exact_non28_source_slots=sum(v for k,v in proved.items() if k!="28"),
               non28_content_exact_targets=content["array_top_mip_layers_exact"]+content["native_raw_and_metadata_exact"])
    need(large.stage_inventory(a,src)==p["source_stage"],"source_inventory")
    out["source_bytes_reverified"]=True
    need(not missing,"full_missing_delta")
    need(proved["28"]==559 and sum(proved.values())==563,"source_slot_closure")
    need(typed["28"]==283 and sum(typed.values())==287,"physical_target_closure")
    need(out.get("full_b46_pass") is True,"b46_full_guard")
    out.update(status=PASS,phase="complete",source_reference_closure_verified=True,
               non28_supported_content_proof_complete=out["non28_content_exact_targets"]==4)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("original","manifest","project","w1","b02","plan","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",full_b46_pass=False,
             source_reference_closure_verified=False,non28_supported_content_proof_complete=False,
             production=False,unity_executed=False,android_device=False,XAPK=False,
             original_game_runtime_verified=False,original_payload_exported=False,
             original_identifiers_exported=False,guard_relaxed=False)
    try:
        with (a.out.parent/("wm01-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (prepare if a.mode=="prepare" else verify)(a,out)
    except Exception as exc:
        out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_FULL_CLOSURE_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="prepare" else PASS) else 2

if __name__=="__main__":raise SystemExit(main())
