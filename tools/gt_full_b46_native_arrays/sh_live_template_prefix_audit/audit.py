"""Admit only count-only ninth capture report with exact verified core prefix.
No handles, identifiers, original payloads, mapped bytes or per-draw attribution.
"""
import argparse,json,re,tempfile,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_live_template_prefix.verify import NAMES,parse,result,synthetic,need
from tools.gt_full_b46_native_arrays.sh_live_api_prefix.verify import read_prefix,synthetic as core_synthetic,encode
from tools.gt_full_b46_native_arrays.sh_live_api_lifecycle.lifecycle import NAMES as MARKERS
PREFIX="api-life-template-capture9.tsv"
def read_report(root):
    f=root/PREFIX
    need(f.is_file() and not f.is_symlink() and 0<f.stat().st_size<=8192,"template_file")
    return parse(f.read_text(encoding="ascii"))
def authenticate(core,preflight,prior):
    need(preflight["run"]==48137462399 and preflight["conclusion"]=="success" and preflight["prior_aggregate_exact"] and preflight["cleanup_pass"] and preflight["independent_aggregate_pass"] and not preflight["ninth_capture_boundary_exercised"],"preflight_receipt")
    need(preflight["observed"]["exact_invocations"]==10 and preflight["observed"]["baseline_and_observed_completed"]==6 and not preflight["original_binding_verified"],"preflight_scope")
    need(prior["run"]==48123328526 and prior["conclusion"]=="success" and prior["cleanup_pass"] and prior["independent_aggregate_pass"],"prior_core")
    need(prior["actual_prefix"]["core_api_metrics"]["CAPTURED_INDEXED"]==9 and not prior["actual_prefix"]["original_runtime_binding_verified"],"prior_core_scope")
    need(core["validated_captured_stages"]==18 and core["coordinate_collision_candidates"]==14 and core["prior_abi_replayed_exact"] and core["prior_authored_memory_calibration_authenticated"],"current_abi")
def assess(root,core,preflight,prior):
    authenticate(core,preflight,prior)
    reread=read_prefix(root)
    need(all(core.get(k)==v for k,v in reread.items()),"core_prefix_replay")
    rows=read_report(root)
    q=result(rows)
    q.update(core_prefix_revalidated_exact=True,prior_core_prefix_authenticated=True,prior_integrated_template_preflight_authenticated=True,validated_captured_stages=18,coordinate_collision_candidates=14,entry_point_count=len(NAMES),counter_field_count=6*len(NAMES),snapshot_boundary="after_successful_ninth_core_prefix_write",full_lifetime_census_verified=False,original_identifiers_exported=False,original_payload_exported=False)
    return q
class Controls(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
    def write(self,text):
        (self.root/PREFIX).write_text(text,encoding="ascii")
    def test_valid(self):
        self.write(synthetic());self.assertEqual(len(read_report(self.root)),8)
    def test_missing(self):
        with self.assertRaises(ValueError):read_report(self.root)
    def test_symlink(self):
        p=self.root/"other";p.write_text(synthetic());(self.root/PREFIX).symlink_to(p)
        with self.assertRaises(ValueError):read_report(self.root)
    def test_oversize(self):
        self.write("x"*8193)
        with self.assertRaises(ValueError):read_report(self.root)
    def test_malformed(self):
        self.write(synthetic()[:-1])
        with self.assertRaises(ValueError):read_report(self.root)
    def test_missing_downstream(self):
        self.write(synthetic("1 1 1 0 0 1"))
        with self.assertRaises(ValueError):read_report(self.root)
    def test_aggregate_not_binding(self):
        self.write(synthetic("1 1 2 1 0 0"));q=result(read_report(self.root))
        self.assertEqual((q["invocations"],q["returns"],q["in_flight_at_snapshot"]),(16,8,8));self.assertFalse(q["original_binding_verified"])
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","core","preflight","prior-core","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_LIVE_TEMPLATE_CAPTURE_AUDIT_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=assess(a.private,json.loads(a.core.read_text()),json.loads(a.preflight.read_text()),json.loads(a.prior_core.read_text()))
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_LIVE_TEMPLATE_CAPTURE_PREFIX "+json.dumps(q,sort_keys=True))
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:
        print("GT_SH_LIVE_TEMPLATE_CAPTURE_PREFIX_INCONCLUSIVE="+(str(e) if re.fullmatch(r"[a-z_]{1,80}",str(e)) else "other"))
        raise SystemExit(2) from None
if __name__=="__main__":main()
