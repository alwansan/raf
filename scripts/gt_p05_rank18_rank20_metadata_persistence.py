#!/usr/bin/env python3
"""Verify original admitted metadata alongside exact raw source persistence.
Do not infer original runtime queue/variant equivalence or pass the strict API gate."""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_raw_saved_persistence as raw
from scripts import gt_p05_rank18_rank20_material_metadata_source as source
BASE,need,sha,dump=raw.BASE,raw.need,raw.old.sha,raw.dump
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank18Rank20MetadataPersistence.cs")
RAW=BASE/"p05-rank18-rank20-raw-saved-persistence-actual-49327280268.json"
META=BASE/"p05-rank18-rank20-material-metadata-source-actual-49320631193.json"
FILE="GTPrivate/material-metadata-input.json"
native=raw.old.tx.native
def previous():
    raw.previous();source.previous()
    r=json.loads(RAW.read_text());m=json.loads(META.read_text());q=r["observed"];v=m["observed"]
    need(r["run"]==49327280268 and r["head"]=="4c4fe0a331cb66aaf39f2e3addd4e9ca9b13d46e"
         and r["job"]==151786470228 and r["conclusion"]=="success" and r["actual_observed"]
         and r["raw_persistence_gate_pass"] and not r["strict_material_gate_pass"]
         and r["cleanup_pass"] and r["independent_aggregate_pass"] and r["artifact_api_and_upload_log_digest_agree"]
         and q["source_raw_persistence_verified"] and q["authored_reference_getters_verified"]
         and not q["strict_source_numeric_api_exact"] and not q["all_source_saved_property_families_restored"]
         and q["saved_numeric_binary32_lanes"]==65 and q["saved_numeric_entries"]==47
         and [x["rank"] for x in q["rows"]]==[18,20]
         and [x["private_witness_counts"]["source_api_rgb_mismatch_lanes"] for x in q["rows"]]==[2,0],"raw_receipt")
    need(m["run"]==49320631193 and m["head"]=="c3f1305e58fbc9729d0bffdd410b5dec15e3a14e"
         and m["job"]==151762595588 and m["conclusion"]=="success" and m["actual_observed"]
         and m["source_only"] and m["cleanup_pass"] and m["independent_aggregate_pass"]
         and m["artifact_api_and_upload_log_digest_agree"] and v["exact_source_material_rejoin"]
         and v["metadata_field_partition"]==dict(typed=10,absent=0,unsupported=0)
         and [x["rank"] for x in v["source_rows"]]==[18,20]
         and [x["queue_mode"] for x in v["source_rows"]]==["custom_range","default_sentinel"]
         and all(x["override_tag_pair_count"]==0 for x in v["source_rows"])
         and not v["source_metadata_persistence_verified"],"metadata_receipt")
    return r,m
def private_values(rank,tree,expected):
    q=source.metadata.classify(tree)
    need(all(q[k]==expected[k] for k in q),"source_metadata_replay")
    need(set(q["field_states"].values())=={"typed"} and q["override_tag_pair_count"]==0
         and q["queue_mode"]==("custom_range" if rank==18 else "default_sentinel"),"metadata_shape")
    flags=tree["m_LightmapFlags"];need(type(flags) is int and 0<=flags<2**32,"source_flags")
    return dict(ordinal=[18,20].index(rank),rank=rank,rawQueue=tree["m_CustomRenderQueue"],
                lightmapFlags=raw.old.signed(flags),instancing=bool(tree["m_EnableInstancingVariants"]),
                doubleSidedGI=bool(tree["m_DoubleSidedGI"]),overrideTagCount=0)
def stage(a):
    r,m=previous();captured={};original=raw.old.numeric
    def numeric(rank,tree,declared,prop):
        result=original(rank,tree,declared,prop)
        need(rank in (18,20) and rank not in captured,"capture_order")
        captured[rank]=private_values(rank,tree,m["observed"]["source_rows"][[18,20].index(rank)])
        return result
    with patch.object(raw,"EDITOR",EDITOR),patch.object(raw.old,"numeric",side_effect=numeric):q=raw.stage(a)
    need(q==r["source_stage"] and set(captured)=={18,20},"raw_stage_replay")
    dump(a.project/FILE,dict(runId=a.run_id,materials=[captured[k] for k in (18,20)]))
    dump(a.project/"GTPrivate/material-metadata-input-state.json",{FILE:sha((a.project/FILE).read_bytes())})
    q.update(status="STAGED_P05_RANK18_RANK20_METADATA_PERSISTENCE",prior_raw_persistence_run=49327280268,
             prior_metadata_source_run=49320631193,source_metadata_field_slots=10,
             source_custom_queue_count=1,source_default_queue_count=1,source_empty_override_maps=2,
             source_metadata_values_published=False)
    return q
def verify_metadata(d,x):
    queue=native.int_field(d,"m_CustomRenderQueue")
    need(queue==x["rawQueue"] and (0<=queue<=5000 if x["rank"]==18 else queue==-1),"yaml_queue")
    flags=native.int_field(d,"m_LightmapFlags")
    need(0<=flags<2**32 and raw.old.signed(flags)==x["lightmapFlags"],"yaml_flags")
    for key,name in (("m_EnableInstancingVariants","instancing"),("m_DoubleSidedGI","doubleSidedGI")):
        need(type(x[name]) is bool and native.int_field(d,key)==int(x[name]),"yaml_boolean")
    found=[k for k in source.metadata.FIELDS["override_tags"] if k in d]
    need(len(found)==1 and source.metadata.tags(d[found[0]])==x["overrideTagCount"]==0,"yaml_override_tags")
def verify(a):
    r,m=previous();p=a.project/"GTPrivate"
    state=json.loads((p/"material-metadata-input-state.json").read_text())
    need(set(state)=={FILE} and sha((a.project/FILE).read_bytes())==state[FILE],"metadata_input_drift")
    cfg=json.loads((a.project/FILE).read_text())
    need(cfg["runId"]==a.run_id and [(x["ordinal"],x["rank"]) for x in cfg["materials"]]==[(0,18),(1,20)],"metadata_input_identity")
    with patch.object(raw,"EDITOR",EDITOR):q=raw.verify(a)
    need(q==r["observed"],"raw_result_replay")
    v=json.loads((p/"result.json").read_text())
    need(v["runId"]==a.run_id and v["metadataComplete"] is True,"metadata_editor")
    for row,o,x in zip(q["rows"],v["materials"],cfg["materials"],strict=True):
        need(row["ordinal"]==o["ordinal"]==x["ordinal"] and row["rank"]==o["rank"]==x["rank"]
             and o["metadataBeforeSave"] is True and o["metadataAfterReload"] is True,"metadata_editor_row")
        _,d=raw.old.tx.yaml_material((a.project/"Assets/GTNative"/("m%d.mat"%x["ordinal"])).read_bytes())
        verify_metadata(d,x)
        row.update(metadata_scalar_fields_api_and_serialized_exact=4,metadata_scalar_fields_yaml_exact=4,
                   empty_override_map_yaml_exact=True,queue_mode="custom_range" if row["rank"]==18 else "default_sentinel",
                   raw_queue_and_effective_candidate_queue_verified=True)
    q.update(status="OBSERVED_P05_RANK18_RANK20_METADATA_PERSISTENCE",prior_raw_persistence_run=49327280268,
             prior_metadata_source_run=49320631193,metadata_scalar_fields_api_and_serialized_exact=8,
             metadata_fields_yaml_exact=10,custom_queues_exact=1,default_queue_sentinels_exact=1,
             empty_override_maps_yaml_exact=2,admitted_source_metadata_persistence_verified=True,
             source_metadata_values_published=False,texture_stack_contents_verified=False,
             original_runtime_queue_or_variant_verified=False)
    return q
def selftest():
    previous();raw.selftest();source.selftest();need(EDITOR.is_file(),"editor")
    for rank,queue in ((18,2345),(20,-1)):
        tree=dict(m_CustomRenderQueue=queue,m_LightmapFlags=4,m_EnableInstancingVariants=True,m_DoubleSidedGI=False,stringTagMap=[])
        x=private_values(rank,tree,source.metadata.classify(tree))
        d=dict(m_CustomRenderQueue=str(queue),m_LightmapFlags="4",m_EnableInstancingVariants="1",m_DoubleSidedGI="0",stringTagMap={})
        verify_metadata(d,x)
        for bad in (dict(d,m_CustomRenderQueue=str(-1 if rank==18 else 2000)),dict(d,m_LightmapFlags="0"),
                    dict(d,m_EnableInstancingVariants="0"),dict(d,m_DoubleSidedGI="1"),
                    dict(d,stringTagMap={"fixture":"x"}),{k:v for k,v in d.items() if k!="stringTagMap"}):
            try:verify_metadata(bad,x)
            except (ValueError,KeyError):pass
            else:raise AssertionError("metadata mutation accepted")
    print("GT_P05_RANK18_RANK20_METADATA_PERSISTENCE_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK18_RANK20_METADATA_PERSISTENCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"raw_receipt","metadata_receipt","source_metadata_replay","metadata_shape","source_flags","capture_order","raw_stage_replay","yaml_queue","yaml_flags","yaml_boolean","yaml_override_tags","metadata_input_drift","metadata_input_identity","raw_result_replay","metadata_editor","metadata_editor_row","paths"}
        print("GT_P05_RANK18_RANK20_METADATA_PERSISTENCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
