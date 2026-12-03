#!/usr/bin/env python3
"""Authored aggregate Private-storage optimizer probe, CPU only. No game assets."""
import hashlib,json,re,subprocess,sys
from collections import Counter
from pathlib import Path
from vk_terrain_hlsl_interface_probe_validate import contract,interface,expected,asm_ids
FLAGS=("--preserve-bindings","--inline-entry-points-exhaustive","--scalar-replacement=100","--convert-local-access-chains","--eliminate-local-single-block","--eliminate-local-single-store","--ssa-rewrite","--eliminate-dead-inserts","--eliminate-dead-code-aggressive","--remove-unused-interface-variables")
BASE_SHA="2a8f71a9f5271108db7166b706a487420e371a9d8a7b524380a6e89152a158ef"
OUT=Path("evidence/private-promotion")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cmd(*args):
    subprocess.run(args,check=True,timeout=90)
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def authored(s,stage,live):
    if stage==0:
        s=replace(s,"Varyings main(VertexIn input) {","static VertexIn stagePrivate;\nVaryings main(VertexIn input) {\n    stagePrivate=input;")
        s=replace(s,"o.position=float4(float2(input.grid)*0.25-1.0,0.25,1.0);","o.position=float4(float2(stagePrivate.grid)*0.25-1.0,0.25,1.0);")
        if live:s=replace(s,"o.payload=first+32u*second;","o.payload=first+32u*second+stagePrivate.unusedMesh;")
    else:
        s=replace(s,"uint4 main(FragmentIn input) : SV_Target0 {","static FragmentIn stagePrivate;\nuint4 main(FragmentIn input) : SV_Target0 {\n    stagePrivate=input;")
        s=replace(s,"return ((uint(input.position.x)%2u)==0u)?input.payload:first+32u*second;","return ((uint(stagePrivate.position.x)%2u)==0u)?stagePrivate.payload:first+32u*second"+("+stagePrivate.unusedFragment" if live else "")+";")
    return s
def instructions(s):
    result=[]
    for line in s.splitlines():
        line=line.strip()
        if not line or line.startswith(";"):continue
        m=re.match(r"(?:(%[A-Za-z0-9_]+) = )?(Op[A-Za-z0-9_]+)(?: (.*))?$",line)
        if m:
            rid,op,args=m.groups()
            result.append((rid,op,asm_ids(args or ""),args or ""))
    return result
def storage_root(defs,p):
    seen=set()
    while p not in seen and len(seen)<64:
        seen.add(p)
        _,op,ids,raw=defs.get(p,(None,"",[],""))
        if op=="OpVariable":
            m=re.fullmatch(r"%[A-Za-z0-9_]+ ([A-Za-z]+)(?: %[A-Za-z0-9_]+)?",raw)
            return m.group(1) if m else "unknown"
        if op in ("OpAccessChain","OpInBoundsAccessChain","OpPtrAccessChain","OpInBoundsPtrAccessChain","OpCopyObject") and len(ids)>=2:p=ids[1]
        else:break
    return "unknown"
def census(s,loc):
    inst=instructions(s);defs={i[0]:i for i in inst if i[0]}
    stores=Counter(storage_root(defs,i[2][0]) if len(i[2])>=2 else "unknown" for i in inst if i[1]=="OpStore")
    variables=Counter(i[3].split()[1] for i in inst if i[1]=="OpVariable" and len(i[3].split())>=2)
    found=re.findall(r"^\s*OpDecorate (%[A-Za-z0-9_]+) Location "+str(loc)+r"\s*$",s,re.M)
    assert len(found)<=1
    if not found:return {"extra_loads":0,"composite_store_roots":{},"other_boundaries":{},"stores":dict(stores),"variables":dict(variables),"bounded":False}
    var=found[0];loads=[i[0] for i in inst if i[1]=="OpLoad" and len(i[2])>=2 and i[2][1]==var]
    assert all(loads)
    todo=list(loads);seen=set();roots=Counter();other=Counter();edges=0;bounded=False
    while todo:
        v=todo.pop()
        if v in seen:continue
        if len(seen)>=64 or edges>=256:bounded=True;break
        seen.add(v)
        for rid,op,ids,raw in inst:
            if v not in ids:continue
            if op in ("OpName","OpDecorate"):continue
            edges+=1
            if edges>256:bounded=True;break
            if op in ("OpCompositeConstruct","OpCompositeExtract","OpCompositeInsert","OpCopyObject") and rid:
                todo.append(rid)
            elif op=="OpStore" and len(ids)>=2 and ids[1]==v:
                roots[storage_root(defs,ids[0])]+=1
            else:other[op]+=1
        if bounded:break
    return {"extra_loads":len(loads),"composite_store_roots":dict(roots),"other_boundaries":dict(other),"stores":dict(stores),"variables":dict(variables),"bounded":bounded}
def selftest():
    sample='''OpDecorate %extra Location 3
%p = OpVariable %ptr Private
%q = OpAccessChain %ptr %p %index
%f = OpVariable %ptr Function
%extra = OpVariable %in Input
%v = OpLoad %vec %extra
%c = OpCompositeConstruct %struct %v %a
%d = OpCompositeExtract %vec %c 0
OpStore %q %d
OpStore %f %d
'''
    r=census(sample,3)
    assert r["extra_loads"]==1 and r["composite_store_roots"]=={"Private":1,"Function":1} and not r["bounded"]
    r=census(sample.replace("OpStore %q %d","OpStore %missing %d"),3)
    assert r["composite_store_roots"]=={"unknown":1,"Function":1}
    r=census(sample.replace("OpStore %q %d","%k = OpIAdd %vec %d %a"),3)
    assert r["other_boundaries"]=={"OpIAdd":1}
    assert census(sample,4)["extra_loads"]==0
    print("VPP_SELFTEST_PASS controls=4")
def main():
    selftest()
    OUT.mkdir(parents=True,exist_ok=True)
    src=Path("qa/vk_terrain_hlsl_interface_probe.hlsl")
    assert digest(src)==BASE_SHA
    helptext=subprocess.run(["spirv-opt","--help"],check=True,capture_output=True,text=True,timeout=30).stdout
    assert all(f.split("=")[0] in helptext for f in (*FLAGS,"--private-to-local"))
    report=[]
    for stage,name in enumerate(("vert","frag")):
        macro=("RAFT_VERTEX","RAFT_FRAGMENT")[stage]
        for live in (False,True):
            mode="live" if live else "dead"
            prefix=OUT/(name+"-"+mode)
            hlsl=Path(str(prefix)+".hlsl")
            hlsl.write_text(authored(src.read_text(),stage,live))
            raw=Path(str(prefix)+"-raw.spv")
            cmd("glslangValidator","-D","-V","--target-env","vulkan1.1","-Od","-S",name,"-e","main","-D"+macro+"=1","-o",str(raw),str(hlsl))
            observation={};signature=None;output_map=None
            for version in ("raw","baseline","private"):
                binary=raw if version=="raw" else Path(str(prefix)+"-"+version+".spv")
                if version!="raw":
                    flags=FLAGS if version=="baseline" else (FLAGS[0],"--private-to-local",*FLAGS[1:])
                    cmd("spirv-opt","--target-env=vulkan1.1",*flags,str(raw),"-o",str(binary))
                cmd("spirv-val","--target-env","vulkan1.1",str(binary))
                asm=Path(str(binary)+".asm")
                cmd("spirv-dis",str(binary),"-o",str(asm))
                text=asm.read_text()
                maps=interface(text,stage)
                has_extra=maps["Input"]==expected(stage,True)
                assert has_extra or maps["Input"]==expected(stage,False),"input_drift"
                r,m=contract(text,stage,has_extra)
                sig=[(n,b,o) for n,_,b,o in r]
                if version=="raw":
                    assert has_extra
                    signature=sig;output_map=m["Output"]
                else:
                    assert signature==sig and output_map==m["Output"],"resource_output_drift"
                info=census(text,(3,4)[stage])
                if version=="raw":
                    assert info["stores"].get("Private",0)>0,"no_private_store"
                if live:assert has_extra,"live_input_removed"
                observation[version]={"extra_retained":has_extra,"strict_interface":not has_extra,"sha256":digest(binary),"census":info}
                print("VPP_OBSERVATION "+json.dumps({"stage":name,"mode":mode,"version":version,**observation[version]},sort_keys=True),flush=True)
            b,p=(observation[k]["extra_retained"] for k in ("baseline","private"))
            assert live or b or not p,"strict_regression"
            state="LIVE_RETAINED" if live else "BOTH_STRICT" if not b and not p else "PRIVATE_ONLY_STRICT" if b and not p else "BOTH_BLOCKED"
            record={"stage":name,"mode":mode,"outcome":state,"source_sha256":digest(hlsl),"observations":observation}
            report.append(record)
            print("VPP_OUTCOME "+json.dumps({"stage":name,"mode":mode,"outcome":state},sort_keys=True),flush=True)
    assert len(report)==4
    result={"schema":1,"authored":True,"cpu_only":True,"game":False,"semantic_equivalence":False,"guest_executed":False,"flags":list(FLAGS),"private_flag":"--private-to-local","records":report}
    (OUT/"report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("VPP_CENSUS_PASS trials=4 observations=12 live_controls=2 guest=false game=false")
if __name__=="__main__":main()
