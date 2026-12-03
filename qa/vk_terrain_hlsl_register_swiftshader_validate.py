#!/usr/bin/env python3
"""Strict descriptor-map gate, isolated collision control and packed oracle."""
import re,sys,json
from pathlib import Path
NAMES=["normal","vertex_first","vertex_second","fragment_first","fragment_second","both_second","all_alias","restored"]
ROUTES=[[0,0,0,0],[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1],[0,1,0,1],[2,2,2,2],[0,0,0,0]]
CLEAR=(9,13,17,21)
REGS=((2,5),(3,7))
OFFSETS=((16,48),(32,64))
def require_unique(pairs):
    if len(set(pairs))!=len(pairs):raise ValueError("descriptor_collision")
def reflection(text,stage):
    result=[]
    for name,off in zip(("StageFirst","StageSecond"),OFFSETS[stage]):
        blocks=re.findall(rf'OpName (%\S+) "{name}"',text)
        assert len(blocks)==1,name
        block=blocks[0]
        assert re.search(rf"OpDecorate {re.escape(block)} Block\s*$",text,re.M)
        t=re.search(rf"^\s*{re.escape(block)} = OpTypeStruct (%\S+)\s*$",text,re.M)
        assert t
        v=re.search(rf"^\s*{re.escape(t.group(1))} = OpTypeVector (%\S+) 4\s*$",text,re.M)
        assert v and re.search(rf"^\s*{re.escape(v.group(1))} = OpTypeInt 32 0\s*$",text,re.M)
        assert re.search(rf"OpMemberDecorate {re.escape(block)} 0 Offset {off}\s*$",text,re.M)
        ptr=re.findall(rf"^\s*(%\S+) = OpTypePointer Uniform {re.escape(block)}\s*$",text,re.M)
        assert len(ptr)==1
        var=re.findall(rf"^\s*(%\S+) = OpVariable {re.escape(ptr[0])} Uniform\s*$",text,re.M)
        assert len(var)==1
        pair=[]
        for kind in ("DescriptorSet","Binding"):
            values=re.findall(rf"OpDecorate {re.escape(var[0])} {kind} (\d+)\s*$",text,re.M)
            assert len(values)==1
            pair.append(int(values[0]))
        result.append((name,var[0],tuple(pair),off))
    assert len(re.findall(r'OpVariable %\S+ Uniform\s*$',text,re.M))==2
    require_unique([r[2] for r in result])
    assert [r[2] for r in result]==[(0,b) for b in REGS[stage]]
    return result
def layout(paths):
    assert len(paths)==4
    for variant in range(2):
        records=[]
        for stage in range(2):
            text=Path(paths[2*variant+stage]).read_text()
            kind=("Vertex","Fragment")[stage]
            assert re.search(rf'OpEntryPoint {kind} %\S+ "main"',text)
            records.extend(reflection(text,stage))
        require_unique([r[2] for r in records])
    print("VTR_LAYOUT_PASS variants=2 blocks=8 offsets=8 unsigned_vector_types=8 bindings=8 pair_unique=4")
    text=Path(paths[3]).read_text()
    records=reflection(text,1)
    old=rf"(OpDecorate {re.escape(records[1][1])} Binding )7(\s*$)"
    mutant,n=re.subn(old,r"\g<1>3\g<2>",text,flags=re.M)
    assert n==1
    try:reflection(mutant,1)
    except ValueError as e:assert str(e)=="descriptor_collision"
    else:raise AssertionError("collision accepted")
    print("VTR_NEGATIVE_PASS host_only=1 set=0 first_binding=3 second_binding=3 collision_rejected=1")
def reference(mode,i):
    x,y=i%8,i//8
    if 7*(2*x+1)+8*(2*y+1)>=112:return CLEAR
    st=x%2;a,b=ROUTES[mode][2*st:2*st+2]
    def value(r,k):return 31-k if r==1 else k+1
    return tuple(value(a,8*st+k)+32*value(b,8*st+4+k) for k in range(4))
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTR_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VTR_CAP color=RGBA32_UINT vertex=R16G16_UINT cb_range=80 registers=4 query=0 admitted=1")
    rows={}
    for line in lines:
        if line.startswith("VTR_ROW "):
            m=re.fullmatch(r"VTR_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert m,line
            name,i,raw=m.groups();key=(name,int(i));assert key not in rows
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==512
    baseline=[reference(0,i) for i in range(64)]
    expected_fields=((0,0),(64,0),(0,64),(48,0),(0,36),(0,100),(0,0),(0,0))
    for mode,name in enumerate(NAMES):
        vals=[rows[name,i] for i in range(64)]
        assert vals==[reference(mode,i) for i in range(64)]
        visible=sum(v!=CLEAR for v in vals)
        delta=[sum(v!=baseline[i] for i,v in enumerate(vals) if i%2==stage) for stage in range(2)]
        route=ROUTES[mode]
        assert visible==28 and delta==[16 if 1 in route[:2] else 0,12 if 1 in route[2:] else 0]
        low=sum((a&31)!=(b&31) for v,w in zip(vals,baseline) for a,b in zip(v,w))
        high=sum((a>>5)!=(b>>5) for v,w in zip(vals,baseline) for a,b in zip(v,w))
        assert (low,high)==expected_fields[mode]
        route_text=",".join(map(str,route))
        exact(f"VTR_CASE name={name} routes={route_text} pixels=64 visible=28 vertex_delta={delta[0]} fragment_delta={delta[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        if mode>=6:assert vals==baseline
    assert sum(s.startswith("VTR_CASE ") for s in lines)==8
    exact("VTR_PASS cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=32 registers=4")
    return rows
def compare(lines,ref):
    assert ref["schema"]==1 and ref["run"]==47054631790 and ref["job"]==144074813841 and ref["commit"]=="6c4296eceba01a232fdb318f0186821973ead8c6"
    assert ref["hashes"]["vtr"]=="6669f230d9676f988705f93b25846a8fe300b15808a4f078b382bbde340abde3"
    assert set(ref["rows"])==set(NAMES)
    rows=validate(lines)
    for mode,name in enumerate(NAMES):
        raw=ref["rows"][name]
        assert len(raw)==64*32 and re.fullmatch(r"[0-9a-f]+",raw)
        for i in range(64):
            expected="".join(f"{w:08x}" for w in reference(mode,i))
            actual="".join(f"{w:08x}" for w in rows[name,i])
            assert raw[32*i:32*(i+1)]==expected==actual,(name,i)
    return {"status":"EXACT","positions":512,"exact_words":2048,"reference_run":47054631790}
if __name__=="__main__":
    if sys.argv[1]=="layout":layout(sys.argv[2:])
    else:
        print("VTR_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text())),sort_keys=True))
