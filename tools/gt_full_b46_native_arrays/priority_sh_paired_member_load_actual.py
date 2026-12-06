"""Count-only SH member loads after an exact authenticated stage-layout replay.
Temporary layout keys are diagnostic only. No original names, IDs, values or
disassembly are emitted. Strict descriptor admission remains unchanged.
"""
import sys,unittest
from unittest.mock import patch
import priority_sh_layout_multiset as multi
import priority_sh_paired_member_load_controls as load
import priority_sh_structural_layout_actual as legacy
import priority_sh_structural_layout_rejection_diagnostic as rejection

need=legacy.need
FIELD="paired_member_load_diagnostic"
ROOT=legacy.BASE.parent
KEYS=("unsupported_member_pairs","equal_nonzero_access_multisets",
      "equal_zero_access_multisets","differing_access_multisets")
FALSE_FLAGS=("descriptor_identity_compared","semantic_identity_verified",
             "runtime_binding_verified","negative_absence_proven")

def prior():
    c=legacy.read(ROOT/"20261206-sh-paired-member-load-controls-actual-47592715764.json")
    need(c["run"]==47592715764 and c["job"]==145902546201 and c["conclusion"]=="success"
         and c["source_free"] is True and c["controls_passed"]==15,"paired_load_control_receipt")
    p=legacy.read(ROOT/"20261206-g4-sh-g6-observed-validator-fix.json")["sh"]
    q=p["observed"]
    need(p["run"]==47582036976 and p["conclusion"]=="success" and
         q["source_unchanged"] is True and q["same_exact_body_in_both_wrappers"] is True
         and q["cpu_named_stage_pairs_pinned"]==4 and q["full_prior_interface_routes_reproduced"]==16
         and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8
         and q["diagnostic_candidate_stage_pairs"]==8,"paired_load_prior")
    rows=q["stage_reports"]
    need(len(rows)==8 and len({key(r) for r in rows})==8,"paired_load_prior_population")
    for r in rows:
        d=r["descriptor_independent_diagnostic"]["counts"]
        need(r["candidate_counts"] is None and d is not None and
             d["unique_named_sh_member_candidates"]==(7 if r["mask"]==3 else 0),"paired_load_prior_members")
    need(sum(r["descriptor_independent_diagnostic"]["counts"]["unique_layout_candidates"] for r in rows)==58,"paired_load_prior_layouts")
    return rows

def key(r):return (r["arm"],r["mask"],r["stage"])

def validate(q,n):
    need(type(n) is int and n>=0,"paired_load_count")
    fields=("candidate_members","same_offset_member_pairs","cpu_exact_access_loads","unity_exact_access_loads")+KEYS
    need(set(q)==set(fields+FALSE_FLAGS),"paired_load_schema")
    need(all(type(q[k]) is int and q[k]>=0 for k in fields),"paired_load_integer")
    need(q["candidate_members"]==q["same_offset_member_pairs"]==n and sum(q[k] for k in KEYS)==n,"paired_load_partition")
    need(all(q[k] is False for k in FALSE_FLAGS),"paired_load_no_admission")
    if n==0:need(q["cpu_exact_access_loads"]==q["unity_exact_access_loads"]==0,"paired_load_empty")
    return q

def compare(named,anonymous):
    r=multi.compare(named,anonymous)
    d=r["descriptor_independent_diagnostic"]["counts"]
    need(d is not None,"paired_load_layout_incomplete")
    q=validate(load.compare(named,anonymous),d["unique_named_sh_member_candidates"])
    return dict(**r,**{FIELD:q})

def actual(a,out):
    old={key(r):r for r in prior()}
    with patch.object(legacy,"compare_pair",compare):
        rejection.original_actual(a,out)
    rows=out["stage_reports"]
    need(len(rows)==8 and {key(r) for r in rows}==set(old),"paired_load_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!=FIELD}==old[key(r)],"paired_load_exact_prior_replay")
        validate(r[FIELD],r["descriptor_independent_diagnostic"]["counts"]["unique_named_sh_member_candidates"])
    need(out["admitted_layout_stages"]==0 and out["unsupported_layout_stages"]==8,"paired_load_strict_gate")
    totals={k:sum(r[FIELD][k] for r in rows) for k in ("candidate_members","same_offset_member_pairs","cpu_exact_access_loads","unity_exact_access_loads")+KEYS}
    validate(dict(**totals,**{k:False for k in FALSE_FLAGS}),28)
    out.update(status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_LOAD_DIAGNOSTIC",
               prior_layout_multiset_reproduced=True,full_layout_gate_unchanged=True,
               diagnostic_only=True,paired_member_load_stage_pairs=8,paired_member_load_totals=totals,
               descriptor_identity_compared=False,runtime_binding_verified=False)

class Controls(unittest.TestCase):
    def pair(self,a,b):return compare(load.FIX+a,load.layout.stripped(load.FIX)+b)[FIELD]
    def test_equal(self):self.assertEqual(self.pair(load.WHOLE,load.WHOLE)["equal_nonzero_access_multisets"],1)
    def test_different(self):self.assertEqual(self.pair(load.WHOLE,load.COMP)["differing_access_multisets"],1)
    def test_unsupported(self):self.assertEqual(self.pair(load.WHOLE,load.WHOLE+"%32 = OpCopyObject %24 %30\n")["unsupported_member_pairs"],1)
    def test_zero(self):
        q=self.pair("","");self.assertEqual(q["equal_zero_access_multisets"],1);self.assertFalse(q["negative_absence_proven"])
    def test_invalid_partition(self):
        q=self.pair(load.WHOLE,load.WHOLE);q["equal_zero_access_multisets"]=1
        with self.assertRaises(ValueError):validate(q,1)
    def test_prior(self):self.assertEqual(len(prior()),8)

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_LOAD_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
