#!/usr/bin/env python3
"""Exact authored multi-extra candidate runtime; mixed maps fully supplied only."""
import hashlib,json,re,struct,sys
from pathlib import Path
import vk_terrain_hlsl_private_multi_extra as m
import vk_terrain_hlsl_private_promotion as p
import vk_terrain_hlsl_private_composite as c
from vk_terrain_hlsl_interface_probe_validate import contract,interface,reflection,reference,NAMES,ROUTES
REF=Path("qa/evidence/terrain_hlsl_private_multi_extra_47086722543.json")
CPU=Path("qa/evidence/terrain_hlsl_private_composite_47080031457.json")
BASE=Path("qa/evidence/terrain_hlsl_interface_47064207734.json")
PARITY=Path("qa/evidence/terrain_hlsl_private_multi_extra_guest_47088754830.json")
PINS={"0":"698196ba177b40c78a2f989c4cb3f2486e5d2d5c40bdbc9ef05b2cb844204f18","1":"a4dffb40867168951da40733f220b76863471eadb3e1de9c2762f50e8f41e9e2","2":"9ebc4f7e48a23cffb4ef056e06ef824fa0fd3c4c41ccba707c09ddd33934a441","3":"c03c023de9fa66c9c3a7e5486e75992a46e33bf8380da47a19b99947df836d2e","4":"b28eb2ca24b979cd8630b0280d9fc9d69d8f2718c8a0dd3c0c99d843e37d2ab4","5":"a3b96378be08b13e46ddf229ec13946506af8a310cd07d91e41e739c6efe90f1","6":"b4c4ec5b746762f07f1c96e99e5f61321054909b6f179b2aa392d96eea0174c0","7":"baa3617c7b5e4b790087a19ac2c3fa5122a072fc133b5a98c07e9c68ff0e4644"}
FRAG="93138fc75d864fb3b2613c0a74385718ac8edf3cf496eccee91f525631bef10e"
DECOY=(1000,2001,3002)
VARIANTS=tuple("mask"+str(k) for k in range(8))
def path(mask):
    return m.OUT/("mask"+str(mask)+"-without_vector-dead-variables.spv")
def prepare(out):
    ref=json.loads(REF.read_text())
    assert (ref["schema"],ref["run"],ref["job"],ref["commit"])==(1,47086722543,144184669698,"2643e0493339e5bc18c3577365183ce212997970")
    assert ref["pins"]==PINS
    current=json.loads((m.OUT/"report.json").read_text())
    assert current["results"]==ref["results"] and current["counts"]==ref["counts"],"multi_reference_drift"
    old=json.loads(CPU.read_text())
    current_cpu=json.loads((p.OUT/"post-private-composite.json").read_text())
    assert (old["run"],old["commit"])==(47080031457,"dcc9a27cd8f8fe1092573fc56359cc3ac01d65d1")
    assert current_cpu["results"]==old["results"] and current_cpu["counts"]==old["counts"],"fragment_reference_drift"
    fs=p.OUT/"frag-dead-dead-variables.spv"
    assert p.digest(fs)==FRAG
    p.cmd("spirv-val","--target-env","vulkan1.1",str(fs))
    asm=Path(str(fs)+".runtime.asm")
    p.cmd("spirv-dis",str(fs),"-o",str(asm))
    fr,fm=contract(asm.read_text(),1,False)
    assert fm["Input"]=={0:(4,True)}
    for mask in range(8):
        vs=path(mask)
        assert p.digest(vs)==PINS[str(mask)],"vertex_identity"
        p.cmd("spirv-val","--target-env","vulkan1.1",str(vs))
        va=Path(str(vs)+".runtime.asm")
        p.cmd("spirv-dis",str(vs),"-o",str(va))
        text=va.read_text()
        vr=reflection(text,0)
        vm=interface(text,0)
        expected={0:(2,False),**{k:(4,False) for k in m.live_set(mask)}}
        assert vm["Input"]==expected and set(vm["Output"])=={0} and vm["Output"][0][0]==fm["Input"][0][0],"supplied_map"
        assert len({x[2] for x in vr+fr})==4,"descriptor_collision"
        if mask==0:contract(text,0,False)
        print("VPMR_SHADER_PIN mask="+str(mask)+" sha256="+PINS[str(mask)],flush=True)
    print("VPMR_FRAGMENT_PIN sha256="+FRAG,flush=True)
    def emit(f,name,binary):
        data=binary.read_bytes()
        assert len(data)>=20 and len(data)%4==0
        words=struct.unpack("<"+"I"*(len(data)//4),data)
        assert words[0]==0x07230203
        f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in words)+"};\n")
    with (Path(out)/"vk_terrain_hlsl_multi_extra_spirv.h").open("w") as f:
        f.write("#include <stdint.h>\n#include <stddef.h>\n")
        for mask in range(8):emit(f,"v"+str(mask),path(mask))
        emit(f,"hlsl_interface_fragment_spv",fs)
        f.write("static const uint32_t *const hlsl_vertex_codes[]={"+",".join("v"+str(k) for k in range(8))+"};\n")
        f.write("static const size_t hlsl_vertex_sizes[]={"+",".join("sizeof(v"+str(k)+")" for k in range(8))+"};\n")
    print("VPMR_PREPARE_PASS masks=8 vertex_pins=8 fragment_pins=1 strict_pairs=1 supplied_pairs=7",flush=True)
def covered(i):return 7*(2*(i%8)+1)+8*(2*(i//8)+1)<112
def packed(words):return "".join(f"{w:08x}" for w in words)
def run(log):
    lines=Path(log).read_text().splitlines()
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VPMR_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VPMR_CAP color=RGBA32_UINT vertex=R16G16_UINT decoy=RGBA32_UINT attributes=0,3,5,6 stride=52 cb_range=80 registers=4 query=0 admitted=1")
    ref=json.loads(BASE.read_text())
    assert (ref["schema"],ref["run"],ref["commit"])==(1,47064207734,"e481a835eb7ae660ecca0837d65520bcc4d3315e")
    rows={}
    for line in lines:
        if line.startswith("VPMR_ROW "):
            q=re.fullmatch(r"VPMR_ROW variant=(mask[0-7]) mode=(\w+) i=(\d+) words=([0-9a-f]{32})",line)
            assert q,line
            v,n,i,h=q.groups();key=(v,n,int(i))
            assert n in NAMES and 0<=int(i)<64 and key not in rows
            rows[key]=tuple(int(h[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==4096
    output={}
    changed=0
    for mask,v in enumerate(VARIANTS):
        exact(f"VPMR_SUPPLY variant={v} mask={mask} attributes={1+len(m.live_set(mask))}")
        output[v]={}
        for mi,n in enumerate(NAMES):
            route=ROUTES[mi]
            exact(f"VPMR_CASE variant={v} name={n} routes={','.join(map(str,route))} pixels=64 visible=28 vertex_delta={16 if 1 in route[:2] else 0} fragment_delta={12 if 1 in route[2:] else 0} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
            for i in range(64):
                base=reference(mi,i)
                assert ref["rows"][n][32*i:32*(i+1)]==packed(base)
                got=rows[v,n,i]
                want=tuple(w+(DECOY[k] if k<3 and mask&(1<<k) and covered(i) and i%2==0 else 0) for k,w in enumerate(base))
                assert got==want,(v,n,i)
                assert rows["mask0",n,i]==base
                # Additivity of measured single-location controls, not just CPU prediction.
                expected=tuple(base[k]+sum(rows["mask"+str(1<<b),n,i][k]-base[k] for b in range(3) if mask&(1<<b)) for k in range(4))
                assert got==expected,"subset_interaction"
                changed+=sum(a!=b for a,b in zip(got,base))
            output[v][n]="".join(packed(rows[v,n,i]) for i in range(64))
        exact(f"VPMR_VARIANT_PASS variant={v} cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=32 registers=4")
    assert changed==1536
    prior=json.loads(PARITY.read_text())
    assert (prior["schema"],prior["run"],prior["job"],prior["commit"])==(1,47088754830,144191773859,"0b3e13af994de79d8f90d626b1ea43e20231c030")
    assert prior["vertex_pins"]==PINS and prior["fragment_pin"]==FRAG
    assert prior["audit"]["positions"]==4096 and prior["audit"]["words"]==16384 and prior["audit"]["interaction"]==0
    assert output==prior["rows"],"cross_backend_row_drift"
    print("VPMR_EXACT_BACKEND_PASS reference_run=47088754830 positions=4096 words=16384",flush=True)
    exact("VPMR_PASS variants=8 draws=64 pixels=4096 exact_words=16384")
    Path("evidence/vpmr-rows.json").write_text(json.dumps(output,sort_keys=True)+"\n")
    print("VPMR_COMPARE_PASS masks=8 positions=4096 words=16384 changed_words=1536 interaction=0 descriptor_writes=256 guard_bytes=2048",flush=True)
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(sys.argv[2])
    elif sys.argv[1]=="run":run(sys.argv[2])
    else:raise SystemExit("unknown mode")
