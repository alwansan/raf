#!/usr/bin/env python3
"""Authored post-Private composite cleanup comparison; no original assets or guest."""
import json,sys
from pathlib import Path
import vk_terrain_hlsl_private_promotion as p
from vk_terrain_hlsl_interface_probe_validate import (
    contract,expected,interface,fold_composite,prune_dead_input,fold_selftest,selftest
)
OUT=p.OUT
REF=Path("qa/evidence/terrain_hlsl_private_47076873972.json")
FLAGS=("--preserve-bindings","--simplify-instructions","--eliminate-dead-code-aggressive","--remove-unused-interface-variables")
def sig(records):
    return [(n,b,o) for n,_,b,o in records]
def load_reference():
    j=json.loads(REF.read_text())
    assert j["schema"]==1 and j["run"]==47076873972 and j["job"]==144150285238
    assert j["commit"]=="4087b7df07040a9e77ecfd4023fd884cff0e9ac9"
    rows=j["observations"]
    assert len(rows)==12
    result={}
    for r in rows:
        k=(r["stage"],r["mode"],r["version"])
        assert k not in result and r["extra_retained"] and not r["strict_interface"]
        result[k]=r
    assert set(result)=={(s,m,v) for s in ("vert","frag") for m in ("dead","live") for v in ("raw","baseline","private")}
    return result
def candidate_layout(text,stage,rawsig,rawmap):
    maps=interface(text,stage)
    has_extra=maps["Input"]==expected(stage,True)
    assert has_extra or maps["Input"]==expected(stage,False),"input_drift"
    records,m=contract(text,stage,has_extra)
    assert sig(records)==rawsig and m["Output"]==rawmap,"layout_drift"
    return has_extra
def proof_trial(text,stage):
    # Reuse the existing exact typed proof and zero-use removal guard unchanged.
    # Reject a nonmatching shape; never weaken the old proof to accept it.
    try:
        out,fold=fold_composite(text,(3,4)[stage])
        clean,removed=prune_dead_input(out,("Vertex","Fragment")[stage],(3,4)[stage])
        assert removed["dead_loads"]==1,"dead_load_count"
        return clean,{"fold":fold,"zero_use_guard":removed}
    except (AssertionError,KeyError,ValueError,IndexError) as exc:
        return None,{"rejection":type(exc).__name__,"reason":str(exc)[:160]}
def main():
    ref=load_reference()
    # Reproduce all twelve exact binary identities before attempting anything new.
    p.main()
    prior=json.loads((OUT/"report.json").read_text())
    assert len(prior["records"])==4
    for trial in prior["records"]:
        for ver,record in trial["observations"].items():
            r=ref[(trial["stage"],trial["mode"],ver)]
            assert all(record[k]==r[k] for k in ("sha256","extra_retained","strict_interface","census")),"reference_drift"
    print("VPC_REFERENCE_PASS exact_binaries=12 observations=12 reference_run=47076873972",flush=True)
    selftest()
    fold_selftest()
    helptext=p.subprocess.run(["spirv-opt","--help"],check=True,capture_output=True,text=True,timeout=30).stdout
    assert all(f in helptext for f in FLAGS)
    results=[]
    for stage,name in enumerate(("vert","frag")):
        for mode in ("dead","live"):
            prefix=OUT/(name+"-"+mode)
            binary=Path(str(prefix)+"-private.spv")
            asm=Path(str(binary)+".asm")
            assert p.digest(binary)==ref[(name,mode,"private")]["sha256"]
            text=asm.read_text()
            records,m=contract(text,stage,True)
            rawsig,rawmap=sig(records),m["Output"]
            # New official optimizer sequence runs on the exact promoted binary.
            official=Path(str(prefix)+"-simplified.spv")
            p.cmd("spirv-opt","--target-env=vulkan1.1",*FLAGS,str(binary),"-o",str(official))
            p.cmd("spirv-val","--target-env","vulkan1.1",str(official))
            official_asm=Path(str(official)+".asm")
            p.cmd("spirv-dis",str(official),"-o",str(official_asm))
            official_text=official_asm.read_text()
            retained=candidate_layout(official_text,stage,rawsig,rawmap)
            if mode=="live":assert retained,"official_removed_live"
            # Separate exact proof counterfactual on the same promoted input, not
            # on the simplified output. Live controls must reject the proof.
            clean,proof=proof_trial(text,stage)
            if mode=="live":assert clean is None,"proof_admitted_live"
            proof_result={"accepted":clean is not None,**proof}
            if clean is not None:
                assert mode=="dead"
                assert not candidate_layout(clean,stage,rawsig,rawmap)
                dst=Path(str(prefix)+"-proof.spvasm")
                dst.write_text(clean)
                folded=Path(str(prefix)+"-proof.spv")
                p.cmd("spirv-as","--target-env","vulkan1.1",str(dst),"-o",str(folded))
                p.cmd("spirv-val","--target-env","vulkan1.1",str(folded))
                folded_asm=Path(str(folded)+".asm")
                p.cmd("spirv-dis",str(folded),"-o",str(folded_asm))
                assert not candidate_layout(folded_asm.read_text(),stage,rawsig,rawmap)
                proof_result["sha256"]=p.digest(folded)
            result={"stage":name,"mode":mode,"promoted_sha256":p.digest(binary),
                    "official":{"extra_retained":retained,"strict_interface":not retained,"sha256":p.digest(official),"census":p.census(official_text,(3,4)[stage])},
                    "proof":proof_result}
            results.append(result)
            print("VPC_RESULT "+json.dumps(result,sort_keys=True),flush=True)
    assert len(results)==4
    assert all(r["official"]["extra_retained"] and not r["proof"]["accepted"] for r in results if r["mode"]=="live")
    counts={"official_dead_strict":sum(r["mode"]=="dead" and r["official"]["strict_interface"] for r in results),
            "proof_dead_strict":sum(r["mode"]=="dead" and r["proof"]["accepted"] for r in results),
            "live_controls_retained":2,"guest_executed":False}
    (OUT/"post-private-composite.json").write_text(json.dumps({"schema":1,"authored":True,"cpu_only":True,"semantic_equivalence":False,"game":False,"results":results,"counts":counts},indent=2,sort_keys=True)+"\n")
    print("VPC_CENSUS_PASS "+json.dumps(counts,sort_keys=True),flush=True)
if __name__=="__main__":main()
