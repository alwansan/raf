#!/usr/bin/env python3
"""Private production-shaped input preparation and audit, no player or production workflow."""
import argparse
import contextlib
import json
import shutil
from pathlib import Path
from scripts import gt_p03_full_native_export_audit as full
from scripts import gt_p03_split_source_bridge as bridge
from scripts import gt_p03_private_unity_array_probe as prior
from scripts import gt_zip2_payloads as zip2
from scripts import gt_stage_serialized_owners as owners
from scripts import fetch_verified_mesh_ranges as fetch
from scripts import inline_verified_mesh_ranges as inline
from scripts import audit_original_mesh_positions as positions

ROOT=Path("clients/GT/sessions/20261129-top-material-engine-context")
NEED=bridge.need
def admission():
    bridge.admission();bridge.reverse_proof()
    r=full.read(ROOT/"p03-split-source-bridge-actual-49058507208.json")
    NEED(r["run"]==49058507208 and r["artifact_digest_locally_verified"] and r["artifact_crc_verified"] and r["independent_aggregate_pass"] and prior.canonical(r["observed"])==r["canonical_observed_json_digest"],"split_bridge_actual")
    q=r["observed"]
    NEED(q["authored_controls"]==14 and q["authority_reverse_exact"] and q["source_free"] and not q["actual_original_split_export_audited"],"split_bridge_actual")
def snapshot(root,keys):
    return {k:zip2.fingerprint(root/k) for k in keys}
def prepare(a):
    admission()
    pins=zip2.manifest(a.checkout);m=full.read(a.manifest)
    NEED(m["statistics"]["source_meshes"]==4708 and m["statistics"]["lfs_streamed_meshes"]==2464 and m["statistics"]["source_headers"]==83 and m["statistics"]["verified_range_bytes"]==695019600 and len(m["streams"])==14,"shape_manifest")
    NEED(set(m["headers"])==set(owners.OWNERS)|{"globalgamemanagers"},"shape_headers")
    source=full.source_snapshot(a.source,a.checkout)
    NEED(full.read(a.source_receipt)==full.source_report(source),"shape_source_receipt")
    NEED(bridge.separate(a.source,a.owners) and bridge.separate(a.source,a.cache) and bridge.separate(a.owners,a.cache) and not a.owners.exists() and not a.cache.exists(),"shape_paths")
    # Reconstitute the exact original owner population from immutable ZIP2
    # (the production workflow uses this same stage function).
    staged=owners.stage(a.checkout/"Raft/Raft_Data",a.checkout/"RAFT_FILE_MANIFEST.tsv",a.owners)
    NEED(staged["selected_owners"]==82 and staged["all_82_serialized_owners"],"shape_owners")
    setting=a.owners/"globalgamemanagers";shutil.copyfile(a.source/"globalgamemanagers",setting)
    preserved=snapshot(a.owners,m["headers"])
    NEED(all(preserved[k]==pins["Raft_Data/"+k][1:] for k in preserved),"shape_pristine")
    # No GH_TOKEN and no LFS fallback: ensure each provider is the exact
    # complete original before the existing local-only fetch path is called.
    NEED(all(zip2.fingerprint(a.source/k)==(v["size"],v["sha256"]) for k,v in m["streams"].items()),"shape_provider_pin")
    r=fetch.fetch(m,a.source,a.cache,"")
    NEED(r["remote_range_bytes"]==r["remote_chunks"]==0 and r["reused_full_providers"]==14 and r["verified_range_bytes"]==695019600 and r["range_sha256_verified"] and not r["whole_object_fallback_allowed"],"shape_fetch")
    i=inline.inline_headers(a.source,m,a.cache)
    NEED(i["inlined_original_meshes"]==2464 and i["original_object_ids_and_external_references_unchanged"] and i["fabricated_whole_stream_files"]==i["verified_whole_scene_streams_restored"]==0,"shape_inline")
    p=positions.audit(a.source,4708)
    NEED(not p["parse_errors"] and p["position_status"]["meshes"]==4708 and not p["position_status"].get("vertex-count-mismatch") and not p["position_status"].get("nonfinite-or-invalid-position"),"shape_positions")
    NEED(snapshot(a.owners,m["headers"])==preserved,"shape_pristine_after")
    changed=0
    for n,fp in source.items():
        rel=Path(n).relative_to("Raft_Data")
        got=zip2.fingerprint(a.source/rel)
        if list(got)!=fp:
            NEED(rel.as_posix() in m["headers"],"shape_nonheader_mutation")
            changed+=1
    NEED(0<changed<=83,"shape_changed_count")
    shutil.rmtree(a.cache)
    return dict(status="OBSERVED_P03_PRODUCTION_SHAPED_PRIVATE_INPUT",initial_graphics_files=134,managed_files=151,pristine_owners=82,pristine_settings_exact=True,
        local_stream_providers=14,verified_range_bytes=695019600,inlined_meshes=2464,mesh_position_population=4708,
        finite_meshes=p["position_status"].get("finite",0),empty_original_meshes=p["position_status"].get("empty-original",0),changed_working_headers=changed,
        unchanged_nonheader_files=285-83,unchanged_original_objects=i["verified_unchanged_original_objects"],all_pristine_owners_exact=True,
        all_nonheader_inputs_exact=True,remote_range_bytes=0,git_lfs_used=False,cache_removed=True,production_workflow_executed=False,
        original_payloads_published=False,original_identifiers_published=False,game=False,device=False,production=False,XAPK=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("source","owners","checkout","cache","manifest","source-receipt","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    try:
        NEED(all(x.is_absolute() for x in (a.source,a.owners,a.checkout,a.cache,a.manifest,a.source_receipt,a.out)),"shape_absolute")
        for x in (a.source,a.owners,a.checkout,a.cache,a.manifest,a.source_receipt,a.out):zip2.safe(x)
        NEED(all(bridge.separate(a.out,x) for x in (a.source,a.owners,a.cache,a.checkout)) and not a.out.exists(),"shape_output")
        with (a.out.parent/"gt-p03-shaped-input-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=prepare(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P03_SHAPED_INPUT_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_P03_SHAPED_INPUT_FAILURE "+type(e).__name__);raise SystemExit(2)
if __name__=="__main__":main()
