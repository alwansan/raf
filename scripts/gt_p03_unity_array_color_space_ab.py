#!/usr/bin/env python3
"""Source-authenticated color space A/B on fresh copies of the nine native arrays.
Original strict import guard and production pipeline remain unchanged.
"""
import argparse,contextlib,json,re,shutil
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_p03_private_unity_array_probe as old
from scripts import b04_restore_original_color_settings as color
from scripts import gt_verify_native_array_mips as bundlecheck
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels

BLOCKED=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-unity-array-shape-format-blocked-49035826125.json")
def need(ok,reason):
    if not ok:raise ValueError(reason)
def read(p,limit=1024**2):return json.loads(pixels.bounded_snapshot(p,limit))
def snapshot(root):
    paths=sorted(p for p in (root/"Assets/Arrays").iterdir())
    need(len(paths)==18 and all(p.is_file() and not p.is_symlink() for p in paths),"ab_asset_population")
    return {p.name:list(zip2.fingerprint(p)) for p in paths}
def stage(a,out):
    b=read(BLOCKED);need(b["run"]==49035826125 and b["observed"]["failureCode"]=="ShapeFormat" and
        b["private_cleanup_pass"] and b["prior_native_export_exact_replayed"],"ab_prior")
    old.stage(a,out)
    need(not a.linear.exists() and a.linear.parent==a.project.parent,"ab_private_path")
    shutil.copytree(a.project,a.linear)
    expected=snapshot(a.project);need(snapshot(a.linear)==expected,"ab_copy_drift")
    for p,arm in ((a.project,"baseline"),(a.linear,"source_linear")):
        (p/"ProbeResults/diagnostic-arm.txt").write_text(arm+"\n")
    need((a.project/"private-array-probe-contract.json").read_bytes()==(a.linear/"private-array-probe-contract.json").read_bytes(),"ab_contract_drift")
    (a.work/"private-ab-assets.json").write_text(json.dumps(expected,sort_keys=True))
    out.update(status="STAGED_P03_ARRAY_COLOR_AB",two_fresh_projects=True,asset_pairs=9,exact_initial_asset_copies=True)
def settings(a,out):
    old.prior(a)
    orig=a.work/"input/Raft/Raft_Data/globalgamemanagers"
    expected=color.original_color_space(orig)
    need(expected==1,"ab_source_color")
    baseline=read(a.project/"ProbeResults/gt-p03-color-arm-safe.json")
    need(baseline["status"]=="OBSERVED_P03_ARRAY_COLOR_SPACE_ARM" and baseline["arm"]=="baseline","ab_baseline")
    settings=a.project/"ProjectSettings/ProjectSettings.asset"
    raw=pixels.bounded_snapshot(settings,color.MAX_PROJECT_SETTINGS_BYTES)
    patched,before=color.patch_settings_bytes(raw,expected)
    need(before==baseline["playerColorSpace"],"ab_baseline_setting_drift")
    expected_assets=read(a.work/"private-ab-assets.json")
    need(snapshot(a.linear)==expected_assets,"ab_copy_drift")
    # Copy only generated ProjectSettings, never imported Library/Temp state.
    # Compare exact every setting file except the single color scalar.
    src=a.project/"ProjectSettings";dst=a.linear/"ProjectSettings"
    need(not (a.linear/"Library").exists() and not (a.linear/"Temp").exists(),"ab_not_fresh")
    files=[p for p in src.rglob("*") if p.is_file()]
    need(0<len(files)<=128 and all(not p.is_symlink() and p.stat().st_size<=8*1024**2 for p in files),"ab_settings_scope")
    shutil.rmtree(dst);shutil.copytree(src,dst)
    (dst/"ProjectSettings.asset").write_bytes(patched)
    for p in files:
        other=dst/p.relative_to(src)
        need(other.read_bytes()==(patched if p==settings else p.read_bytes()),"ab_other_settings_drift")
    need(snapshot(a.linear)==expected_assets,"ab_copy_drift")
    out.update(status="STAGED_P03_SOURCE_LINEAR_SETTINGS",source_color_space=expected,baseline_color_space=before,
        settings_byte_changes=sum(x!=y for x,y in zip(raw,patched)),fresh_library=True,other_settings_exact=True,
        native_asset_copies_exact=True,source_color_space_sha_verified=True,baseline_asset_files_unchanged=snapshot(a.project)==expected_assets)
def arm(q,contract,arm):
    need(q["status"]=="OBSERVED_P03_ARRAY_COLOR_SPACE_ARM" and q["arm"]==arm and q["phase"]=="complete" and q["unityVersion"]=="2021.3.45f2" and q["androidVulkanOnly"],"ab_arm_status")
    need(q["playerColorSpace"] in (0,1) and q["activeColorSpace"] in (0,1, -1) and type(q["graphicsDeviceType"]) is int,"ab_color_enum")
    need(not q["gamePlayerBuilt"] and not q["deviceRenderVerified"] and not q["originalBytesPublished"],"ab_false_claim")
    need(len(q["observations"])==len(contract)==9,"ab_arm_population")
    rows=[];counts=Counter();api=Counter();serialized=Counter();readable=Counter()
    for i,(o,c) in enumerate(zip(q["observations"],contract)):
        need(o["ordinal"]==i and [o[k] for k in ("sourceWidth","sourceHeight","sourceDepth","sourceMips","sourceFormat")]==[c[k] for k in ("width","height","depth","mipmap_count","graphics_format")],"ab_source_join")
        dims=[o[k] for k in ("actualWidth","actualHeight","actualDepth","actualMips")]
        need(all(type(v) is int and 0<v<=16384 for v in dims) and type(o["apiFormat"]) is int and -1<=o["apiFormat"]<=4096,"ab_actual_extent")
        d=dims==[c[k] for k in ("width","height","depth","mipmap_count")]
        f=o["apiFormat"]==c["graphics_format"]
        need(o["dimensionsExact"]==d and o["apiFormatExact"]==f and type(o["identityExact"]) is bool and type(o["readable"]) is bool and 0<=o["samplerExact"]<=6,"ab_derived_mismatch")
        n=c["depth"]*c["mipmap_count"];r=o["readableCompared"];e=o["readableExact"]
        need(r==(n if o["readable"] and d and f else 0) and 0<=e<=r and 0<=o["readableExactBytes"]<=c["source_payload_bytes"],"ab_readable_counts")
        strict=o["identityExact"] and d and f and o["samplerExact"]==6 and (not o["readable"] or e==n)
        need(o["strictExact"]==strict,"ab_strict_gate")
        present=o["serializedFormatPresent"];sv=o["serializedFormat"]
        need(type(present) is bool and type(sv) is int and (-1<=sv<=4096 if present else sv==-1),"ab_serialized_enum")
        api[str(c["graphics_format"])+"->"+str(o["apiFormat"])]+=1
        serialized[str(c["graphics_format"])+"->"+(str(sv) if present else "unavailable")]+=1
        for k,v in (("identity_exact",o["identityExact"]),("dimensions_exact",d),("api_format_exact",f),("strict_exact",strict)):
            counts[k]+=int(v)
        counts["sampler_fields_exact"]+=o["samplerExact"]
        for key,actual,expected in zip(("width","height","depth","mips"),dims,[c[k] for k in ("width","height","depth","mipmap_count")]):counts[key+"_exact"]+=int(actual==expected)
        readable["readable_arrays"]+=int(o["readable"]);readable["readable_subresources_compared"]+=r
        readable["readable_subresources_exact"]+=e;readable["readable_bytes_exact"]+=o["readableExactBytes"]
        rows.append((d,f,strict,o["apiFormat"]))
    need(q["allStrictExact"]==(counts["strict_exact"]==9),"ab_strict_gate")
    eligible=arm=="source_linear" and counts["identity_exact"]==counts["dimensions_exact"]==9 and counts["sampler_fields_exact"]==54
    need(q["diagnosticBundleAttempted"]==eligible and q["diagnosticBundleBuilt"]==eligible and (q["privateBundleBytes"]>0)==eligible,"ab_bundle_arm")
    return dict(player_color_space=q["playerColorSpace"],active_color_space=q["activeColorSpace"],graphics_device_type=q["graphicsDeviceType"],
        counts=dict(counts),api_format_transitions=dict(api),serialized_format_transitions=dict(serialized),readable=dict(readable),
        diagnostic_bundle_built=q["diagnosticBundleBuilt"],all_strict_exact=q["allStrictExact"]),rows
def bundle_observation(expected,observed):
    def partition(inv,kind):
        out=Counter()
        for ((shape,sampler),size,digest),count in inv.items():
            key=(shape[:-1],size,digest) if kind=="bytes_ignore_format" else (shape,size,digest) if kind=="bytes_with_format" else (shape[:-1],sampler,size,digest)
            out[key]+=count
        return out
    e=partition(expected,"bytes_ignore_format");o=partition(observed,"bytes_ignore_format")
    same=sum((e&o).values())
    ef=partition(expected,"bytes_with_format");of=partition(observed,"bytes_with_format")
    es=partition(expected,"sampler_ignore_format");os=partition(observed,"sampler_ignore_format")
    # Full inventory is a multiset; do not associate arbitrary duplicate data by order.
    return dict(arrays=sum(observed.values()),payload_bytes=sum(k[1]*n for k,n in observed.items()),
        exact_shape_payload_ignore_format=same,exact_shape_format_payload=sum((ef&of).values()),
        exact_shape_payload_sampler_ignore_format=sum((es&os).values()),exact_full_inventory=sum((expected&observed).values()),
        exact_full_multiset=expected==observed,byte_multiset_ignore_format_exact=e==o)
def verify(a,out):
    old.prior(a);c=read(a.project/"private-array-probe-contract.json")["arrays"]
    need(read(a.linear/"private-array-probe-contract.json")["arrays"]==c,"ab_contract_drift")
    b,br=arm(read(a.project/"ProbeResults/gt-p03-color-arm-safe.json"),c,"baseline")
    l,lr=arm(read(a.linear/"ProbeResults/gt-p03-color-arm-safe.json"),c,"source_linear")
    st=read(a.work.parent/"gt-p03-ab-settings-safe.json")
    need(st["status"]=="STAGED_P03_SOURCE_LINEAR_SETTINGS" and st["source_color_space"]==l["player_color_space"]==1 and st["baseline_color_space"]==b["player_color_space"] and st["other_settings_exact"],"ab_settings_evidence")
    expected_assets=read(a.work/"private-ab-assets.json")
    unchanged=snapshot(a.project)==expected_assets and snapshot(a.linear)==expected_assets
    need(unchanged,"ab_import_asset_bytes_changed")
    distinct=b["player_color_space"]!=l["player_color_space"]
    bc=sum(not x[1] and y[1] for x,y in zip(br,lr));regressed=sum(x[1] and not y[1] for x,y in zip(br,lr))
    diag=None
    if l["diagnostic_bundle_built"]:
        bundle=a.linear/"ProbeResults/private-array-bundle/gt-p03-array-probe"
        zip2.safe(bundle);q=read(a.linear/"ProbeResults/gt-p03-color-arm-safe.json")
        need(bundle.is_file() and bundle.stat().st_size==q["privateBundleBytes"] and 0<bundle.stat().st_size<=old.MAX_BUNDLE,"ab_bundle_extent")
        diag=bundle_observation(old.inventory(a),bundlecheck.packaged_arrays(bundle))
    # Diagnostic success is separate from admission; no format-only waiver.
    accepted=l["all_strict_exact"] and diag is not None and diag["exact_full_multiset"]
    out.update(status="OBSERVED_P03_ARRAY_COLOR_SPACE_AB",phase="complete",baseline=b,source_linear=l,
        distinct_color_space_intervention=distinct,settings_byte_changes=st["settings_byte_changes"],
        api_format_recovered=bc,api_format_regressed=regressed,exact_native_asset_bytes_unchanged=unchanged,
        source_linear_bundle=diag,strict_editor_and_bundle_parity=accepted,
        baseline_reproduces_shape_format_rejection=(b["counts"]["dimensions_exact"]!=9 or b["counts"]["api_format_exact"]!=9),
        full_game_materials_imported=False,device=False,game=False,production=False,XAPK=False,game_player_built=False,
        original_payloads_published=False,original_identifiers_published=False)
def selftest():
    d=b"a"*32;sam=(1,2,0.0,0,0,0);k=(((4,4,2,1,100),sam),32,d)
    a=Counter({k:1});assert bundle_observation(a,a)["exact_full_multiset"]
    other=(((4,4,2,1,101),sam),32,d)
    r=bundle_observation(a,Counter({other:1}));assert r["byte_multiset_ignore_format_exact"] and r["exact_shape_format_payload"]==0 and not r["exact_full_multiset"]
    r=bundle_observation(a,Counter({(k[0],32,b"b"*32):1}));assert not r["byte_multiset_ignore_format_exact"]
    r=bundle_observation(a,Counter({((k[0][0],(2,2,0.0,0,0,0)),32,d):1}));assert r["exact_shape_format_payload"]==1 and r["exact_shape_payload_sampler_ignore_format"]==0
    assert not bundle_observation(a,Counter({k:2}))["exact_full_multiset"]
    y=b"%YAML 1.1\n--- !u!129 &1\nPlayerSettings:\n  m_ActiveColorSpace: 0\n  other: 12\n"
    p,v=color.patch_settings_bytes(y,1);assert v==0 and len(p)==len(y) and sum(x!=z for x,z in zip(p,y))==1
    p,v=color.patch_settings_bytes(p,1);assert v==1
    print("GT_P03_ARRAY_COLOR_AB_CONTROLS_PASS=7")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--phase",choices=("stage","settings","verify"))
    for k in ("work","project","linear","editor","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission")
    try:
        with (a.out.parent/("gt-p03-ab-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"settings":settings,"verify":verify}[a.phase](a,out)
    except Exception as e:
        s=str(e);out.update(failure_type=type(e).__name__,failure_reason=s if re.fullmatch(r"ab_[a-z_]+",s) else "private_failure")
        out["status"]="INCONCLUSIVE"
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_ARRAY_COLOR_AB "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith(("STAGED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
