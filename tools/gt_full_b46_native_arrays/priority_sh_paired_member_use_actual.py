"""Same-run SH member use signature diagnostic, exact historical load replay first."""
import sys,unittest
from unittest.mock import patch
import priority_sh_paired_member_load_actual as old
import priority_sh_paired_member_use_controls as use
legacy=old.legacy
need=old.need
FIELD="paired_member_use_diagnostic"
KEYS=("unsupported_load_member_pairs","zero_load_member_pairs","differing_load_multisets","equal_use_signature_multisets","differing_use_signature_multisets")
SCALARS=("candidate_members","cpu_traced_loads","unity_traced_loads")+KEYS
FLAGS=("runtime_binding_verified","output_causality_verified","negative_absence_proven")
def prior():
    old.prior()
    c=legacy.read(old.ROOT/"20261207-sh-paired-member-use-controls-actual-47918068927.json")
    need(c["run"]==47918068927 and c["job"]==146973297790 and c["conclusion"]=="success" and c["source_free"] is True and c["old_controls_passed"]==15 and c["new_controls_passed"]==16 and c["private_source_absent"] is True,"use_control_receipt")
    p=legacy.read(old.ROOT/"20261206-sh-paired-member-load-actual-47593467850.json")
    need(p["run"]==47593467850 and p["job"]==145904972428 and p["conclusion"]=="success" and p["cleanup_pass"] is True,"use_prior_receipt")
    q=p["observed"];rows=q["stage_reports"]
    need(len(rows)==8 and len({old.key(r) for r in rows})==8 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8,"use_prior_population")
    need(q["paired_member_load_totals"]["candidate_members"]==28 and q["paired_member_load_totals"]["cpu_exact_access_loads"]==q["paired_member_load_totals"]["unity_exact_access_loads"]==54,"use_prior_loads")
    return q
def validate(q,l):
    need(set(q)==set(SCALARS+FLAGS+("terminal_categories","cpu_terminal_presence","unity_terminal_presence")),"use_schema")
    need(all(type(q[k]) is int and 0<=q[k]<=500000 for k in SCALARS),"use_counts")
    need(all(q[k] is False for k in FLAGS),"use_no_admission")
    need(q["terminal_categories"]==list(use.TERMINALS),"use_categories")
    need(q["candidate_members"]==l["candidate_members"] and sum(q[k] for k in KEYS)==q["candidate_members"],"use_partition")
    need(q["unsupported_load_member_pairs"]==l["unsupported_member_pairs"] and q["zero_load_member_pairs"]==l["equal_zero_access_multisets"] and q["differing_load_multisets"]==l["differing_access_multisets"],"use_load_partition")
    need(q["equal_use_signature_multisets"]+q["differing_use_signature_multisets"]==l["equal_nonzero_access_multisets"],"use_nonzero_partition")
    for prefix in ("cpu","unity"):
        n=q[prefix+"_traced_loads"];r=q[prefix+"_terminal_presence"]
        need(n<=l[prefix+"_exact_access_loads"] and len(r)==len(use.TERMINALS) and all(type(x) is int and 0<=x<=n for x in r) and sum(r)>=n,"use_terminal_partition")
        if l["differing_access_multisets"]==0:need(n==l[prefix+"_exact_access_loads"],"use_exact_load_total")
    need(q["cpu_traced_loads"]==q["unity_traced_loads"],"use_trace_pair_total")
    return q
def compare(named,anonymous):
    r=old.compare(named,anonymous)
    q=validate(use.compare(named,anonymous),r[old.FIELD])
    return dict(**r,**{FIELD:q})
def actual(a,out):
    previous=prior();p={old.key(r):r for r in previous["stage_reports"]}
    with patch.object(legacy,"compare_pair",compare):
        old.rejection.original_actual(a,out)
    rows=out["stage_reports"]
    need(len(rows)==8 and {old.key(r) for r in rows}==set(p),"use_stage_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!=FIELD}==p[old.key(r)],"use_exact_prior_stage_replay")
        validate(r[FIELD],r[old.FIELD])
    need(out["admitted_layout_stages"]==0 and out["unsupported_layout_stages"]==8,"use_strict_gate")
    load_totals={k:sum(r[old.FIELD][k] for r in rows) for k in previous["paired_member_load_totals"]}
    need(load_totals==previous["paired_member_load_totals"],"use_prior_load_total")
    replay=dict(out,stage_reports=[{k:v for k,v in r.items() if k!=FIELD} for r in rows])
    replay.update(status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_LOAD_DIAGNOSTIC",prior_layout_multiset_reproduced=True,full_layout_gate_unchanged=True,diagnostic_only=True,paired_member_load_stage_pairs=8,paired_member_load_totals=load_totals,descriptor_identity_compared=False,runtime_binding_verified=False)
    need(replay==previous,"use_full_prior_replay")
    totals={k:sum(r[FIELD][k] for r in rows) for k in SCALARS}
    for prefix in ("cpu","unity"):
        totals[prefix+"_terminal_presence"]=[sum(r[FIELD][prefix+"_terminal_presence"][i] for r in rows) for i in range(len(use.TERMINALS))]
    totals.update(terminal_categories=list(use.TERMINALS),**{k:False for k in FLAGS})
    validate(totals,load_totals)
    out.update(status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_USE_DIAGNOSTIC",prior_layout_multiset_reproduced=True,full_layout_gate_unchanged=True,diagnostic_only=True,paired_member_load_stage_pairs=8,paired_member_load_totals=load_totals,descriptor_identity_compared=False,runtime_binding_verified=False,prior_member_load_exact_replay=True,paired_member_use_stage_pairs=8,paired_member_use_totals=totals,output_causality_verified=False)
class Controls(unittest.TestCase):
    def pair(self,a,b):
        r=compare(use.load.FIX+a,use.load.layout.stripped(use.load.FIX)+b)
        return r[FIELD],r[old.FIELD]
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_equal(self):self.assertEqual(self.pair(use.load.WHOLE,use.load.WHOLE)[0]["equal_use_signature_multisets"],1)
    def test_different(self):self.assertEqual(self.pair(use.load.WHOLE+"OpReturnValue %31\n",use.load.WHOLE)[0]["differing_use_signature_multisets"],1)
    def test_zero(self):self.assertEqual(self.pair("","")[0]["zero_load_member_pairs"],1)
    def test_load_different(self):self.assertEqual(self.pair(use.load.WHOLE,use.load.COMP)[0]["differing_load_multisets"],1)
    def test_taint(self):self.assertEqual(self.pair(use.load.WHOLE,use.load.WHOLE+"%32 = OpCopyObject %24 %30\n")[0]["unsupported_load_member_pairs"],1)
    def test_invalid_counts(self):
        q,l=self.pair(use.load.WHOLE,use.load.WHOLE);q["cpu_traced_loads"]=2
        with self.assertRaises(ValueError):validate(q,l)
    def test_false_flags(self):
        q,l=self.pair(use.load.WHOLE,use.load.WHOLE);q["output_causality_verified"]=True
        with self.assertRaises(ValueError):validate(q,l)
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_USE_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
