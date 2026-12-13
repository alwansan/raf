#!/usr/bin/env python3
"""Opt-in B46 full traversal with source-bound native Class187 admission.

The legacy guard is unmodified. This copy of its traversal admits only exact
authenticated source arrays and insists on the complete source reference
population. The test uses authored fixtures; actual mode requires original
owner and provider SHA authentication, same-export trace and V2 contract.
"""
import argparse
import contextlib
import hashlib
import inspect
import json
import os
import re
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from scripts import verify_exported_material_texture_links as reg
from scripts.verify_exported_material_texture_links import (
    fail,physical_entries,read,meta_identity,RESERVED_META_GUIDS,material_docs,
    texenv,ZERO,CLASSES,BUILTIN,is_texture,
)
from scripts import gt_p03_native_array_b46_target_probe as target
from scripts import gt_verify_original_native_array_export_v2 as native
from scripts import gt_native_array_contract_v2 as v2
from scripts import gt_p03_private_unity_array_probe as prior
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b05_verify_material_texenv_bindings import exported_texenvs,_slot
from scripts.gt_full_original_export_texenvs import original
from tools.gt_top_engine_cohort_payload import mip_census as mip

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
PROOF=ROOT/"p03-unity-original-material-slot-import-actual-49050704587.json"
LEGACY_BLOB="26e2a4166fda46bbfee6d413376c0aa021589aa3"
def need(ok,k):
    if not ok:raise ValueError(k)
def admission():
    r=json.loads(pixels.bounded_snapshot(PROOF,1024**2))
    q=r["observed"];e=q["editor"]
    need(r["run"]==49050704587 and r["artifact_digest_locally_verified"] and r["artifact_crc_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"] and prior.canonical(q)==r["canonical_observed_json_digest"],"bound_prior")
    need(e["materials"]==e["materialIdentities"]==e["shaderIdentityExact"]==24 and e["slots"]==e["serializedExact"]==e["apiExact"]==28 and q["all_serialized_slots_exact"] and q["all_shader_api_slots_exact"] and not q["original_material_draw_verified"],"bound_prior")
    v2.evidence()
def legacy_pin():
    p=Path(reg.__file__)
    b=p.read_bytes()
    need(hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==LEGACY_BLOB,"bound_legacy_blob")
    # Reverse exactly the four intended edits and require every other line
    # to be identical to the existing fail-closed legacy traversal.
    s=inspect.getsource(audit_bound).strip()
    edits=[
        ("def audit_bound(project,expected_materials=None,*,authority=None):","def audit(project,expected_materials=None):"),
        ('\n                    if authority is not None and local.get(fid)==187: fail("bound_unexpected_embedded_array")',""),
        ('                    if authority is not None and guid in authority.entries:\n                        authority.admit(guid,fid,kind,target,meta)\n                        verified[key]=True\n                    else:\n                        if authority is not None and fid==18700000: fail("bound_unknown_array_guid")\n                        if key not in verified: verified[key]=is_texture(target,meta,fid)',
         '                    if key not in verified: verified[key]=is_texture(target,meta,fid)'),
        ("    if authority is not None: authority.finish()\n",""),
    ]
    for a,b in edits:
        need(s.count(a)==1,"bound_traversal_anchor")
        s=s.replace(a,b)
    need(s==inspect.getsource(reg.audit).strip(),"bound_traversal_drift")
    need(reg.TEXT_LIMIT==4*1024**2 and reg.NATIVE_TEXTURE2D_LIMIT==16*1024**2,"bound_legacy_limits")
@dataclass(frozen=True)
class Entry:
    path:Path
    row:dict
    payload:bytes
    expected_slots:int
    asset_fingerprint:tuple
    meta_fingerprint:tuple

def make_entry(path,row,payload,slots):
    need(type(slots) is int and 0<slots<=28 and type(payload) is bytes,"bound_entry")
    meta=path.with_name(path.name+".meta")
    return Entry(path,row,payload,slots,zip2.fingerprint(path),zip2.fingerprint(meta))

class Authority:
    def __init__(self,entries):
        need(type(entries) is dict and 0<len(entries)<=9 and all(re.fullmatch("[0-9a-f]{32}",g) and g not in RESERVED_META_GUIDS for g in entries),"bound_authority")
        self.entries=entries.copy()
        self.counts=Counter()
        self.accepted=set()
        self.finished=False
    def admit(self,guid,fid,kind,path,meta):
        need(not self.finished and guid in self.entries and fid==18700000 and kind==2,"bound_pointer")
        e=self.entries[guid];mp=path.with_name(path.name+".meta")
        need(path==e.path and zip2.fingerprint(mp)==e.meta_fingerprint and read(mp)==meta,"bound_identity")
        if guid not in self.accepted:
            need(zip2.fingerprint(path)==e.asset_fingerprint and target.candidate(path,meta,fid,guid,e.row,e.payload)==e.asset_fingerprint,"bound_candidate")
            self.accepted.add(guid)
        self.counts[guid]+=1
        need(self.counts[guid]<=e.expected_slots,"bound_extra_slot")
    def finish(self):
        need(not self.finished and self.accepted==set(self.entries) and self.counts==Counter({g:e.expected_slots for g,e in self.entries.items()}),"bound_population")
        for e in self.entries.values():
            need(zip2.fingerprint(e.path)==e.asset_fingerprint and zip2.fingerprint(e.path.with_name(e.path.name+".meta"))==e.meta_fingerprint,"bound_asset_drift")
        self.finished=True

def audit_bound(project,expected_materials=None,*,authority=None):
    root=Path(os.path.abspath(project))
    if any(p.is_symlink() for p in (root,*root.parents)): fail("symlinked_project_root")
    assets=root/"Assets"
    if not assets.is_dir() or assets.is_symlink(): fail("missing_assets_root")
    files,dirs=physical_entries(assets)
    targets={}
    folder_count=0
    for meta in sorted(files):
        if not meta.name.lower().endswith(".meta"): continue
        if not meta.name.endswith(".meta"): fail("noncanonical_meta_suffix")
        data=read(meta)
        guid,folder=meta_identity(data)
        target=meta.with_name(meta.name[:-5])
        if guid in targets or guid in RESERVED_META_GUIDS: fail("duplicate_or_reserved_meta_guid")
        if target in dirs:
            if not folder: fail("folder_meta_flag_required")
            folder_count+=1
        elif target in files:
            if folder: fail("folder_meta_targets_file")
            if target.name.lower().endswith(".meta"): fail("meta_targets_meta")
        else:
            fail("orphan_asset_meta")
        # One collision namespace, separate physical target kinds.
        targets[guid]=(target,data,folder)
    mats=sorted(p for p in files if p.suffix.lower()==".mat")
    if not mats: fail("missing_exported_materials")
    counts=Counter(); verified={}
    for mat in mats:
        if mat.with_name(mat.name+".meta") not in files: fail("missing_material_meta")
        docs,local=material_docs(read(mat))
        for d in docs:
            counts["materials"]+=1
            for fid,guid,kind in texenv(d):
                counts["slots"]+=1
                if fid==0:
                    if guid is not None and (guid!=ZERO or kind!=0): fail("invalid_null_texture_pointer")
                    counts["null"]+=1
                elif fid<0: fail("negative_texture_file_id")
                elif guid is None or guid==ZERO:
                    if kind not in (None,0) or local.get(fid) not in CLASSES: fail("unresolved_local_texture")
                    if authority is not None and local.get(fid)==187: fail("bound_unexpected_embedded_array")
                    counts["embedded"]+=1
                elif guid in BUILTIN:
                    if kind!=0: fail("invalid_builtin_texture_type")
                    counts["builtin"]+=1
                else:
                    if kind not in (2,3): fail("invalid_external_texture_type")
                    if guid not in targets: fail("missing_texture_guid")
                    key=(guid,fid)
                    target,meta,folder=targets[guid]
                    if folder: fail("reference_target_not_verified_texture")
                    if authority is not None and guid in authority.entries:
                        authority.admit(guid,fid,kind,target,meta)
                        verified[key]=True
                    else:
                        if authority is not None and fid==18700000: fail("bound_unknown_array_guid")
                        if key not in verified: verified[key]=is_texture(target,meta,fid)
                    if not verified[key]: fail("reference_target_not_verified_texture")
                    counts["resolved"]+=1
    if expected_materials is not None and (expected_materials<=0 or expected_materials!=counts["materials"]):
        fail("expected_material_count_mismatch")
    if authority is not None: authority.finish()
    return {"material_files":len(mats),"material_objects":counts["materials"],
            "registered_asset_guids":len(targets)-folder_count,
            "registered_folder_guids":folder_count,
            "texture_slots":counts["slots"],"null_slots":counts["null"],
            "resolved_local_texture_refs":counts["resolved"],
            "local_embedded_texture_refs":counts["embedded"],
            "builtin_unverified_refs":counts["builtin"],
            "export_texture_guid_target_integrity_verified":True,
            "source_export_equivalence_verified":False,"texture_pixel_color_verified":False,
            "device_render_verified":False,"ready_for_build":False}

def real_authority(project,source,zip2_checkout,trace_path):
    # No admission from a user-provided aggregate or GUID allowlist alone.
    pins=zip2.manifest(zip2_checkout)
    native.history()
    desc,inline,requests=native.source_rows(source,pins)
    raw=dict(inline);tokens={k:i for i,k in enumerate(sorted(desc))}
    for rel,keys in sorted(requests.items()):
        captured=mip.capture(source/Path(rel).name,pins[rel][1:],[(tokens[k],desc[k]["offset"],desc[k]["byte_length"]) for k in keys])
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
    need(v2.color.original_color_space(source/"globalgamemanagers")==1,"bound_linear")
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
    admission();legacy_pin()
    project=a.project
    need(all(x is not None and x.is_absolute() for x in (project,a.source,a.zip2_checkout,a.trace,a.out)) and not a.out.is_relative_to(project),"bound_paths")
    authority=real_authority(project,a.source,a.zip2_checkout,a.trace)
    q=audit_bound(project,authority=authority)
    need(authority.finished and len(authority.accepted)==9 and sum(authority.counts.values())==28,"bound_actual")
    return dict(status="OBSERVED_P03_SOURCE_BOUND_B46_FULL_TRAVERSAL",legacy_guard_unchanged=True,all_original_arrays_authenticated=True,
                original_arrays=9,original_array_slots=28,original_bytes=72702656,original_v2_contract_exact=True,full_export_guard=q,
                full_134_source_export_verified_by_this_helper=False,production=False,device=False,game=False,XAPK=False,
                original_payloads_published=False,original_identifiers_published=False)
def selftest():
    admission();legacy_pin()
    raw=b"\x12"*target.bc.array_payload_bytes(1024,1024,2,11,100)
    row=dict(width=1024,height=1024,depth=2,source_mipmap_count=11,source_format_enum=100,
        payload_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        sampler=dict(m_FilterMode=1,m_Aniso=2,m_MipBias=0.0,m_WrapU=0,m_WrapV=1,m_WrapW=2))
    guid="a"*32;ordinary="b"*32;matguid="c"*32;unknown="d"*32
    meta="fileFormatVersion: 2\nguid: "+guid+"\nNativeFormatImporter:\n  mainObjectFileID: 18700000\n"
    text="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!187 &18700000\nTexture2DArray:\n  m_Width: 1024\n  m_Height: 1024\n  m_Depth: 2\n  m_MipCount: 11\n  m_Format: 100\n  m_TextureSettings:\n    m_FilterMode: 1\n    m_Aniso: 2\n    m_MipBias: 0\n    m_WrapU: 0\n    m_WrapV: 1\n    m_WrapW: 2\n  image data: "+str(len(raw))+"\n  _typelessdata: "+raw.hex()+"\n"
    def mat(slots,embedded=False):
        t="%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"
        for i,(f,g,k) in enumerate(slots):
            pointer="{fileID: "+str(f)+((", guid: "+g+", type: "+str(k)) if g is not None else "")+"}"
            t+=f"    - _Slot{i}:\n        m_Texture: {pointer}\n        m_Scale: {{x: 1, y: 1}}\n        m_Offset: {{x: 0, y: 0}}\n"
        if embedded:t+="--- !u!187 &123\nTexture2DArray:\n"
        return t
    def rejected(fn,code):
        try:fn()
        except ValueError as e:need(str(e)==code,"bound_wrong_rejection")
        else:raise AssertionError("bound_invalid_acceptance")
    with tempfile.TemporaryDirectory() as td:
        project=Path(td);assets=project/"Assets";assets.mkdir()
        p=assets/"array.asset";mp=p.with_name(p.name+".meta")
        m=assets/"material.mat";(assets/"material.mat.meta").write_text("fileFormatVersion: 2\nguid: "+matguid+"\nNativeFormatImporter:\n  mainObjectFileID: 2100000\n")
        img=assets/"plain.png";img.write_bytes(b"authored")
        (assets/"plain.png.meta").write_text("fileFormatVersion: 2\nguid: "+ordinary+"\nTextureImporter:\n  textureShape: 1\n")
        basic=[(2800000,ordinary,3),(0,None,None)]
        m.write_text(mat(basic))
        need(reg.audit(project)==audit_bound(project),"bound_legacy_equivalence")
        p.write_text(text);mp.write_text(meta);need(p.stat().st_size>reg.TEXT_LIMIT,"bound_control_extent")
        good=basic+[(18700000,guid,2)]*2
        m.write_text(mat(good))
        rejected(lambda:reg.audit(project),"oversized_asset")
        def auth(row=row,payload=raw,slots=2):return Authority({guid:make_entry(p,row,payload,slots)})
        a=auth();q=audit_bound(project,expected_materials=1,authority=a)
        need(a.finished and a.counts=={guid:2} and q["resolved_local_texture_refs"]==3 and q["texture_slots"]==4 and q["null_slots"]==1 and not q["ready_for_build"],"bound_control_success")
        m.write_text(mat(basic+[(18700000,guid,2)]));rejected(lambda:audit_bound(project,authority=auth()),"bound_population")
        m.write_text(mat(good+[(18700000,guid,2)]));rejected(lambda:audit_bound(project,authority=auth()),"bound_extra_slot")
        for f,k in ((2800000,2),(18700000,3)):
            m.write_text(mat(basic+[(f,guid,k)]*2));rejected(lambda:audit_bound(project,authority=auth()),"bound_pointer")
        m.write_text(mat(good+[(123,None,None)],True));rejected(lambda:audit_bound(project,authority=auth()),"bound_unexpected_embedded_array")
        m.write_text(mat(good+[(18700000,ordinary,2)]));rejected(lambda:audit_bound(project,authority=auth()),"bound_unknown_array_guid")
        m.write_text(mat(good+[(2800000,unknown,3)]));rejected(lambda:audit_bound(project,authority=auth()),"missing_texture_guid")
        m.write_text(mat(good));a=auth();p.write_text(text.replace("_typelessdata: 12","_typelessdata: 13",1))
        rejected(lambda:audit_bound(project,authority=a),"bound_candidate")
        p.write_text(text)
        # Wrong source bytes are rejected even if file snapshots match.
        rejected(lambda:audit_bound(project,authority=auth(dict(row,sha256="0"*64))),"array_target_source_payload")
        a=auth();mp.write_text(meta.replace("NativeFormatImporter","TextureImporter"))
        rejected(lambda:audit_bound(project,authority=a),"bound_identity")
        mp.write_text(meta);a=auth()
        a.admit(guid,18700000,2,p,meta);a.admit(guid,18700000,2,p,meta)
        p.write_text(text.replace("m_WrapV: 1","m_WrapV: 2"))
        rejected(a.finish,"bound_asset_drift")
        p.write_text(text)
        a=auth();q2=audit_bound(project,expected_materials=1,authority=a)
        need(q2==q and a.finished,"bound_control_replay")
    print("GT_P03_SOURCE_BOUND_B46_CONTROLS_PASS=14")
    return dict(status="OBSERVED_P03_AUTHORED_SOURCE_BOUND_B46_TRAVERSAL",authored_controls=14,legacy_traversal_exact_except_explicit_bound_branches=True,
                legacy_generic_limit=reg.TEXT_LIMIT,legacy_native2d_limit=reg.NATIVE_TEXTURE2D_LIMIT,source_free=True,
                actual_original_full_export_audited=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("project","source","zip2-checkout","trace","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.selftest:
            q=selftest()
        else:
            # No raw exceptions or private identifiers in public logs.
            need(a.out is not None and a.out.is_absolute(),"bound_paths")
            with (a.out.parent/"gt-p03-source-bound-b46-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                q=actual(a)
        if a.out is not None:
            with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P03_SOURCE_BOUND_B46_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e)
        print("GT_P03_SOURCE_BOUND_B46_FAILURE "+(s if re.fullmatch(r"(?:bound|array_target|native)_[a-z_]{1,80}",s) else type(e).__name__),file=sys.stderr)
        raise SystemExit(2)
if __name__=="__main__":main()
