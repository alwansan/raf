#!/usr/bin/env python3
"""Independent authored depth-copy consumer arithmetic and measured parity."""
import json,re,sys,math
from pathlib import Path
CASES=("direct","decoy","partial","full","wrong_source","restored","source_after")
FORMATS=("D16","D32")
def expected(rev,mode,i):
    physical=(.25,.5,.75,.875)[i%4]
    if mode=="decoy" or mode=="partial" and i%4>=2:physical=.125
    if mode=="wrong_source":physical=1-physical
    raw=1-physical if rev else physical
    eye=9/(9-8*physical)
    gap=max(0,eye-1.125)
    return tuple(math.floor(max(0,min(1,x))*255+.5) for x in (raw,eye/9,gap/4,1-gap/1.5))
def guest_reference(rev,mode,i):
    # Mirror only the C reference arithmetic for checking its reported maximum.
    # Keep expected() independent (rational projection) for numerical admission.
    physical=(.25,.5,.75,.875)[i%4]
    if mode=="decoy" or mode=="partial" and i%4>=2:physical=.125
    if mode=="wrong_source":physical=1-physical
    raw=1-physical if rev else physical
    depth=1-raw if rev else raw
    eye=1.0/(1.0-depth*(1.0-1.0/9.0))
    gap=max(0.0,eye-1.125)
    return tuple(math.floor(max(0,min(1,x))*255+.5) for x in (raw,eye/9.0,gap/4.0,1.0-gap/1.5))
def maxima(rev,mode,vals):
    independent=max(abs(a-b) for i,w in enumerate(vals) for a,b in zip(w,expected(rev,mode,i)))
    guest=max(abs(a-b) for i,w in enumerate(vals) for a,b in zip(w,guest_reference(rev,mode,i)))
    assert independent<=1 and guest<=1,"numeric_tolerance"
    return independent,guest
def selftest():
    for rev in (0,1):
        assert expected(rev,"direct",3)[1]==128
        assert guest_reference(rev,"direct",3)[1]==127
        rational=[expected(rev,"direct",i) for i in range(16)]
        reciprocal=[guest_reference(rev,"direct",i) for i in range(16)]
        assert maxima(rev,"direct",rational)==(0,1)
        assert maxima(rev,"direct",reciprocal)==(1,0)
        bad=[list(v) for v in rational]
        bad[3][1]+=3
        try:
            maxima(rev,"direct",bad)
        except AssertionError as exc:
            assert str(exc)=="numeric_tolerance"
        else:
            raise AssertionError("accepted_out_of_tolerance")
    print("VDCF_VALIDATOR_SELFTEST_PASS controls=10 tolerance=1",flush=True)
def main(log):
    selftest()
    lines=Path(log).read_text().splitlines()
    def exact(s):assert lines.count(s)==1,s
    backend=[x for x in lines if x.startswith("VDCF_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    rows={}
    for line in lines:
        if line.startswith("VDCF_ROW "):
            m=re.fullmatch(r"VDCF_ROW format=(D16|D32) reversed=([01]) name=(\w+) i=(\d+) rgba=([a-f0-9]{8})",line)
            assert m,line
            fmt,r,mode,i,h=m.groups();r,i=int(r),int(i)
            key=(fmt,r,mode,i)
            assert mode in CASES and 0<=i<16 and key not in rows
            rows[key]=tuple(bytes.fromhex(h))
    assert len(rows)==448
    output={}
    for fmt in FORMATS:
        exact(f"VDCF_CAP format={fmt} query=0 admitted=1")
        output[fmt]={}
        for r in (0,1):
            exact(f"VDCF_DEPTH format={fmt} convention={'reversed' if r else 'forward'} draws=4 depth_test={'GREATER' if r else 'LESS'} clear={0 if r else 1}")
            output[fmt][str(r)]={}
            for mode,width in (("partial",2),("full",4),("wrong_source",4),("restored",4)):
                exact(f"VDCF_COPY format={fmt} reversed={r} name={mode} width={width} height=4")
            for mode in CASES:
                vals=[rows[fmt,r,mode,i] for i in range(16)]
                independent,guest=maxima(r,mode,vals)
                exact(f"VDCF_CASE format={fmt} reversed={r} name={mode} pixels=16 bad=0 guard_bad=0 max_error={guest}")
                print(f"VDCF_ORACLE format={fmt} reversed={r} name={mode} rational_max={independent} guest_reference_max={guest}")
                output[fmt][str(r)][mode]="".join(bytes(w).hex() for w in vals)
            counts=[]
            for mode in ("decoy","partial","wrong_source"):
                counts.append(sum(any(abs(a-b)>1 for a,b in zip(rows[fmt,r,mode,i],rows[fmt,r,"direct",i])) for i in range(16)))
            assert counts==[16,8,12]
            for i in range(16):
                direct=rows[fmt,r,"direct",i]
                assert all(rows[fmt,r,mode,i]==direct for mode in ("full","restored","source_after"))
                assert rows[fmt,r,"partial",i]==rows[fmt,r,"direct" if i%4<2 else "decoy",i]
                assert rows[fmt,r,"wrong_source",i][0]==rows[fmt,1-r,"direct",i][0]
            exact(f"VDCF_PARITY format={fmt} reversed={r} full=16 restored=16 source_unchanged=16 partial_exact=16 wrong_source_raw_exact=16 decoy_delta=16 partial_delta=8 wrong_source_delta=12")
        exact(f"VDCF_FORMAT_PASS format={fmt} cases=14 pixels=224 depth_images=4 copies=8")
    assert sum(x.startswith("VDCF_CASE ") for x in lines)==28
    assert sum(x.startswith("VDCF_COPY ") for x in lines)==16
    assert sum(x.startswith("VDCF_PARITY ") for x in lines)==4
    exact("VDCF_PASS formats=2 cases=28 pixels=448 words=1792 depth_images=8 copies=16")
    prior=json.loads(Path("qa/evidence/depth_copy_foam_47095025463.json").read_text())
    assert (prior["schema"],prior["run"],prior["job"],prior["commit"])==(1,47095025463,144213569275,"b704b0b83359f433ad4cd661f6316e1e3abd52c8")
    assert prior["workflow_pass"] is True and prior["audit"]["positions"]==448 and prior["audit"]["words"]==1792
    assert set(prior["rows"])==set(FORMATS)
    count=0
    changed=0
    max_delta=0
    delta_by_channel=[0,0,0,0]
    differences=[]
    for fmt in FORMATS:
        assert set(prior["rows"][fmt])=={"0","1"}
        for r in (0,1):
            assert set(prior["rows"][fmt][str(r)])==set(CASES)
            for mode in CASES:
                before=bytes.fromhex(prior["rows"][fmt][str(r)][mode])
                after=bytes.fromhex(output[fmt][str(r)][mode])
                assert len(before)==len(after)==64
                for i,(a,b) in enumerate(zip(before,after)):
                    delta=abs(a-b)
                    # Separate backend comparison; original two independent
                    # arithmetic tolerance gates and exact copy/restore checks
                    # above remain unchanged.
                    assert delta<=1,("cross_backend_word_drift",fmt,r,mode,i)
                    count+=1
                    max_delta=max(max_delta,delta)
                    if delta:
                        changed+=1
                        delta_by_channel[i%4]+=1
                        differences.append({"format":fmt,"reversed":r,"mode":mode,"position":i//4,"channel":i%4,"lavapipe":a,"swiftshader":b})
    assert count==1792 and sum(delta_by_channel)==changed
    Path("evidence/vdcf-backend-comparison.json").write_text(json.dumps({"reference_run":prior["run"],"words":count,"exact_words":count-changed,"changed_words":changed,"max_delta":max_delta,"delta_by_channel":delta_by_channel,"differences":differences},sort_keys=True)+"\n")
    print(f"VDCF_BACKEND_COMPARE_PASS reference_run=47095025463 words={count} exact_words={count-changed} changed_words={changed} max_delta={max_delta}",flush=True)
    Path("evidence/vdcf-rows.json").write_text(json.dumps(output,sort_keys=True)+"\n")
    print("VDCF_COMPARE_PASS positions=448 words=1792 full=64 restored=64 source_unchanged=64 partial_exact=64 wrong_source_raw_exact=64 negative_positions=144 guard_words=112",flush=True)
if __name__=="__main__":main(sys.argv[1])
