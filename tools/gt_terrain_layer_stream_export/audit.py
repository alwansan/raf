"""Bounded two-stream same-export retry, preserving original strict comparator.
Original files and private exporter captures remain on the disposable runner.
"""
import argparse
import json
import re
import shutil
from pathlib import Path
from tools.gt_terrain_texture_stream import audit as stream

ex=stream.ex
a,r,c,scene=ex.a,ex.r,ex.c,ex.scene
RECEIPT=Path("clients/GT/sessions/20261202-terrain-source/terrain-texture-stream-actual-46923340715.json")
RECEIPT_BLOB="b534be9f4c7d0d0d2534f4a5992562c977e4074f"
PINS=Path("clients/GT/sessions/20261202-terrain-source/terrain-stream-provider-pins.json")
PINS_BLOB="63bca632708d86ff106f19d0412f12c364db92b7"
EXPECTED={"sharedassets0.assets.resS":(1779131136,38),
          "sharedassets1.assets.resS":(388054288,9)}
STREAM_BYTES=2167185424
TOTAL=2318051924
STAGE="PASS_EXACT_TERRAIN_STREAM_EXPORT_STAGE"
PASS=ex.PASS

def validate_pins(q):
    a.require(q["status"]=="PINNED_EXACT_TWO_STREAM_PROVIDER_METADATA_NOT_PAYLOAD"
              and q["source_commit"]==scene.PIN
              and q["manifest_blob"]=="4201fda426d80caba36c275ceaddb440b05c5b4e"
              and q["provider_count"]==2 and q["total_provider_bytes"]==STREAM_BYTES
              and q["total_parts"]==47 and q["raw_provider_bytes_read_in_session"] is False,
              "provider_catalog_receipt")
    rows=q["providers"]
    a.require(set(rows)==set(EXPECTED),"stream_provider_population")
    for name,(size,n) in EXPECTED.items():
        p=rows[name]
        parts=p["parts"]
        a.require(p["kind"]=="split" and p["bytes"]==size
                  and re.fullmatch(r"[a-f0-9]{64}",p["sha256"])
                  and re.fullmatch(r"[a-f0-9]{40}",p["git_object"])
                  and len(parts)==n and sum(v["bytes"] for v in parts)==size
                  and all(v["name"]==f"part-{i:05d}" and type(v["bytes"]) is int
                          and 0<v["bytes"]<=47185920 and re.fullmatch(r"[a-f0-9]{40}",v["blob"])
                          for i,v in enumerate(parts)),"stream_provider_part_pins")
    return rows

def plan():
    owners,catalog=stream.plan()
    q=c.pinned_json(RECEIPT,RECEIPT_BLOB)
    x=q["observed"]
    a.require(q["run"]==46923340715 and x["status"]==stream.PASS
              and x["source_commit"]==scene.PIN and x["selected_owners"]==2
              and x["verified_bytes"]==ex.ext.TOTAL and x["source_unchanged"] is True
              and x["distinct_texture_targets"]==x["strict_decoded"]==19
              and x["nonnull_layer_links"]==26
              and x["unique_target_states"]=={"stream_extent_within_manifest_not_staged":19}
              and x["link_weighted_states"]=={"stream_extent_within_manifest_not_staged":26}
              and x["manifest_stream_provider_candidate_counts"]==
                  {"sharedassets0.assets.resS":3,"sharedassets1.assets.resS":16}
              and x["stream_payload_read"] is False and x["missing_export_cause_proven"] is False
              and x["texture_payload_or_importer_verified"] is False,"prior_stream_receipt")
    resources=validate_pins(c.pinned_json(PINS,PINS_BLOB))
    a.require(not(set(owners)&set(resources)) and sum(p["bytes"] for p in owners.values())+
              sum(p["bytes"] for p in resources.values())==TOTAL,"combined_budget")
    return owners,resources,catalog

def verify_sources(args,owners,resources):
    ex.verify_original(args.source,owners)
    # Same immutable manifest, exact two resource directories, every pinned
    # Git tree, ordered part blob, part size and whole staged SHA256.
    ex.verify_original(args.stream_source,resources)

def verify_inputs(args,owners,resources):
    ex.verify_staged(args.destination,owners)
    ex.verify_staged(args.export_source,{**owners,**resources})

def stage(args):
    owners,resources,catalog=plan()
    verify_sources(args,owners,resources)
    a.require(shutil.disk_usage(args.export_source.parent).free>=TOTAL+6*1024**3,"stage_disk_budget")
    report=ex.stage(args.source,args.destination)
    a.require(report["status"]==ex.STAGE and report["source_layer_objects"]==14,"prior_stage_contract")
    a.require(not args.export_source.exists(),"export_source_already_exists")
    root=args.export_source/"Raft_Data"
    root.mkdir(parents=True)
    for name,p in owners.items():
        src=args.destination/"Raft_Data"/name
        dst=root/name
        ex.safe(src);ex.safe(dst)
        shutil.copyfile(src,dst)
        a.require(ex.fingerprint(dst)==(p["bytes"],p["sha256"]),"serialized_copy_digest")
    staged=ex.stage_files(args.stream_source,args.export_source,
                          {"Raft_Data/"+k:(v["bytes"],v["sha256"]) for k,v in resources.items()})
    a.require(staged["verified_bytes"]==STREAM_BYTES and len(staged["owners"])==2
              and not staged["lfs_used"],"stream_stage_budget")
    verify_inputs(args,owners,resources)
    verify_sources(args,owners,resources)
    a.require(shutil.disk_usage(args.export_source.parent).free>=6*1024**3,"export_disk_budget")
    return {"status":STAGE,"serialized_owners":2,"stream_providers":2,
            "stream_split_parts":47,"combined_split_parts":50,
            "verified_serialized_bytes":ex.ext.TOTAL,"verified_stream_bytes":STREAM_BYTES,
            "verified_export_input_bytes":TOTAL,"source_layer_objects":14,
            "source_nonnull_texture_links":26,"stream_provider_sha256_verified":True,
            "export_input_serialized_copies_verified":True,"actual_export":False,
            "texture_payload_or_importer_verified":False,"production_integration":False,"XAPK":False}

def qualified(report):
    # The existing comparator's acceptance is deliberately unchanged.
    return (report.get("status")==PASS and report.get("actual_export") is True
            and report.get("same_instance_trace_mapping_proven") is True
            and report.get("layer_documents_compared")==14
            and report.get("pointer_observations_equal")==42
            and report.get("float32_observations_equal")==42
            and report.get("distinct_texture_targets_mapped")==19
            and report.get("texture_export_files_verified")==19
            and report.get("same_export_mapping_proven") is True
            and report.get("source_unchanged") is True
            and report.get("texture_payload_or_importer_verified") is False
            and report.get("production_integration") is False
            and report.get("XAPK") is False)

def compare(args):
    owners,resources,_=plan()
    verify_sources(args,owners,resources)
    verify_inputs(args,owners,resources)
    result=ex.compare(args)
    verify_inputs(args,owners,resources)
    verify_sources(args,owners,resources)
    ok=qualified(result)
    return {"status":PASS if ok else "PARTIAL_STREAM_ADMITTED_TERRAINLAYER_SAME_EXPORT",
            "strict_prior_comparator":result,"strict_prior_acceptance_unchanged":True,
            "verified_export_input_bytes":TOTAL,"verified_stream_bytes":STREAM_BYTES,
            "stream_providers_verified_unchanged":2,"export_input_files_verified_unchanged":4,
            "controlled_added_stream_provider_scope":True,
            "scoped_same_export_fields_verified":ok,
            "full_dependency_closure_proven":False,"texture_payload_or_importer_verified":False,
            "terrain_layer_payload_verified":False,"Unity_import_verified":False,
            "production_integration":False,"device":False,"XAPK":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","compare"))
    for k in ("source","stream-source","destination","export-source","project","trace","w1","b02","report"):
        p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    try:
        report=stage(args) if args.mode=="stage" else compare(args)
    except Exception:
        report={"status":"INCONCLUSIVE_TERRAIN_STREAM_ADMITTED_EXPORT",
                "phase":args.mode,"production_integration":False,"XAPK":False}
    args.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_STREAM_EXPORT_"+args.mode.upper()+" "+json.dumps(report,sort_keys=True,separators=(",",":")))
    return 0 if report["status"] in (STAGE,PASS) else 2

if __name__=="__main__":
    raise SystemExit(main())
