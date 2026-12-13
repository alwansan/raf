#!/usr/bin/env python3
"""Carry exact source-authenticated native array bytes and slots across restorers.

Private runner only. No size-limit waiver for any other target; the historical
source-bound B46 traversal is byte-identical. The late audit remains diagnostic
for unrelated textures; final staging must preserve all original array slots.
"""
import argparse,contextlib,hashlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from scripts import gt_p03_production_v2_integration as integration
from scripts import gt_p03_split_source_bridge as bridge
from scripts import gt_p03_source_bound_b46 as bound
from scripts import gt_verify_original_native_array_export_v2 as native
from scripts import gt_zip2_payloads as zip2
from scripts import verify_exported_material_texture_links as reg
from scripts.b05_verify_material_texenv_bindings import exported_texenvs,_slot

SCHEMA="GT_PRIVATE_P03_POSTRESTORER_ARRAY_RETENTION_V1"
def need(ok,code):
    if not ok:raise ValueError(code)
def fingerprint(path):
    return list(zip2.fingerprint(path))
def projection(project,guids):
    counts=Counter();rows=[]
    for (fid,mg),slots in exported_texenvs(project).items():
        for prop,val in slots.items():
            ptr,uv=_slot(val)
            if len(ptr)!=3 or ptr[1] not in guids:continue
            need(ptr[0]==18700000 and ptr[2]==2 and uv is not None,"retained_slot_type")
            counts[ptr[1]]+=1
            rows.append([fid,mg,prop,list(ptr),list(uv)])
    rows.sort(key=lambda r:(r[0],r[1],r[2]))
    return dict(counts),integration.canonical(rows)
def safe_snapshot(project,snapshot,*,new=False):
    need(project.is_absolute() and snapshot.is_absolute() and not snapshot.is_relative_to(project),"retained_snapshot_path")
    zip2.safe(project);zip2.safe(snapshot)
    if new:need(not snapshot.exists(),"retained_snapshot_exists")
    else:need(snapshot.is_file() and snapshot.stat().st_size<=1024**2 and snapshot.stat().st_nlink==1,"retained_snapshot_file")
def capture_core(project,authority,contract_digest,expected_arrays,expected_slots):
    result=bound.audit_bound(project,authority=authority)
    need(authority.finished and len(authority.entries)==expected_arrays and sum(authority.counts.values())==expected_slots,"retained_early_authority")
    counts,slots=projection(project,set(authority.entries))
    need(counts==dict(authority.counts),"retained_early_slots")
    return dict(schema=SCHEMA,contract_sha256=contract_digest,slot_projection_digest=slots,entries={
        g:dict(relative=e.path.relative_to(project).as_posix(),asset=list(e.asset_fingerprint),meta=list(e.meta_fingerprint),slots=e.expected_slots)
        for g,e in sorted(authority.entries.items())})
def validate(project,doc,contract_digest,expected_arrays,expected_slots):
    need(type(doc) is dict and set(doc)=={"schema","contract_sha256","slot_projection_digest","entries"} and doc["schema"]==SCHEMA and doc["contract_sha256"]==contract_digest,"retained_contract")
    entries=doc["entries"]
    need(type(entries) is dict and len(entries)==expected_arrays and all(re.fullmatch("[0-9a-f]{32}",g) and g not in reg.RESERVED_META_GUIDS for g in entries),"retained_guid_scope")
    paths=native.target_index(project,set(entries))
    for g,e in entries.items():
        p=paths[g];mp=p.with_name(p.name+".meta")
        need(type(e) is dict and set(e)=={"relative","asset","meta","slots"} and type(e["slots"]) is int and e["slots"]>0,"retained_entry")
        need(p.relative_to(project).as_posix()==e["relative"] and fingerprint(p)==e["asset"] and fingerprint(mp)==e["meta"],"retained_array_drift")
    counts,digest=projection(project,set(entries))
    need(counts=={g:e["slots"] for g,e in entries.items()} and sum(counts.values())==expected_slots and digest==doc["slot_projection_digest"],"retained_slot_drift")
    return paths
class RetainedAuthority:
    def __init__(self,project,doc,contract_digest,expected_arrays,expected_slots):
        self.paths=validate(project,doc,contract_digest,expected_arrays,expected_slots)
        self.entries=doc["entries"];self.counts=Counter();self.accepted=set();self.finished=False
    def admit(self,guid,fid,kind,path,meta):
        need(not self.finished and guid in self.entries and fid==18700000 and kind==2,"retained_pointer")
        e=self.entries[guid];mp=path.with_name(path.name+".meta")
        need(path==self.paths[guid] and fingerprint(mp)==e["meta"] and reg.read(mp)==meta,"retained_meta")
        if guid not in self.accepted:need(fingerprint(path)==e["asset"],"retained_array_drift");self.accepted.add(guid)
        self.counts[guid]+=1;need(self.counts[guid]<=e["slots"],"retained_extra_slot")
    def finish(self):
        need(not self.finished and self.accepted==set(self.entries) and self.counts==Counter({g:e["slots"] for g,e in self.entries.items()}),"retained_population")
        for g,p in self.paths.items():
            e=self.entries[g];need(fingerprint(p)==e["asset"] and fingerprint(p.with_name(p.name+".meta"))==e["meta"],"retained_array_drift")
        self.finished=True
def capture(a):
    integration.admission();integration.verify_contract(a.project,a.contract_snapshot);bound.legacy_pin();bridge.admission();bridge.reverse_proof()
    safe_snapshot(a.project,a.snapshot,new=True)
    pins=zip2.manifest(a.checkout);bridge.settings_pin(a.original_settings,pins)
    authority=bridge.real_authority_split(a.project,a.source,a.stream_source,a.original_settings,a.checkout,a.trace)
    doc=capture_core(a.project,authority,integration.digest(integration.contract_bytes(a.project)),9,28)
    # Private identity and slot digest never enter logs or uploaded evidence.
    fd=os.open(a.snapshot,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:json.dump(doc,f,sort_keys=True)
    return dict(status="CAPTURED_SOURCE_BOUND_ARRAY_RETENTION",arrays=9,slots=28,original_payloads_published=False)
def recheck(a):
    integration.admission();integration.verify_contract(a.project,a.contract_snapshot);bound.legacy_pin()
    safe_snapshot(a.project,a.snapshot)
    doc=integration.read(a.snapshot);cd=integration.digest(integration.contract_bytes(a.project))
    if a.phase=="audit":
        authority=RetainedAuthority(a.project,doc,cd,9,28)
        q=bound.audit_bound(a.project,authority=authority)
        need(authority.finished,"retained_finish")
        # Also re-read exact slot identity/UV after the whole-tree traversal.
        validate(a.project,doc,cd,9,28)
        return dict(status="OBSERVED_POSTRESTORER_SOURCE_BOUND_ARRAY_AND_TEXTURE_LINKS",arrays=9,slots=28,whole_tree=q,original_payloads_published=False)
    validate(a.project,doc,cd,9,28)
    return dict(status="OBSERVED_FINAL_STAGED_ARRAY_RETENTION",arrays=9,slots=28,original_payloads_published=False,ready_for_build=False)
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("invalid retention admitted")
def selftest():
    # Use the actual old source-free authority and an oversized authored native array.
    bound.legacy_pin()
    with tempfile.TemporaryDirectory() as td:
        project=Path(td);assets=project/"Assets";assets.mkdir()
        g="a"*32;mg="b"*32;other="c"*32
        raw=b"\x12"*bound.target.bc.array_payload_bytes(1024,1024,2,11,100)
        row=dict(width=1024,height=1024,depth=2,source_mipmap_count=11,source_format_enum=100,payload_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),sampler=dict(m_FilterMode=1,m_Aniso=2,m_MipBias=0.0,m_WrapU=0,m_WrapV=1,m_WrapW=2))
        p=assets/"array.asset";mp=p.with_name(p.name+".meta")
        text="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!187 &18700000\nTexture2DArray:\n  m_Width: 1024\n  m_Height: 1024\n  m_Depth: 2\n  m_MipCount: 11\n  m_Format: 100\n  m_TextureSettings:\n    m_FilterMode: 1\n    m_Aniso: 2\n    m_MipBias: 0\n    m_WrapU: 0\n    m_WrapV: 1\n    m_WrapW: 2\n  image data: "+str(len(raw))+"\n  _typelessdata: "+raw.hex()+"\n"
        meta="fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  mainObjectFileID: 18700000\n"
        p.write_text(text);mp.write_text(meta)
        m=assets/"material.mat";mm=m.with_name(m.name+".meta");mm.write_text("fileFormatVersion: 2\nguid: "+mg+"\nNativeFormatImporter:\n  mainObjectFileID: 2100000\n")
        mat="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n    - _Slot0:\n        m_Texture: {fileID: 18700000, guid: "+g+", type: 2}\n        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        m.write_text(mat);assert p.stat().st_size>reg.TEXT_LIMIT;reject(lambda:reg.audit(project))
        a=bound.Authority({g:bound.make_entry(p,row,raw,1)})
        doc=capture_core(project,a,"d"*64,1,1)
        def valid():return validate(project,doc,"d"*64,1,1)
        assert valid()=={g:p}
        auth=RetainedAuthority(project,doc,"d"*64,1,1);assert bound.audit_bound(project,authority=auth)["resolved_local_texture_refs"]==1 and auth.finished
        for changed in (mat.replace("_Slot0","_Slot1"),mat.replace("x: 1, y: 1","x: 2, y: 1"),mat.replace("type: 2","type: 3"),mat.replace(g,other),mat.replace("2100000","2100001")):
            m.write_text(changed);reject(valid)
        m.write_text(mat);p.write_text(text.replace("_typelessdata: 12","_typelessdata: 13",1));reject(valid);p.write_text(text)
        mp.write_text(meta+"  userData: changed\n");reject(valid);mp.write_text(meta)
        reject(lambda:validate(project,doc,"e"*64,1,1))
        # Unrelated authored material edit does not weaken native array identity.
        m.write_text(mat.replace("Material:\n","Material:\n  m_Name: changed\n"));assert valid()=={g:p}
    print("GT_P03_POSTRESTORER_ARRAY_RETENTION_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--phase",required=True,choices=("capture","audit","verify","selftest"))
    for k in ("project","source","stream-source","original-settings","checkout","trace","snapshot","contract-snapshot"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.phase=="selftest":selftest();return
    try:
        # Redirect all parser/asset identity diagnostics to private ephemeral memory.
        with open(os.devnull,"w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=capture(a) if a.phase=="capture" else recheck(a)
        print("GT_P03_POSTRESTORER_ARRAY_RETENTION_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_P03_POSTRESTORER_ARRAY_RETENTION_BLOCKED phase="+a.phase+" type="+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
