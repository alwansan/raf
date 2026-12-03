#!/usr/bin/env python3
"""Independent exact-rational fog oracle, typed descriptor reflection, full rows."""
import json,re,sys,math
from fractions import Fraction as F
from pathlib import Path
FORMATS=("D16","D32")
CASES=("direct","decoy","partial","copied","params_b","tint_b","both_b","wrong_source","restored","source_after")
P=(0,0,0,0,1,0,1,0,0,0)
T=(0,0,0,0,0,1,1,0,0,0)
def reflection(asm):
    text=Path(asm).read_text()
    bindings={int(n):v for v,n in re.findall(r"OpDecorate (%\S+) Binding (\d+)",text)}
    assert set(bindings)=={0,1,2,5}
    assert len(re.findall(r"OpDecorate %\S+ Binding \d+",text))==4
    for v in bindings.values():assert re.search(r"OpDecorate "+re.escape(v)+r" DescriptorSet 0\b",text)
    for b,offset in ((2,16),(5,48)):
        v=bindings[b]
        ptr=re.search(r"^\s*"+re.escape(v)+r" = OpVariable (%\S+) Uniform\b",text,re.M)
        assert ptr
        block=re.search(r"^\s*"+re.escape(ptr[1])+r" = OpTypePointer Uniform (%\S+)\s*$",text,re.M)
        assert block
        assert re.search(r"OpDecorate "+re.escape(block[1])+r" Block\b",text)
        assert re.findall(r"OpMemberDecorate "+re.escape(block[1])+r" (\d+) Offset (\d+)",text)==[("0",str(offset))]
    print("VDFG_LAYOUT_PASS bindings=0,1,2,5 params_offset=16 tint_offset=48",flush=True)
def reference(mode,i,exact=True):
    m=CASES.index(mode)
    d=(F(1,4),F(1,2),F(3,4),F(7,8))[i%4]
    if m==1 or m==2 and i%4>=2:d=F(1,8)
    if m==7:d=1-d
    if not exact:d=float(d)
    p,t=P[m],T[m]
    eye=9/(9-8*d)
    start,end=((1,5),(2,8))[p]
    factor=max(0,min(1,(eye-start)/(end-start)))
    scene=(F(3,8),F(1,2),F(5,8))
    tint=((F(1,8),F(3,4),F(1,4)),(F(7,8),F(1,4),F(3,4)))[t]
    if not exact:scene=tuple(map(float,scene));tint=tuple(map(float,tint))
    rgb=tuple(v+(w-v)*factor for v,w in zip(scene,tint))
    return tuple(math.floor(max(0,min(1,x))*255+F(1,2)) for x in (factor,*rgb))
def delta(a,b):return any(abs(x-y)>1 for x,y in zip(a,b))
def main(log):
    lines=Path(log).read_text().splitlines()
    def exact(s):assert lines.count(s)==1,s
    backend=[x for x in lines if x.startswith("VDFG_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    rows={}
    for line in lines:
        if line.startswith("VDFG_ROW "):
            q=re.fullmatch(r"VDFG_ROW format=(D16|D32) reversed=([01]) name=(\w+) i=(\d+) rgba=([0-9a-f]{8})",line)
            assert q,line
            f,r,m,i,h=q.groups();key=(f,int(r),m,int(i))
            assert m in CASES and 0<=int(i)<16 and key not in rows
            rows[key]=tuple(bytes.fromhex(h))
    assert len(rows)==640
    output={}
    for f in FORMATS:
        exact(f"VDFG_CAP format={f} query=0 admitted=1")
        output[f]={}
        for r in (0,1):
            exact(f"VDFG_DEPTH format={f} convention={'reversed' if r else 'forward'} draws=4 depth_test={'GREATER' if r else 'LESS'} clear={0 if r else 1}")
            for m,width in (("partial",2),("copied",4),("wrong_source",4),("restored",4)):
                exact(f"VDFG_COPY format={f} reversed={r} name={m} width={width} height=4")
            output[f][str(r)]={}
            for j,m in enumerate(CASES):
                vals=[rows[f,r,m,i] for i in range(16)]
                independent=max(abs(x-y) for i,v in enumerate(vals) for x,y in zip(v,reference(m,i,True)))
                guest=max(abs(x-y) for i,v in enumerate(vals) for x,y in zip(v,reference(m,i,False)))
                assert independent<=1 and guest<=1
                exact(f"VDFG_CASE format={f} reversed={r} name={m} params={P[j]} tint={T[j]} pixels=16 bad=0 guard_bad=0 max_error={guest}")
                print(f"VDFG_ORACLE format={f} reversed={r} name={m} rational_max={independent} guest_max={guest}")
                output[f][str(r)][m]="".join(bytes(v).hex() for v in vals)
            for i in range(16):
                direct=rows[f,r,"direct",i]
                assert all(rows[f,r,m,i]==direct for m in ("copied","restored","source_after"))
                assert rows[f,r,"partial",i]==rows[f,r,"direct" if i%4<2 else "decoy",i]
                assert direct[0]==rows[f,r,"tint_b",i][0]
                assert rows[f,r,"params_b",i][0]==rows[f,r,"both_b",i][0]
                if i%4<2:
                    assert rows[f,r,"params_b",i][0]==0
                    assert rows[f,r,"params_b",i]==rows[f,r,"both_b",i]
            counts=[sum(delta(rows[f,r,m,i],rows[f,r,"direct",i]) for i in range(16)) for m in ("decoy","partial","params_b","tint_b","both_b","wrong_source")]
            assert counts==[16,8,16,16,16,12]
            assert sum(delta(rows[f,r,"params_b",i],rows[f,r,"both_b",i]) for i in range(16))==8
            exact(f"VDFG_PARITY format={f} reversed={r} copied=16 restored=16 source_unchanged=16 partial_exact=16 factor_isolation=32 zero_factor=8 tint_b_delta=8 negatives=16,8,16,16,16,12")
        exact(f"VDFG_FORMAT_PASS format={f} cases=20 pixels=320 depth_images=4 copies=8 descriptor_writes=80 uniform_bytes=192 uniform_tail_guard_bytes=64")
    assert sum(x.startswith("VDFG_CASE ") for x in lines)==40
    assert sum(x.startswith("VDFG_COPY ") for x in lines)==16
    assert sum(x.startswith("VDFG_PARITY ") for x in lines)==4
    exact("VDFG_PASS formats=2 cases=40 pixels=640 words=2560 depth_images=8 copies=16")
    prior=json.loads(Path("qa/evidence/depth_copy_dynamic_fog_47098433982.json").read_text())
    assert (prior["schema"],prior["run"],prior["job"],prior["commit"])==(1,47098433982,144225505823,"492e15e09f40538b10471a597ba86544760deb9d")
    assert prior["workflow_pass"] is True and prior["audit"]["positions"]==640 and prior["audit"]["words"]==2560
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
                    word_delta=abs(a-b)
                    assert word_delta<=1,("cross_backend_word_drift",fmt,r,mode,i)
                    count+=1
                    max_delta=max(max_delta,word_delta)
                    if word_delta:
                        changed+=1
                        delta_by_channel[i%4]+=1
                        differences.append({"format":fmt,"reversed":r,"mode":mode,"position":i//4,"channel":i%4,"lavapipe":a,"swiftshader":b})
    assert count==2560 and sum(delta_by_channel)==changed
    Path("evidence/vdfg-backend-comparison.json").write_text(json.dumps({"reference_run":prior["run"],"words":count,"exact_words":count-changed,"changed_words":changed,"max_delta":max_delta,"delta_by_channel":delta_by_channel,"differences":differences},sort_keys=True)+"\n")
    print(f"VDFG_BACKEND_COMPARE_PASS reference_run=47098433982 words={count} exact_words={count-changed} changed_words={changed} max_delta={max_delta}",flush=True)
    Path("evidence/vdfg-rows.json").write_text(json.dumps(output,sort_keys=True)+"\n")
    print("VDFG_COMPARE_PASS cases=40 positions=640 words=2560 copied=64 restored=64 source_unchanged=64 partial_exact=64 factor_isolation=128 zero_factor=32 tint_b_delta=32 negatives=336 descriptor_writes=160 output_guard_words=160 uniform_tail_guard_bytes=128",flush=True)
if __name__=="__main__":
    if sys.argv[1]=="reflection":reflection(sys.argv[2])
    elif sys.argv[1]=="run":main(sys.argv[2])
    else:raise SystemExit("unknown mode")
