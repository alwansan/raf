#!/usr/bin/env python3
"""Opt-in split-source P03 bridge; no build, no production workflow invocation.

Original serialized owners and stream provider roots are independently authenticated.
The old whole-tree traversal and original source authority remain byte-identical.
"""
import argparse
import contextlib
import hashlib
import inspect
import json
import os
import re
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_p03_source_bound_b46 as bound
from scripts import gt_p03_full_native_export_audit as full
from scripts import gt_native_array_contract_v2 as v2
from scripts import gt_verify_original_native_array_export_v2 as native
from scripts import gt_p03_private_unity_array_probe as prior
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b05_verify_material_texenv_bindings import exported_texenvs,_slot
from scripts.gt_full_original_export_texenvs import original
from tools.gt_top_engine_cohort_payload import mip_census as mip
from scripts.gt_p03_source_bound_b46 import Authority,make_entry,need

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
FULL=ROOT/"p03-full-native-export-source-bound-b46-actual-49053376202.json"
VERIFY=ROOT/"p03-sampler-archive-verification-20261213.json"
def admission():
    full.admission()
    r=full.read(FULL);v=full.read(VERIFY)
    a=[x for x in v["archives"] if x["artifact"]==16650713632]
    need(len(a)==1 and a[0]["archive_crc_verified"] and a[0]["canonical_receipt_observed_exact"],"split_prior_archive")
    a=a[0]
    need(r["run"]==49053376202 and r["artifact"]==a["artifact"] and r["artifact_api_sha256"]==a["zip_sha256"],"split_prior_identity")
    need(prior.canonical(r["observed"])=="sha256:"+a["members"]["gt-p03-full-native-audit-safe.json"] and prior.canonical(r["source"])=="sha256:"+a["members"]["gt-p03-full-native-input-safe.json"],"split_prior_digest")
    o=r["observed"]
    need(o["full_bound_guard_pass"] and o["authority_arrays"]==9 and o["authority_slots"]==28 and o["authority_bytes"]==72702656 and o["legacy"]=={"passed":False,"reason":"oversized_asset"} and not o["bound_guard"]["ready_for_build"],"split_prior_scope")
def separate(a,b):
    return a!=b and not a.is_relative_to(b) and not b.is_relative_to(a)
def paths(project,source,stream_source,original_settings,checkout,trace,out):
    items=(project,source,stream_source,original_settings,checkout,trace,out)
    need(all(isinstance(p,Path) and p.is_absolute() for p in items),"split_absolute")
    for p in items:zip2.safe(p)
    roots=(project,source,stream_source,checkout)
    need(all(p.is_dir() for p in roots) and all(separate(a,b) for i,a in enumerate(roots) for b in roots[i+1:]),"split_root_overlap")
    need(original_settings.is_file() and original_settings.name=="globalgamemanagers" and trace.is_file() and not out.exists(),"split_file")
    need(all(separate(project,p) for p in (original_settings,trace,out)) and all(separate(out,p) for p in (source,stream_source,checkout,original_settings,trace)),"split_output_overlap")
def stream_path(root,relative):
    need(type(relative) is str and re.fullmatch(r"Raft_Data/[A-Za-z0-9_. -]+\.(?:resS|resource)",relative) is not None,"split_provider_relative")
    leaf=Path(relative).name
    p=root/leaf
    zip2.safe(p);need(p.is_file(),"split_provider_file")
    return p
def settings_pin(path,pins):
    need(zip2.fingerprint(path)==pins["Raft_Data/globalgamemanagers"][1:],"split_settings_pin")
def reverse_proof():
    s=inspect.getsource(real_authority_split).strip()
    edits=(
        ("def real_authority_split(project,source,stream_source,original_settings,zip2_checkout,trace_path):","def real_authority(project,source,zip2_checkout,trace_path):"),
        ("mip.capture(stream_path(stream_source,rel),pins[rel][1:]","mip.capture(source/Path(rel).name,pins[rel][1:]"),
        ("v2.color.original_color_space(original_settings)",'v2.color.original_color_space(source/"globalgamemanagers")'),
    )
    for a,b in edits:
        need(s.count(a)==1,"split_reverse_anchor");s=s.replace(a,b)
    need(s==inspect.getsource(bound.real_authority).strip(),"split_authority_drift")

def real_authority_split(project,source,stream_source,original_settings,zip2_checkout,trace_path):
    # No admission from a user-provided aggregate or GUID allowlist alone.
    pins=zip2.manifest(zip2_checkout)
    native.history()
    desc,inline,requests=native.source_rows(source,pins)
    raw=dict(inline);tokens={k:i for i,k in enumerate(sorted(desc))}
    for rel,keys in sorted(requests.items()):
        captured=mip.capture(stream_path(stream_source,rel),pins[rel][1:],[(tokens[k],desc[k]["offset"],desc[k]["byte_length"]) for k in keys])
        for k in keys:raw[k]=v2.immutable_capture(captured.pop(tokens[k]),desc[k]["byte_length"])
        need(not captured,"bound_capture")
    need(set(raw)==set(desc) and len(raw)==9 and sum(map(len,raw.values()))==72702656,"bound_source")
    trace=json.loads(pixels.bounded_snapshot(trace_path,64*1024**2))
    _,tx=native.links.trace_targets(trace)
    targets={k:p for k,(cls,p) in tx.items() if cls==187}
    need(set(targets)==set(desc) and all(p[0]==18700000 and p[2]==2 for p in targets.values()),"bound_trace")
    guids={p[1] for p in targets.values()};need(len(guids)==9,"bound_trace")
    paths=native.target_index(project,guids)
    manifest=zip2_checkout/"RAFT_FILE_MANIFEST.tsv"
    tables,types=native.links.load_tables(source,manifest)
    ex=exported_texenvs(project)
    inline_guid=targets[next(iter(inline))][1]
    need(native.links.verify_native_array_slots(original(source,manifest),tables,types,trace,ex,inline_guid)==20,"bound_original_slots")
    consumers=Counter()
    for slots in ex.values():
        for value in slots.values():
            p,_=_slot(value)
            if p[1] in guids:
                need(p[0]==18700000 and p[2]==2,"bound_source_pointer")
                consumers[p[1]]+=1
    need(set(consumers)==guids and sum(consumers.values())==28 and consumers[inline_guid]==20,"bound_original_population")
    doc=v2.read(project/v2.RELATIVE);need(doc["schema"]==v2.SCHEMA and doc["source_color_space"]==1,"bound_contract")
    need(v2.color.original_color_space(original_settings)==1,"bound_linear")
    v2.population(doc["arrays"])
    expected={r["guid"]:r for r in doc["arrays"]}
    need(set(expected)==guids,"bound_contract")
    entries={}
    for k in sorted(desc):
        d=desc[k];payload=raw[k];g=targets[k][1]
        row=dict(d,payload_bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
        c=dict(guid=g,native_file_id=18700000,width=d["width"],height=d["height"],depth=d["depth"],
            mipmap_count=d["source_mipmap_count"],graphics_format=d["source_format_enum"],has_original_source_pixels=True,
            source_storage=d["storage"],source_payload_bytes=len(payload),source_sampler=d["sampler"])
        c["subresources"]=prior.subresources(payload,c)
        need(expected[g]==c,"bound_contract_source_drift")
        entries[g]=make_entry(paths[g],row,payload,consumers[g])
    return Authority(entries)

def actual(a):
    admission();reverse_proof()
    paths(a.project,a.source,a.stream_source,a.original_settings,a.checkout,a.trace,a.out)
    pins=zip2.manifest(a.checkout);settings_pin(a.original_settings,pins)
    # V2 only on a fresh disposable project. No V1 removal or overwrite.
    target=a.project/v2.RELATIVE
    need(not target.exists() and not target.is_symlink() and not target.with_name(target.name+".meta").exists(),"split_contract_collision")
    before=full.inventory(a.project)
    contract={}
    v2.produce(SimpleNamespace(project=a.project,source=a.source,stream_source=a.stream_source,
        original_settings=a.original_settings,zip2_checkout=a.checkout,trace=a.trace),contract)
    need(contract["status"]=="OBSERVED_P03_NATIVE_ARRAY_CONTRACT_V2" and contract["exact_native_target_admissions"]==9 and contract["total_bytes"]==72702656 and contract["exact_source_slots"]==28 and contract["subresources"]==572,"split_contract")
    authority=real_authority_split(a.project,a.source,a.stream_source,a.original_settings,a.checkout,a.trace)
    q=bound.audit_bound(a.project,authority=authority)
    need(authority.finished and len(authority.accepted)==9 and sum(authority.counts.values())==28 and q["export_texture_guid_target_integrity_verified"] and not q["ready_for_build"],"split_whole_tree")
    need(full.unchanged_except_contract(before,full.inventory(a.project)),"split_asset_drift")
    settings_pin(a.original_settings,pins)
    return dict(status="OBSERVED_P03_SPLIT_SOURCE_V2_B46",source_roots_distinct=True,settings_pin_verified=True,authority_reverse_exact=True,
        arrays=9,layers=52,subresources=572,source_bytes=72702656,source_slots=28,all_original_assets_unchanged_except_private_contract=True,
        full_bound_guard=q,source_free=False,unity_executed=False,production_workflow_executed=False,production=False,game=False,device=False,XAPK=False,
        original_identifiers_published=False,original_payloads_published=False)
def rejected(f):
    try:f()
    except ValueError:pass
    else:raise AssertionError("invalid split source admitted")
def selftest():
    admission();reverse_proof()
    with tempfile.TemporaryDirectory() as td:
        r=Path(td);p=r/"project";s=r/"owners";t=r/"streams";z=r/"checkout"
        for x in (p,s,t,z):x.mkdir()
        setting=r/"globalgamemanagers";setting.write_bytes(b"authored settings")
        trace=r/"trace.json";trace.write_text("{}");out=r/"out.json"
        paths(p,s,t,setting,z,trace,out)
        rejected(lambda:paths(p,s,s,setting,z,trace,out))
        (s/"nested").mkdir()
        rejected(lambda:paths(p,s,s/"nested",setting,z,trace,out))
        rejected(lambda:paths(p,s,t,setting,z,trace,p/"report.json"))
        rel="Raft_Data/fixture.resS";raw=b"prefix-authenticated-range-tail"
        good=t/"fixture.resS";good.write_bytes(raw)
        bad=s/"fixture.resS";bad.write_bytes(b"x"*len(raw))
        pin=(len(raw),hashlib.sha256(raw).hexdigest())
        got=mip.capture(stream_path(t,rel),pin,[(0,7,19)],chunk=5)
        need(v2.immutable_capture(got[0],19)==raw[7:26],"split_fixture")
        rejected(lambda:mip.capture(stream_path(s,rel),pin,[(0,7,19)]))
        rejected(lambda:stream_path(t,"Raft_Data/../fixture.resS"))
        rejected(lambda:stream_path(t,"Raft_Data/nested/fixture.resS"))
        (t/"linked.resS").symlink_to(good)
        rejected(lambda:stream_path(t,"Raft_Data/linked.resS"))
        os.link(good,t/"hard.resS")
        rejected(lambda:stream_path(t,"Raft_Data/hard.resS"))
        (t/"hard.resS").unlink()
        rejected(lambda:mip.capture(stream_path(t,rel),pin,[(0,len(raw),1)]))
        good.write_bytes(b"X"+raw[1:])
        rejected(lambda:mip.capture(stream_path(t,rel),pin,[(0,7,19)]))
        sp={"Raft_Data/globalgamemanagers":("plain",*zip2.fingerprint(setting))}
        settings_pin(setting,sp)
        setting.write_bytes(b"changed settings")
        rejected(lambda:settings_pin(setting,sp))
    return dict(status="OBSERVED_P03_AUTHORED_SPLIT_SOURCE_BRIDGE",authored_controls=14,source_free=True,authority_reverse_exact=True,
        legacy_traversal_unchanged=True,production_workflow_executed=False,actual_original_split_export_audited=False,
        production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("project","source","stream-source","original-settings","checkout","trace","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.out is None or not a.out.is_absolute():raise SystemExit(2)
    try:
        if a.selftest:q=selftest()
        else:
            # Keep identifiers and original paths private even in failures.
            paths(a.project,a.source,a.stream_source,a.original_settings,a.checkout,a.trace,a.out)
            with (a.out.parent/"gt-p03-split-source-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P03_SPLIT_SOURCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_P03_SPLIT_SOURCE_FAILURE "+type(e).__name__);raise SystemExit(2)
if __name__=="__main__":main()
