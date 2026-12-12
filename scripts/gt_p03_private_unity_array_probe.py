#!/usr/bin/env python3
"""Stage only nine previously verified native arrays, independently verify private Android bundle."""
import argparse,contextlib,hashlib,json,re,shutil
from collections import Counter
from pathlib import Path
from scripts import gt_verify_original_native_array_export_v2 as native
from scripts import gt_recover_original_array_storage_v2 as source
from scripts import gt_compare_original_bc3_to_flipbook_pixels as layout
from scripts import gt_verify_native_array_mips as bundlecheck
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-native-array-export-actual-49033926478.json")
MAX_BUNDLE=256*1024**2
def need(ok,reason):
    if not ok:raise ValueError(reason)
def canonical(x):
    return "sha256:"+hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def prior(a):
    r=json.loads(PRIOR.read_text())
    need(r["run"]==49033926478 and r["artifact_digest_locally_verified"] and r["independent_aggregate_pass"],"unity_prior")
    for k,d in (("observed","canonical_observed_json_digest"),("stage_observed","canonical_stage_json_digest")):
        need(canonical(r[k])==r[d],"unity_prior_digest")
    need(json.loads((a.work.parent/"gt-p03-native-safe.json").read_text())==r["observed"] and
         json.loads((a.work.parent/"gt-p03-native-stage-safe.json").read_text())==r["stage_observed"],"unity_replay_drift")
    return r
def subresources(raw,row):
    w,h,d,m=(row[k] for k in ("width","height","depth","mipmap_count"))
    out=[];cursor=0
    for layer in range(d):
        for mip in range(m):
            off,n=layout.mip_range(w,h,d,m,layer,mip,"slice_major")
            need(off==cursor and off+n<=len(raw),"unity_subresource_extent")
            out.append(dict(layer=layer,mip=mip,bytes=n,sha256=hashlib.sha256(raw[off:off+n]).hexdigest()))
            cursor+=n
    need(cursor==len(raw),"unity_subresource_extent")
    return out
def exact_pairs(a):
    doc=json.loads(pixels.bounded_snapshot(a.work/"private-editor-array-contract-v2.json",1024**2))
    src=json.loads(pixels.bounded_snapshot(a.work/"payloads/private-native-source.json",1024**2))
    trace=json.loads(pixels.bounded_snapshot(a.work/"private-trace.json",64*1024**2))
    _,targets=native.links.trace_targets(trace)
    rows={r["guid"]:r for r in doc["arrays"]}
    need(doc["schema"]==native.SCHEMA and src["schema"]=="GT_PRIVATE_P03_NATIVE_ARRAY_SOURCE_V2" and len(rows)==len(doc["arrays"])==len(src["arrays"])==9,"unity_contract")
    seen=set()
    for row in src["arrays"]:
        key=(row["source_owner"],row["source_path_id"]);cls,ptr=targets[key];guid=ptr[1]
        need(cls==187 and ptr[0]==18700000 and ptr[2]==2 and guid in rows and guid not in seen,"unity_identity")
        seen.add(guid);c=rows[guid]
        need(c["native_file_id"]==18700000 and c["has_original_source_pixels"] and c["source_storage"]==row["storage"] and
             c["source_payload_bytes"]==row["payload_bytes"] and c["source_sampler"]==row["sampler"] and
             all(c[k]==row[k] for k in ("width","height","depth")) and c["mipmap_count"]==row["source_mipmap_count"] and
             c["graphics_format"]==row["source_format_enum"],"unity_contract_join")
        raw=source.read_stage(a.work/"payloads",row)
        yield c,row,raw
    need(seen==set(rows),"unity_identity")
def stage(a,out):
    prior(a)
    need(a.project.is_absolute() and not a.project.exists() and not a.project.is_relative_to(a.work) and
         a.editor.is_file() and not a.editor.is_symlink(),"unity_private_project")
    pairs=sorted(exact_pairs(a),key=lambda p:p[0]["guid"])
    paths=native.target_index(a.work/"project/ExportedProject",{x[0]["guid"] for x in pairs})
    a.project.mkdir();p=a.project
    for directory in ("Assets/Arrays","Assets/Editor","Packages","ProjectSettings","ProbeResults"):
        (p/directory).mkdir(parents=True)
    rows=[];n=0;total=0
    for i,(c,s,raw) in enumerate(pairs):
        orig=paths[c["guid"]];meta=orig.with_name(orig.name+".meta")
        native.native_payload(pixels.bounded_snapshot(orig,2*len(raw)+1024**2).decode("utf-8-sig").replace("\r\n","\n"),s,raw)
        rel=f"Assets/Arrays/array-{i:02d}.asset";dest=p/rel
        for old,new in ((orig,dest),(meta,dest.with_name(dest.name+".meta"))):
            shutil.copyfile(old,new)
            need(zip2.fingerprint(old)==zip2.fingerprint(new),"unity_copy_digest")
        subs=subresources(raw,c);n+=len(subs);total+=len(raw)
        rows.append(dict(c,asset_path=rel,subresources=subs))
    need(len(rows)==9 and n==572 and total==72702656,"unity_stage_population")
    data=dict(schema="GT_PRIVATE_UNITY_ARRAY_PROBE_V2",arrays=rows)
    (p/"private-array-probe-contract.json").write_text(json.dumps(data,sort_keys=True))
    shutil.copyfile(a.editor,p/"Assets/Editor/OriginalArrayStorageValidationV2.cs")
    (p/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (p/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    need(len(list((p/"Assets/Arrays").iterdir()))==18 and json.loads((p/"private-array-probe-contract.json").read_text())==data,"unity_stage_population")
    out.update(status="STAGED_P03_ISOLATED_UNITY_ARRAY_PROBE",phase="complete",prior_native_export_exact=True,
               arrays=9,original_bytes=total,subresources=n,private_asset_copies_exact=True,unity_executed=False,game=False,device=False,XAPK=False)
def inventory(a):
    expected=Counter()
    for c,row,raw in exact_pairs(a):
        shape=tuple(row[k] for k in ("width","height","depth","source_mipmap_count","source_format_enum"))
        sampler=tuple(row["sampler"][k] for k in bundlecheck.SAMPLER_FIELDS)
        expected[(shape,sampler),len(raw),hashlib.sha256(raw).digest()]+=1
    need(sum(expected.values())==9 and sum(k[1]*n for k,n in expected.items())==72702656,"unity_expected_inventory")
    return expected
def verify(a,out):
    prior(a);p=a.project;out["phase"]="editor_report"
    q=json.loads(pixels.bounded_snapshot(p/"ProbeResults/gt-p03-editor-safe.json",65536))
    need(q["status"]=="OBSERVED_P03_UNITY_ARRAY_IMPORT_AND_PRIVATE_ANDROID_BUNDLE" and q["phase"]=="complete" and
         q["unityVersion"]=="2021.3.45f2" and q["editorImportVerified"] and q["privateAndroidArrayBundleBuilt"] and q["androidVulkanOnly"],"unity_editor_status")
    for k,v in (("arrays",9),("layers",52),("mipSubresources",572),("sourceBytes",72702656),("guidFileIdExact",9),("shapeFieldsExact",45),("samplerFieldsExact",54)):
        need(type(q[k]) is int and q[k]==v,"unity_editor_population")
    need(q["readableArrays"]+q["unreadableArrays"]==9 and q["readableSubresources"]+q["unreadableSubresources"]==572 and
         q["exactReadableSubresources"]==q["readableSubresources"] and 0<=q["exactReadableBytes"]<=72702656 and
         not q["gamePlayerBuilt"] and not q["deviceRenderVerified"] and not q["originalBytesPublished"],"unity_editor_population")
    out["phase"]="android_bundle_comparison"
    bundle=p/"ProbeResults/private-array-bundle/gt-p03-array-probe"
    zip2.safe(bundle)
    need(bundle.is_file() and 0<bundle.stat().st_size<=MAX_BUNDLE and bundle.stat().st_size==q["privateBundleBytes"],"unity_bundle_extent")
    expected=inventory(a);observed=bundlecheck.packaged_arrays(bundle)
    bundlecheck.verify_packaged_arrays(expected,observed)
    need(sum(observed.values())==9,"unity_bundle_population")
    out.update(status="OBSERVED_P03_EDITOR_AND_ANDROID_BUNDLE_ARRAY_PARITY",phase="complete",editor_import_verified=True,
        editor_version=q["unityVersion"],android_vulkan_target=True,editor_arrays=9,editor_layers=52,editor_subresources=572,
        editor_guid_file_id_exact=9,editor_shape_fields_exact=45,editor_sampler_fields_exact=54,
        editor_readable_arrays=q["readableArrays"],editor_unreadable_arrays=q["unreadableArrays"],
        editor_readable_subresources=q["readableSubresources"],editor_unreadable_subresources=q["unreadableSubresources"],
        editor_exact_readable_subresources=q["exactReadableSubresources"],editor_exact_readable_bytes=q["exactReadableBytes"],
        android_bundle_arrays=9,android_bundle_payload_bytes=72702656,android_bundle_subresources=572,
        android_bundle_exact_source_payload_multiset=True,android_bundle_exact_source_sampler_multiset=True,
        private_bundle_size=q["privateBundleBytes"],full_game_materials_imported=False,game_player_built=False,
        device_render_verified=False,original_payloads_published=False,original_identifiers_published=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    raw=bytes(range(32));r=dict(width=4,height=4,depth=2,mipmap_count=1)
    q=subresources(raw,r)
    assert len(q)==2 and q[0]["sha256"]==hashlib.sha256(raw[:16]).hexdigest() and q[1]["sha256"]==hashlib.sha256(raw[16:]).hexdigest()
    try:subresources(raw[:-1],r)
    except ValueError:pass
    else:raise AssertionError("truncated source")
    try:subresources(raw+b"x",r)
    except ValueError:pass
    else:raise AssertionError("trailing source")
    k=(((4,4,2,1,100),(1,1,0.0,0,0,0)),32,hashlib.sha256(raw).digest())
    bundlecheck.verify_packaged_arrays(Counter({k:1}),Counter({k:1}))
    for bad in (Counter(),Counter({k:2}),Counter({(k[0],32,bytes(32)):1}),
                Counter({((k[0][0],(2,1,0.0,0,0,0)),32,k[2]):1})):
        try:bundlecheck.verify_packaged_arrays(Counter({k:1}),bad)
        except ValueError:pass
        else:raise AssertionError("nonexact bundle admitted")
    print("GT_P03_UNITY_ARRAY_AUTHORED_CONTROLS_PASS=8")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--phase",choices=("stage","verify"))
    for k in ("work","project","editor","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission")
    try:
        need(a.out.is_absolute() and not a.out.is_relative_to(a.project) and not a.out.is_relative_to(a.work),"unity_output")
        with (a.out.parent/("gt-p03-unity-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.phase=="stage" else verify)(a,out)
    except Exception as e:
        s=str(e);out.update(failure_type=type(e).__name__,failure_reason=s if re.fullmatch(r"(?:unity_[a-z_]+|android_bundle_original_array_(?:payload|sampler)_mismatch)",s) else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_UNITY_ARRAY "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith(("STAGED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
