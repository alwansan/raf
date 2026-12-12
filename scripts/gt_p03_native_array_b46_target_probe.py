#!/usr/bin/env python3
"""Diagnostic only: exact source-bound native class187 target admission.

Do not modify B46, install a replacement guard, or claim full-project audit.
Only compare genuine same-instance targets of the previously proved 28 slots.
"""
import argparse,contextlib,hashlib,json,re,tempfile
from collections import Counter
from pathlib import Path
from scripts import verify_exported_material_texture_links as reg
from scripts import gt_verify_original_native_array_export_v2 as native
from scripts import gt_p03_private_unity_array_probe as prior
from scripts import gt_bc3_array_layout as bc
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts import gt_zip2_payloads as zip2
from scripts.b05_verify_material_texenv_bindings import exported_texenvs,_slot

def need(ok,reason):
    if not ok:raise ValueError(reason)
def legacy(path,meta):
    try:return "accepted" if reg.is_texture(path,meta,18700000) else "rejected_reference"
    except reg.GuardError as e:return str(e)
def candidate(path,meta,fid,guid,row,raw):
    # Source identity and range are authenticated by the caller's exact replay.
    # No generic oversized target allowance; bound by exact BC3 extent.
    need(path.suffix.lower()==".asset" and fid==18700000,"array_target_kind")
    mg,folder=reg.meta_identity(meta)
    need(not folder and mg==guid and guid not in reg.RESERVED_META_GUIDS,"array_target_guid")
    importers=re.findall(r"(?m)^([A-Za-z][A-Za-z0-9]*Importer):[ \t]*$",meta)
    mainids=re.findall(r"(?m)^[ \t]*mainObjectFileID[ \t]*:[^\n]*$",meta)
    need(importers==["NativeFormatImporter"] and len(mainids)==1 and
         re.fullmatch(r"  mainObjectFileID:[ \t]*18700000[ \t]*",mainids[0]) is not None,"array_target_importer")
    expected=bc.array_payload_bytes(row["width"],row["height"],row["depth"],row["source_mipmap_count"],row["source_format_enum"])
    need(type(raw) is bytes and 0<expected==len(raw)==row["payload_bytes"]<=72702656 and
         hashlib.sha256(raw).hexdigest()==row["sha256"],"array_target_source_payload")
    snapshot=pixels.bounded_snapshot(path,2*expected+1024**2)
    text=snapshot.decode("utf-8-sig").replace("\r\n","\n")
    marks=list(reg.SERIALIZED_MARKER.finditer(text))
    need(len(marks)==1 and marks[0].group()=="--- !u!187 &18700000" and
         text[:marks[0].start()]=="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n","array_target_document")
    need(reg.serialized_texture_document(text,fid),"array_target_root")
    native.native_payload(text,row,raw)
    return len(snapshot),hashlib.sha256(snapshot).hexdigest()

def run(a,out):
    prior.prior(a)
    project=a.work/"project/ExportedProject"
    pairs=list(prior.exact_pairs(a))
    guids={c["guid"] for c,s,raw in pairs}
    need(len(pairs)==len(guids)==9,"array_target_scope")
    paths=native.target_index(project,guids)
    consumers=Counter()
    for slots in exported_texenvs(project).values():
        for v in slots.values():
            ptr,_=_slot(v)
            if len(ptr)==3 and ptr[1] in guids:
                need(ptr[0]==18700000 and ptr[2]==2,"array_target_pointer")
                consumers[ptr[1]]+=1
    need(set(consumers)==guids and sum(consumers.values())==28,"array_target_slots")
    old=Counter();oldslots=Counter();new=Counter();newslots=Counter();sizes=Counter();bytes_by_storage=Counter()
    for c,row,raw in pairs:
        g=c["guid"];p=paths[g];mp=p.with_name(p.name+".meta")
        before=zip2.fingerprint(p);mb=zip2.fingerprint(mp)
        meta=reg.read(mp)
        result=legacy(p,meta)
        need(result in ("accepted","rejected_reference","oversized_asset","large_native_texture2d_document"),"array_target_legacy_reason")
        old[result]+=1;oldslots[result]+=consumers[g]
        try:
            size,digest=candidate(p,meta,18700000,g,row,raw)
            need((size,digest)==before,"array_target_same_read")
            outcome="accepted_exact_source"
        except (ValueError,UnicodeError) as e:
            reason=str(e)
            outcome=reason if re.fullmatch(r"(?:array_target_[a-z_]+|native_[a-z_]+|pixel_input_[a-z_]+)",reason) else "candidate_private_rejection"
        new[outcome]+=1;newslots[outcome]+=consumers[g]
        sizes["above_generic_limit" if before[0]>reg.TEXT_LIMIT else "within_generic_limit"]+=1
        bytes_by_storage[row["storage"]]+=len(raw)
        need(zip2.fingerprint(p)==before and zip2.fingerprint(mp)==mb,"array_target_mutated")
    need(sum(old.values())==sum(new.values())==9 and sum(oldslots.values())==sum(newslots.values())==28,"array_target_partition")
    need(bytes_by_storage=={"stream":69906400,"inline":2796256},"array_target_source_extent")
    out.update(status="OBSERVED_P03_NATIVE_B46_TARGET_DIAGNOSTIC",phase="complete",
        source_arrays=9,source_slots=28,source_bytes=72702656,prior_native_export_exact=True,
        legacy_target_outcomes=dict(old),legacy_slot_outcomes=dict(oldslots),candidate_target_outcomes=dict(new),
        candidate_slot_outcomes=dict(newslots),yaml_size_partition=dict(sizes),
        candidate_all_source_targets_accepted=new["accepted_exact_source"]==9,all_native_assets_and_metas_unchanged=True,
        generic_read_limit_unchanged=reg.TEXT_LIMIT==4*1024**2,full_b46_audit_executed=False,
        original_guard_modified=False,original_payloads_published=False,original_identifiers_published=False,
        unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    # Source-free fixture >4 MiB from exact BC3 geometry; do not use game data.
    raw=b"\x12"*bc.array_payload_bytes(1024,1024,2,11,100)
    row=dict(width=1024,height=1024,depth=2,source_mipmap_count=11,source_format_enum=100,
        payload_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        sampler=dict(m_FilterMode=1,m_Aniso=2,m_MipBias=0.0,m_WrapU=0,m_WrapV=1,m_WrapW=2))
    guid="a"*32
    meta="fileFormatVersion: 2\nguid: "+guid+"\nNativeFormatImporter:\n  mainObjectFileID: 18700000\n"
    text="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!187 &18700000\nTexture2DArray:\n  m_Width: 1024\n  m_Height: 1024\n  m_Depth: 2\n  m_MipCount: 11\n  m_Format: 100\n  m_TextureSettings:\n    m_FilterMode: 1\n    m_Aniso: 2\n    m_MipBias: 0\n    m_WrapU: 0\n    m_WrapV: 1\n    m_WrapW: 2\n  image data: "+str(len(raw))+"\n  _typelessdata: "+raw.hex()+"\n"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"array.asset";p.write_text(text)
        assert p.stat().st_size>reg.TEXT_LIMIT and legacy(p,meta)=="oversized_asset"
        assert candidate(p,meta,18700000,guid,row,raw)==zip2.fingerprint(p)
        cases=[(meta.replace("18700000","2800000"),18700000,guid,row,raw),
               (meta.replace("NativeFormatImporter","TextureImporter"),18700000,guid,row,raw),
               (meta,2800000,guid,row,raw),(meta,18700000,"b"*32,row,raw),
               (meta,18700000,guid,dict(row,sha256="0"*64),raw),
               (meta,18700000,guid,row,raw[:-1])]
        for args in cases:
            try:candidate(p,*args)
            except ValueError:pass
            else:raise AssertionError("invalid source-bound target admitted")
        for bad in (text.replace("!u!187","!u!28"),text+"Other:\n",
                    text+"--- !u!187 &42\nTexture2DArray:\n",
                    text.replace("m_Depth: 2","m_Depth: 3"),
                    text.replace("m_WrapV: 1","m_WrapV: 2"),
                    text.replace("_typelessdata: 12","_typelessdata: 13",1)):
            p.write_text(bad)
            try:candidate(p,meta,18700000,guid,row,raw)
            except ValueError:pass
            else:raise AssertionError("invalid array YAML admitted")
    print("GT_P03_NATIVE_B46_TARGET_CONTROLS_PASS=14")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    p.add_argument("--work",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission")
    try:
        need(a.work.is_absolute() and a.out.is_absolute() and not a.out.is_relative_to(a.work),"array_target_output")
        with (a.out.parent/"gt-p03-b46-targets-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if re.fullmatch(r"array_target_[a-z_]+",str(e)) else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_NATIVE_B46_TARGETS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
