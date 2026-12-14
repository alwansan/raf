#!/usr/bin/env python3
"""Rank17 exact five original source Texture2D mip-chain census.
Replay deduplicated original pointer/payload evidence; do not generate mips,
publish source bytes, run Unity or infer runtime semantics.
"""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank17_texture_source_closure as rank
from scripts import gt_p05_rank18_rank20_source_mip_chains as mip
from scripts import gt_p05_eighteenth_texture_stream_payload_retry as stream

need=rank.need
BASE=rank.BASE
PROOF=BASE/"p05-rank17-texture-source-closure-actual-49349175654.json"
NATIVE=BASE/"p05-rank18-rank20-native-mip-persistence-actual-49269271001.json"

def previous():
    rank.previous();mip.receipts()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49349175654 and r["job"]==151865354120 and r["head"]=="fabe2469cdc84c7b0d5671241aed8e57e9855c14" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["strict_pointer_gate_pass"],"prior_receipt")
    need(q["exact_property_replay"] and q["all_bound_pointer_slots_verified"] and q["all_static_bound_payload_slots_verified"] and q["verified_texture_pointer_slots"]==q["verified_payload_slots"]==7 and q["source_null_slots"]==5 and q["distinct_verified_textures"]==q["distinct_verified_payloads"]==5 and q["distinct_verified_payload_bytes"]==22413432 and q["verified_payload_slot_bytes"]==33598296 and q["distinct_target_classes"]=={"Texture2D":5} and q["distinct_target_payload_states"]=={"stream_original_bytes_verified":5} and q["source_stream_files"]==1 and q["source_stream_bytes_verified"]==1779131136,"prior_scope")
    v=json.loads(NATIVE.read_text());x=v["observed"]
    need(v["run"]==49269271001 and v["head"]=="08ceadb8965e55858083ccdaad390b2328474ee7" and v["conclusion"]=="success" and v["artifact_api_and_upload_log_digest_agree"] and v["independent_aggregate_pass"] and v["cleanup_pass"] and x["all_native_serialized_bytes_and_editor_reload_exact"] and x["textures"]==4 and x["mips"]==46 and x["source_sampler_fields_exact"]==24 and not x["source_mip_gpu_sampling_verified"],"prior_native")
    return q

def actual(a):
    prior=previous();seen=[];old=stream.payload
    sizes=Counter(r["payload_bytes"] for m in prior["anonymous_materials"] for r in m["slots"] if r["payload_bytes"])
    def payload(tree,args,pins,staged,spent):
        captured=[]
        def auth(parts,total,digest,offset,length):
            need(not captured and length in sizes,"payload_scope")
            first,second=mip.capture(parts,total,digest,offset,length)
            captured.append(mip.classify(tree,first,second))
            return length
        with patch.object(stream,"authenticate",side_effect=auth):
            row=old(tree,args,pins,staged,spent)
        need(row["payload_state"]=="stream_original_bytes_verified" and len(captured)==1 and captured[0]["payload_bytes"]==row["payload_bytes"],"payload_scope")
        seen.extend(captured);return row
    with patch.object(stream,"payload",side_effect=payload):q=rank.actual(a)
    need(q==prior,"exact_prior_payload_replay")
    counts=Counter(x["payload_bytes"] for x in seen)
    need(len(seen)==5 and sum(x["payload_bytes"] for x in seen)==22413432 and all(counts[k]<=v and counts[k]>0 for k,v in sizes.items()) and set(counts)==set(sizes),"distinct_population")
    return dict(status="OBSERVED_P05_RANK17_SOURCE_MIP_CHAINS",prior_rank17_payload_run=49349175654,prior_rank18_rank20_native_run=49269271001,exact_prior_payload_replay=True,verified_texture_slots=7,distinct_verified_textures=5,source_null_slots=5,total_payload_bytes=22413432,payload_slot_bytes=33598296,texture_observations=sorted(seen,key=lambda x:json.dumps(x,sort_keys=True)),total_mips=sum(x["mips"] for x in seen),decoded_mips=sum(x["decoded_mips"] for x in seen),decoded_lower_mips=sum(x["decoded_lower_mips"] for x in seen),all_source_mip_extents_verified=True,all_source_mip_dds_decodes_verified=True,independent_range_mip_hashes_verified=True,one_proof_per_distinct_target=True,source_mip_order_runtime_verified=False,export_mip_parity_verified=False,unity_import_verified=False,unity_executed=False,source_identifiers_published=False,source_payloads_published=False,original_pixels_published=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();rank.selftest();mip.selftest()
    print("GT_P05_RANK17_SOURCE_MIP_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank17-source-mip-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK17_SOURCE_MIP_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_receipt","prior_scope","prior_native","payload_scope","exact_prior_payload_replay","distinct_population","paths","range_bounds","manifest_digest","range_short_read","range_replay","texture_shape","chain_extent","mip_partition","mip_digest","mip_coverage","unsupported_source_mip_descriptor","source_mip_extent_budget","mip_decode_extent_mismatch","decoded_mip_geometry"}
        print("GT_P05_RANK17_SOURCE_MIP_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
