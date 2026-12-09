"""Independent authored numeric reference for the pinned public EyeHistogram source.

This models the public source on synthetic power-of-two RGB inputs only.
The exact rational and explicitly rounded binary32 paths are references,
not statements about driver contraction, log2 implementation, original DXBC,
Unity runtime bindings, or Android hardware.
"""
import argparse
import hashlib
import json
import math
import struct
import unittest
from fractions import Fraction
from pathlib import Path

from scripts.restore_postfx_compute import verified_source
from scripts.restore_postfx_shaders import download, PREFIX

CASES=((16,16,0,0),(17,19,1,0),(32,16,2,0),(17,19,1,7))
GOLD=(11428,14396,22846,14396)
EXPECTED_COUNTS=(1,9,9,9)
INCLUDE_BLOB="f2d1e1def735552d7d9404eefa44f9803086d674"
INCLUDE_BYTES=695

def need(b,reason):
    if not b:raise ValueError(reason)
def f32(x):
    return struct.unpack("<f",struct.pack("<f",x))[0]
def clamp(x):
    return min(1,max(0,x))
def index(z):
    need(type(z) is int and 0<=z<=8,"synthetic_z")
    return 63*z//8
def exact_weight(x,y,w,h):
    dx=Fraction(2*x-w,2*w);dy=Fraction(2*y-h,2*h)
    v=clamp(1-dx*dx-dy*dy)
    return 64*v*v
def rounded_weight(x,y,w,h):
    dx=abs(f32(f32(x/w)-0.5));dy=abs(f32(f32(y/h)-0.5))
    v=f32(clamp(f32(1-f32(f32(dx*dx)+f32(dy*dy)))))
    return f32(64*f32(v*v))
def evaluate(case):
    w,h,seed,initial=case
    need(1<=w<=64 and 1<=h<=64 and 0<=seed<8 and 0<=initial<=7,"case_bounds")
    a=[initial]*64;b=[initial]*64
    changed=near=0
    max_error=0.0
    for y in range(h):
        for x in range(w):
            z=4 if seed==0 else (7*x+11*y+3*seed)%9
            k=index(z)
            e=exact_weight(x,y,w,h);r=rounded_weight(x,y,w,h)
            a[k]+=int(e);b[k]+=int(r)
            changed+=int(int(e)!=int(r))
            near+=int(abs(e-round(e))<=Fraction(1,4096))
            max_error=max(max_error,abs(float(e)-r))
    return a,b,dict(case=list(case),exact_delta=sum(a)-64*initial,
                    sequential_float32_delta=sum(b)-64*initial,
                    nonzero_bins=sum(v!=initial for v in a),weight_truncation_differences=changed,
                    near_integer_pixels=near,max_float32_error=max_error,
                    exact_and_sequential_f32_bins_equal=a==b,
                    authored_exact_bins_sha256=hashlib.sha256(struct.pack("<64I",*a)).hexdigest())

def verify_public_source():
    raw=download(PREFIX+"EyeHistogram.compute")
    src=verified_source(raw)
    inc=download(PREFIX+"EyeAdaptation.cginc")
    need(len(inc)==INCLUDE_BYTES and hashlib.sha1(b"blob "+str(len(inc)).encode()+b"\0"+inc).hexdigest()==INCLUDE_BLOB,"include_pin")
    include=inc.decode("utf-8-sig")
    # Source anchor check in addition to complete official blob authentication.
    for term in ("#define USE_VIGNETTE_WEIGHTING 1","RWStructuredBuffer<uint> _Histogram;",
                 "float2 uv01 = float2(dispatchThreadId) / float2(_ScaleOffsetRes.z, _ScaleOffsetRes.w);",
                 "float vfactor = Pow2(saturate(1.0 - dot(d, d)));",
                 "uint weight = (uint)(64.0 * vfactor);",
                 "float luminance = Max3(color);","uint idx = (uint)(logLuminance * (HISTOGRAM_BINS - 1u));"):
        need(term in src,"source_anchor")
    need("return saturate(log2(value) * scaleOffset.x + scaleOffset.y);" in include,"include_anchor")
    return True

def run():
    need(verify_public_source(),"source_authentication")
    rows=[evaluate(c)[2] for c in CASES]
    need(tuple(r["exact_delta"] for r in rows)==GOLD,"expected_aggregate")
    need(tuple(r["nonzero_bins"] for r in rows)==EXPECTED_COUNTS,"expected_bin_population")
    need(all(r["exact_and_sequential_f32_bins_equal"] for r in rows),"independent_math_paths")
    a,_,_=evaluate(CASES[1]);b,_,_=evaluate(CASES[3])
    need(all(y==x+7 for x,y in zip(a,b,strict=True)),"initial_preservation")
    return dict(status="OBSERVED_AUTHORED_PUBLIC_HISTOGRAM_REFERENCE",
                source_pins_verified=True,case_rows=rows,authored_cases=4,authored_bins=256,
                exact_rational_float32_match=True,initial_offset_preserved=True,
                original_source_read=False,vulkan_dispatches=0,original_program_equivalence=False,
                runtime_verified=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_index_endpoints(self):self.assertEqual([index(z) for z in range(9)],[0,7,15,23,31,39,47,55,63])
    def test_center(self):self.assertEqual(exact_weight(8,8,16,16),64)
    def test_corner(self):self.assertEqual(exact_weight(0,0,16,16),16)
    def test_one_pixel(self):
        a,b,_=evaluate((1,1,0,7));self.assertEqual(a,b);self.assertEqual(a[31],23);self.assertEqual(sum(a),464)
    def test_gold(self):self.assertEqual(tuple(evaluate(c)[2]["exact_delta"] for c in CASES),GOLD)
    def test_initial(self):
        a,_,_=evaluate(CASES[1]);b,_,_=evaluate(CASES[3]);self.assertEqual([y-x for x,y in zip(a,b)],[7]*64)
    def test_bounded(self):
        with self.assertRaisesRegex(ValueError,"case_bounds"):evaluate((65,1,0,0))
    def test_exact_float32_agreement(self):
        for c in CASES:
            a,b,_=evaluate(c);self.assertEqual(a,b)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_HISTOGRAM_PUBLIC_ORACLE_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        need(a.out is not None and not a.out.exists(),"output_scope")
        q=run()
        with a.out.open("x") as out:json.dump(q,out,sort_keys=True)
        print("GT_HISTOGRAM_PUBLIC_ORACLE "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        print("GT_HISTOGRAM_PUBLIC_ORACLE_INCONCLUSIVE="+type(e).__name__);return 2
if __name__=="__main__":raise SystemExit(main())
