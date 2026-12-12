#!/usr/bin/env python3
"""Opt-in V2 native array contract producer for pristine owners and exact export.

No dependency on historical external-only population. Does not change existing
production workflow or B46; private contract contains original GUIDs and hashes.
"""
import argparse,contextlib,hashlib,json,re,shutil
from collections import Counter
from pathlib import Path
from scripts import gt_verify_original_native_array_export_v2 as native
from scripts import gt_p03_private_unity_array_probe as prior
from scripts import gt_p03_native_array_b46_target_probe as admission
from scripts import b04_restore_original_color_settings as color
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_top_engine_cohort_payload import mip_census as mip
from scripts.b05_verify_material_texenv_bindings import exported_texenvs
from scripts.gt_full_original_export_texenvs import original

AB=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-unity-array-linear-bundle-actual-49036846739.json")
B46=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-native-array-b46-targets-actual-49037673301.json")
SCHEMA="GT_ORIGINAL_UNITY_TEXTURE2DARRAY_IMPORT_CONTRACT_V2"
RELATIVE=Path("Assets/Editor/RaftAndroid/GTOriginalArrayImportContract.json")
def need(ok,reason):
    if not ok:raise ValueError(reason)
def read(path,limit=1024**2):
    return json.loads(pixels.bounded_snapshot(path,limit))
def evidence():
    a,b=read(AB),read(B46)
    for r,run in ((a,49036846739),(b,49037673301)):
        need(r["run"]==run and r["conclusion"]=="success" and r["artifact_digest_locally_verified"]
             and r["independent_aggregate_pass"] and r["private_cleanup_pass"]
             and prior.canonical(r["observed"])==r["canonical_observed_json_digest"],"contract_prior")
    need(a["observed"]["strict_editor_and_bundle_parity"] and a["observed"]["source_linear"]["counts"]["strict_exact"]==9
         and a["observed"]["source_linear_bundle"]["exact_full_multiset"]
         and b["observed"]["candidate_target_outcomes"]=={"accepted_exact_source":9}
         and b["observed"]["candidate_slot_outcomes"]=={"accepted_exact_source":28},"contract_prior")
def population(rows):
    counts=Counter();sizes=Counter();layers=Counter();sub=0
    seen=set()
    for r in rows:
        g=r["guid"];k=r["source_storage"]
        need(type(g) is str and re.fullmatch("[0-9a-f]{32}",g) is not None and g not in seen and k in ("stream","inline")
             and r["native_file_id"]==18700000 and r["has_original_source_pixels"] is True
             and r["width"]==r["height"]==1024 and r["mipmap_count"]==11 and r["graphics_format"] in (100,101),"contract_row")
        seen.add(g);counts[k]+=1;sizes[k]+=r["source_payload_bytes"];layers[k]+=r["depth"]
        expected=r["depth"]*r["mipmap_count"];need(len(r["subresources"])==expected,"contract_subresources")
        cursor=0
        for i,x in enumerate(r["subresources"]):
            level=i%r["mipmap_count"];w=max(1,r["width"]>>level);h=max(1,r["height"]>>level)
            n=((w+3)//4)*((h+3)//4)*16
            need(x["layer"]==i//r["mipmap_count"] and x["mip"]==level and x["bytes"]==n and re.fullmatch("[0-9a-f]{64}",x["sha256"]) is not None,"contract_subresource")
            cursor+=n
        need(cursor==r["source_payload_bytes"],"contract_extent");sub+=expected
    need(counts=={"stream":8,"inline":1} and sizes=={"stream":69906400,"inline":2796256}
         and layers=={"stream":50,"inline":2} and sub==572,"contract_population")
    return counts,sizes,layers,sub
def produce(a,out):
    evidence();pins=zip2.manifest(a.zip2_checkout)
    need(a.project.is_absolute() and a.source.is_absolute() and a.stream_source.is_absolute()
         and a.trace.is_absolute() and a.original_settings.is_absolute(),"contract_absolute_paths")
    for p in (a.project,a.source,a.stream_source,a.trace,a.original_settings):zip2.safe(p)
    need(not a.project.is_relative_to(a.source) and not a.source.is_relative_to(a.project)
         and not a.project.is_relative_to(a.stream_source) and not a.stream_source.is_relative_to(a.project)
         and not a.trace.is_relative_to(a.project),"contract_overlap")
    target=a.project/RELATIVE
    need(not target.exists() and not target.is_symlink() and not target.with_name(target.name+".meta").exists(),"contract_collision")
    zip2.safe(target)
    out["phase"]="authenticated_source_storage"
    desc,inline,requests=native.source_rows(a.source,pins)
    raw=dict(inline);ids=sorted(desc);tokens={k:i for i,k in enumerate(ids)}
    for rel,keys in sorted(requests.items()):
        path=a.stream_source/Path(rel).name
        captured=mip.capture(path,pins[rel][1:],[(tokens[k],desc[k]["offset"],desc[k]["byte_length"]) for k in keys])
        for k in keys:raw[k]=captured.pop(tokens[k])
    need(set(raw)==set(desc) and sum(len(v) for v in raw.values())==72702656,"contract_source_payload")
    out["phase"]="exact_native_targets"
    trace=read(a.trace,64*1024**2)
    _,tx=native.links.trace_targets(trace)
    targets={k:ptr for k,(cls,ptr) in tx.items() if cls==187}
    need(set(targets)==set(desc) and all(p[0]==18700000 and p[2]==2 for p in targets.values()),"contract_trace")
    guids={p[1] for p in targets.values()};need(len(guids)==9,"contract_guid")
    paths=native.target_index(a.project,guids);rows=[];inline_guid=None
    before={}
    for k in ids:
        d=desc[k];payload=raw[k];guid=targets[k][1];path=paths[guid];meta=path.with_name(path.name+".meta")
        before[path]=zip2.fingerprint(path);before[meta]=zip2.fingerprint(meta)
        row=dict(d,payload_bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
        need(admission.candidate(path,native.reg.read(meta),18700000,guid,row,payload)==before[path],"contract_target")
        c=dict(guid=guid,native_file_id=18700000,width=d["width"],height=d["height"],depth=d["depth"],
            mipmap_count=d["source_mipmap_count"],graphics_format=d["source_format_enum"],has_original_source_pixels=True,
            source_storage=d["storage"],source_payload_bytes=len(payload),source_sampler=d["sampler"])
        c["subresources"]=prior.subresources(payload,c)
        if d["storage"]=="inline":inline_guid=guid
        rows.append(c)
    need(inline_guid is not None,"contract_inline")
    out["phase"]="exact_material_slots"
    manifest=a.zip2_checkout/"RAFT_FILE_MANIFEST.tsv"
    tables,types=native.links.load_tables(a.source,manifest)
    inline_slots=native.links.verify_native_array_slots(original(a.source,manifest),tables,types,trace,exported_texenvs(a.project),inline_guid)
    need(inline_slots==20,"contract_inline_refs")
    need(all(zip2.fingerprint(p)==v for p,v in before.items()),"contract_asset_mutation")
    rows.sort(key=lambda x:x["guid"]);counts,sizes,layers,sub=population(rows)
    source_space=color.original_color_space(a.original_settings);need(source_space==1,"contract_color_source")
    # Require source parity but do not change the export here. The production
    # B04 repair remains a distinct explicitly invoked action.
    data=dict(schema=SCHEMA,source_color_space=source_space,arrays=rows)
    out["phase"]="private_contract_write"
    target.parent.mkdir(parents=True,exist_ok=True);zip2.safe(target)
    with target.open("x",encoding="utf-8") as f:json.dump(data,f,sort_keys=True)
    need(read(target)==data,"contract_roundtrip")
    out.update(status="OBSERVED_P03_NATIVE_ARRAY_CONTRACT_V2",phase="complete",
        authenticated_owners=82,source_arrays=dict(counts),source_layers=dict(layers),source_bytes=dict(sizes),
        total_arrays=9,total_layers=52,total_bytes=sum(sizes.values()),subresources=sub,
        exact_native_target_admissions=9,exact_source_slots=28,inline_source_slots=20,source_color_space=source_space,
        private_contract_written=True,native_assets_and_metas_unchanged=True,original_settings_unchanged=True,
        original_guard_modified=False,full_b46_audit_executed=False,unity_executed=False,device=False,
        game=False,production=False,XAPK=False,original_identifiers_published=False,original_payloads_published=False)
def stage(a,out):
    evidence()
    # Only for the isolated CI replay: compare producer's private contract with
    # previously proved native export metadata, then build a fresh array-only project.
    old=read(a.work/"private-editor-array-contract-v2.json")
    new=read(a.project/RELATIVE)
    need(new["schema"]==SCHEMA and new["source_color_space"]==1,"contract_schema")
    population(new["arrays"])
    need([{k:v for k,v in r.items() if k!="subresources"} for r in new["arrays"]]==old["arrays"],"contract_prior_replay")
    a.project=a.probe_project
    prior.stage(a,out)
    (a.project/RELATIVE).parent.mkdir(parents=True,exist_ok=True)
    with (a.project/RELATIVE).open("x",encoding="utf-8") as f:json.dump(new,f,sort_keys=True)
    # Explicit pre-import Linear setting, no unrelated original settings copied.
    settings=a.project/"ProjectSettings/ProjectSettings.asset"
    raw=b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  serializedVersion: 26\n  m_ActiveColorSpace: 1\n"
    need(color.patch_settings_bytes(raw,1)==(raw,1),"contract_linear_seed")
    with settings.open("xb") as f:f.write(raw)
    expected=read(a.project/"private-array-probe-contract.json")
    for x,y in zip(expected["arrays"],new["arrays"]):
        need({k:v for k,v in x.items() if k!="asset_path"}==y,"contract_probe_digest")
    out.update(status="STAGED_P03_NATIVE_ARRAY_CONTRACT_V2_UNITY_PROBE",source_linear_seeded=True,
               contract_exact_prior_projection=True,subresource_digests_exact=572)
def verify(a,out):
    evidence();q=read(a.probe_project/"ProbeResults/gt-p03-contract-v2-safe.json")
    need(q["status"]=="OBSERVED_P03_NATIVE_ARRAY_EDITOR_GUARD_V2" and q["unityVersion"]=="2021.3.45f2"
         and q["playerColorSpace"]==q["activeColorSpace"]==1 and q["arrays"]==9 and q["layers"]==52
         and q["streamLayers"]==50 and q["inlineLayers"]==2 and q["sourceBytes"]==72702656 and q["subresources"]==572
         and q["samplerFieldsExact"]==54 and q["guidFileIdsExact"]==9 and q["readableArrays"]+q["unreadableArrays"]==9
         and q["readableSubresources"]==q["exactReadableSubresources"] and q["readableSubresources"]+q["unreadableSubresources"]==572
         and q["readableArrays"]==1 and q["exactReadableSubresources"]==22 and q["exactReadableBytes"]==2796256
         and not q["gamePlayerBuilt"] and not q["deviceRenderVerified"],"contract_editor")
    out.update(status="OBSERVED_P03_NATIVE_ARRAY_CONTRACT_V2_EDITOR",phase="complete",editor=q,
               source_linear_preserved=True,legacy_guard_replaced=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    import copy
    import hashlib
    # Authored full geometry only; no original bytes/identity in tests.
    depths=[8,8,8,8,6,4,4,4,2]
    rows=[]
    for i,d in enumerate(depths):
        raw=b"\0"*(1398128*d)
        c=dict(guid=f"{i+1:032x}",native_file_id=18700000,width=1024,height=1024,depth=d,
            mipmap_count=11,graphics_format=100,has_original_source_pixels=True,source_storage="inline" if i==8 else "stream",source_payload_bytes=len(raw))
        c["subresources"]=prior.subresources(raw,c);rows.append(c)
    assert population(rows)[3]==572
    for key,value in (("has_original_source_pixels",False),("source_storage","stream"),("source_payload_bytes",0),
                      ("native_file_id",2800000),("mipmap_count",10)):
        bad=copy.deepcopy(rows);bad[-1][key]=value
        try:population(bad)
        except ValueError:pass
        else:raise AssertionError("invalid V2 contract accepted")
    bad=copy.deepcopy(rows);bad[0]["subresources"][0]["mip"]=1
    try:population(bad)
    except ValueError:pass
    else:raise AssertionError("bad mip order accepted")
    print("GT_P03_NATIVE_CONTRACT_V2_CONTROLS_PASS=7")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--phase",choices=("produce","stage","verify"))
    for k in ("zip2-checkout","source","stream-source","original-settings","trace","project","work","probe-project","editor","out"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission")
    try:
        need(a.out.is_absolute() and not a.out.is_relative_to(a.project) and (a.probe_project is None or not a.out.is_relative_to(a.probe_project)),"contract_report")
        with (a.out.parent/("gt-p03-contract-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"produce":produce,"stage":stage,"verify":verify}[a.phase](a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if re.fullmatch(r"contract_[a-z_]+",str(e)) else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_NATIVE_CONTRACT_V2 "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith(("OBSERVED_","STAGED_")) else 2
if __name__=="__main__":raise SystemExit(main())
