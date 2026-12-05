"""Bounded syntax-only refinement of authenticated original CS0246 default sites.
Private current locations are never published. Reproduce the old aggregate in
the same invocation; no claim of exact site identity across scrubbed runs.
"""
import argparse
import json
import subprocess
import unittest
from pathlib import Path
from scripts.gt_zip2_payloads import safe, fingerprint
from scripts.gt_original_script_editor_projection import read_json
from scripts import gt_original_script_default_context as old

BASE = Path("clients/GT/sessions/20261203-nonfft-compute-translation")
OLD = BASE / "original-script-default-context-actual-47548249229.json"
AUTHORED = BASE / "original-script-default-shape-controls-actual-47551279502.json"
SHAPES = 26
COUNTS = ("sites", "missing_sites", "parse_errors", "parenthesized_sites", "max_parentheses")
ARRAYS = ("immediate_shapes", "outer_shapes")
FLAGS = ("syntax_only", "semantic_binding_verified", "exact_instruction_mapping_verified")
need = old.need

def empty():
    return {**dict.fromkeys(COUNTS, 0), **{k:[0]*SHAPES for k in ARRAYS},
            "syntax_only":True, "semantic_binding_verified":False, "exact_instruction_mapping_verified":False}

def validate(r, expected):
    need(isinstance(r, dict) and set(r)==set(COUNTS+ARRAYS+FLAGS), "shape_schema")
    need(type(expected) is int and 0 <= expected <= 32, "shape_expected")
    for k in COUNTS:
        need(type(r[k]) is int and 0 <= r[k] <= (8*1024*1024 if k=="parse_errors" else 128), "shape_count")
    for k in ARRAYS:
        need(isinstance(r[k], list) and len(r[k])==SHAPES and all(type(x) is int and 0<=x<=32 for x in r[k]), "shape_array")
    need(r["syntax_only"] is True and r["semantic_binding_verified"] is False and r["exact_instruction_mapping_verified"] is False, "shape_no_binding")
    need(r["sites"]==expected and r["missing_sites"]<=expected, "shape_population")
    n=expected-r["missing_sites"]
    need(all(sum(r[k])==n for k in ARRAYS), "shape_partition")
    need(r["immediate_shapes"][0]==r["outer_shapes"][0], "shape_not_default")
    need(r["parenthesized_sites"]<=n-r["immediate_shapes"][0], "shape_parentheses")
    need((r["parenthesized_sites"]==0)==(r["max_parentheses"]==0), "shape_parentheses_max")
    return r

def merge(agg,row):
    for k in COUNTS:
        agg[k]=max(agg[k],row[k]) if k=="max_parentheses" else agg[k]+row[k]
    for k in ARRAYS:
        for i,x in enumerate(row[k]):agg[k][i]+=x

def authenticate_receipts(prior_receipt, authored):
    need(prior_receipt["run"]==47548249229 and prior_receipt["conclusion"]=="success", "prior_run")
    a=prior_receipt["actual"]
    q=a["observed"]
    need(a["status"]=="PASS_AUTHENTICATED_CS0246_DEFAULT_CONTEXT" and a["prior_site_aggregate_reproduced"] is True and a["authenticated_sites"]==2 and a["owner_unmatched_sites"]==0 and a["queries"]==1, "prior_identity")
    old.validate(q,2)
    need(q["default_shapes"]==[0,0,0,0,0,0,2] and q["roles"]==[0,0,0,0,2] and q["unique_methods_with_body"]==2 and q["default_candidates"]==q["initobj_candidates"]==q["parse_errors"]==q["missing_sites"]==0, "prior_population")
    need(prior_receipt["editor_identity"]["status"]=="BLOCKED_ORIGINAL_SCRIPT_EDITOR_IDENTITY" and prior_receipt["editor_identity"]["compilation_failed_observed"] is True, "prior_blocked")
    need(authored["run"]==47551279502 and authored["conclusion"]=="success" and authored["controls_passed"]==24 and authored["source_free"] is True and authored["code_blob"]=="787bc310e0690d09d7ca8b126dc555ba272dbd0f" and authored["original_site_shape_verified"] is False and authored["semantic_binding_verified"] is False, "authored_controls")
    return a

def match_old(current, historical):
    need(current==historical, "prior_aggregate_drift")
    need(current["authenticated_sites"]==2 and current["observed"]["unique_methods_with_body"]==2, "current_owner_population")

def analyze(source,project,stage,private,run,prior,old_tool,shape_tool):
    previous=authenticate_receipts(read_json(OLD),read_json(AUTHORED))
    need(prior["status"]=="BLOCKED_ORIGINAL_SCRIPT_EDITOR_IDENTITY" and prior["compilation_failed_observed"] is True and prior["cs0246_metadata_readable_providers"]==151 and prior["cs0246_distinct_simple_names"]==1 and prior["original_destination_script_identity_verified"] is False, "current_editor_blocked")
    # The old tool authenticates exact current owner and method metadata and
    # source/assembly pins. Re-run that gate once, then refine only those sites.
    observed=old.analyze(source,project,stage,private,run,prior,old_tool)
    match_old(observed,previous)
    s=read_json(private/"stage-state.json",16*1024*1024)
    need(s["run"]==run, "current_run")
    log=""
    for name in ("editor.log","editor-stdout.log"):
        p=private/name
        if p.exists():
            safe(p);need(p.is_file() and p.stat().st_size<=64*1024*1024,"log_bound")
            log+=p.read_text(errors="replace")
    groups=old.authenticated_sites(log,stage,project,s)
    need(len(groups)==1 and sum(map(len,groups.values()))==2,"current_group_population")
    safe(shape_tool);need(shape_tool.is_file(),"shape_tool")
    agg=empty()
    for (path,token),positions in sorted(groups.items()):
        p=stage/path;q=project/path
        pin=tuple(s["inputs"][path])
        need(fingerprint(p)==fingerprint(q)==pin,"current_source_pin")
        req=dict(token=token,source_sha256=pin[1],positions=positions)
        proc=subprocess.run(["dotnet",str(shape_tool),str(p)],input=json.dumps(req),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=False)
        need(proc.returncode==0 and len(proc.stdout)<=8192,"shape_tool_result")
        row=validate(json.loads(proc.stdout),len(positions))
        need(fingerprint(p)==fingerprint(q)==pin,"current_source_drift")
        merge(agg,row)
    validate(agg,2)
    need(agg["missing_sites"]==agg["parse_errors"]==agg["immediate_shapes"][0]==agg["outer_shapes"][0]==0,"shape_nonadmission")
    return dict(status="PASS_AUTHENTICATED_CS0246_DEFAULT_SHAPE",authenticated_sites=2,unique_methods_with_body=2,
        prior_aggregate_reproduced=True,exact_cross_run_site_identity_verified=False,
        original_destination_identity_verified=False,observed=agg,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def row(self):
        r=empty();r["sites"]=1;r["immediate_shapes"][12]=1;r["outer_shapes"][12]=1
        return r
    def test_valid(self): self.assertEqual(validate(self.row(),1)["sites"],1)
    def test_reject_private_field(self):
        r=self.row();r["token"]="private"
        with self.assertRaises(ValueError):validate(r,1)
    def test_partition(self):
        r=self.row();r["outer_shapes"][12]=0
        with self.assertRaises(ValueError):validate(r,1)
    def test_no_semantic(self):
        r=self.row();r["semantic_binding_verified"]=True
        with self.assertRaises(ValueError):validate(r,1)
    def test_no_instruction_mapping(self):
        r=self.row();r["exact_instruction_mapping_verified"]=True
        with self.assertRaises(ValueError):validate(r,1)
    def test_not_default_partition(self):
        r=self.row();r["outer_shapes"][12]=0;r["outer_shapes"][0]=1
        with self.assertRaises(ValueError):validate(r,1)
    def test_parens_max(self):
        r=self.row();r["max_parentheses"]=1
        with self.assertRaises(ValueError):validate(r,1)
    def test_parens_not_default(self):
        r=self.row();r["immediate_shapes"][12]=0;r["outer_shapes"][12]=0
        r["immediate_shapes"][0]=r["outer_shapes"][0]=1
        r["parenthesized_sites"]=r["max_parentheses"]=1
        with self.assertRaises(ValueError):validate(r,1)
    def test_bool_count(self):
        r=self.row();r["sites"]=True
        with self.assertRaises(ValueError):validate(r,1)
    def test_merge_max(self):
        a=empty();r=self.row();r["parenthesized_sites"]=1;r["max_parentheses"]=2
        merge(a,r);merge(a,r);self.assertEqual(validate(a,2)["max_parentheses"],2)
    def test_receipts(self):
        a=authenticate_receipts(read_json(OLD),read_json(AUTHORED))
        match_old(a,a)
    def test_drift(self):
        a=authenticate_receipts(read_json(OLD),read_json(AUTHORED))
        b=dict(a);b["queries"]=2
        with self.assertRaises(ValueError):match_old(b,a)

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","prior","old-tool","shape-tool","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    try:
        r=analyze(a.source,a.project,a.stage,a.private,a.run,read_json(a.prior),a.old_tool,a.shape_tool)
    except Exception:
        r=dict(status="INCONCLUSIVE_AUTHENTICATED_CS0246_DEFAULT_SHAPE",production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_SCRIPT_DEFAULT_SHAPE "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"]=="PASS_AUTHENTICATED_CS0246_DEFAULT_SHAPE" else 2

if __name__=="__main__":raise SystemExit(main())
