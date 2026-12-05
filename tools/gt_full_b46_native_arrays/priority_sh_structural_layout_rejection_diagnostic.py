"""Diagnose previous strict full-layout nonadmission, independently per module.
No parser changes, no admission from partial fingerprints, no private strings.
Run with PYTHONPATH=. python3 -B <this file> stage|audit|selftest.
"""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
import priority_sh_structural_layout_actual as legacy
import priority_sh_structural_layout_compiler_canary as strict
import priority_sh_structural_layout_controls as layout

# Fixed error vocabulary derived from both immutable authored parsers.
REASONS=frozenset("""
annotation_input_bound unsupported_annotation_encoding raw_id_required duplicate_definition
annotation_arity annotation_population annotation_type_graph variable_layout pointer_layout
vector_matrix_layout array_layout constant_layout unsupported_reachable_type
expanded_layout_bound expanded_resource_bound unsupported_resource_decoration invalid_member_target
unsupported_member_decoration input_bound duplicate unsigned_literal literal_bound decoration_arity
member_decoration_arity unsupported_decoration_encoding population_bound type_arity unknown_type
nonliteral_array_length array_length_type array_length_bound type_graph float_layout int_layout
vector_layout vector_component matrix_layout matrix_component array_stride struct_layout member_offset
member_matrix_layout offset_order_or_alias member_index unsupported_resource_type
unsupported_resource_root uniform_pointer direct_uniform_block descriptor_missing descriptor_duplicate
""".split())
PRIOR="priority-sh-structural-layout-actual-47574478041.json"
original_compare=legacy.compare_pair
original_actual=legacy.actual

def fixed_reason(error):
    # Never return the exception string unless it is in the fixed vocabulary.
    return str(error) if str(error) in REASONS else "other_value_error"

def diagnose(text):
    try:strict.strict_preflight(text)
    except ValueError as e:return dict(phase="annotation_preflight",reason=fixed_reason(e),fingerprint_attempted=False,full_layout_parsed=False)
    try:layout.parse(text)
    except ValueError as e:return dict(phase="full_fingerprint",reason=fixed_reason(e),fingerprint_attempted=True,full_layout_parsed=False)
    return dict(phase="complete",reason="none",fingerprint_attempted=True,full_layout_parsed=True)

def compare(named,anonymous):
    a,b=diagnose(named),diagnose(anonymous)
    r=original_compare(named,anonymous)
    legacy.need((r["candidate_counts"] is not None)==(a["full_layout_parsed"] and b["full_layout_parsed"]),"independent_diagnostic_partition")
    return dict(**r,cpu_layout_diagnostic=a,unity_layout_diagnostic=b)

def prior():
    p=legacy.read(legacy.BASE/PRIOR)
    q=p["observed"]
    legacy.need(p["run"]==47574478041 and p["conclusion"]=="success" and p["new_controls_passed"]==4 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8 and q["full_prior_interface_routes_reproduced"]==16,"prior_nonadmission")
    legacy.need(q["source_unchanged"] is True and q["same_exact_body_in_both_wrappers"] is True and q["cpu_named_stage_pairs_pinned"]==4 and len(q["stage_reports"])==8,"prior_scope")
    legacy.need(all(r["candidate_counts"] is None and r["layout_state"]=="unsupported_or_incomplete_layout" for r in q["stage_reports"]),"prior_partition")
    return q

def actual(a,out):
    q=prior()
    with patch.object(legacy,"compare_pair",compare):original_actual(a,out)
    fields=("cpu_layout_diagnostic","unity_layout_diagnostic")
    old={ (r["arm"],r["mask"],r["stage"]):r for r in q["stage_reports"]}
    rows=out["stage_reports"]
    legacy.need(len(rows)==len(old)==8,"diagnostic_population")
    for r in rows:
        k=(r["arm"],r["mask"],r["stage"])
        legacy.need({k2:v for k2,v in r.items() if k2 not in fields}==old[k],"prior_result_drift")
        legacy.need(not all(r[f]["full_layout_parsed"] for f in fields),"nonadmission_partition")
    legacy.need(out["admitted_layout_stages"]==0 and out["unsupported_layout_stages"]==8,"strict_gate_unchanged")
    # Named CPU stages occur in both arms. A per-stage CPU diagnosis must agree.
    for m in legacy.MASKS:
        for label in legacy.LABELS.values():
            ds=[r["cpu_layout_diagnostic"] for r in rows if r["mask"]==m and r["stage"]==label]
            legacy.need(len(ds)==2 and ds[0]==ds[1],"cpu_diagnostic_drift")
    out.update(status="OBSERVED_AUTHENTICATED_SH_LAYOUT_FIRST_REJECTION_DIAGNOSTIC",prior_nonadmission_reproduced=True,
        independently_diagnosed_stage_pairs=8,full_layout_gate_unchanged=True,
        cpu_rejected_stage_pairs=sum(not r[fields[0]]["full_layout_parsed"] for r in rows),
        unity_rejected_stage_pairs=sum(not r[fields[1]]["full_layout_parsed"] for r in rows))

class Controls(unittest.TestCase):
    def test_both_supported(self):
        q=compare(layout.FIX,layout.stripped(layout.FIX))
        self.assertTrue(q["cpu_layout_diagnostic"]["full_layout_parsed"] and q["unity_layout_diagnostic"]["full_layout_parsed"])
        self.assertEqual(q["candidate_counts"]["unique_layout_candidates"],1)
    def test_cpu_annotation_rejection(self):
        q=compare(layout.FIX+"OpDecorate %10 CPacked\n",layout.stripped(layout.FIX))
        self.assertEqual(q["cpu_layout_diagnostic"]["reason"],"unsupported_resource_decoration")
        self.assertTrue(q["unity_layout_diagnostic"]["full_layout_parsed"])
        self.assertIsNone(q["candidate_counts"])
    def test_unity_annotation_rejection(self):
        q=compare(layout.FIX,layout.stripped(layout.FIX)+"%99 = OpDecorationGroup\n")
        self.assertEqual(q["unity_layout_diagnostic"]["reason"],"unsupported_annotation_encoding")
        self.assertTrue(q["cpu_layout_diagnostic"]["full_layout_parsed"])
        self.assertIsNone(q["candidate_counts"])
    def test_fingerprint_rejection(self):
        q=diagnose(layout.FIX.replace("OpMemberDecorate %10 0 Offset 0\n",""))
        self.assertEqual(q,dict(phase="full_fingerprint",reason="member_offset",fingerprint_attempted=True,full_layout_parsed=False))
    def test_both_rejected_independent(self):
        q=compare(layout.FIX+"%99 = OpDecorationGroup\n",layout.stripped(layout.FIX).replace("OpDecorate %12 Binding 2\n",""))
        self.assertEqual(q["cpu_layout_diagnostic"]["reason"],"unsupported_annotation_encoding")
        self.assertEqual(q["unity_layout_diagnostic"]["reason"],"descriptor_missing")
        self.assertIsNone(q["candidate_counts"])
    def test_unrecognized_exception_redacted(self):
        self.assertEqual(fixed_reason(ValueError("private identifier")), "other_value_error")
    def test_skip_fingerprint_after_annotation_rejection(self):
        with patch.object(layout,"parse",side_effect=AssertionError("must not parse")):
            q=diagnose(layout.FIX+"%99 = OpDecorationGroup\n")
        self.assertFalse(q["fingerprint_attempted"])
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls)).wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
