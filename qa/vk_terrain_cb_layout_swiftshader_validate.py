#!/usr/bin/env python3
"""Independent byte packing and SPIR-V layout checks."""
import re,sys,json
from pathlib import Path
NAMES=["normal","vertex_decoy","fragment_decoy","both_decoy","vertex_alias","fragment_alias","restored"]
ROUTES=[[0,0],[1,0],[0,1],[1,1],[2,0],[0,2],[0,0]]
CLEAR=(9,13,17,21)
def layout(text,binding):
    names=re.findall(r'OpName (%\S+) "Parameters"',text)
    assert len(names)==1
    block=names[0]
    for index,offset in enumerate((16,64,128,176)):
        assert re.search(rf"OpMemberDecorate {re.escape(block)} {index} Offset {offset}\s*$",text,re.M)
    for index,major in ((0,"ColMajor"),(1,"RowMajor")):
        assert re.search(rf"OpMemberDecorate {re.escape(block)} {index} {major}\s*$",text,re.M)
        assert re.search(rf"OpMemberDecorate {re.escape(block)} {index} MatrixStride 16\s*$",text,re.M)
    types=re.search(rf"^\s*{re.escape(block)} = OpTypeStruct (\S+) (\S+) (\S+) (\S+)\s*$",text,re.M)
    assert types and re.search(rf"OpDecorate {re.escape(types.group(3))} ArrayStride 16\s*$",text,re.M)
    ptr=re.findall(rf"^\s*(%\S+) = OpTypePointer Uniform {re.escape(block)}\s*$",text,re.M)
    assert len(ptr)==1
    var=re.findall(rf"^\s*(%\S+) = OpVariable {re.escape(ptr[0])} Uniform\s*$",text,re.M)
    assert len(var)==1
    for label,value in (("DescriptorSet",0),("Binding",binding)):
        assert re.search(rf"OpDecorate {re.escape(var[0])} {label} {value}\s*$",text,re.M)
def reference(mode,i):
    x,y=i%8,i//8
    if 7*(2*x+1)+8*(2*y+1)>=112:return CLEAR
    r=ROUTES[mode][x%2]
    values=[31-k if r==1 else k+1 for k in range(20)]
    def pack(v):return sum(a*32**k for k,a in enumerate(v))
    return (pack(values[:6]),pack(values[6:12]),pack(values[12:16]),pack(values[16:]))
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTC_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VTC_CAP color=RGBA32_UINT vertex=R16G16_UINT cb_range=192 query=0 admitted=1")
    rows={}
    for line in lines:
        if line.startswith("VTC_ROW "):
            m=re.fullmatch(r"VTC_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert m,line
            name,i,raw=m.groups()
            key=(name,int(i));assert key not in rows
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==448
    baseline=[reference(0,i) for i in range(64)]
    for mode,name in enumerate(NAMES):
        vals=[rows[name,i] for i in range(64)]
        assert vals==[reference(mode,i) for i in range(64)]
        visible=sum(v!=CLEAR for v in vals)
        delta=[sum(v!=baseline[i] for i,v in enumerate(vals) if i%2==stage) for stage in range(2)]
        v,f=ROUTES[mode]
        assert visible==28 and delta==[16 if v==1 else 0,12 if f==1 else 0]
        exact(f"VTC_CASE name={name} vertex={v} fragment={f} pixels=64 visible=28 vertex_delta={delta[0]} fragment_delta={delta[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        if mode>=4:assert vals==baseline
    assert sum(s.startswith("VTC_CASE ") for s in lines)==7
    exact("VTC_PASS cases=7 draws=7 pixels=448 exact_words=1792 vertex_pixels=112 fragment_pixels=84 restored=64 output_guard_bytes=224 cb_bytes=576 cb_tail_guards=96 descriptor_writes=14")
    return rows
def compare(lines,ref):
    assert ref["schema"]==1 and ref["run"]==47046818719 and ref["job"]==144048519755 and ref["commit"]=="6fa231c0937ef7ade8b5b1340a9bb428d47039fc"
    assert ref["hashes"]["vtc"]=="de5d87d6120cd509464416b399470b4f827b5726398a7355073fa85701162b3e"
    assert set(ref["rows"])==set(NAMES)
    rows=validate(lines)
    for mode,name in enumerate(NAMES):
        raw=ref["rows"][name]
        assert len(raw)==64*32 and re.fullmatch(r"[0-9a-f]+",raw)
        for i in range(64):
            expected="".join(f"{w:08x}" for w in reference(mode,i))
            actual="".join(f"{w:08x}" for w in rows[name,i])
            assert raw[32*i:32*(i+1)]==expected==actual,(name,i)
    return {"status":"EXACT","positions":448,"exact_words":1792,"reference_run":47046818719}
if __name__=="__main__":
    if sys.argv[1]=="layout":
        layout(Path(sys.argv[2]).read_text(),0);layout(Path(sys.argv[3]).read_text(),1)
        print("VTC_LAYOUT_PASS blocks=2 offsets=8 matrix_strides=4 matrix_majors=4 array_strides=2 bindings=2")
    else:
        print("VTC_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text())),sort_keys=True))
