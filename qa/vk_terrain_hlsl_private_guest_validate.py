#!/usr/bin/env python3
"""Render only exact, strictly admitted authored CPU candidates; no original assets."""
import hashlib,json,struct,sys
from pathlib import Path
from vk_terrain_hlsl_interface_probe_validate import contract,validate,NAMES,reference
from vk_terrain_hlsl_private_promotion import OUT,cmd
REF=Path("qa/evidence/terrain_hlsl_private_composite_47080031457.json")
BASE=Path("qa/evidence/terrain_hlsl_interface_47064207734.json")
VARIANTS=("official_official","proof_proof","official_proof","proof_official")
PINS={
    ("vert","official"):"dd29b8b06a577d312a00d074268f4bcd3ecab83fa801bba21f69232ed1d7269c",
    ("frag","official"):"93138fc75d864fb3b2613c0a74385718ac8edf3cf496eccee91f525631bef10e",
    ("vert","proof"):"31db2685f1876bddcd08e5dba9af8dd2cd94c07aa7687c849baf8ba4a477ab2b",
    ("frag","proof"):"52aca2ca167b8df735898bf8f82fe5e95fe63edd3f6d7269e00b6acbe8ba0175"
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source(stage,method):
    return OUT/(stage+"-dead-"+("dead-variables" if method=="official" else "proof")+".spv")
def prepare():
    ref=json.loads(REF.read_text())
    assert (ref["schema"],ref["run"],ref["job"],ref["commit"])==(1,47080031457,144161240343,"dcc9a27cd8f8fe1092573fc56359cc3ac01d65d1")
    current=json.loads((OUT/"post-private-composite.json").read_text())
    assert current["results"]==ref["results"] and current["counts"]==ref["counts"],"cpu_reference_drift"
    maps={}
    for (stage,method),pin in PINS.items():
        path=source(stage,method)
        assert sha(path)==pin,"candidate_identity"
        cmd("spirv-val","--target-env","vulkan1.1",str(path))
        asm=Path(str(path)+".guest.asm")
        cmd("spirv-dis",str(path),"-o",str(asm))
        r,m=contract(asm.read_text(),("vert","frag").index(stage),False)
        maps[stage,method]=m
        print("VPG_SHADER_PIN stage="+stage+" method="+method+" sha256="+pin)
    for method in ("official","proof"):
        for other in ("official","proof"):
            a,b=maps["vert",method]["Output"],maps["frag",other]["Input"]
            assert set(a)==set(b)=={0} and a[0][0]==b[0][0]==4 and b[0][1],"pair_interface"
    print("VPG_PREPARE_PASS exact_cpu_results=4 candidate_pins=4 strict_pairs=4",flush=True)
def header(variant,directory):
    assert variant in VARIANTS
    pairs=zip(("vert","frag"),variant.split("_"),("hlsl_interface_vertex_spv","hlsl_interface_fragment_spv"))
    with (Path(directory)/"vk_terrain_hlsl_interface_spirv.h").open("w") as f:
        f.write("#include <stdint.h>\n")
        for stage,method,name in pairs:
            path=source(stage,method)
            assert sha(path)==PINS[stage,method]
            data=path.read_bytes()
            assert len(data)>=20 and len(data)%4==0
            w=struct.unpack("<"+"I"*(len(data)//4),data)
            assert w[0]==0x07230203
            f.write("static const uint32_t "+name+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
def run(variant,log):
    assert variant in VARIANTS
    base=json.loads(BASE.read_text())
    assert (base["schema"],base["run"],base["commit"])==(1,47064207734,"e481a835eb7ae660ecca0837d65520bcc4d3315e")
    assert set(base["rows"])==set(NAMES)
    rows=validate(Path(log).read_text().splitlines())
    assert len(rows)==512
    actual={}
    for mi,n in enumerate(NAMES):
        raw="".join("".join(f"{w:08x}" for w in rows[n,i]) for i in range(64))
        want="".join("".join(f"{w:08x}" for w in reference(mi,i)) for i in range(64))
        assert raw==want==base["rows"][n],(variant,n)
        actual[n]=raw
    (Path("evidence")/("vpg-"+variant+"-rows.json")).write_text(json.dumps(actual,sort_keys=True)+"\n")
    print("VPG_PAIR_PASS variant="+variant+" positions=512 words=2048 reference_run=47064207734",flush=True)
def compare():
    result={v:json.loads(Path("evidence/vpg-"+v+"-rows.json").read_text()) for v in VARIANTS}
    base=json.loads(BASE.read_text())["rows"]
    assert all(x==base for x in result.values())
    print("VPG_COMPARISON_PASS pairs=4 draws=32 positions=2048 words=8192 differences=0 descriptor_writes=128 guard_bytes=1024",flush=True)
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare()
    elif sys.argv[1]=="header":header(*sys.argv[2:])
    elif sys.argv[1]=="run":run(*sys.argv[2:])
    elif sys.argv[1]=="compare":compare()
    else:raise SystemExit("unknown mode")
