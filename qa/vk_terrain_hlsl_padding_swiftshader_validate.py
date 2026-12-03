#!/usr/bin/env python3
"""Exact reflection, isolated invalid-module control and output oracle."""
import re,sys,json
from pathlib import Path
NAMES=["normal","vertex_decoy","fragment_decoy","both_decoy","vertex_padding","fragment_padding","both_padding","restored"]
ROUTES=[[0,0],[1,0],[0,1],[1,1],[2,0],[0,2],[2,2],[0,0]]
CLEAR=(9,13,17,21)
def block_layout(text,binding):
    names=re.findall(r'OpName (%\S+) "Globals"',text)
    assert len(names)==1
    block=names[0]
    assert re.search(rf"OpDecorate {re.escape(block)} Block\s*$",text,re.M)
    types=re.search(rf"^\s*{re.escape(block)} = OpTypeStruct (\S+) (\S+)\s*$",text,re.M)
    assert types
    array,tag=types.groups()
    arr=re.search(rf"^\s*{re.escape(array)} = OpTypeArray (\S+) (\S+)\s*$",text,re.M)
    assert arr and re.search(rf"OpDecorate {re.escape(array)} ArrayStride 16\s*$",text,re.M)
    element,count=arr.groups()
    assert re.search(rf"^\s*{re.escape(count)} = OpConstant %\S+ 3\s*$",text,re.M)
    def uint_vector(t,n):
        m=re.search(rf"^\s*{re.escape(t)} = OpTypeVector (%\S+) {n}\s*$",text,re.M)
        assert m and re.search(rf"^\s*{re.escape(m.group(1))} = OpTypeInt 32 0\s*$",text,re.M)
    uint_vector(element,2);uint_vector(tag,4)
    for index,off in enumerate((16,64)):
        assert re.search(rf"OpMemberDecorate {re.escape(block)} {index} Offset {off}\s*$",text,re.M)
    ptr=re.findall(rf"^\s*(%\S+) = OpTypePointer Uniform {re.escape(block)}\s*$",text,re.M)
    assert len(ptr)==1
    var=re.findall(rf"^\s*(%\S+) = OpVariable {re.escape(ptr[0])} Uniform\s*$",text,re.M)
    assert len(var)==1
    for label,value in (("DescriptorSet",0),("Binding",binding)):
        assert re.search(rf"OpDecorate {re.escape(var[0])} {label} {value}\s*$",text,re.M)
    assert len(re.findall(r'OpVariable %\S+ Uniform\s*$',text,re.M))==1
    return block
def layout(paths):
    for i,p in enumerate(paths):
        text=Path(p).read_text()
        block_layout(text,i)
        kind=("Vertex","Fragment")[i]
        assert re.search(rf'OpEntryPoint {kind} %\S+ "main"',text)
    print("VTP_LAYOUT_PASS blocks=2 offsets=4 array_strides=2 array_lengths=2 unsigned_vector_types=4 bindings=2")
def mutate(src,dst):
    text=Path(src).read_text()
    block=block_layout(text,1)
    old=rf"(OpMemberDecorate {re.escape(block)} 1 Offset )64(\s*$)"
    out,n=re.subn(old,r"\g<1>32\g<2>",text,flags=re.M)
    assert n==1 and out!=text
    Path(dst).write_text(out)
def reference(mode,i):
    x,y=i%8,i//8
    if 7*(2*x+1)+8*(2*y+1)>=112:return CLEAR
    st=x%2;r=ROUTES[mode][st];rot=(x//2)%3 if st else 0
    v=[31-k if r==1 else k+1 for k in range(10)]
    pairs=[v[2*k]+32*v[2*k+1] for k in range(3)]
    return tuple(pairs[(k+rot)%3] for k in range(3))+(sum(v[6+k]*32**k for k in range(4)),)
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTP_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VTP_CAP color=RGBA32_UINT vertex=R16G16_UINT cb_range=80 query=0 admitted=1")
    exact("VTP_BYTES active=40 padding=40 padding_delta=40 active_bad=0 tail_bad=0 decoy_changed=10")
    rows={}
    for line in lines:
        if line.startswith("VTP_ROW "):
            m=re.fullmatch(r"VTP_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert m,line
            name,i,raw=m.groups();key=(name,int(i));assert key not in rows
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==512
    baseline=[reference(0,i) for i in range(64)]
    for mode,name in enumerate(NAMES):
        vals=[rows[name,i] for i in range(64)]
        assert vals==[reference(mode,i) for i in range(64)]
        visible=sum(v!=CLEAR for v in vals)
        delta=[sum(v!=baseline[i] for i,v in enumerate(vals) if i%2==stage) for stage in range(2)]
        v,f=ROUTES[mode]
        assert visible==28 and delta==[16 if v==1 else 0,12 if f==1 else 0]
        exact(f"VTP_CASE name={name} vertex={v} fragment={f} pixels=64 visible=28 vertex_delta={delta[0]} fragment_delta={delta[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        if mode>=4:assert vals==baseline
    assert sum(s.startswith("VTP_CASE ") for s in lines)==8
    exact("VTP_PASS cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=16 padding_bytes_changed=40")
    return rows
def compare(lines,ref):
    assert ref["schema"]==1 and ref["run"]==47051898942 and ref["job"]==144065638210 and ref["commit"]=="f118b740249036a2693008c9c88a1b05be3fc0aa"
    assert ref["hashes"]["vtp"]=="60b497c3d909d49c0cf4d6dbcd52bf1efa4cbbc38e65eb033d7e43afedfe4429"
    assert set(ref["rows"])==set(NAMES)
    rows=validate(lines)
    for mode,name in enumerate(NAMES):
        raw=ref["rows"][name]
        assert len(raw)==64*32 and re.fullmatch(r"[0-9a-f]+",raw)
        for i in range(64):
            expected="".join(f"{w:08x}" for w in reference(mode,i))
            actual="".join(f"{w:08x}" for w in rows[name,i])
            assert raw[32*i:32*(i+1)]==expected==actual,(name,i)
    return {"status":"EXACT","positions":512,"exact_words":2048,"reference_run":47051898942}
if __name__=="__main__":
    if sys.argv[1]=="layout":layout(sys.argv[2:])
    elif sys.argv[1]=="mutate":mutate(*sys.argv[2:])
    else:
        print("VTP_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text())),sort_keys=True))
