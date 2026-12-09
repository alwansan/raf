"""Authored four-descriptor Vulkan calibration; no original resource reads."""
import argparse
from pathlib import Path
from scripts.gt_nonfft_resource_names import reflect_raw
from tools.gt_postfx_histogram_numeric_comparison.audit import vendor_map,dispatch,need
def main():
    p=argparse.ArgumentParser();p.add_argument("--module",type=Path,required=True);p.add_argument("--runner",type=Path,required=True);a=p.parse_args()
    args=vendor_map(reflect_raw(a.module),a.module)
    need(args[1:]==["0","2","2","3","1","5","ssbo","2","4"],"authored_map")
    for w,h,initial in ((16,16,0),(17,19,7)):
        values,total=dispatch(a.runner,a.module,args,(w,h,0,initial))
        need(values==[initial+4*w*h]+[initial]*63 and total==4*w*h,"authored_numeric")
    print("GT_HISTOGRAM_FOUR_DESCRIPTOR_NATIVE_CANARY_PASS cases=2 bins=128")
if __name__=="__main__":main()
