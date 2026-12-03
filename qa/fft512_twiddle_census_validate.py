#!/usr/bin/env python3
"""Validate full diagnostic census and independently replay worst observed pairs."""
import json,math,re,struct,sys
from pathlib import Path
FORMATS=("rg16f","rg32f","rgba16f","rgba32f")
CASES=(("frame0",0,0,0,512),("stale_frame0",0,0,262130,0),("frame1",1,0,0,512),("wrong_direction",1,1,261752,512),("restored_frame1",1,0,0,512))
SPECTRUM=((0,0,6,2),(3,7,1.125,-.625),(17,7,-.5,.875),(509,505,.75,.25),(13,251,-.375,-.875),(257,129,.625,-.25))
def oracle(x,y,frame,negative,row):
    real=imag=0.
    for i,(kx,ky,a,b) in enumerate(SPECTRUM):
        if row and ky!=y:continue
        if frame:
            if i==0:a,b=a+5,b-3
            else:a,b=-b,a
        angle=2*math.pi*((kx*x+(0 if row else ky*y))%512)/512
        if negative:angle=-angle
        u,v=math.cos(angle),math.sin(angle)
        real+=a*u-b*v
        imag+=a*v+b*u
    return real,imag
def number(word):
    return struct.unpack("<f",struct.pack("<I",int(word,16)))[0]
def census(path):
    lines=Path(path).read_text().splitlines()
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("FFTD_BACKEND device=")]
    assert len(backend)==1 and "SwiftShader" in backend[0] and backend[0].endswith("extended=1")
    stats={}
    total_pass=0
    for fmt in FORMATS:
        exact(f"FFTD_CAP format={fmt} query=0 admitted=1")
        limit=25000 if "16f" in fmt else 200
        stats[fmt]={}
        passed=0
        for name,frame,negative,sep,groups in CASES:
            pat=rf"FFTD_CASE format={fmt} name={name} pixels=262144 frame={frame} negative={negative} row_bad=(\d+) final_bad=(\d+) separated={sep} detected=(\d+) guard_bad=0 max_micro=(\d+) row_groups={groups} column_groups={groups} numeric_pass=([01])"
            matches=[m for s in lines if (m:=re.fullmatch(pat,s))]
            assert len(matches)==1,pat
            rb,fb,det,mx,ok=map(int,matches[0].groups())
            assert 0<=rb<=262144 and 0<=fb<=262144 and 0<=det<=sep
            assert ok==int(rb==0 and fb==0 and det==sep and mx<=limit)
            worst={}
            for stage in ("row","final"):
                pat=rf"FFTD_WORST format={fmt} name={name} stage={stage} x=(\d+) y=(\d+) bits=([0-9a-f]{{16}}) ref=([^, ]+),([^ ]+) max_micro=(\d+)"
                matches=[m for s in lines if (m:=re.fullmatch(pat,s))]
                assert len(matches)==1,pat
                x,y,bits,a,b,micro=matches[0].groups()
                x,y,micro=int(x),int(y),int(micro)
                assert 0<=x<512 and 0<=y<512
                got=(number(bits[:8]),number(bits[8:]))
                want=oracle(x,y,frame,negative,stage=="row")
                assert all(math.isfinite(v) for v in got)
                assert max(abs(float(a)-want[0]),abs(float(b)-want[1]))<=1e-12
                err=max(abs(g-w) for g,w in zip(got,want))
                assert abs(math.ceil(err*1e6)-micro)<=1
                worst[stage]={"x":x,"y":y,"bits":bits,"reference":want,"max_micro":micro}
            assert max(v["max_micro"] for v in worst.values())==mx
            assert (rb>0)==(worst["row"]["max_micro"]>limit)
            assert (fb>0)==(worst["final"]["max_micro"]>limit)
            stats[fmt][name]={"row_bad":rb,"final_bad":fb,"separated":sep,"detected":det,"guard_bad":0,"max_micro":mx,"row_groups":groups,"column_groups":groups,"numeric_pass":bool(ok),"limit_micro":limit,"worst":worst}
            passed+=ok
        exact(f"FFTD_FORMAT_CENSUS format={fmt} cases=5 numeric_pass={passed} numeric_fail={5-passed} pixels=1310720 paired_samples=2621440 reused_images=2")
        total_pass+=passed
    assert sum(s.startswith("FFTD_CASE ") for s in lines)==20
    assert sum(s.startswith("FFTD_WORST ") for s in lines)==40
    exact(f"FFTD_CENSUS_COMPLETE formats=4 cases=20 numeric_pass={total_pass} numeric_fail={20-total_pass} pixels=5242880 paired_samples=10485760 admission=false")
    return {"backend":backend[0],"stats":stats,"numeric_pass":total_pass,"numeric_fail":20-total_pass}
def main():
    previous=json.loads(Path("qa/evidence/fft512_phase_47106440118.json").read_text())
    assert (previous["run"],previous["job"],previous["commit"])==(47106440118,144253390726,"3eea7a84a6b3b1e8610fb53614300e87258b9c55")
    assert previous["conclusion"]=="failure"
    result={v:census(f"evidence/fftd-{v}-runtime.txt") for v in ("intrinsic","lut")}
    keys=("row_bad","final_bad","max_micro","separated","detected","guard_bad","row_groups","column_groups","limit_micro")
    reproduced=sum(all(result["intrinsic"]["stats"][fmt][case][k]==old[k] for k in keys) for fmt,cs in previous["stats"].items() for case,old in cs.items())
    result["previous_six_exact"]=reproduced
    result["admission"]=False
    Path("evidence/fftd-comparison.json").write_text(json.dumps(result,sort_keys=True)+"\n")
    print(f"FFTD_COMPARE_COMPLETE cases=40 worst_pairs=80 intrinsic_pass={result['intrinsic']['numeric_pass']} lut_pass={result['lut']['numeric_pass']} previous_six_exact={reproduced} limits_unchanged=1 admission=false",flush=True)
if __name__=="__main__":main()
