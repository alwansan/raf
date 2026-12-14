#!/usr/bin/env python3
"""Source-only texture stack shape census for the exact rank18/20 Materials.
No interpretation of nonempty stack entries, guessed defaults or Unity persistence."""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_material_metadata_source as source
BASE,need=source.BASE,source.need
META=BASE/"p05-rank18-rank20-material-metadata-source-actual-49320631193.json"
PERSISTED=BASE/"p05-rank18-rank20-metadata-persistence-actual-49331328350.json"
FIELD="m_BuildTextureStacks"
STATES=("absent","empty_sequence","nonempty_sequence","empty_mapping","nonempty_mapping","unsupported")
def previous():
    source.previous();r=json.loads(META.read_text());p=json.loads(PERSISTED.read_text())
    q=r["observed"];v=p["observed"]
    need(r["run"]==49320631193 and r["head"]=="c3f1305e58fbc9729d0bffdd410b5dec15e3a14e"
         and r["job"]==151762595588 and r["conclusion"]=="success" and r["actual_observed"]
         and r["source_only"] and r["independent_aggregate_pass"] and r["cleanup_pass"]
         and r["artifact_api_and_upload_log_digest_agree"] and q["exact_source_material_rejoin"]
         and q["metadata_field_partition"]==dict(typed=10,absent=0,unsupported=0)
         and [x["rank"] for x in q["source_rows"]]==[18,20]
         and all(x["additional_field_presence"]==dict(parent=False,modified_properties=False,locked_properties=False,texture_stacks=True) for x in q["source_rows"]),"source_receipt")
    need(p["run"]==49331328350 and p["head"]=="24e7c54fd9565d930a41db920e4a299ec6d489b7"
         and p["conclusion"]=="success" and p["actual_observed"] and p["metadata_persistence_gate_pass"]
         and p["raw_persistence_gate_pass"] and p["independent_aggregate_pass"] and p["cleanup_pass"]
         and p["artifact_api_and_upload_log_digest_agree"] and not p["strict_material_gate_pass"]
         and v["metadata_fields_yaml_exact"]==10 and not v["texture_stack_contents_verified"],"persisted_receipt")
    return q
def shape(tree):
    need(type(tree) is dict,"tree")
    if FIELD not in tree:return dict(state="absent",entries=None)
    x=tree[FIELD]
    if type(x) not in (list,dict) or len(x)>4096:return dict(state="unsupported",entries=None)
    return dict(state=("empty_" if not x else "nonempty_")+("sequence" if type(x) is list else "mapping"),entries=len(x))
def actual(a):
    expected=previous();rows=[];original=source.metadata.classify
    def classify(tree):
        q=original(tree)
        i=len(rows);need(i<2 and q["additional_field_presence"]["texture_stacks"],"stack_capture")
        need(all(q[k]==expected["source_rows"][i][k] for k in q),"metadata_rejoin")
        rows.append(dict(rank=[18,20][i],**shape(tree)))
        return q
    with patch.object(source.metadata,"classify",side_effect=classify):q=source.actual(a)
    need(q==expected and len(rows)==2,"exact_metadata_replay")
    counts=Counter(r["state"] for r in rows);partition={s:counts[s] for s in STATES}
    need(sum(partition.values())==2 and partition["absent"]==0,"stack_population")
    return dict(status="OBSERVED_P05_RANK18_RANK20_TEXTURE_STACK_SOURCE",prior_metadata_source_run=49320631193,
                prior_metadata_persistence_run=49331328350,source_metadata_replay_exact=True,
                source_materials=2,source_scene_slots=1,source_all_owner_slots=5,
                source_saved_numeric_entries=47,source_saved_numeric_lanes=65,source_texture_slots=5,
                stack_rows=rows,stack_shape_partition=partition,
                all_source_texture_stack_sequences_explicitly_empty=partition["empty_sequence"]==2,
                nonempty_stack_entry_semantics_decoded=False,source_texture_stack_persistence_verified=False,
                source_identifiers_published=False,source_metadata_values_published=False,source_payloads_published=False,
                source_only=True,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def selftest():
    previous();source.selftest()
    for x,kind,n in (([], "empty_sequence",0),([{"fixture":"value"}],"nonempty_sequence",1),
                     ({},"empty_mapping",0),({"fixture":[]},"nonempty_mapping",1),
                     (None,"unsupported",None),(True,"unsupported",None),("", "unsupported",None),
                     ([0]*4097,"unsupported",None)):
        need(shape({FIELD:x})==dict(state=kind,entries=n),"shape_fixture")
    need(shape({})==dict(state="absent",entries=None),"absence_fixture")
    print("GT_P05_RANK18_RANK20_TEXTURE_STACK_SOURCE_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out))
             and not any(x.exists() for x in (a.work,a.project,a.out)),"paths")
        with (a.out.parent/"gt-p05-rank18-rank20-metadata-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_RANK20_TEXTURE_STACK_SOURCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"source_receipt","persisted_receipt","tree","stack_capture","metadata_rejoin","exact_metadata_replay","stack_population","shape_fixture","absence_fixture","paths"}
        print("GT_P05_RANK18_RANK20_TEXTURE_STACK_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
