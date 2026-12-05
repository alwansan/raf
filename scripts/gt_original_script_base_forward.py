"""Bounded original direct-base forwarding census; only fixed aggregate fields.
Reauthenticate same-current owner/shape/cast/generic population; no source mutation.
"""
import argparse
import contextlib
import io
import json
import subprocess
import unittest
from pathlib import Path
from scripts import gt_original_script_base_generic as generic
from scripts.gt_original_script_base_generic import cast, old, shape, read_json, metadata_owner_index, rows, safe, fingerprint

BASE=generic.BASE
PRIOR=BASE/"original-script-base-generic-actual-47561008398.json"
CONTROLS=BASE/"original-script-base-forward-controls-actual-47563019252.json"
need=generic.need
COUNTS={"status":(0,5),"prefix_instruction_count":(0,200000),"base_argument_count":(0,200000),
        "parameter_count":(0,65535),"loaded_parameter_index":(-1,65535),
        "loaded_parameter_category":(-1,12),"source_parameter_relation":(-1,3)}
FLAGS=("unique_base_call","exact_base_slot","direct_parameter_load","straight_line_prefix",
       "receiver_is_this","stack_height_exact","no_parameter_write","exact_parameter_type",
       "source_parameter_name_exact","source_parameter_type_syntax_exact","source_parameter_unmodified",
       "source_cast_target_matches","full_prefix_argument_types_exact")

def authenticate_receipts():
    previous=generic.authenticate_receipts(read_json(generic.PRIOR),read_json(generic.CONTROLS))
    p=read_json(PRIOR);c=read_json(CONTROLS)
    a=p["actual"];q=a["observed"]
    need(p["run"]==47561008398 and p["conclusion"]=="success" and
         a["authenticated_sites"]==2 and a["prior_cast_aggregate_reproduced"] is True and
         p["editor_identity"]["compilation_failed_observed"] is True and
         p["editor_identity"]["cs0246_metadata_readable_providers"]==151,"prior_generic_run")
    reconstructed=generic.validate(dict(cast=previous,generic_rows=[x["generic"] for x in q["rows"]],
        **dict.fromkeys(generic.NO_BINDING,False)),previous)
    need(reconstructed==q and q["admitted_slots"]==2 and
         sorted((x["generic"]["substituted_type_category"],x["generic"]["substituted_target_relation"]) for x in q["rows"])==[(6,2),(10,3)] and
         all(x["generic"]["adjacent_opcode_category"]==5 and not x["generic"]["adjacent_or_call_control_flow_boundary"] for x in q["rows"]),"prior_generic_population")
    need(c["run"]==47563019252 and c["conclusion"]=="success" and c["prior_actual_run"]==p["run"] and
         c["source_free"] is True and c["new_controls_passed"]==11 and
         c["previous_generic_controls_passed"]==10 and c["previous_cast_controls_passed"]==12 and
         c["previous_owner_controls_passed"]==13 and
         c["code_blob"]=="1bf468d7394027daf88e9ec3d0f340545b5e5542" and
         c["stage_blob"]=="48634c7ff2697637f624311039af35129e19e048" and
         all(c[k] is False for k in (*generic.NO_BINDING,"original_forwarding_verified","production","device","XAPK")),"forward_controls_receipt")
    return previous,q

def validate_row(r,g):
    need(isinstance(r,dict) and set(r)==set(COUNTS)|set(FLAGS),"forward_schema")
    need(all(type(r[k]) is int and lo<=r[k]<=hi for k,(lo,hi) in COUNTS.items()),"forward_counts")
    need(all(type(r[k]) is bool for k in FLAGS),"forward_flags")
    need(r["no_parameter_write"]==r["straight_line_prefix"],"forward_prefix_write")
    if r["direct_parameter_load"]:
        need(0<=r["loaded_parameter_index"]<r["parameter_count"] and r["loaded_parameter_category"]>=0 and r["source_parameter_relation"]>=0,"forward_parameter")
    else:
        need(r["loaded_parameter_index"]==r["loaded_parameter_category"]==r["source_parameter_relation"]==-1,"forward_no_parameter")
    if r["stack_height_exact"]:
        need(r["straight_line_prefix"] and r["prefix_instruction_count"]>=r["base_argument_count"]+1,"forward_stack")
    if r["full_prefix_argument_types_exact"]:
        need(r["stack_height_exact"] and r["receiver_is_this"],"forward_full_types")
    if r["status"]==5:
        need(all(r[k] for k in FLAGS) and 1<=r["base_argument_count"]<256 and
             r["parameter_count"]<=128 and 1<=r["prefix_instruction_count"]<=256 and
             r["loaded_parameter_category"]==g["substituted_type_category"] and
             r["source_parameter_relation"]==g["substituted_target_relation"],"forward_admission")
    else:
        need(not all(r[k] for k in FLAGS),"forward_false_nonadmission")
    return r

def validate(raw,previous,expected):
    need(isinstance(raw,dict) and set(raw)=={"cast","generic_rows","forward_rows",*generic.NO_BINDING},"forward_top_schema")
    q=generic.validate({k:v for k,v in raw.items() if k!="forward_rows"},previous)
    need(q==expected,"prior_generic_aggregate_drift")
    need(isinstance(raw["forward_rows"],list) and len(raw["forward_rows"])==2,"forward_population")
    pairs=[]
    for c,g,r in zip(raw["cast"]["rows"],raw["generic_rows"],raw["forward_rows"],strict=True):
        pairs.append(dict(cast=cast.validate_row(c),generic=generic.validate_row(g,c),forward=validate_row(r,g)))
    pairs.sort(key=lambda x:json.dumps(x,sort_keys=True))
    return dict(sites=2,unique_methods_with_body=2,rows=pairs,
        admitted_forwarding_sites=sum(x["forward"]["status"]==5 for x in pairs),
        **dict.fromkeys(generic.NO_BINDING,False))

def analyze(source, project, stage, private, run, prior, old_tool, shape_tool, cast_tool):
    previous, expected = authenticate_receipts()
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
        result = validate(json.loads(proc.stdout),previous,expected)
        need(fingerprint(p) == fingerprint(q) == source_pin, "source_drift")
    finally:
        if pe is not None:
            pe.close()
        need(fingerprint(dll) == pin, "assembly_drift")
    return dict(status="OBSERVED_AUTHENTICATED_CS0246_BASE_DIRECT_FORWARDING",
                authenticated_sites=2, prior_shape_aggregate_reproduced=True,
                prior_cast_aggregate_reproduced=True, prior_generic_aggregate_reproduced=True,
                exact_cross_run_site_identity_verified=False,
                original_destination_identity_verified=False,
                observed=result, production=False, device=False, XAPK=False)


class Controls(unittest.TestCase):
    def fixture(self):
        previous,q=authenticate_receipts()
        gs=[x["generic"] for x in q["rows"]]
        rs=[dict(status=5,prefix_instruction_count=2,base_argument_count=1,parameter_count=1,
             loaded_parameter_index=0,loaded_parameter_category=g["substituted_type_category"],
             source_parameter_relation=g["substituted_target_relation"],**dict.fromkeys(FLAGS,True)) for g in gs]
        raw=dict(cast=previous,generic_rows=gs,forward_rows=rs,**dict.fromkeys(generic.NO_BINDING,False))
        return raw,previous,q
    def test_admission(self):
        r,p,q=self.fixture();self.assertEqual(validate(r,p,q)["admitted_forwarding_sites"],2)
    def test_prior_drift(self):
        r,p,q=self.fixture();r["generic_rows"][0]=dict(r["generic_rows"][0],adjacent_opcode_category=4)
        with self.assertRaises(ValueError):validate(r,p,q)
    def test_private_field(self):
        r,p,q=self.fixture();r["forward_rows"][0]["operand"]="private"
        with self.assertRaises(ValueError):validate(r,p,q)
    def test_parameter_index(self):
        r,p,q=self.fixture();r["forward_rows"][0]["loaded_parameter_index"]=1
        with self.assertRaises(ValueError):validate(r,p,q)
    def test_parameter_type(self):
        r,p,q=self.fixture();r["forward_rows"][0]["loaded_parameter_category"]=3
        with self.assertRaises(ValueError):validate(r,p,q)
    def test_stack(self):
        r,p,q=self.fixture();r["forward_rows"][0]["prefix_instruction_count"]=1
        with self.assertRaises(ValueError):validate(r,p,q)
    def test_semantic(self):
        r,p,q=self.fixture();r["exact_instruction_mapping_verified"]=True
        with self.assertRaises(ValueError):validate(r,p,q)
    def test_nonadmission(self):
        r,p,q=self.fixture();r["forward_rows"][0].update(status=4,source_parameter_name_exact=False)
        self.assertEqual(validate(r,p,q)["admitted_forwarding_sites"],1)
    def test_false_nonadmission(self):
        r,p,q=self.fixture();r["forward_rows"][0]["status"]=4
        with self.assertRaises(ValueError):validate(r,p,q)
    def test_pair_order(self):
        r,p,q=self.fixture();a=validate(r,p,q)
        r=dict(r,cast=dict(r["cast"],rows=list(reversed(r["cast"]["rows"]))),generic_rows=list(reversed(r["generic_rows"])),forward_rows=list(reversed(r["forward_rows"])))
        self.assertEqual(a,validate(r,p,q))

def main():
    p=argparse.ArgumentParser()
    for k in ("source","project","stage","private","prior","old-tool","shape-tool","cast-tool","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    try:
        r=analyze(a.source,a.project,a.stage,a.private,a.run,read_json(a.prior),
                  a.old_tool,a.shape_tool,a.cast_tool)
    except Exception:
        r=dict(status="INCONCLUSIVE_AUTHENTICATED_CS0246_BASE_DIRECT_FORWARDING",
               production=False,device=False,XAPK=False)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("GT_SCRIPT_BASE_DIRECT_FORWARDING "+json.dumps(r,sort_keys=True),flush=True)
    return 0 if r["status"]=="OBSERVED_AUTHENTICATED_CS0246_BASE_DIRECT_FORWARDING" else 2

if __name__=="__main__":raise SystemExit(main())
