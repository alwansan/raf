"""Gate exact public bundle storage ABI before obtaining original game resources."""
import argparse,json,tempfile
from pathlib import Path
from scripts.gt_zip2_payloads import safe
from tools.gt_postfx_histogram_numeric_comparison.audit import vendor,vendor_map,public_word_abi,need
def main():
    p=argparse.ArgumentParser()
    for k in ("project","scratch","prior","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    try:
        for x in (a.project,a.scratch,a.prior,a.out):safe(x)
        need(not a.out.exists() and not a.out.resolve().is_relative_to(a.project.resolve()),"output_scope")
        prior=json.loads(a.prior.read_text())
        need(prior["run"]==48232967195 and prior["conclusion"]=="success" and prior["private_cleanup_pass"],"prior")
        with tempfile.TemporaryDirectory(prefix="public-word-abi-",dir=a.scratch) as td:
            path,args=vendor(a.project,Path(td),prior,mapper=vendor_map)
            layout=public_word_abi(path,args)
        q=dict(status="OBSERVED_PUBLIC_HISTOGRAM_WORD_ABI",prior_run=48232967195,
               exact_prior_module_sha_verified=True,public_four_descriptor_map=True,layout=layout,
               original_source_read=False,dispatches=0,production=False,device=False,XAPK=False)
        with a.out.open("x") as out:json.dump(q,out,sort_keys=True)
        print("GT_HISTOGRAM_PUBLIC_PREFLIGHT_PASS "+json.dumps(q,sort_keys=True),flush=True)
        return 0
    except Exception as e:
        print("GT_HISTOGRAM_PUBLIC_PREFLIGHT_INCONCLUSIVE="+type(e).__name__,flush=True)
        return 2
if __name__=="__main__":raise SystemExit(main())
