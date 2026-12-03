#!/usr/bin/env python3
"""Authored 3-extra vertex input subset census. CPU only; no original shader."""
import json
from pathlib import Path
import vk_terrain_hlsl_private_promotion as p
import vk_terrain_hlsl_private_composite as c
import vk_terrain_hlsl_private_vector as v
from vk_terrain_hlsl_interface_probe_validate import interface,reflection,contract
OUT=Path("evidence/multi-extra")
LOCS=(3,5,6)
FIELDS=("unusedMesh","extra5","extra6")
# Each active field contributes only one distinct lane; its other three lanes
# are unused, but a live vector input still requires the complete location.
def authored(src,mask):
    s=p.authored(src,0,False)
    s=p.replace(s,"uint4 unusedMesh : TEXCOORD3; };",
        "uint4 unusedMesh : TEXCOORD3; [[vk::location(5)]] uint4 extra5 : TEXCOORD5; [[vk::location(6)]] uint4 extra6 : TEXCOORD6; };")
    terms=[]
    for i,field in enumerate(FIELDS):
        if mask&(1<<i):
            args=["0u"]*4
            args[i]="stagePrivate."+field+"."+("x","y","z")[i]
            terms.append("uint4("+",".join(args)+")")
    return p.replace(s,"o.payload=first+32u*second;","o.payload=first+32u*second"+("+"+"+".join(terms) if terms else "")+";")
def live_set(mask):
    assert 0<=mask<8
    return {loc for i,loc in enumerate(LOCS) if mask&(1<<i)}
def map_observation(text,mask,rawsig,rawout):
    # Exact existing reflection and interface remain the only map gate.
    # The stale observer is diagnostic only, never used to admit an interface.
    assert c.sig(reflection(text,0))==rawsig,"resource_drift"
    live=live_set(mask)
    try:
        maps=interface(text,0)
    except AssertionError as e:
        if str(e)!="location_not_entrypoint":raise
        stale=c.stale_location_census(text,0)
        assert stale,"missing_stale"
        eligible=all(row["location"] in set(LOCS)-live and row["storage"]=="Input"
                     and row["nonmetadata_uses"]=={} for row in stale)
        assert len({x["location"] for x in stale})==len(stale),"duplicate_stale"
        return {"status":"rejected_location_not_entrypoint","stale":stale,"eligible_unused_stale":eligible,
                "strict_interface":False,"exact_live_subset":False,"retained":None}
    assert maps["Output"]==rawout and maps["Input"].get(0)==(2,False),"required_map_drift"
    retained=set(maps["Input"])-{0}
    assert retained<=set(LOCS) and live<=retained,"extra_or_missing_live"
    assert all(maps["Input"][k]==(4,False) for k in retained),"type_or_flat_drift"
    strict=not retained
    if strict:
        # Original single-stage strict gate, unchanged.
        contract(text,0,False)
    return {"status":"strict" if strict else "supplied_subset" if retained==live else "over_retained",
            "retained":sorted(retained),"stale":[],"eligible_unused_stale":False,
            "strict_interface":strict,"exact_live_subset":retained==live}
def check(binary,mask,rawsig,rawout):
    p.cmd("spirv-val","--target-env","vulkan1.1",str(binary))
    asm=Path(str(binary)+".asm")
    p.cmd("spirv-dis",str(binary),"-o",str(asm))
    text=asm.read_text()
    result=map_observation(text,mask,rawsig,rawout)
    result["sha256"]=p.digest(binary)
    result["loads"]={str(k):p.census(text,k)["extra_loads"] for k in LOCS}
    return result
def selftest(src):
    assert [len(live_set(i)) for i in range(8)]==[0,1,1,2,1,2,2,3]
    for mask in range(8):
        s=authored(src,mask)
        assert all(s.count("stagePrivate."+field+".")==int(bool(mask&(1<<i))) for i,field in enumerate(FIELDS))
        assert all(s.count("vk::location("+str(loc)+")")==1 for loc in LOCS)
    print("VPM_SELFTEST_PASS masks=8 locations=3 lane_assignments=24",flush=True)
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    src=Path("qa/vk_terrain_hlsl_interface_probe.hlsl")
    assert p.digest(src)==p.BASE_SHA
    selftest(src.read_text())
    helptext=p.subprocess.run(["spirv-opt","--help"],capture_output=True,text=True,check=True,timeout=30).stdout
    assert all(f.split("=")[0] in helptext for f in (*p.FLAGS,"--private-to-local",*v.VECTOR_FLAGS,*v.CLEAN_FLAGS))
    results=[]
    for mask in range(8):
        prefix=OUT/("mask"+str(mask))
        hlsl=Path(str(prefix)+".hlsl")
        hlsl.write_text(authored(src.read_text(),mask))
        raw=Path(str(prefix)+"-raw.spv")
        p.cmd("glslangValidator","-D","-V","--target-env","vulkan1.1","-Od","-S","vert","-e","main","-DRAFT_VERTEX=1","-o",str(raw),str(hlsl))
        p.cmd("spirv-val","--target-env","vulkan1.1",str(raw))
        rawasm=Path(str(raw)+".asm")
        p.cmd("spirv-dis",str(raw),"-o",str(rawasm))
        rawtext=rawasm.read_text()
        rawmap=interface(rawtext,0)
        rawsig=c.sig(reflection(rawtext,0))
        assert rawmap["Input"]=={0:(2,False),3:(4,False),5:(4,False),6:(4,False)}
        assert set(rawmap["Output"])=={0} and rawmap["Output"][0][0]==4
        assert all(p.census(rawtext,k)["extra_loads"]==1 for k in LOCS)
        assert p.census(rawtext,3)["stores"].get("Private",0)>0
        promoted=Path(str(prefix)+"-private.spv")
        p.cmd("spirv-opt","--target-env=vulkan1.1",p.FLAGS[0],"--private-to-local",*p.FLAGS[1:],str(raw),"-o",str(promoted))
        prom=check(promoted,mask,rawsig,rawmap["Output"])
        assert prom["retained"] is not None,"promotion_map_rejected"
        pin=p.digest(promoted)
        print("VPM_PROMOTED "+json.dumps({"mask":mask,"live":sorted(live_set(mask)),"raw_sha256":p.digest(raw),"promoted":prom},sort_keys=True),flush=True)
        for use_vector,flags in ((False,v.NO_VECTOR_FLAGS),(True,v.VECTOR_FLAGS)):
            label="with_vector" if use_vector else "without_vector"
            first=Path(str(prefix)+"-"+label+".spv")
            p.cmd("spirv-opt","--target-env=vulkan1.1",*flags,str(promoted),"-o",str(first))
            f=check(first,mask,rawsig,rawmap["Output"])
            second={"status":"not_eligible"}
            # Official dead-variable cleanup only when all observed stale
            # locations are known dead Inputs with zero nonmetadata uses.
            # Also exercise the all-live mask with no stale locations.
            if f["eligible_unused_stale"] or mask==7 and f["retained"]==list(LOCS):
                dst=Path(str(prefix)+"-"+label+"-dead-variables.spv")
                p.cmd("spirv-opt","--target-env=vulkan1.1",*v.CLEAN_FLAGS,str(first),"-o",str(dst))
                second=check(dst,mask,rawsig,rawmap["Output"])
            assert p.digest(promoted)==pin,"promoted_mutation"
            terminal=second if second["status"]!="not_eligible" else f
            result={"mask":mask,"live":sorted(live_set(mask)),"vector_dce":use_vector,
                    "promoted_sha256":pin,"first":f,"second":second,
                    "exact_live_subset":terminal["exact_live_subset"],
                    "strict_interface":terminal["strict_interface"]}
            # No strict admission for any mixed or all-live input mask.
            assert not result["strict_interface"] or mask==0
            print("VPM_RESULT "+json.dumps(result,sort_keys=True),flush=True)
            results.append(result)
    assert len(results)==16
    counts={}
    for flag in (False,True):
        group=[r for r in results if r["vector_dce"]==flag]
        assert {r["mask"] for r in group}==set(range(8))
        counts["with_vector" if flag else "without_vector"]={
            "trials":len(group),"exact_live_subsets":sum(r["exact_live_subset"] for r in group),
            "strict_all_dead":sum(r["strict_interface"] for r in group),
            "first_stale_rejected":sum(r["first"]["status"]=="rejected_location_not_entrypoint" for r in group)}
    (OUT/"report.json").write_text(json.dumps({"schema":1,"authored":True,"cpu_only":True,"guest_executed":False,"game":False,"semantic_equivalence":False,"results":results,"counts":counts},indent=2,sort_keys=True)+"\n")
    print("VPM_CENSUS_PASS "+json.dumps(counts,sort_keys=True),flush=True)
if __name__=="__main__":main()
