#!/usr/bin/env python3
"""Preserve original Rank17 invalid keyword buckets without activating them.
Exact prior metadata, numeric and TexEnv verification remains mandatory.
The independent YAML gate checks actual private source names, never just counts.
No original variant execution, game, device, GUID or production claim.
"""
import argparse, contextlib, json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank17_material_metadata_persistence as meta

BASE=meta.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank17InvalidKeywordPersistence.cs")
PROOF=BASE/"p05-rank17-material-metadata-persistence-actual-49403835713.json"
need,sha,dump=meta.need,meta.sha,meta.dump
keywords=meta.full.declared.prop.keywords
FILE="GTPrivate/keyword-input.json"

def previous():
    meta.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49403835713 and r["head"]=="e4d013247de5df7ad7f99126d6ab326717951072" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["strict_metadata_gate_pass"] and r["cleanup_pass"],"metadata_receipt")
    need(q["admitted_source_metadata_persistence_verified"] and q["metadata_fields_yaml_exact"]==10 and q["source_invalid_keywords_not_restored"]==4 and not q["source_serialized_keywords_restored"] and q["all_source_saved_property_families_restored"] and q["all_source_texenv_candidate_bindings_exact"] and not q["source_variant_execution_verified"],"metadata_scope")
    return r

def private_keywords(tree,ordinal,normalize):
    # The caller supplies the original normalizer, not the patched stage callback.
    v,i,d=normalize(tree)
    need((len(v),len(i),len(d))==(0,2,0),"source_buckets")
    return dict(ordinal=ordinal,invalid=sorted(i))

def verify_keywords(tree,x):
    expected=dict(m_ValidKeywords=[],m_InvalidKeywords=x["invalid"],disabledShaderPasses=[])
    need(keywords.compare(expected,tree)==dict(valid_keyword=0,invalid_keyword=2,disabled_pass=0),"yaml_buckets")

def stage(a):
    r=previous();captured=[];old=meta.private_values
    original_normalize=keywords.normalize
    def capture(tree,expected,ordinal):
        value=old(tree,expected,ordinal)
        need(ordinal==len(captured),"capture_order")
        captured.append(private_keywords(tree,ordinal,original_normalize))
        return value
    with patch.object(meta,"EDITOR",EDITOR),patch.object(meta,"private_values",side_effect=capture):
        q=meta.stage(a)
    need(q==r["source_stage"] and len(captured)==2 and captured[0]["invalid"]==captured[1]["invalid"],"metadata_stage_replay")
    dump(a.project/FILE,dict(runId=a.run_id,materials=captured))
    dump(a.project/"GTPrivate/keyword-input-state.json",{FILE:sha((a.project/FILE).read_bytes())})
    q.update(status="STAGED_P05_RANK17_INVALID_KEYWORD_PERSISTENCE",prior_metadata_persistence_run=49403835713,source_invalid_keyword_entries=4,source_distinct_invalid_keywords=2)
    return q

def verify(a):
    r=previous();p=a.project/"GTPrivate"
    state=json.loads((p/"keyword-input-state.json").read_text())
    need(set(state)=={FILE} and sha((a.project/FILE).read_bytes())==state[FILE],"keyword_input_drift")
    cfg=json.loads((a.project/FILE).read_text())
    need(cfg["runId"]==a.run_id and [x["ordinal"] for x in cfg["materials"]]==[0,1],"keyword_input_identity")
    with patch.object(meta,"EDITOR",EDITOR):
        q=meta.verify(a)
    need(q==r["observed"],"metadata_result_replay")
    v=json.loads((p/"result.json").read_text())
    need(v["runId"]==a.run_id and v["keywordComplete"] is True,"editor_keyword_receipt")
    for row,o,x in zip(q["rows"],v["materials"],cfg["materials"],strict=True):
        need(row["ordinal"]==o["ordinal"]==x["ordinal"] and o["keywordBeforeSave"] is True and o["keywordAfterReload"] is True and o["invalidKeywordCount"]==2 and o["activeKeywordsBefore"]==o["activeKeywordsAfter"]==0,"editor_keyword_row")
        _,d=meta.shell.yaml_material((a.project/"Assets/GTNative"/("m%d.mat"%x["ordinal"])).read_bytes())
        verify_keywords(d,x)
        row.pop("source_invalid_keywords_not_restored")
        row.update(source_invalid_keywords_persisted=2,source_keyword_buckets_serialized_exact=True,source_keyword_buckets_yaml_exact=True,active_candidate_keywords=0)
    q.pop("source_invalid_keywords_not_restored")
    q.update(status="OBSERVED_P05_RANK17_INVALID_KEYWORD_PERSISTENCE",prior_metadata_persistence_run=49403835713,source_invalid_keywords_persisted=4,source_distinct_invalid_keywords=2,source_serialized_keywords_restored=True,source_invalid_keywords_activated=False,source_keyword_buckets_serialized_exact=True,source_keyword_buckets_yaml_exact=True)
    return q

def selftest():
    previous();meta.selftest()
    tree=dict(m_ValidKeywords=[],m_InvalidKeywords=["FIXTURE_A","FIXTURE_B"],disabledShaderPasses=[])
    original_normalize=keywords.normalize
    x=private_keywords(tree,0,original_normalize);verify_keywords(tree,x)
    # Reproduce the nested capture path: an installed stage normalizer must
    # not be re-entered when metadata capture reads the original keyword lanes.
    calls=[]
    def stage_normalizer(t):
        calls.append(1)
        need(len(calls)==1,"nested_normalizer_reentry")
        lanes=original_normalize(t)
        need(private_keywords(t,0,original_normalize)==x,"nested_capture_exact")
        return lanes
    with patch.object(keywords,"normalize",side_effect=stage_normalizer):
        need(tuple(map(len,keywords.normalize(tree)))==(0,2,0),"nested_capture_lanes")
    need(calls==[1],"nested_capture_count")
    print("GT_P05_RANK17_INVALID_KEYWORD_NESTED_CAPTURE_PASS")
    verify_keywords(dict(tree,m_InvalidKeywords=["FIXTURE_B","FIXTURE_A"]),x)
    for bad in (dict(tree,m_InvalidKeywords=["FIXTURE_A","FIXTURE_C"]),dict(tree,m_ValidKeywords=["FIXTURE_A"],m_InvalidKeywords=["FIXTURE_B"]),dict(tree,disabledShaderPasses=["FIXTURE_PASS"]),dict(tree,m_InvalidKeywords=["FIXTURE_A","FIXTURE_A"])):
        try:verify_keywords(bad,x)
        except ValueError:pass
        else:raise AssertionError("keyword bucket mutation accepted")
    print("GT_P05_RANK17_INVALID_KEYWORD_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK17_INVALID_KEYWORD_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"metadata_receipt","metadata_scope","source_buckets","yaml_buckets","capture_order","nested_normalizer_reentry","nested_capture_exact","nested_capture_lanes","nested_capture_count","metadata_stage_replay","keyword_input_drift","keyword_input_identity","metadata_result_replay","editor_keyword_receipt","editor_keyword_row","paths"}
        print("GT_P05_RANK17_INVALID_KEYWORD_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
