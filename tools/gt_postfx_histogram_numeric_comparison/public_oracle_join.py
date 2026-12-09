"""Exact public module calibration against independently proven authored reference."""
import hashlib
import struct
from tools.gt_postfx_histogram_numeric_comparison.audit import CASES,compare_bins,need
from tools.gt_postfx_histogram_numeric_comparison.public_oracle import evaluate

def bins_hash(bins):
    need(len(bins)==64 and all(type(v) is int and 0<=v<=0xffffffff for v in bins),"oracle_bin_shape")
    return hashlib.sha256(struct.pack("<64I",*bins)).hexdigest()

def reference(receipt):
    need(receipt["run"]==48244521667 and receipt["conclusion"]=="success" and receipt["independent_aggregate_pass"],"oracle_receipt")
    q=receipt["observed"]
    need(q["source_pins_verified"] and q["exact_rational_float32_match"] and q["authored_cases"]==4 and q["authored_bins"]==256 and q["vulkan_dispatches"]==0,"oracle_receipt")
    out=[]
    for c,row in zip(CASES,q["case_rows"],strict=True):
        a,b,r=evaluate(c)
        need(a==b and list(c)==row["case"] and bins_hash(a)==row["authored_exact_bins_sha256"] and r["exact_delta"]==row["exact_delta"],"oracle_replay")
        out.append(a)
    return out

def observation(i,case,bins,delta,expected):
    return dict(case=i,inputs=list(case),actual_delta=delta,authored_delta=sum(expected)-64*case[3],
                actual_bins_sha256=bins_hash(bins),authored_bins_sha256=bins_hash(expected),
                public_vs_authored=compare_bins(bins,expected))
