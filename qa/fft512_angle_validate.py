#!/usr/bin/env python3
"""Independently classify angle error versus trig residual; never claim admission."""
import math,struct,re,json,sys
from pathlib import Path
def bits(v):return struct.pack(">f",v).hex()
def value(h):return struct.unpack(">f",bytes.fromhex(h))[0]
def f32(v):return value(bits(v))
def main():
    mode=sys.argv[1]
    assert mode in ("lavapipe","swiftshader")
    lines=Path("evidence/ffta-runtime.txt").read_text().splitlines()
    b=[x for x in lines if x.startswith("FFTA_BACKEND device=")]
    assert len(b)==1 and (("llvmpipe" in b[0]) if mode=="lavapipe" else ("SwiftShader" in b[0]))
    expected=[(s,j,n) for n in (0,1) for s in (2,4,8,16,32,64,128,256,512) for j in range(s//2)]
    assert len(expected)==1022
    rows={}
    for l in lines:
        if not l.startswith("FFTA_ROW "):continue
        m=re.fullmatch(r"FFTA_ROW i=(\d+) span=(\d+) j=(\d+) negative=([01]) bits=([0-9a-f]{48})",l)
        assert m,l
        i,s,j,n=map(int,m.groups()[:4])
        assert 0<=i<1022 and i not in rows and expected[i]==(s,j,n)
        rows[i]=m[5]
    assert len(rows)==1022
    assert lines.count("FFTA_COMPLETE rows=1022 float_words=6132 input_bytes=16368 input_unchanged=1 output_guard_words=4 dispatch_groups=16 admission=false")==1
    names=("angle_vs_ideal","angle_vs_float_expression","computed_cos_residual","computed_sin_residual","supplied_cos_residual","supplied_sin_residual")
    maxerr={k:0. for k in names}
    count={k:0 for k in names}
    maxima={}
    per_span={}
    for i,(s,j,n) in enumerate(expected):
        h=rows[i]
        words=[h[k:k+8] for k in range(0,48,8)]
        theta,cs,sn,sup,sc,ss=map(value,words)
        assert all(math.isfinite(x) for x in (theta,cs,sn,sup,sc,ss))
        ideal=(-1 if n else 1)*2*math.pi*j/s
        # Permit only signed-zero representation variation; supplied angle
        # must otherwise match correctly rounded binary32 host data.
        assert words[3]==bits(ideal) or (sup==0 and ideal==0)
        expr=f32(f32(f32((-1 if n else 1)*2*math.pi)*j)/s)
        errors=(abs(theta-ideal),abs(theta-expr),abs(cs-math.cos(theta)),abs(sn-math.sin(theta)),abs(sc-math.cos(sup)),abs(ss-math.sin(sup)))
        key=f"{s}/{n}"
        p=per_span.setdefault(key,{k:0. for k in names})
        for k,e in zip(names,errors):
            p[k]=max(p[k],e)
            if k not in maxima or e>maxerr[k]:
                maxerr[k]=e
                maxima[k]={"i":i,"span":s,"j":j,"negative":n,"bits":h}
            count[k]+=int(e>2e-6)
    report={"schema":1,"backend":b[0],"rows":[rows[i] for i in range(1022)],"diagnostic_threshold":2e-6,"maxima":maxerr,"worst":maxima,"exceeds_threshold":count,"per_span":per_span,"admission":False}
    Path("evidence/ffta-report.json").write_text(json.dumps(report,sort_keys=True)+"\n")
    print("FFTA_METRICS "+json.dumps({"maxima":maxerr,"exceeds_threshold":count,"worst":maxima},sort_keys=True),flush=True)
    print("FFTA_COMPARE_COMPLETE rows=1022 float_words=6132 angle_and_trig_separate=1 admission=false",flush=True)
if __name__=="__main__":main()
