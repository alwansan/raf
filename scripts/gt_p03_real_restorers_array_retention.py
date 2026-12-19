#!/usr/bin/env python3
"""Actual selected production CPU restorers with source-bound native array retention.

This operates only on a fresh disposable full export. Re-authenticate prior
input shape and exact bridge before capturing authority. Never run a player,
all production restorers, or publish private identities. Keep a safe phase
receipt on failure; successful earlier observations are not a full PASS.
"""
import argparse,contextlib,json,os,shutil
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_p03_production_v2_integration as integration
from scripts import gt_p03_postrestorer_array_retention as retained
from scripts import gt_p03_split_source_bridge as bridge
from scripts import gt_zip2_payloads as zip2
from scripts import b04_restore_original_color_settings as b04
from scripts import b11_restore_original_color_gamuts as b11
from scripts import reembed_scene_bound_assets as scene
from scripts import restore_fmod_resource_layout as fmod

TEST=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-postrestorer-b46-integration-actual-49072788713.json")
PINS={
    Path("scripts/gt_p03_postrestorer_array_retention.py"):"7e8aecc7558fb5f12cad8788cdcbcfa87008bf7c",
    Path("scripts/gt_p03_production_v2_integration.py"):"6e71b5671dbfccfc2d93fae16fd37b2720097a25",
    Path("scripts/reembed_scene_bound_assets.py"):"5f170cad5f23fc971c09df92130791b6070f48e4",
    Path("scripts/restore_fmod_resource_layout.py"):"72b8ae290b0a3aefb71536074ca854e1d90a7455",
    Path("scripts/b04_restore_original_color_settings.py"):"ada921dc53b667f531e6787f38ae6bc97ea4171f",
    Path("scripts/b11_restore_original_color_gamuts.py"):"bc3169ff3aeb6d9b148e84ee849182fe859654b8",
}
def need(ok,code):
    if not ok:raise ValueError(code)
def admission():
    q=integration.admission()
    for p,h in PINS.items():need(integration.blob(integration.regular(p))==h,"restorer_pin")
    t=integration.read(TEST)
    need(t["run"]==49072788713 and t["head"]=="f8ff2024686e30fdbb494794b76fb62a6d9b1fbc" and t["conclusion"]=="success" and t["legacy_fixture_tests_passed"]==41 and t["integration_tests_passed"]==6,"authored_controls")
    return q
def actual(a,out):
    prior=admission();need(integration.read(a.source_report)==prior["source"] and integration.read(a.shape_report)==prior["shape"] and integration.read(a.bridge_report)==prior["split"],"prior_exact_replay")
    need(all(x.is_absolute() for x in (a.project,a.source,a.stream_source,a.original_settings,a.checkout,a.trace,a.source_report,a.shape_report,a.bridge_report,a.work,a.out)),"paths")
    need(a.project.is_relative_to(a.work) and not a.out.is_relative_to(a.work) and not a.out.exists(),"paths")
    for p in (a.project,a.source,a.stream_source,a.original_settings,a.checkout,a.trace,a.work,a.out):zip2.safe(p)
    contract=a.work/"contract-snapshot.json";snapshot=a.work/"array-retention-private.json"
    ns=SimpleNamespace(project=a.project,source=a.source,stream_source=a.stream_source,original_settings=a.original_settings,checkout=a.checkout,trace=a.trace,snapshot=snapshot,contract_snapshot=contract)
    out["phase"]="capture"
    integration.bind(a.project,a.bridge_report,contract)
    out["capture"]=retained.capture(ns)
    initial=integration.regular(snapshot);initial_contract=integration.regular(contract)
    doc=integration.read(snapshot);cd=integration.digest(integration.contract_bytes(a.project))
    need(len(doc["entries"])==9 and sum(e["slots"] for e in doc["entries"].values())==28,"capture_population")
    checks=[]
    def boundary(phase):
        out["phase"]=phase
        need(integration.regular(snapshot)==initial and integration.regular(contract)==initial_contract,"private_snapshot_drift")
        retained.validate(a.project,doc,cd,9,28);integration.verify_contract(a.project,contract)
        checks.append(phase);out["exact_array_slot_retention_boundaries"]=list(checks)
    boundary("after_capture")
    out["phase"]="b04_original_linear"
    out["b04"]=b04.restore_color_space(a.project,b04.original_color_space(a.original_settings),apply=True)
    need(out["b04"]["parity_after"] and out["b04"]["other_bytes_preserved"] and out["b04"]["original_color_space"]==1,"b04")
    boundary("after_b04")
    out["phase"]="b11_original_srgb"
    b04.original_color_space(a.original_settings)
    out["b11"]=b11.restore_gamut(a.project,apply=True)
    need(out["b11"]["parity_after"] and out["b11"]["other_project_settings_bytes_preserved"] and not out["b11"]["original_assets_changed"],"b11")
    boundary("after_b11")
    out["phase"]="scene_reembed"
    result=scene.plan(a.project)
    out["scene_reembed"]=scene.apply(result,a.work/"scene-backup")
    need(out["scene_reembed"]["applied"] and out["scene_reembed"]["logical_object_fingerprints_unchanged"] and out["scene_reembed"]["installed_object_fingerprints_verified"] and out["scene_reembed"]["source_meta_bytes_preserved"],"scene")
    del result
    boundary("after_scene_reembed")
    out["phase"]="fmod_layout"
    out["fmod"]=fmod.restore(a.project,apply=True)
    need(out["fmod"]["applied"] and out["fmod"]["platforms"]==15 and out["fmod"]["asset_meta_files"]==30 and out["fmod"]["asset_and_meta_bytes_unchanged"],"fmod")
    boundary("after_fmod")
    out["phase"]="late_whole_tree"
    ns.phase="audit";out["audit"]=retained.recheck(ns)
    need(out["audit"]["whole_tree"]["export_texture_guid_target_integrity_verified"] and not out["audit"]["whole_tree"]["ready_for_build"],"late_audit")
    boundary("after_late_audit")
    # Stage the exact shared Editor entry into the disposable candidate and
    # run the already-admitted reversible V2 edit; no Unity process.
    out["phase"]="stage"
    entry=a.project/integration.REL/integration.BUILD.name
    need(not entry.exists() and not entry.is_symlink(),"stage_collision")
    shutil.copyfile(integration.BUILD,entry)
    integration.stage(a.project,contract)
    boundary("after_editor_staging")
    out["phase"]="candidate_relocation"
    candidate=a.work/"unity-candidate"
    need(not candidate.exists(),"candidate_collision")
    # Rename, not copy, to avoid duplicating the 7GB+ private export.
    a.project.rename(candidate);ns.project=candidate
    integration.verify(candidate,contract)
    ns.phase="verify";out["final"]=retained.recheck(ns)
    need(integration.regular(snapshot)==initial and integration.regular(contract)==initial_contract,"private_snapshot_drift")
    need(out["final"]["status"]=="OBSERVED_FINAL_STAGED_ARRAY_RETENTION" and out["final"]["arrays"]==9 and out["final"]["slots"]==28,"final")
    out.update(status="OBSERVED_P03_REAL_SELECTED_RESTORERS_ARRAY_RETENTION",phase="complete",
        prior_full_shape_and_bridge_replayed=True,exact_final_array_meta_slot_uv_contract_retained=True,
        selected_restorers_executed=4,private_candidate_relocation_verified=True,full_production_restorer_sequence_executed=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--preflight",action="store_true")
    for k in ("project","source","stream-source","original-settings","checkout","trace","source-report","shape-report","bridge-report","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.preflight:admission();retained.selftest();print("GT_P03_REAL_RETENTION_PREFLIGHT_PASS");return
    out=dict(status="INCONCLUSIVE_P03_REAL_SELECTED_RESTORERS_ARRAY_RETENTION",phase="admission",unity_executed=False,production_workflow_executed=False,production=False,game=False,device=False,XAPK=False,original_identifiers_published=False,original_payloads_published=False,full_production_restorer_sequence_executed=False)
    code=0
    try:
        with (a.work/"retention-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):actual(a,out)
    except Exception as e:
        out["rejection_type"]=type(e).__name__;code=2
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_P03_REAL_SELECTED_RESTORERS_RETENTION_SAFE "+json.dumps(out,sort_keys=True))
    raise SystemExit(code)
if __name__=="__main__":main()
