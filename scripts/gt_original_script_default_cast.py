"""Authenticate the current two original default-cast sites and classify metadata.
Never publish source, names, locations, IL operands, or a guessed binding.
"""
import argparse
import contextlib
import io
import json
import subprocess
import unittest
from pathlib import Path
from scripts import gt_original_script_default_shape as shape
from scripts import gt_original_script_default_context as old
from scripts.gt_original_script_editor_projection import read_json
from scripts.gt_original_script_error_owner import metadata_owner_index, rows
from scripts.gt_zip2_payloads import safe, fingerprint

BASE = Path("clients/GT/sessions/20261203-nonfft-compute-translation")
PRIOR = BASE / "original-script-default-shape-actual-47552145928.json"
CONTROLS = BASE / "original-script-default-cast-controls-actual-47554194011.json"
COUNTS = ("kind", "target_kind", "call_candidates", "distinct_call_signatures",
          "last_argument_candidates", "missing_name_parameter_matches",
          "conversion_operator_candidates", "conversion_missing_name_input_matches",
          "type_conversion_operands", "type_conversion_missing_name_matches",
          "numeric_conversion_instructions")
ARRAYS = {"call_parameter_kinds": 6, "call_target_relations": 4,
          "call_adjacent_predecessors": 8, "conversion_return_relations": 4,
          "conversion_input_kinds": 6, "type_conversion_target_relations": 4}
FLAGS = {"lexical_metadata_candidates_only": True, "semantic_binding_verified": False,
         "exact_instruction_mapping_verified": False}
need = old.need

def authenticate(p, c):
    need(p["run"] == 47552145928 and p["conclusion"] == "success", "prior_run")
    a = p["actual"]
    need(a["status"] == "PASS_AUTHENTICATED_CS0246_DEFAULT_SHAPE" and
         a["authenticated_sites"] == a["unique_methods_with_body"] == 2 and
         a["prior_aggregate_reproduced"] is True and
         a["exact_cross_run_site_identity_verified"] is False and
         a["original_destination_identity_verified"] is False, "prior_owner")
    s = shape.validate(a["observed"], 2)
    need(s["immediate_shapes"] == [0]*16+[2]+[0]*9 and
         s["outer_shapes"] == [0,2]+[0]*24 and
         s["missing_sites"] == s["parse_errors"] == s["parenthesized_sites"] == 0,
         "prior_shape")
    need(p["editor_identity"]["compilation_failed_observed"] is True, "prior_editor")
    need(c["run"] == 47554194011 and c["conclusion"] == "success" and
         c["prior_actual_run"] == p["run"] and c["new_controls_passed"] == 12 and
         c["existing_owner_controls_passed"] == 13 and c["source_free"] is True and
         c["code_blob"] == "97e64cc2a7854fea3d7949bd66c307e560ed039f" and
         c["stage_blob"] == "a2cce6acaf9f002d4f7f9eef3595b4ea78cb3910" and
         c["semantic_binding_verified"] is False and
         c["exact_instruction_mapping_verified"] is False and
         c["original_metadata_candidates_verified"] is False, "authored_controls")
    return a

def validate_row(r):
    need(isinstance(r, dict) and set(r) == set(COUNTS) | set(ARRAYS), "cast_row_schema")
    for k in COUNTS:
        need(type(r[k]) is int and 0 <= r[k] <= 200000, "cast_count")
    for k, n in ARRAYS.items():
        need(isinstance(r[k], list) and len(r[k]) == n and
             all(type(x) is int and 0 <= x <= 200000 for x in r[k]), "cast_array")
    need(1 <= r["kind"] <= 5 and 1 <= r["target_kind"] <= 8, "cast_site")
    calls = r["call_candidates"]
    need(calls < 100000 and
         all(sum(r[k]) == calls for k in ("call_parameter_kinds",
             "call_target_relations", "call_adjacent_predecessors")), "call_partition")
    need((calls == 0) == (r["distinct_call_signatures"] == 0) and
         0 <= r["distinct_call_signatures"] <= calls and
         r["last_argument_candidates"] in (0, calls) and
         r["missing_name_parameter_matches"] <= calls, "call_bounds")
    ops = r["conversion_operator_candidates"]
    need(sum(r["conversion_return_relations"]) == sum(r["conversion_input_kinds"]) == ops
         and r["conversion_missing_name_input_matches"] <= ops, "operator_partition")
    types = r["type_conversion_operands"]
    need(sum(r["type_conversion_target_relations"]) == types and
         r["type_conversion_missing_name_matches"] <= types, "type_partition")
    if r["kind"] == 5:
        need(all(r[k] == 0 for k in COUNTS if k not in ("kind", "target_kind")),
             "unsupported_claim")
    return r

def validate(r, expected=2):
    counters = ("sites", "missing_sites", "parse_errors", "unique_methods_with_body")
    need(isinstance(r, dict) and set(r) == set(counters) | set(FLAGS) | {"rows"}, "cast_schema")
    need(all(type(r[k]) is int and r[k] >= 0 for k in counters), "cast_population_count")
    need(r["sites"] == r["unique_methods_with_body"] == expected and
         r["missing_sites"] == r["parse_errors"] == 0 and
         isinstance(r["rows"], list) and len(r["rows"]) == expected, "cast_population")
    need(all(r[k] is v for k, v in FLAGS.items()), "cast_no_binding")
    for row in r["rows"]:
        validate_row(row)
    # Preserve multiplicity but not source order / site coordinates.
    return {**r, "rows": sorted(r["rows"], key=lambda x: json.dumps(x, sort_keys=True))}

def analyze(source, project, stage, private, run, prior, old_tool, shape_tool, cast_tool):
    historical = authenticate(read_json(PRIOR), read_json(CONTROLS))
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
        result = validate(json.loads(proc.stdout))
        need(fingerprint(p) == fingerprint(q) == source_pin, "source_drift")
    finally:
        if pe is not None:
            pe.close()
        need(fingerprint(dll) == pin, "assembly_drift")
    return dict(status="OBSERVED_AUTHENTICATED_CS0246_DEFAULT_CAST_METADATA",
                authenticated_sites=2, prior_shape_aggregate_reproduced=True,
                exact_cross_run_site_identity_verified=False,
                original_destination_identity_verified=False,
                observed=result, production=False, device=False, XAPK=False)

class Controls(unittest.TestCase):
    def row(self):
        r = {**dict.fromkeys(COUNTS, 0), **{k:[0]*n for k,n in ARRAYS.items()}}
        r["kind"] = 4; r["target_kind"] = 1
        return r
    def report(self):
        return dict(sites=2, missing_sites=0, parse_errors=0, unique_methods_with_body=2,
                    rows=[self.row(), self.row()], **FLAGS)
    def with_calls(self):
        r = self.row()
        r["call_candidates"] = r["distinct_call_signatures"] = r["last_argument_candidates"] = 1
        r["call_parameter_kinds"][0] = r["call_target_relations"][2] = r["call_adjacent_predecessors"][2] = 1
        return r
    def test_receipts(self):
        self.assertEqual(authenticate(read_json(PRIOR), read_json(CONTROLS))["authenticated_sites"], 2)
    def test_valid_zero_candidates(self):
        self.assertEqual(validate(self.report())["sites"], 2)
    def test_valid_call(self):
        self.assertEqual(validate_row(self.with_calls())["call_candidates"], 1)
    def test_private_field(self):
        r=self.report();r["rows"][0]["name"]="private"
        with self.assertRaises(ValueError): validate(r)
    def test_call_partition(self):
        r=self.with_calls();r["call_parameter_kinds"][0]=0
        with self.assertRaises(ValueError): validate_row(r)
    def test_signature_bounds(self):
        r=self.with_calls();r["distinct_call_signatures"]=0
        with self.assertRaises(ValueError): validate_row(r)
    def test_operator_partition(self):
        r=self.row();r["conversion_operator_candidates"]=1
        with self.assertRaises(ValueError): validate_row(r)
    def test_type_partition(self):
        r=self.row();r["type_conversion_operands"]=1
        with self.assertRaises(ValueError): validate_row(r)
    def test_unsupported_claim(self):
        r=self.with_calls();r["kind"]=5
        with self.assertRaises(ValueError): validate_row(r)
    def test_semantic(self):
        r=self.report();r["semantic_binding_verified"]=True
        with self.assertRaises(ValueError): validate(r)
    def test_method_population(self):
        r=self.report();r["unique_methods_with_body"]=1
        with self.assertRaises(ValueError): validate(r)
    def test_bool_count(self):
        r=self.row();r["kind"]=True
        with self.assertRaises(ValueError): validate_row(r)
    def test_sort_preserves_multiplicity(self):
        r=self.report();r["rows"]=[self.with_calls(),self.row()]
        a=validate(r);r["rows"].reverse()
        self.assertEqual(a,validate(r))

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","prior","old-tool","shape-tool","cast-tool","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    try:
        r=analyze(a.source,a.project,a.stage,a.private,a.run,read_json(a.prior),
                  a.old_tool,a.shape_tool,a.cast_tool)
    except Exception:
        r=dict(status="INCONCLUSIVE_AUTHENTICATED_CS0246_DEFAULT_CAST_METADATA",
               production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_SCRIPT_DEFAULT_CAST_METADATA "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"]=="OBSERVED_AUTHENTICATED_CS0246_DEFAULT_CAST_METADATA" else 2

if __name__=="__main__": raise SystemExit(main())
