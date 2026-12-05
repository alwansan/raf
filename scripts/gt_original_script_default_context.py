"""Authenticate original compiler sites and classify default-expression argument metadata candidates.
Keep the prior exact site/method population and strict original pins. Report only fixed counters,
not member names, stack provenance, missing-type substitutions, or semantic binding.
"""
import argparse
import contextlib
import io
import json
import subprocess
import unittest
from collections import defaultdict
from pathlib import Path
from scripts.gt_zip2_payloads import safe,fingerprint
from scripts.gt_original_script_editor_projection import read_json,error_locations,token_at,assembly_root,RUN
from scripts.gt_original_script_error_owner import metadata_owner_index,rows

COUNTS=("sites","missing_sites","parse_errors","unique_methods_with_body","generic_slot_candidates","type_token_candidates","initobj_candidates","base_candidates","default_candidates","default_name_matches")
ARRAYS={"roles":5,"type_matches":3,"member_kinds":4,"method_matches":4,"generic_slot_kinds":6,"generic_slot_container_kinds":2,
        "type_token_kinds":6,"initobj_kinds":6,"base_kinds":6,"exact_or_arity_name_matches":4,"default_shapes":7,"default_candidate_kinds":6,"default_adjacent_producers":5}
FALSE=("exact_instruction_mapping_verified","semantic_binding_verified")
def need(ok,code):
    if not ok:raise ValueError(code)
def empty():
    return {**{k:0 for k in COUNTS},**{k:[0]*v for k,v in ARRAYS.items()},**{k:False for k in FALSE}}
def validate(r,expected):
    need(isinstance(r,dict) and set(r)==set(COUNTS)|set(ARRAYS)|set(FALSE),"site_schema")
    for k in COUNTS:need(type(r[k]) is int and 0<=r[k]<=500000,"site_count")
    for k,n in ARRAYS.items():
        need(isinstance(r[k],list) and len(r[k])==n and all(type(x) is int and 0<=x<=500000 for x in r[k]),"site_array")
    need(all(r[k] is False for k in FALSE),"no_semantic_claim")
    need(r["sites"]==expected and 0<=r["missing_sites"]<=expected,"site_partition")
    n=expected-r["missing_sites"]
    need(all(sum(r[k])==n for k in ("roles","type_matches","member_kinds","method_matches")),"site_partition")
    need(r["unique_methods_with_body"]<=r["method_matches"][2]<=r["type_matches"][1],"method_partition")
    for i,k in enumerate(("generic_slot","type_token","initobj","base")):
        need(sum(r[k+"_kinds"])==r[k+"_candidates"] and r["exact_or_arity_name_matches"][i]<=r[k+"_candidates"],"candidate_partition")
    need(sum(r["generic_slot_container_kinds"])==r["generic_slot_candidates"],"generic_partition")
    need(sum(r["default_shapes"])==n,"default_site_partition")
    need(sum(r["default_candidate_kinds"])==sum(r["default_adjacent_producers"])==r["default_candidates"] and r["default_name_matches"]<=r["default_candidates"],"default_candidate_partition")
    need(r["default_candidates"]==0 or sum(r["default_shapes"][1:6])>0,"default_candidate_without_site")
    return r
def merge(aggregate,row):
    for k in COUNTS:aggregate[k]+=row[k]
    for k,n in ARRAYS.items():
        for i in range(n):aggregate[k][i]+=row[k][i]
def authenticated_sites(log,stage,project,s):
    locations,_,_=error_locations(log)
    prefix=assembly_root(s["target_assembly"])+"/"
    groups=defaultdict(list)
    for path,line,col,name in sorted(locations):
        if not path.startswith(prefix) or path not in s["inputs"]:continue
        p=stage/path;q=project/path;safe(p);safe(q)
        pin=tuple(s["inputs"][path])
        if not p.is_file() or not q.is_file() or fingerprint(p)!=pin or fingerprint(q)!=pin:continue
        need(0<pin[0]<=8*1024*1024,"site_source_bound")
        src=p.read_text(encoding="utf-8-sig").splitlines()
        if not 0<line<=len(src) or not token_at(src[line-1],col,name):continue
        groups[(path,name)].append((line,col))
    need(len(groups)<=32 and sum(map(len,groups.values()))<=32,"site_group_bound")
    return groups
def analyze(source,project,stage,private,run,prior,tool):
    import dnfile
    need(RUN.fullmatch(run),"run")
    s=read_json(private/"stage-state.json",16*1024*1024)
    need(s["run"]==run and prior["full_export_unchanged"] is True and prior["projected_code_drift_files"]==0,"source_state")
    need(prior["original_source_named_pointer_roundtrip_rows"]==9 and prior["editor_guard_observed"] is True,"prior_gate")
    guard=private/"editor-output-private";safe(guard)
    need(guard.is_file() and guard.stat().st_size<=256 and guard.read_text().strip()==run,"guard")
    log=""
    for name in ("editor.log","editor-stdout.log"):
        p=private/name
        if p.exists():
            safe(p);need(p.is_file() and p.stat().st_size<=64*1024*1024,"log_bound")
            log+=p.read_text(errors="replace")
    groups=authenticated_sites(log,stage,project,s)
    site_count=sum(map(len,groups.values()))
    need(site_count==prior["cs0246_owner_authenticated_token_sites"],"prior_site_identity")
    agg=empty();unmatched=0;queries=0
    if not groups:
        return dict(status="NO_AUTHENTICATED_CS0246_SITES",authenticated_sites=0,owner_unmatched_sites=0,queries=0,observed=agg,production=False,device=False,XAPK=False)
    name=s["target_assembly"];dll=source/"Managed"/(name+".dll");safe(dll);safe(tool)
    pin=tuple(s["managed_pins"][name])
    need(dll.is_file() and fingerprint(dll)==pin and 0<pin[0]<=128*1024*1024,"assembly_pin")
    need(tool.is_file(),"tool")
    pe=None
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            pe=dnfile.dnPE(str(dll))
            t=pe.net.mdtables if pe.net is not None else None
            need(t is not None and len(rows(t,"Assembly",1))==1 and str(rows(t,"Assembly",1)[0].Name)==name,"assembly_identity")
            owners=metadata_owner_index(t,name)
            ids={id(row):i+1 for i,row in enumerate(rows(t,"TypeDef",50000))}
        for (path,token),positions in sorted(groups.items()):
            candidates=owners.get(path,[])
            if len(candidates)!=1:
                unmatched+=len(positions);continue
            rids=sorted(ids[id(row)] for row in candidates[0])
            need(0<len(rids)<=512,"family_rids")
            source_pin=tuple(s["inputs"][path])
            p=stage/path;q=project/path
            need(fingerprint(p)==fingerprint(q)==source_pin,"source_pin")
            req=dict(token=token,source_sha256=source_pin[1],assembly_sha256=pin[1],assembly=name,type_rids=rids,positions=positions)
            proc=subprocess.run(["dotnet",str(tool),str(p),str(dll)],input=json.dumps(req),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=False)
            need(proc.returncode==0 and len(proc.stdout)<=8192,"site_tool")
            row=validate(json.loads(proc.stdout),len(positions))
            need(fingerprint(p)==fingerprint(q)==source_pin,"source_drift")
            merge(agg,row);queries+=1
    finally:
        if pe is not None:pe.close()
        need(fingerprint(dll)==pin,"assembly_drift")
    need(agg["sites"]+unmatched==site_count and queries<=site_count,"owner_partition")
    validate(agg,agg["sites"])
    # The prior observation is only an aggregate comparison: the private compiler
    # locations are not retained across workflows. Do not infer identity from counts.
    old=read_json(Path("clients/GT/sessions/20261203-nonfft-compute-translation/original-script-site-context-actual-47304488168.json"))
    need(old["actual_run"]==47304488168 and old["authenticated_sites"]==site_count==2 and old["unique_methods_with_body"]==agg["unique_methods_with_body"]==2 and unmatched==agg["missing_sites"]==agg["parse_errors"]==0,"default_prior_population")
    need(agg["roles"]==old["role_counts"] and agg["exact_or_arity_name_matches"]==old["exact_or_arity_name_matches"] and all(agg[k]==old[k] for k in ("generic_slot_candidates","type_token_candidates","initobj_candidates","base_candidates")),"default_prior_aggregate_drift")
    need(sum(agg["default_shapes"][1:])==2 and agg["default_shapes"][0]==0,"default_expression_population")
    return dict(prior_site_aggregate_reproduced=True,status="PASS_AUTHENTICATED_CS0246_DEFAULT_CONTEXT" if agg["sites"]>0 and agg["missing_sites"]==0 and unmatched==0 else "PARTIAL_AUTHENTICATED_CS0246_DEFAULT_CONTEXT",
        authenticated_sites=site_count,owner_unmatched_sites=unmatched,queries=queries,observed=agg,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def row(self):
        r=empty();r["sites"]=1;r["roles"][3]=1;r["type_matches"][1]=1;r["member_kinds"][1]=1;r["method_matches"][2]=1
        r["unique_methods_with_body"]=1;r["type_token_candidates"]=1;r["type_token_kinds"][5]=1;r["default_shapes"][0]=1
        return r
    def test_valid(self):self.assertEqual(validate(self.row(),1)["sites"],1)
    def test_reject_extra(self):
        r=self.row();r["private"]="raw"
        with self.assertRaises(ValueError):validate(r,1)
    def test_reject_role_partition(self):
        r=self.row();r["roles"][4]=1
        with self.assertRaises(ValueError):validate(r,1)
    def test_reject_candidate_partition(self):
        r=self.row();r["type_token_kinds"][5]=0
        with self.assertRaises(ValueError):validate(r,1)
    def test_reject_semantic_claim(self):
        r=self.row();r["semantic_binding_verified"]=True
        with self.assertRaises(ValueError):validate(r,1)
    def test_merge(self):
        r=empty();merge(r,self.row());merge(r,self.row());self.assertEqual(validate(r,2)["type_token_candidates"],2)
    def default_row(self):
        r=self.row()
        r["roles"]=[0,0,0,0,1];r["type_token_candidates"]=0;r["type_token_kinds"]=[0]*6
        r["default_shapes"]=[0,1,0,0,0,0,0];r["default_candidates"]=1;r["default_candidate_kinds"][5]=1;r["default_adjacent_producers"][1]=1
        return r
    def test_default_valid(self):self.assertEqual(validate(self.default_row(),1)["default_candidates"],1)
    def test_default_shape_population(self):
        r=self.default_row();r["default_shapes"][1]=0
        with self.assertRaisesRegex(ValueError,"default_site_partition"):validate(r,1)
    def test_default_candidate_partition(self):
        r=self.default_row();r["default_adjacent_producers"][1]=0
        with self.assertRaisesRegex(ValueError,"default_candidate_partition"):validate(r,1)
    def test_default_candidate_without_site(self):
        r=self.default_row();r["default_shapes"]=[0,0,0,0,0,0,1]
        with self.assertRaisesRegex(ValueError,"default_candidate_without_site"):validate(r,1)
def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","prior","tool","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    try:
        report=analyze(a.source,a.project,a.stage,a.private,a.run,read_json(a.prior),a.tool)
    except Exception:
        report=dict(status="INCONCLUSIVE_AUTHENTICATED_CS0246_DEFAULT_CONTEXT",production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_SCRIPT_DEFAULT_CONTEXT "+json.dumps(report,sort_keys=True),flush=True)
    return 0 if report["status"]=="PASS_AUTHENTICATED_CS0246_DEFAULT_CONTEXT" and report.get("prior_site_aggregate_reproduced") is True else 2
if __name__=="__main__":raise SystemExit(main())
