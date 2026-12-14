#!/usr/bin/env python3
"""Verify explicitly empty source texture stack sequences on disposable exact Materials.
Observe target SerializedObject and YAML without adding a field or guessing a default.
Keep strict source API and original runtime claims separate."""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank17_invalid_keyword_persistence as keyword
from scripts import gt_p05_rank17_material_metadata_persistence as meta
from scripts import gt_p05_rank17_texture_stack_source as stack
BASE,need,sha,dump=meta.BASE,meta.need,meta.sha,meta.dump
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank17TextureStackPersistence.cs")
META=BASE/"p05-rank17-invalid-keyword-persistence-actual-49409333573.json"
SOURCE=BASE/"p05-rank17-texture-stack-source-actual-49411235041.json"
FILE="GTPrivate/texture-stack-source-state.json"
def previous():
    keyword.previous();stack.previous()
    p=json.loads(META.read_text());s=json.loads(SOURCE.read_text());q=s["observed"];v=p["observed"]
    need(p["run"]==49409333573 and p["head"]=="83e997c26a086b776d2ed8c6c8dbc2a9d0623d1c"
         and p["job"]==152080018944 and p["conclusion"]=="success" and p["actual_observed"]
         and p["strict_keyword_gate_pass"] and p["cleanup_pass"] and p["independent_aggregate_pass"]
         and p["artifact_api_and_upload_log_digest_agree"] and v["metadata_fields_yaml_exact"]==10
         and v["all_source_saved_property_families_restored"] and v["saved_numeric_entries"]==59
         and v["saved_numeric_binary32_lanes"]==71 and v["source_serialized_keywords_restored"]
         and v["source_invalid_keywords_persisted"]==4 and not v["source_invalid_keywords_activated"]
         and not v["texture_stack_contents_verified"],"keyword_receipt")
    need(s["run"]==49411235041 and s["head"]=="f78f529a1332b13f34575b73f343f04c98950913"
         and s["job"]==152086780628 and s["conclusion"]=="success" and s["actual_observed"]
         and s["source_only"] and s["independent_aggregate_pass"] and s["cleanup_pass"]
         and s["artifact_api_and_upload_log_digest_agree"] and q["source_metadata_replay_exact"]
         and q["all_source_texture_stack_sequences_explicitly_empty"]
         and q["stack_rows"]==[dict(ordinal=i,all_owner_slots=w,state="empty_sequence",entries=0) for i,w in enumerate((3,15))]
         and not q["source_texture_stack_persistence_verified"],"stack_receipt")
    return p,s
def stage(a):
    p,s=previous();captured=[];original=meta.private_values
    def values(tree,expected,ordinal):
        v=original(tree,expected,ordinal)
        need(ordinal==len(captured) and ordinal in (0,1),"stack_capture_order")
        row=dict(ordinal=ordinal,all_owner_slots=expected["all_owner_slots"],**stack.shape(tree))
        need(len(captured)<2 and row==s["observed"]["stack_rows"][len(captured)],"same_tree_empty_stack")
        captured.append(row);return v
    with patch.object(keyword,"EDITOR",EDITOR),patch.object(meta,"private_values",side_effect=values):q=keyword.stage(a)
    need(q==p["source_stage"] and captured==s["observed"]["stack_rows"],"keyword_stage_replay")
    dump(a.project/FILE,dict(runId=a.run_id,rows=captured))
    dump(a.project/"GTPrivate/texture-stack-input-digest.json",{FILE:sha((a.project/FILE).read_bytes())})
    q.update(status="STAGED_P05_RANK17_TEXTURE_STACK_PERSISTENCE",prior_stack_source_run=49411235041,
             prior_keyword_persistence_run=49409333573,source_explicit_empty_stack_sequences=2,
             source_stack_entries=0,stack_source_same_material_tree=True)
    return q
def api_shape(v):
    need(type(v) is int and -2<=v<=4096,"stack_api_value")
    return dict(state="absent" if v==-1 else "unsupported" if v==-2 else "empty_sequence" if v==0 else "nonempty_sequence",
                entries=None if v<0 else v)
def row_result(before,after,d,expected):
    b,a,y=api_shape(before),api_shape(after),stack.shape(d)
    need(expected==dict(state="empty_sequence",entries=0),"expected_shape")
    return dict(stack_before=b,stack_after=a,stack_yaml=y,
                explicit_source_empty_sequence_exact=b==a==y==expected)
def verify(a):
    p,s=previous()
    with patch.object(keyword,"EDITOR",EDITOR):q=keyword.verify(a)
    need(q==p["observed"],"keyword_result_replay")
    state=json.loads((a.project/"GTPrivate/texture-stack-input-digest.json").read_text())
    cfg=json.loads((a.project/FILE).read_text())
    need(state=={FILE:sha((a.project/FILE).read_bytes())} and cfg==dict(runId=a.run_id,rows=s["observed"]["stack_rows"]),"stack_input_drift")
    v=json.loads((a.project/"GTPrivate/result.json").read_text())
    need(v["runId"]==a.run_id and len(v["materials"])==2,"editor_identity")
    for row,o,x in zip(q["rows"],v["materials"],cfg["rows"],strict=True):
        need(row["ordinal"]==o["ordinal"]==x["ordinal"],"row_identity")
        _,d=meta.shell.yaml_material((a.project/"Assets/GTNative"/("m%d.mat"%row["ordinal"])).read_bytes())
        row.update(row_result(o["stackBefore"],o["stackAfter"],d,{k:x[k] for k in ("state","entries")}))
    n=sum(r["explicit_source_empty_sequence_exact"] for r in q["rows"])
    q.update(status="OBSERVED_P05_RANK17_TEXTURE_STACK_PERSISTENCE",prior_stack_source_run=49411235041,
             prior_keyword_persistence_run=49409333573,source_explicit_empty_stack_sequences=2,
             target_explicit_empty_stack_sequences_verified=n,texture_stack_contents_verified=n==2,
             source_texture_stack_persistence_verified=n==2,stack_field_written_by_probe=False,
             source_stack_values_published=False,original_runtime_stack_semantics_verified=False)
    return q
def selftest():
    previous();keyword.selftest();stack.selftest();need(EDITOR.is_file(),"editor")
    x=dict(state="empty_sequence",entries=0);f=stack.FIELD
    need(row_result(0,0,{f:[]},x)["explicit_source_empty_sequence_exact"],"empty_fixture")
    for b,a,d in ((-1,0,{f:[]}),(0,-1,{f:[]}),(0,0,{}),(0,0,{f:{}}),(0,0,{f:[0]}),(0,-2,{f:[]})):
        need(not row_result(b,a,d,x)["explicit_source_empty_sequence_exact"],"negative_fixture")
    print("GT_P05_RANK17_TEXTURE_STACK_PERSISTENCE_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK17_TEXTURE_STACK_PERSISTENCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"keyword_receipt","stack_receipt","same_tree_empty_stack","keyword_stage_replay","stack_api_value","expected_shape","keyword_result_replay","stack_input_drift","editor_identity","row_identity","paths"}
        print("GT_P05_RANK17_TEXTURE_STACK_PERSISTENCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
