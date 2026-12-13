#!/usr/bin/env python3
"""Same full-export native array assets -> isolated Android policy -> private bundle.

No production workflow, player, real game scripts or original shader draw.
"""
import argparse,contextlib,json,hashlib,shutil
from collections import Counter
from pathlib import Path
from scripts import gt_p03_split_source_bridge as bridge
from scripts import gt_p03_full_native_export_audit as full
from scripts import gt_native_array_contract_v2 as v2
from scripts import gt_p03_private_unity_array_probe as prior
from scripts import gt_verify_native_array_mips as bundlecheck
from scripts import gt_zip2_payloads as zip2
ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
FULL=ROOT/"p03-production-shaped-split-source-export-actual-49059350659.json"
POLICY=ROOT/"p03-authored-array-policy-v2-actual-49061062537.json"
need=bridge.need
def admission():
    bridge.admission();bridge.reverse_proof()
    for path,run in ((FULL,49059350659),(POLICY,49061062537)):
        r=full.read(path)
        need(r["run"]==run and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and r["artifact_crc_verified"] and r["independent_aggregate_pass"] and r["private_cleanup_pass"] and prior.canonical(r["observed"])==r["canonical_observed_json_digest"],"policy_prior")
    a=full.read(FULL);b=full.read(POLICY)["observed"]
    need(a["observed"]["source_slots"]==28 and a["shaped"]["inlined_meshes"]==2464 and not a["observed"]["full_bound_guard"]["ready_for_build"],"policy_full_scope")
    need(b["sourceFree"] and b["guardPasses"]==b["unchangedSnapshots"]==5 and b["rejections"]==4 and b["smallControlChanged"] and b["largeControlChanged"],"policy_authored_scope")
    return a
def capture(project):
    paths=[v2.RELATIVE]+[Path("Assets/Arrays/array-%02d.asset"%i) for i in range(9)]
    paths+= [p.with_name(p.name+".meta") for p in paths[1:]]
    return {p.as_posix():list(zip2.fingerprint(project/p)) for p in paths}
def stage(a):
    r=admission()
    need(all(full.read(a.reports/name)==r[k] for name,k in (("gt-p03-full-native-input-safe.json","source"),("gt-p03-shaped-input-safe.json","shaped"),("gt-p03-shaped-split-bridge-safe.json","observed"))),"policy_full_replay")
    need(a.project.is_absolute() and a.probe.is_absolute() and bridge.separate(a.project,a.probe) and not a.probe.exists(),"policy_stage_paths")
    doc=v2.read(a.project/v2.RELATIVE);need(doc["schema"]==v2.SCHEMA and doc["source_color_space"]==1,"policy_contract")
    v2.population(doc["arrays"])
    auth=bridge.real_authority_split(a.project,a.source,a.stream_source,a.original_settings,a.checkout,a.trace)
    need(len(auth.entries)==9 and sum(x.expected_slots for x in auth.entries.values())==28,"policy_authority")
    p=a.probe
    for d in ("Assets/Arrays","Assets/Editor/RaftAndroid","Packages","ProjectSettings","ProbeResults"):(p/d).mkdir(parents=True,exist_ok=False)
    expected=[]
    for i,row in enumerate(doc["arrays"]):
        e=auth.entries[row["guid"]]
        need(prior.subresources(e.payload,row)==row["subresources"],"policy_subresources")
        orig=e.path;meta=orig.with_name(orig.name+".meta");dest=p/("Assets/Arrays/array-%02d.asset"%i)
        for old,new,fp in ((orig,dest,e.asset_fingerprint),(meta,dest.with_name(dest.name+".meta"),e.meta_fingerprint)):
            shutil.copyfile(old,new);need(zip2.fingerprint(old)==zip2.fingerprint(new)==fp,"policy_copy")
        expected.append(dict(shape=[row[k] for k in ("width","height","depth","mipmap_count","graphics_format")],
            sampler=[row["source_sampler"][k] for k in bundlecheck.SAMPLER_FIELDS],length=len(e.payload),sha256=hashlib.sha256(e.payload).hexdigest()))
    shutil.copyfile(a.project/v2.RELATIVE,p/v2.RELATIVE)
    need(zip2.fingerprint(a.project/v2.RELATIVE)==zip2.fingerprint(p/v2.RELATIVE),"policy_contract_copy")
    c=v2.color.restore_color_space(a.project,v2.color.original_color_space(a.original_settings),apply=True)
    need(c["original_color_space"]==1 and c["parity_after"] and c["other_bytes_preserved"],"policy_b04")
    (p/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (p/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (p/"ProjectSettings/ProjectSettings.asset").write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  serializedVersion: 26\n  m_ActiveColorSpace: 1\n")
    for path in ("android-port/Experiments/GT/Editor/OriginalTextureArrayImportGuardV2.cs","android-port/Editor/AndroidTextureBudget.cs","android-port/Editor/AndroidColourTexturePolicy.cs","tools/gt_p03_original_array_policy/MipImportValidation.cs"):
        shutil.copyfile(path,p/"Assets/Editor/RaftAndroid"/Path(path).name)
    private={"expected":expected,"snapshot":capture(p)}
    need(len(private["snapshot"])==19 and sum(x["length"] for x in expected)==72702656,"policy_stage_count")
    with a.private.open("x") as f:json.dump(private,f,sort_keys=True)
    # No original data is inside Assets during license activation or other
    # non-target Editor calls. The guarded executeMethod imports it privately.
    pending=p/"PrivateOriginal";pending.mkdir(mode=0o700)
    (p/"Assets/Arrays").rename(pending/"Arrays")
    (p/v2.RELATIVE).rename(pending/"contract.json")
    need(not (p/"Assets/Arrays").exists() and not (p/v2.RELATIVE).exists(),"policy_private_stage")
    return dict(status="STAGED_P03_SHAPED_ORIGINAL_ARRAY_POLICY",original_arrays=9,original_slots=28,subresources=572,source_bytes=72702656,
        exact_full_export_replay=True,source_authentic_contract_copy=True,private_native_asset_and_meta_copies_exact=True,
        source_linear_applied=True,original_assets_outside_assets_until_guarded_entry=True,isolated_project=True,full_game_imported=False,production=False,game=False,device=False,XAPK=False)
def verify(a):
    admission();p=a.probe;d=full.read(a.private);q=full.read(p/"ProbeResults/array-policy-safe.json")
    need(q["status"]=="OBSERVED_P03_ORIGINAL_ARRAY_POLICY_V2" and q["phase"]=="complete" and q["unityVersion"]=="2021.3.45f2" and q["androidTarget"] and q["linear"] and q["androidVulkanOnly"],"policy_editor")
    need((q["arrays"],q["layers"],q["subresources"],q["readableArrays"],q["unreadableArrays"],q["sourceBytes"])==(9,52,572,1,8,72702656),"policy_editor_population")
    need(q["guardPasses"]==q["unchangedSnapshots"]==5 and q["largeControlChanged"] and q["smallControlChanged"] and q["smallUnaffectedByBudget"] and q["largeUnaffectedByCompression"],"policy_editor_checks")
    need(capture(p)==d["snapshot"],"policy_post_editor_original_bytes")
    expected=Counter()
    for x in d["expected"]:expected[((tuple(x["shape"]),tuple(x["sampler"])),x["length"],bytes.fromhex(x["sha256"]))]+=1
    need(sum(expected.values())==9 and sum(k[1]*n for k,n in expected.items())==72702656,"policy_expected_bundle")
    bundle=p/"ProbeResults/private-array-bundle/gt-p03-policy-arrays"
    zip2.safe(bundle);need(bundle.is_file() and 0<bundle.stat().st_size<=prior.MAX_BUNDLE and q["privateBundleBytes"]==bundle.stat().st_size,"policy_bundle")
    actual=bundlecheck.packaged_arrays(bundle)
    bundlecheck.verify_packaged_arrays(expected,actual)
    return dict(status="OBSERVED_P03_SHAPED_ORIGINAL_ARRAY_POLICY_AND_BUNDLE",editor=q,source_array_assets_metas_contract_exact_after_editor=True,
        original_bundle_arrays=9,original_bundle_bytes=72702656,original_bundle_subresources=572,exact_bundle_shape_format_payload_sampler_multiset=True,
        unreadable_gpu_pixels_not_readback_verified=True,original_identifiers_published=False,original_payloads_published=False,
        full_game_imported=False,production_workflow_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--phase",choices=("admission","stage","verify"),required=True)
    for k in ("project","source","stream-source","original-settings","checkout","trace","reports","probe","private","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.phase=="admission":admission();print("GT_P03_ORIGINAL_POLICY_ADMISSION_PASS");return
    try:
        need(a.out.is_absolute() and not a.out.exists(),"policy_out")
        with (a.out.parent/("gt-p03-original-policy-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.phase=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P03_ORIGINAL_POLICY_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_P03_ORIGINAL_POLICY_FAILURE "+type(e).__name__);raise SystemExit(2)
if __name__=="__main__":main()
