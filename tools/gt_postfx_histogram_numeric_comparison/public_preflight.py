"""Gate exact public bundle storage ABI before obtaining original game resources."""
import argparse,json,tempfile,unittest
from pathlib import Path
from scripts.gt_zip2_payloads import safe
from tools.gt_postfx_histogram_numeric_comparison.audit import CASES,vendor,vendor_map,public_word_abi,need,dispatch
from tools.gt_postfx_histogram_numeric_comparison.public_oracle_join import reference,observation

def staged_bundle(project):
    need(project.is_dir(),"project_missing")
    bundle=project/"ProbeResults/Private/histogram"
    safe(bundle)
    need(bundle.is_file() or bundle.is_dir(),"bundle_missing")
    return bundle

class Controls(unittest.TestCase):
    def test_missing_project(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError,"project_missing"):staged_bundle(Path(td)/"missing")
    def test_missing_bundle(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError,"bundle_missing"):staged_bundle(Path(td))
    def test_exact_bundle_path(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"ProbeResults/Private/histogram";p.parent.mkdir(parents=True);p.write_bytes(b"authored")
            self.assertEqual(staged_bundle(Path(td)),p)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for k in ("project","scratch","prior","out","runner","oracle"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_HISTOGRAM_PREFLIGHT_PATH_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        for x in (a.project,a.scratch,a.prior,a.out,a.runner,a.oracle):
            need(x is not None,"arguments_missing");safe(x)
        staged_bundle(a.project)
        expected=reference(json.loads(a.oracle.read_text()))
        need(not a.out.exists() and not a.out.resolve().is_relative_to(a.project.resolve()),"output_scope")
        prior=json.loads(a.prior.read_text())
        need(prior["run"]==48232967195 and prior["conclusion"]=="success" and prior["private_cleanup_pass"],"prior")
        with tempfile.TemporaryDirectory(prefix="public-word-abi-",dir=a.scratch) as td:
            path,args=vendor(a.project,Path(td),prior,mapper=vendor_map)
            layout=public_word_abi(path,args)
            rows=[]
            for i,c in enumerate(CASES):
                print("GT_HISTOGRAM_PUBLIC_PREFLIGHT_DISPATCH_START case="+str(i),flush=True)
                bins,delta=dispatch(a.runner,path,args,c)
                row=observation(i,c,bins,delta,expected[i]);rows.append(row)
                print("GT_HISTOGRAM_PUBLIC_PREFLIGHT_DISPATCH_OBSERVED "+json.dumps(row,sort_keys=True),flush=True)
        q=dict(status="OBSERVED_PUBLIC_HISTOGRAM_WORD_ABI_AND_NUMERIC",prior_run=48232967195,oracle_run=48244521667,
               exact_prior_module_sha_verified=True,public_four_descriptor_map=True,layout=layout,
               original_source_read=False,dispatches=4,case_rows=rows,public_exact_authored_cases=sum(r["public_vs_authored"]["different_bins"]==0 for r in rows),
               production=False,device=False,XAPK=False)
        with a.out.open("x") as out:json.dump(q,out,sort_keys=True)
        print("GT_HISTOGRAM_PUBLIC_PREFLIGHT_PASS "+json.dumps(q,sort_keys=True),flush=True)
        return 0
    except Exception as e:
        allowed={"arguments_missing","project_missing","bundle_missing","output_scope","prior","oracle_receipt","oracle_replay","oracle_bin_shape","vendor_population","prior_module","vendor_module_pin","vendor_entry","vendor_descriptor_shape","vendor_overlap","vendor_parameter_texture_sampler","vendor_parameter_layout","vendor_outer_storage","vendor_word_abi","module_group","dispatch_failed","dispatch_output","dispatch_bounds","dispatch_nontrivial","comparison_count"}
        print("GT_HISTOGRAM_PUBLIC_PREFLIGHT_INCONCLUSIVE="+(str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__),flush=True)
        return 2
if __name__=="__main__":raise SystemExit(main())
