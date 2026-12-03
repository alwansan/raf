#!/usr/bin/env python3
"""Dedicated fully supplied vertex interface A/B; no original game resources."""
import json,re,sys
from pathlib import Path
from vk_terrain_hlsl_interface_probe_validate import contract,reference,NAMES,ROUTES,CLEAR
VARIANTS=("retained_a","retained_b","folded_a","folded_b","live_a","live_b")
DECOYS=((1000,2000,3000,4000),(5000,6000,7000,8000))
def layout(paths):
    assert len(paths)==4
    records=[];maps=[]
    for i,path in enumerate(paths):
        st=1 if i==3 else 0
        r,m=contract(Path(path).read_text(),st,i in (0,2))
        records.append([(n,b,o) for n,_,b,o in r]);maps.append(m)
    assert records[0]==records[1]==records[2]
    assert maps[0]["Output"]==maps[1]["Output"]==maps[2]["Output"]
    assert maps[0]["Input"]==maps[2]["Input"]
    assert maps[0]["Input"][0]==maps[1]["Input"][0]
    assert maps[0]["Output"][0][0]==maps[3]["Input"][0][0]==4
    print("VTA_LAYOUT_PASS retained_vertex_inputs=2 folded_vertex_inputs=1 live_vertex_inputs=2 fragment_inputs=1 supplied_location=3 registers=4")
def run(lines,ref,prior):
    assert prior["schema"]==1 and prior["run"]==47065756439 and prior["job"]==144112200517 and prior["commit"]=="a28196ebf8fd9f86b2ac4886f08a4a181870a913" and prior["hashes"]["vta"]=="b9ca658d8fd3051dac24eaa4a919622629839ff77aaee4064bc621674dac7ea3"
    assert set(prior["rows"])==set(VARIANTS)
    assert ref["run"]==47064207734 and ref["schema"]==1 and set(ref["rows"])==set(NAMES)
    def exact(s):assert lines.count(s)==1,s
    backend=[s for s in lines if s.startswith("VTA_BACKEND device=")]
    assert len(backend)==1 and re.search("SwiftShader",backend[0],re.I) and not re.search("llvmpipe|lavapipe",backend[0],re.I)
    exact("VTA_CAP color=RGBA32_UINT vertex=R16G16_UINT decoy=RGBA32_UINT stride=20 cb_range=80 registers=4 query=0 admitted=1")
    rows={}
    for s in lines:
        if s.startswith("VTA_ROW "):
            m=re.fullmatch(r"VTA_ROW variant=(\w+) mode=(\w+) i=(\d+) words=([0-9a-f]{32})",s)
            assert m
            variant,name,i,raw=m.groups()
            key=(variant,name,int(i));assert key not in rows
            rows[key]=tuple(int(raw[j:j+8],16) for j in range(0,32,8))
    assert len(rows)==3072
    controls=0;parity=0;live_changes=0
    for vi,variant in enumerate(VARIANTS):
        for m,name in enumerate(NAMES):
            route=ROUTES[m];delta=[16 if 1 in route[:2] else 0,12 if 1 in route[2:] else 0]
            exact(f"VTA_CASE variant={variant} name={name} routes={','.join(map(str,route))} pixels=64 visible=28 vertex_delta={delta[0]} fragment_delta={delta[1]} bad=0 guard_bad=0 input_bad=0 restored_bad=0")
            for i in range(64):
                covered=7*(2*(i%8)+1)+8*(2*(i//8)+1)<112
                base=reference(m,i)
                raw=ref["rows"][name][32*i:32*(i+1)]
                assert raw=="".join(f"{w:08x}" for w in base)
                expected=tuple(w+DECOYS[vi%2][k] if vi>=4 and covered and i%2==0 else w for k,w in enumerate(base))
                got=rows[variant,name,i]
                assert got==expected,(variant,name,i)
                assert prior["rows"][variant][name][32*i:32*(i+1)]=="".join(f"{w:08x}" for w in got),(variant,name,i,"backend parity")
                if vi<4:parity+=1
                if vi>=4:
                    controls+=1
                    if covered and i%2==0:
                        assert got!=base
                        if vi==5:
                            assert all(a-b==4000 for a,b in zip(got,rows["live_a",name,i]))
                            live_changes+=1
                    else:assert got==base
        exact(f"VTA_VARIANT_PASS variant={variant} cases=8 draws=8 pixels=512 exact_words=2048 vertex_pixels=128 fragment_pixels=96 restored=64 output_guard_bytes=256 cb_bytes=240 cb_tail_guards=96 descriptor_writes=32 registers=4")
    assert parity==2048 and controls==1024 and live_changes==128
    exact("VTA_PASS variants=6 draws=48 pixels=3072 exact_words=12288")
    print("VTA_ORACLE_PASS retained_folded_positions=2048 live_control_positions=1024 live_ab_changed=128 exact_words=12288")
    print("VTA_COMPARISON_PASS reference_run=47065756439 positions=3072 words=12288")
def verify_proof(ref_path,*paths):
    ref=json.loads(Path(ref_path).read_text())
    assert ref["run"]==47065756439 and ref["commit"]=="a28196ebf8fd9f86b2ac4886f08a4a181870a913" and ref["proof"]["controls"]==21
    assert len(paths)==7
    for p,marker in zip(paths[:2],["VTI_LAYOUT_PASS retained_extra=2 removed_extra=2 required_locations=4 unchanged_registers=4 unchanged_offsets=4","VTA_LAYOUT_PASS retained_vertex_inputs=2 folded_vertex_inputs=1 live_vertex_inputs=2 fragment_inputs=1 supplied_location=3 registers=4"]):
        assert Path(p).read_text().splitlines().count(marker)==1
    assert Path(paths[0]).read_text().splitlines().count("VTI_NEGATIVE_PASS host_only=1 retained_extra_rejected=1")==1
    for i,p in enumerate(paths[2:4]):
        records=[json.loads(s[len("VTI_FOLD_PASS "):]) for s in Path(p).read_text().splitlines() if s.startswith("VTI_FOLD_PASS ")]
        assert records==[ref["proof"]["folds"][i]]
    for p,marker in zip(paths[4:],["VTI_PRUNE_SELFTEST_PASS controls=9 accepted=3 rejected=6","VTI_TRACE_SELFTEST_PASS controls=3","VTI_FOLD_SELFTEST_PASS controls=9 accepted=2 rejected=7"]):
        assert Path(p).read_text().splitlines().count(marker)==1
    print("VTA_PROOF_PARITY_PASS folds=2 controls=21 reference_run=47065756439")
if __name__=="__main__":
    if sys.argv[1]=="layout":layout(sys.argv[2:])
    elif sys.argv[1]=="proof":verify_proof(*sys.argv[2:])
    else:run(Path(sys.argv[1]).read_text().splitlines(),json.loads(Path(sys.argv[3]).read_text()),json.loads(Path(sys.argv[2]).read_text()))
