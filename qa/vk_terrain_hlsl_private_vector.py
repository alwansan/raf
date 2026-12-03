#!/usr/bin/env python3
"""Source-free authored vector cleanup factorial; CPU-only, fail closed."""
import json
from pathlib import Path
import vk_terrain_hlsl_private_composite as c
import vk_terrain_hlsl_private_promotion as p
from vk_terrain_hlsl_interface_probe_validate import contract
REF=Path("qa/evidence/terrain_hlsl_private_composite_47080031457.json")
# Match the GT published pass sequence only; never fetch original shaders.
VECTOR_FLAGS=("--preserve-bindings","--simplify-instructions","--vector-dce","--eliminate-dead-inserts","--eliminate-dead-code-aggressive","--remove-unused-interface-variables")
NO_VECTOR_FLAGS=tuple(f for f in VECTOR_FLAGS if f!="--vector-dce")
CLEAN_FLAGS=("--preserve-bindings","--eliminate-dead-variables","--eliminate-dead-code-aggressive","--remove-unused-interface-variables")
def checked_output(binary,stage,rawsig,rawmap):
    # Explicit split validator argument; no candidate accepted without validation.
    p.cmd("spirv-val","--target-env","vulkan1.1",str(binary))
    asm=Path(str(binary)+".asm")
    p.cmd("spirv-dis",str(binary),"-o",str(asm))
    return c.official_observation(asm.read_text(),stage,rawsig,rawmap,binary)
def main():
    # Exact reproduction of already successful, authored comparison.
    c.main()
    ref=json.loads(REF.read_text())
    assert (ref["schema"],ref["run"],ref["job"],ref["commit"])==(1,47080031457,144161240343,"dcc9a27cd8f8fe1092573fc56359cc3ac01d65d1")
    current=json.loads((p.OUT/"post-private-composite.json").read_text())
    assert current["results"]==ref["results"] and current["counts"]==ref["counts"]
    print("VPV_REFERENCE_PASS exact_cpu_results=4 prior_binaries=12",flush=True)
    helptext=p.subprocess.run(["spirv-opt","--help"],capture_output=True,text=True,check=True,timeout=30).stdout
    assert all(f in helptext for f in (*VECTOR_FLAGS,*CLEAN_FLAGS))
    results=[]
    for stage,name in enumerate(("vert","frag")):
        for mode in ("dead","live"):
            old=next(r for r in ref["results"] if r["stage"]==name and r["mode"]==mode)
            prefix=p.OUT/(name+"-"+mode)
            source=Path(str(prefix)+"-private.spv")
            assert p.digest(source)==old["promoted_sha256"]
            rawasm=Path(str(source)+".asm")
            r,m=contract(rawasm.read_text(),stage,True)
            rawsig,rawmap=c.sig(r),m["Output"]
            expected_stale=[{"location":(3,4)[stage],"storage":"Input","nonmetadata_uses":{}}]
            for use_vector,flags in ((False,NO_VECTOR_FLAGS),(True,VECTOR_FLAGS)):
                label="with_vector" if use_vector else "without_vector"
                binary=Path(str(prefix)+"-"+label+".spv")
                # Both trials start from the identical pinned promoted shader.
                p.cmd("spirv-opt","--target-env=vulkan1.1",*flags,str(source),"-o",str(binary))
                first=checked_output(binary,stage,rawsig,rawmap)
                eligible=first["stale_locations"]==expected_stale
                if mode=="live":
                    assert first["status"]=="retained","live_not_retained"
                second={"status":"not_eligible"}
                if eligible or mode=="live":
                    cleaned=Path(str(prefix)+"-"+label+"-dead-variables.spv")
                    p.cmd("spirv-opt","--target-env=vulkan1.1",*CLEAN_FLAGS,str(binary),"-o",str(cleaned))
                    second=checked_output(cleaned,stage,rawsig,rawmap)
                    if mode=="live":assert second["status"]=="retained","cleanup_removed_live"
                assert p.digest(source)==old["promoted_sha256"],"source_changed"
                result={"stage":name,"mode":mode,"vector_dce":use_vector,"source_sha256":p.digest(source),
                        "first":first,"second":second,"eligible_unused_stale":eligible,
                        "first_equal_prior_official":first["sha256"]==old["official"]["sha256"],
                        "second_equal_prior_official":second.get("sha256")==old["official_dead_variables"]["sha256"]}
                results.append(result)
                print("VPV_RESULT "+json.dumps(result,sort_keys=True),flush=True)
    assert len(results)==8
    assert all(r["first"]["status"]=="retained" and r["second"]["status"]=="retained" for r in results if r["mode"]=="live")
    counts={}
    for flag in (False,True):
        rr=[r for r in results if r["vector_dce"]==flag]
        counts["with_vector" if flag else "without_vector"]={
            "trials":len(rr),"first_strict_dead":sum(r["mode"]=="dead" and r["first"]["strict_interface"] for r in rr),
            "stale_rejected":sum(r["first"]["status"]=="rejected_location_not_entrypoint" for r in rr),
            "second_strict_dead":sum(r["mode"]=="dead" and r["second"].get("strict_interface",False) for r in rr),
            "live_retained":sum(r["mode"]=="live" and r["first"]["status"]=="retained" and r["second"]["status"]=="retained" for r in rr)}
    (p.OUT/"vector-factorial.json").write_text(json.dumps({"schema":1,"authored":True,"cpu_only":True,"game":False,"guest_executed":False,"semantic_equivalence":False,"results":results,"counts":counts},indent=2,sort_keys=True)+"\n")
    print("VPV_CENSUS_PASS "+json.dumps(counts,sort_keys=True),flush=True)
if __name__=="__main__":main()
