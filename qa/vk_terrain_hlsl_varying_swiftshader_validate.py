#!/usr/bin/env python3
"""Dedicated fully supplied fragment varying A/B; no original game resources."""
import json,re,sys
from pathlib import Path
from vk_terrain_hlsl_interface_probe_validate import contract,reference,NAMES,ROUTES,CLEAR,reflection,interface,expected
VARIANTS=("retained_a","retained_b","folded_a","folded_b","live_a","live_b")
DECOYS=((1000,2000,3000,4000),(5000,6000,7000,8000))
def layout(paths):
    assert len(paths)==5
    records=[];maps=[]
    for i,path in enumerate(paths):
        st=0 if i in (0,2) else 1
        text=Path(path).read_text()
        if i==2:
            # Producer deliberately has two outputs. All other exact resource
            # and interface gates still apply; this is not original admission.
            r,m=reflection(text,st),interface(text,st)
            assert m["Input"]==expected(st,True)
            assert set(m["Output"])=={0,4}
            assert all(t[0]==4 for t in m["Output"].values())
        else:
            r,m=contract(text,st,i in (3,4))
        records.append([(n,b,o) for n,_,b,o in r]);maps.append(m)
    assert records[0]==records[2]
    assert records[1]==records[3]==records[4]
    assert maps[0]["Output"][0]==maps[2]["Output"][0]
    assert maps[2]["Input"][0]==maps[0]["Input"][0]
    assert maps[3]["Input"]==maps[4]["Input"]=={0:(4,True),4:(4,True)}
    assert maps[1]["Input"]=={0:(4,True)}
    assert maps[1]["Output"]==maps[3]["Output"]==maps[4]["Output"]
    assert set(maps[2]["Output"])==set(maps[3]["Input"])
    assert all(maps[2]["Output"][k][0]==v[0] for k,v in maps[3]["Input"].items())
    # Vulkan integer varying Flat is required at the fragment input; do not
    # require optional producer-side decoration to match across stages.
    print("VFV_LAYOUT_PASS producer_outputs=2 retained_fragment_inputs=2 folded_fragment_inputs=1 live_fragment_inputs=2 supplied_location=4 source_location=3 registers=4")
def run(lines,ref,prior):
    assert prior["schema"]==1 and prior["run"]==47068761787 and prior["job"]==144122475888 and prior["commit"]=="89273f7dcaab23f8d78dd0fd4c26a336009ed91f" and prior["hashes"]["vfv"]=="3fbd4ecd929fb5e1351b04b23b2db45d40f07cfe9202205106994447c0fea723"
    assert set(prior["rows"])==set(VARIANTS)
    assert ref["run"]==47064207734 and ref["schema"]==1 and set(ref["rows"])==set(NAMES)
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VFV_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VFV_CAP color=RGBA32_UINT vertex=R16G16_UINT decoy=RGBA32_UINT stride=20 cb_range=80 registers=4 query=0 admitted=1")
    rows={}
    for s in lines:
        if s.startswith("VFV_ROW "):
            m=re.fullmatch(r"VFV_ROW variant=(\w+) mode=(\w+) i=(\d+) words=([0-9a-f]{32})",s)
            assert m
            variant,name,i,raw=m.groups()
            key=(variant,name,int(i));assert key not in rows
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==3072
    controls=0;parity=0;live_changes=0
    for vi,variant in enumerate(VARIANTS):
        for m,name in enumerate(NAMES):
            route=ROUTES[m];delta=[16 if 1 in route[:2] else 0,12 if 1 in route[2:] else 0]
            exact(f"VFV_CASE variant={variant} name={name} routes={','.join(map(str,route))} pixels=64 visible=28 vertex_delta={delta[0]} fragment_delta={delta[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
            for i in range(64):
                covered=7*(2*(i%8)+1)+8*(2*(i//8)+1)<112
                base=reference(m,i)
                raw=ref["rows"][name][32*i:32*(i+1)]
                assert raw=="".join(f"{w:08x}" for w in base)
                expected=tuple(w+DECOYS[vi%2][k] if vi>=4 and covered and i%2==1 else w for k,w in enumerate(base))
                got=rows[variant,name,i]
                assert got==expected,(variant,name,i)
                assert prior["rows"][variant][name][32*i:32*(i+1)]=="".join(f"{w:08x}" for w in got),(variant,name,i,"backend parity")
                if vi<4:parity+=1
                if vi>=4:
                    controls+=1
                    if covered and i%2==1:
                        assert got!=base
                        if vi==5:
                            assert all(a-b==4000 for a,b in zip(got,rows["live_a",name,i]))
                            live_changes+=1
                    else:assert got==base
        exact(f"VFV_VARIANT_PASS variant={variant} cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=32 registers=4")
    assert parity==2048 and controls==1024 and live_changes==96
    exact("VFV_PASS variants=6 draws=48 pixels=3072 exact_words=12288")
    print("VFV_ORACLE_PASS retained_folded_positions=2048 live_control_positions=1024 live_ab_changed=96 exact_words=12288")
    print("VFV_COMPARISON_PASS reference_run=47068761787 positions=3072 words=12288")
def verify_proof(ref_path,*paths):
    ref=json.loads(Path(ref_path).read_text())
    assert ref["run"]==47068761787 and ref["commit"]=="89273f7dcaab23f8d78dd0fd4c26a336009ed91f" and ref["proof"]["controls"]==21
    assert len(paths)==7
    for p,marker in zip(paths[:2],["VTI_LAYOUT_PASS retained_extra=2 removed_extra=2 required_locations=4 unchanged_registers=4 unchanged_offsets=4","VFV_LAYOUT_PASS producer_outputs=2 retained_fragment_inputs=2 folded_fragment_inputs=1 live_fragment_inputs=2 supplied_location=4 source_location=3 registers=4"]):
        assert Path(p).read_text().splitlines().count(marker)==1
    assert Path(paths[0]).read_text().splitlines().count("VTI_NEGATIVE_PASS host_only=1 retained_extra_rejected=1")==1
    for i,p in enumerate(paths[2:4]):
        records=[json.loads(s[len("VTI_FOLD_PASS "):]) for s in Path(p).read_text().splitlines() if s.startswith("VTI_FOLD_PASS ")]
        assert records==[ref["proof"]["folds"][i]]
    for p,marker in zip(paths[4:],["VTI_PRUNE_SELFTEST_PASS controls=9 accepted=3 rejected=6","VTI_TRACE_SELFTEST_PASS controls=3","VTI_FOLD_SELFTEST_PASS controls=9 accepted=2 rejected=7"]):
        assert Path(p).read_text().splitlines().count(marker)==1
    print("VFV_PROOF_PARITY_PASS folds=2 controls=21 reference_run=47068761787")
if __name__=="__main__":
    if sys.argv[1]=="layout":layout(sys.argv[2:])
    elif sys.argv[1]=="proof":verify_proof(*sys.argv[2:])
    else:run(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[3]).read_text()),json.loads(Path(sys.argv[2]).read_text()))
