"""Exact current original owner/cast replay and scoped generic slot metadata.
Report only fixed categories, never names, IL operands, coordinates or guesses.
"""
import argparse
import contextlib
import io
import json
import subprocess
import unittest
from pathlib import Path
from scripts import gt_original_script_default_cast as cast
from scripts import gt_original_script_default_context as old
from scripts import gt_original_script_default_shape as shape
from scripts.gt_original_script_editor_projection import read_json
from scripts.gt_original_script_error_owner import metadata_owner_index, rows
from scripts.gt_zip2_payloads import safe, fingerprint

BASE=cast.BASE
PRIOR=BASE/"original-script-default-cast-actual-47558097065.json"
CONTROLS=BASE/"original-script-base-generic-controls-actual-47560098289.json"
need=cast.need
COUNTS={"candidate_count":(0,200000),"status":(0,5),"raw_parameter_kind":(-1,5),
        "slot_position":(-1,65535),"base_arity":(-1,65535),"substituted_kind":(-1,5),
        "substituted_target_relation":(-1,3),"substituted_type_category":(-1,12),
        "adjacent_opcode_category":(-1,16)}
BOOLS=("base_identity_exact","slot_owner_exact","last_argument","substituted_owner_parameter",
       "substituted_name_matches_missing","adjacent_or_call_control_flow_boundary")
NO_BINDING=("semantic_binding_verified","exact_instruction_mapping_verified","stack_provenance_verified")

def authenticate_receipts(p,c):
    need(p["run"]==47558097065 and p["conclusion"]=="success" and
         p["editor_identity"]["compilation_failed_observed"] is True and
         p["editor_identity"]["cs0246_metadata_readable_providers"]==151,"prior_run")
    a=p["actual"];q=cast.validate(a["observed"])
    need(a["authenticated_sites"]==2 and a["prior_shape_aggregate_reproduced"] is True and
         a["original_destination_identity_verified"] is False,"prior_owner")
    need(all(x["kind"]==2 and x["call_candidates"]==x["distinct_call_signatures"]==x["last_argument_candidates"]==1
             and x["call_parameter_kinds"]==[1,0,0,0,0,0] and x["call_adjacent_predecessors"]==[0]*7+[1]
             and x["conversion_operator_candidates"]==x["type_conversion_operands"]==x["numeric_conversion_instructions"]==0
             for x in q["rows"]),"prior_base_population")
    need(sorted((x["target_kind"],x["call_target_relations"]) for x in q["rows"])==
         [(1,[0,1,0,0]),(2,[1,0,0,0])],"prior_relation")
    need(c["run"]==47560098289 and c["conclusion"]=="success" and c["prior_actual_run"]==p["run"]
         and c["source_free"] is True and c["new_controls_passed"]==10 and
         c["previous_cast_controls_passed"]==12 and c["previous_owner_controls_passed"]==13 and
         c["code_blob"]=="69fa51c5766676c7ab0a222a93513af0bbd429e0" and
         c["stage_blob"]=="56eef1a85365b0fbb234748d7b18927234e929ca" and
         c["original_generic_substitution_verified"] is False and
         all(c[k] is False for k in NO_BINDING),"authored_receipt")
    return q

def validate_row(r,c):
    need(isinstance(r,dict) and set(r)==set(COUNTS)|set(BOOLS),"generic_row_schema")
    need(all(type(r[k]) is int and lo<=r[k]<=hi for k,(lo,hi) in COUNTS.items()),"generic_row_count")
    need(all(type(r[k]) is bool for k in BOOLS),"generic_row_flags")
    # Same current site, paired by the tool's private in-process iteration.
    need(c["kind"]==2 and c["call_candidates"]==r["candidate_count"]==1 and
         c["call_parameter_kinds"]==[1,0,0,0,0,0] and r["raw_parameter_kind"]==0
         and r["last_argument"] is True and r["status"] in (3,4,5),"generic_prior_population")
    # Prior "other" adjacency excludes the specific old categories. The
    # refined classification may not falsely contradict them.
    need(r["adjacent_opcode_category"] in (3,4,5,6,8,9,10,12,13,15,16),"generic_adjacent")
    if r["status"]==3:
        need(r["base_arity"]==r["slot_position"]==-1 and not r["base_identity_exact"]
             and not r["slot_owner_exact"],"generic_no_instance")
    if r["status"]==4:
        need(not (r["base_identity_exact"] and r["slot_owner_exact"] and
             0<=r["slot_position"]<r["base_arity"]<=128),"generic_rejected_slot")
    if r["status"]==5:
        need(r["base_identity_exact"] and r["slot_owner_exact"] and
             0<=r["slot_position"]<r["base_arity"]<=128,"generic_admitted_slot")
        need(r["substituted_kind"]>=0 and r["substituted_target_relation"]>=0 and
             r["substituted_type_category"]>=0,"generic_substitution")
        k=r["substituted_kind"];t=r["substituted_type_category"]
        need((k==t if k<=2 else t>=3) and
             (not r["substituted_owner_parameter"] or k==0),"generic_type_relation")
        need(not (k==0 and c["target_kind"]==2) or r["substituted_target_relation"]==0,
             "generic_unresolved_owner")
    else:
        need(r["substituted_kind"]==r["substituted_target_relation"]==r["substituted_type_category"]==-1
             and not r["substituted_owner_parameter"] and not r["substituted_name_matches_missing"],
             "generic_unproved_substitution")
    return r

def validate(raw,previous):
    need(isinstance(raw,dict) and set(raw)=={"cast","generic_rows",*NO_BINDING},"generic_schema")
    need(all(raw[k] is False for k in NO_BINDING),"generic_no_binding")
    current=cast.validate(raw["cast"])
    need(current==previous,"prior_cast_aggregate_drift")
    need(isinstance(raw["generic_rows"],list) and len(raw["generic_rows"])==2,"generic_population")
    pairs=[]
    for c,r in zip(raw["cast"]["rows"],raw["generic_rows"],strict=True):
        pairs.append({"cast":cast.validate_row(c),"generic":validate_row(r,c)})
    pairs.sort(key=lambda x:json.dumps(x,sort_keys=True))
    return dict(sites=2,unique_methods_with_body=2,rows=pairs,
                admitted_slots=sum(x["generic"]["status"]==5 for x in pairs),
                **dict.fromkeys(NO_BINDING,False))

def analyze(source, project, stage, private, run, prior, old_tool, shape_tool, cast_tool):
    previous = authenticate_receipts(read_json(PRIOR), read_json(CONTROLS))
    historical = cast.authenticate(read_json(cast.PRIOR), read_json(cast.CONTROLS))
    current = shape.analyze(source, project, stage, private, run, prior, old_tool, shape_tool)
    need(current == historical, "prior_shape_aggregate_drift")
    s = read_json(private/"stage-state.json", 16*1024*1024)
    need(s["run"] == run, "current_run")
    log = ""
    for name in ("editor.log", "editor-stdout.log"):
        p = private/name
        if p.exists():
            safe(p)
            need(p.is_file() and p.stat().st_size <= 64*1024*1024, "log_bound")
            log += p.read_text(errors="replace")
    groups = old.authenticated_sites(log, stage, project, s)
    need(len(groups) == 1 and sum(map(len, groups.values())) == 2, "current_group")
    name = s["target_assembly"]
    dll = source/"Managed"/(name+".dll")
    safe(dll); safe(cast_tool)
    pin = tuple(s["managed_pins"][name])
    need(dll.is_file() and fingerprint(dll) == pin and
         0 < pin[0] <= 128*1024*1024 and cast_tool.is_file(), "assembly_tool_pin")
    import dnfile
    pe = None
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            pe = dnfile.dnPE(str(dll))
            t = pe.net.mdtables if pe.net is not None else None
            need(t is not None and len(rows(t, "Assembly", 1)) == 1 and
                 str(rows(t, "Assembly", 1)[0].Name) == name, "assembly_identity")
            owners = metadata_owner_index(t, name)
            ids = {id(row):i+1 for i,row in enumerate(rows(t, "TypeDef", 50000))}
        (path, token), positions = next(iter(groups.items()))
        candidates = owners.get(path, [])
        need(len(candidates) == 1, "exact_owner")
        rids = sorted(ids[id(row)] for row in candidates[0])
        need(0 < len(rids) <= 512, "family_rids")
        p = stage/path; q = project/path
        source_pin = tuple(s["inputs"][path])
        need(fingerprint(p) == fingerprint(q) == source_pin, "source_pin")
        req = dict(token=token, source_sha256=source_pin[1], assembly_sha256=pin[1],
                   assembly=name, type_rids=rids, positions=positions)
        proc = subprocess.run(["dotnet", str(cast_tool), str(p), str(dll)],
            input=json.dumps(req), text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=90, check=False)
        need(proc.returncode == 0 and len(proc.stdout) <= 16384, "cast_tool")
        result = validate(json.loads(proc.stdout),previous)
        need(fingerprint(p) == fingerprint(q) == source_pin, "source_drift")
    finally:
        if pe is not None:
            pe.close()
        need(fingerprint(dll) == pin, "assembly_drift")
    return dict(status="OBSERVED_AUTHENTICATED_CS0246_BASE_GENERIC_SLOT_METADATA",
                authenticated_sites=2, prior_shape_aggregate_reproduced=True,
                prior_cast_aggregate_reproduced=True,
                exact_cross_run_site_identity_verified=False,
                original_destination_identity_verified=False,
                observed=result, production=False, device=False, XAPK=False)


class Controls(unittest.TestCase):
    def prior(self):
        return authenticate_receipts(read_json(PRIOR),read_json(CONTROLS))
    def row(self):
        return dict(candidate_count=1,status=5,raw_parameter_kind=0,slot_position=0,base_arity=1,
             base_identity_exact=True,slot_owner_exact=True,last_argument=True,
             substituted_kind=5,substituted_target_relation=2,substituted_type_category=5,
             substituted_owner_parameter=False,substituted_name_matches_missing=False,
             adjacent_opcode_category=3,adjacent_or_call_control_flow_boundary=False)
    def raw(self):
        return dict(cast=self.prior(),generic_rows=[self.row(),self.row()],**dict.fromkeys(NO_BINDING,False))
    def test_receipts(self):self.assertEqual(self.prior()["sites"],2)
    def test_valid(self):self.assertEqual(validate(self.raw(),self.prior())["admitted_slots"],2)
    def test_scope(self):
        r=self.raw();r["generic_rows"][0]["slot_owner_exact"]=False
        with self.assertRaises(ValueError):validate(r,self.prior())
    def test_slot(self):
        r=self.raw();r["generic_rows"][0]["slot_position"]=1
        with self.assertRaises(ValueError):validate(r,self.prior())
    def test_adjacent(self):
        r=self.raw();r["generic_rows"][0]["adjacent_opcode_category"]=1
        with self.assertRaises(ValueError):validate(r,self.prior())
    def test_prior_drift(self):
        r=self.raw();r["cast"]["rows"][0]["missing_name_parameter_matches"]=1
        with self.assertRaises(ValueError):validate(r,self.prior())
    def test_private_field(self):
        r=self.raw();r["generic_rows"][0]["operand"]="private"
        with self.assertRaises(ValueError):validate(r,self.prior())
    def test_unproved(self):
        r=self.raw();r["generic_rows"][0].update(status=4,slot_owner_exact=False)
        with self.assertRaises(ValueError):validate(r,self.prior())
    def test_rejected(self):
        r=self.raw();r["generic_rows"][0].update(status=4,slot_owner_exact=False,
               substituted_kind=-1,substituted_target_relation=-1,substituted_type_category=-1)
        self.assertEqual(validate(r,self.prior())["admitted_slots"],1)
    def test_no_instance(self):
        r=self.raw();r["generic_rows"][0].update(status=3,base_identity_exact=False,slot_owner_exact=False,
               slot_position=-1,base_arity=-1,substituted_kind=-1,substituted_target_relation=-1,substituted_type_category=-1)
        self.assertEqual(validate(r,self.prior())["admitted_slots"],1)
    def test_semantic(self):
        r=self.raw();r["stack_provenance_verified"]=True
        with self.assertRaises(ValueError):validate(r,self.prior())
    def test_pair_order(self):
        r=self.raw();r["generic_rows"][0]["adjacent_opcode_category"]=4
        a=validate(r,self.prior());r["cast"]["rows"].reverse();r["generic_rows"].reverse()
        self.assertEqual(a,validate(r,self.prior()))
    def test_type_partition(self):
        r=self.raw();r["generic_rows"][0]["substituted_type_category"]=0
        with self.assertRaises(ValueError):validate(r,self.prior())

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","prior","old-tool","shape-tool","cast-tool","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    try:
        r=analyze(a.source,a.project,a.stage,a.private,a.run,read_json(a.prior),
                  a.old_tool,a.shape_tool,a.cast_tool)
    except Exception:
        r=dict(status="INCONCLUSIVE_AUTHENTICATED_CS0246_BASE_GENERIC_SLOT_METADATA",
               production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_SCRIPT_BASE_GENERIC_METADATA "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"]=="OBSERVED_AUTHENTICATED_CS0246_BASE_GENERIC_SLOT_METADATA" else 2

if __name__=="__main__":raise SystemExit(main())
