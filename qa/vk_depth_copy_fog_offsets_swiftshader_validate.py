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
    print("VDFO_LAYOUT_PASS bindings=0,1,2,5 params_offset=16 tint_offset=48",flush=True)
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
    backend=[x for x in lines if x.startswith("VDFO_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    rows={}
    for line in lines:
        if line.startswith("VDFO_ROW "):
            q=re.fullmatch(r"VDFO_ROW format=(D16|D32) reversed=([01]) name=(\w+) i=(\d+) rgba=([0-9a-f]{8})",line)
            assert q,line
            f,r,m,i,h=q.groups();key=(f,int(r),m,int(i))
            assert m in CASES and 0<=int(i)<16 and key not in rows
            rows[key]=tuple(bytes.fromhex(h))
    assert len(rows)==640
    output={}
    layouts={}
    for f in FORMATS:
        matches=[re.fullmatch(rf"VDFO_UBO format={f} align=(\d+) stride=(\d+) base=(\d+) range=(\d+) bytes=(\d+) guard_bytes=(\d+) dynamic_writes=2",line) for line in lines]
        matches=[m for m in matches if m]
        assert len(matches)==1
        align,stride,base,size,total,guards=map(int,matches[0].groups())
        assert 0<align<=65536 and stride==((96+align-1)//align)*align
        assert stride>=96 and base==stride and size==64 and total==3*stride+32 and guards==total-64
        assert base+stride+size<=total
        layouts[f]={"alignment":align,"stride":stride,"base":base,"range":size,"bytes":total,"guard_bytes":guards}
        exact(f"VDFO_UBO_PASS format={f} bytes={total} guard_bytes={guards} unchanged=1")
        exact(f"VDFO_CAP format={f} query=0 admitted=1")
        output[f]={}
        for r in (0,1):
            exact(f"VDFO_DEPTH format={f} convention={'reversed' if r else 'forward'} draws=4 depth_test={'GREATER' if r else 'LESS'} clear={0 if r else 1}")
            for m,width in (("partial",2),("copied",4),("wrong_source",4),("restored",4)):
                exact(f"VDFO_COPY format={f} reversed={r} name={m} width={width} height=4")
            output[f][str(r)]={}
            for j,m in enumerate(CASES):
                exact(f"VDFO_OFFSETS format={f} reversed={r} name={m} params_offset={P[j]*stride} tint_offset={T[j]*stride}")
                vals=[rows[f,r,m,i] for i in range(16)]
                independent=max(abs(x-y) for i,v in enumerate(vals) for x,y in zip(v,reference(m,i,True)))
                guest=max(abs(x-y) for i,v in enumerate(vals) for x,y in zip(v,reference(m,i,False)))
                assert independent<=1 and guest<=1
                exact(f"VDFO_CASE format={f} reversed={r} name={m} params={P[j]} tint={T[j]} pixels=16 bad=0 guard_bad=0 max_error={guest}")
                print(f"VDFO_ORACLE format={f} reversed={r} name={m} rational_max={independent} guest_max={guest}")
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
            exact(f"VDFO_PARITY format={f} reversed={r} copied=16 restored=16 source_unchanged=16 partial_exact=16 factor_isolation=32 zero_factor=8 tint_b_delta=8 negatives=16,8,16,16,16,12")
        exact(f"VDFO_FORMAT_PASS format={f} cases=20 pixels=320 depth_images=4 copies=8 descriptor_writes=42 dynamic_writes=2 offset_binds=20")
    assert sum(x.startswith("VDFO_CASE ") for x in lines)==40
    assert sum(x.startswith("VDFO_COPY ") for x in lines)==16
    assert sum(x.startswith("VDFO_PARITY ") for x in lines)==4
    assert sum(x.startswith("VDFO_UBO ") for x in lines)==2
    assert sum(x.startswith("VDFO_UBO_PASS ") for x in lines)==2
    assert sum(x.startswith("VDFO_OFFSETS ") for x in lines)==40
    exact("VDFO_PASS formats=2 cases=40 pixels=640 words=2560 depth_images=8 copies=16")
    prior=json.loads(Path("qa/evidence/depth_copy_dynamic_fog_47098433982.json").read_text())
    assert (prior["schema"],prior["run"],prior["job"],prior["commit"])==(1,47098433982,144225505823,"492e15e09f40538b10471a597ba86544760deb9d")
    assert prior["workflow_pass"] is True and prior["audit"]["positions"]==640 and prior["audit"]["words"]==2560
    assert output==prior["rows"],"dynamic_offset_row_drift"
    print("VDFO_EXACT_STATIC_PASS reference_run=47098433982 positions=640 words=2560",flush=True)
    dynamic=json.loads(Path("qa/evidence/depth_copy_fog_offsets_47103163439.json").read_text())
    static_swift=json.loads(Path("qa/evidence/depth_copy_dynamic_fog_47101454645.json").read_text())
    assert (dynamic["schema"],dynamic["run"],dynamic["job"],dynamic["commit"])==(1,47103163439,144241889461,"ba9ea351a5853e25a8b5bfadc4439b4d4e981d6a")
    assert (static_swift["schema"],static_swift["run"],static_swift["job"],static_swift["commit"])==(1,47101454645,144235987220,"2dd3bc2739542ab87c3091c7908afb585e71f59d")
    assert dynamic["workflow_pass"] is True and static_swift["workflow_pass"] is True
    assert all(rec["audit"]["positions"]==640 and rec["audit"]["words"]==2560 for rec in (dynamic,static_swift))
    assert output==dynamic["rows"]==static_swift["rows"],"exact_cross_backend_dynamic_offset_drift"
    # Driver-specific alignment and allocation size may differ. Validate the
    # current layouts above, report both, do not force a Lavapipe alignment.
    print("VDFO_EXACT_BACKEND_PASS dynamic_run=47103163439 static_swift_run=47101454645 positions=640 words=2560 differences=0",flush=True)
    Path("evidence/vdfo-layouts.json").write_text(json.dumps(layouts,sort_keys=True)+"\n")
    Path("evidence/vdfo-rows.json").write_text(json.dumps(output,sort_keys=True)+"\n")
    print("VDFO_COMPARE_PASS cases=40 positions=640 words=2560 copied=64 restored=64 source_unchanged=64 partial_exact=64 factor_isolation=128 zero_factor=32 tint_b_delta=32 negatives=336 descriptor_writes=84 dynamic_writes=4 offset_binds=40 output_guard_words=160",flush=True)
if __name__=="__main__":
    if sys.argv[1]=="reflection":reflection(sys.argv[2])
    elif sys.argv[1]=="run":main(sys.argv[2])
    else:raise SystemExit("unknown mode")
