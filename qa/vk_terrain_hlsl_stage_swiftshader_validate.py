#!/usr/bin/env python3
"""Independent HLSL stage-local Globals reflection and packed output oracle."""
import re,sys,json
from pathlib import Path
NAMES=["normal","vertex_decoy","fragment_decoy","both_decoy","vertex_alias","fragment_alias","restored"]
ROUTES=[[0,0],[1,0],[0,1],[1,1],[2,0],[0,2],[0,0]]
CLEAR=(9,13,17,21)
def globals_layout(text,binding,required=True):
    names=re.findall(r'OpName (%\S+) "Globals"',text)
    # Absence for unused declarations is a recorded compiler observation, not a requirement.
    if not names:
        assert not required and not re.search(r'OpVariable %\S+ Uniform\s*$',text,re.M)
        return 0
    assert len(names)==1
    block=names[0]
    assert re.search(rf"OpDecorate {re.escape(block)} Block\s*$",text,re.M)
    assert re.search(rf"^\s*{re.escape(block)} = OpTypeStruct (\S+) (\S+)\s*$",text,re.M)
    for i,offset in enumerate((16+16*binding,48+16*binding)):
        assert re.search(rf"OpMemberDecorate {re.escape(block)} {i} Offset {offset}\s*$",text,re.M)
    ptr=re.findall(rf"^\s*(%\S+) = OpTypePointer Uniform {re.escape(block)}\s*$",text,re.M)
    assert len(ptr)==1
    var=re.findall(rf"^\s*(%\S+) = OpVariable {re.escape(ptr[0])} Uniform\s*$",text,re.M)
    assert len(var)==1
    for label,value in (("DescriptorSet",0),("Binding",binding)):
        assert re.search(rf"OpDecorate {re.escape(var[0])} {label} {value}\s*$",text,re.M)
    assert len(re.findall(r'OpVariable %\S+ Uniform\s*$',text,re.M))==1
    return 1
def location(text,storage,flat=False):
    loc=re.findall(r"OpDecorate (%\S+) Location 0\s*$",text,re.M)
    selected=[v for v in loc if re.search(rf"^\s*{re.escape(v)} = OpVariable %\S+ {storage}\s*$",text,re.M)]
    assert len(selected)==1,(storage,selected)
    if flat:assert re.search(rf"OpDecorate {re.escape(selected[0])} Flat\s*$",text,re.M)
def layout(paths):
    v,f,vu,fu=[Path(p).read_text() for p in paths]
    for text,binding,kind in ((v,0,"Vertex"),(f,1,"Fragment")):
        assert re.search(rf'OpEntryPoint {kind} %\S+ "main"',text)
        assert globals_layout(text,binding)==1
        location(text,"Input",binding==1)
        location(text,"Output")
    unused=[globals_layout(vu,0,False),globals_layout(fu,1,False)]
    print(f"VTH_LAYOUT_PASS active_blocks=2 offsets=4 bindings=2 location_checks=4 fragment_flat=1 unused_vertex_present={unused[0]} unused_fragment_present={unused[1]}")
def reference(mode,i):
    x,y=i%8,i//8
    if 7*(2*x+1)+8*(2*y+1)>=112:return CLEAR
    stage=x%2;r=ROUTES[mode][stage]
    values=[31-k if r==1 else k+1 for k in range(16)]
    return tuple(values[8*stage+k]+32*values[8*stage+4+k] for k in range(4))
def validate(lines):
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTH_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VTH_CAP color=RGBA32_UINT vertex=R16G16_UINT cb_range=80 query=0 admitted=1")
    rows={}
    for line in lines:
        if line.startswith("VTH_ROW "):
            m=re.fullmatch(r"VTH_ROW mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert m,line
            name,i,raw=m.groups();key=(name,int(i));assert key not in rows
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
        exact(f"VTH_CASE name={name} vertex={v} fragment={f} pixels=64 visible=28 vertex_delta={delta[0]} fragment_delta={delta[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
        if mode>=4:assert vals==baseline
    assert sum(s.startswith("VTH_CASE ") for s in lines)==7
    exact("VTH_PASS cases=7 draws=7 pixels=448 exact_words=1792 vertex_pixels=112 fragment_pixels=84 restored=64 output_guard_bytes=224 cb_bytes=240 cb_tail_guards=96 descriptor_writes=14")
    return rows
def compare(lines,ref):
    assert ref["schema"]==1 and ref["run"]==47049308692 and ref["job"]==144056887691 and ref["commit"]=="b3991c85331561bf20f5196c6042ae5b102d8830"
    assert ref["hashes"]["vth"]=="07de5eaa33e17231b365d0fda0c230038392c3b293dca15bf23c4b7dc42ee6e6"
    assert set(ref["rows"])==set(NAMES)
    rows=validate(lines)
    for mode,name in enumerate(NAMES):
        raw=ref["rows"][name]
        assert len(raw)==64*32 and re.fullmatch(r"[0-9a-f]+",raw)
        for i in range(64):
            expected="".join(f"{w:08x}" for w in reference(mode,i))
            actual="".join(f"{w:08x}" for w in rows[name,i])
            assert raw[32*i:32*(i+1)]==expected==actual,(name,i)
    return {"status":"EXACT","positions":448,"exact_words":1792,"reference_run":47049308692}
if __name__=="__main__":
    if sys.argv[1]=="layout":
        layout(sys.argv[2:])
    else:
        print("VTH_COMPARISON "+json.dumps(compare(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[2]).read_text())),sort_keys=True))
