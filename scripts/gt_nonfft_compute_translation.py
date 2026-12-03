"""Bounded non-FFT compute translation from exact class72 objects; private outputs only."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify,program_blob,classify_object,CLASSES,GROUPS
from scripts.gt_zip2_payloads import fingerprint
from scripts.probe_directx_shader_bridge import inspect
from scripts.run_original_dxbc_translation_probe import version_tokens

MAX_MODULE=8*1024*1024
KINDS=("ubos","ssbos","images","textures","separate_images","separate_samplers",
       "subpass_inputs","push_constants","acceleration_structures","atomic_counters")
PHASES=("unsupported_dxbc_stage","translation_failed","direct_invalid","direct_workgroup_mismatch",
        "direct_reflection_failed","cross_compile_failed","roundtrip_compile_failed",
        "roundtrip_invalid","roundtrip_workgroup_mismatch","roundtrip_reflection_failed",
        "roundtrip_resource_drift","structural_match")

def exact_program(k):
    c,g,d=classify(k)
    if c!=CLASSES[0] or g!=GROUPS[0] or d is None:raise ValueError("prior_entry_gate")
    vals=k["variantMap"][0][1].values()
    blobs=[b for v in vals if (b:=program_blob(v)) is not None]
    groups=[list(v) for v in vals if isinstance(v,(tuple,list)) and len(v)==3 and
            all(type(x) is int and 1<=x<=1024 for x in v) and math.prod(v)<=1024]
    if len(blobs)!=1 or len(groups)!=1 or (hashlib.sha256(blobs[0]).hexdigest(),len(blobs[0]))!=d:
        raise ValueError("prior_entry_identity")
    return blobs[0],groups[0]

def command(args,timeout=35):
    try:
        p=subprocess.run(args,capture_output=True,timeout=timeout,check=False)
        return p.returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False

def module(path):
    if not path.is_file() or path.is_symlink() or not 20<=path.stat().st_size<=MAX_MODULE:
        raise ValueError("module_bound")
    p=inspect(path.read_bytes())
    if p["container"]!="SPIR-V":raise ValueError("module_kind")
    return p

def is_compute(p,group):
    return p["entrypoint_execution_models"]=={5:1} and p["declared_local_workgroup_sizes"]==[group]

def reflection_schema(p):
    if not isinstance(p,dict):raise ValueError("reflection_root")
    # Compare resource class and descriptor binding/array dimensions, not private names or type bodies.
    result={}
    for kind in KINDS:
        rows=p.get(kind,[])
        if not isinstance(rows,list) or len(rows)>128:raise ValueError("reflection_rows")
        group=[]
        for row in rows:
            if not isinstance(row,dict):raise ValueError("reflection_item")
            s,b=row.get("set"),row.get("binding")
            if kind=="push_constants":
                if s is not None or b is not None:raise ValueError("push_binding")
            elif any(type(n) is not int or not 0<=n<=65535 for n in (s,b)):
                raise ValueError("descriptor_binding")
            arr=row.get("array",[])
            literal=row.get("array_size_is_literal",[])
            if not isinstance(arr,list) or len(arr)>8 or any(type(n) is not int or not 0<=n<=2**31-1 for n in arr):
                raise ValueError("descriptor_array")
            if not isinstance(literal,list) or len(literal)!=len(arr) or any(type(x) is not bool for x in literal):
                raise ValueError("descriptor_array_literal")
            if not all(literal):raise ValueError("nonliteral_descriptor_array")
            group.append((s,b,tuple(arr)))
        result[kind]=Counter(group)
    return result

def reflect(path):
    p=subprocess.run(["spirv-cross",str(path),"--reflect"],capture_output=True,timeout=25,check=False)
    if p.returncode or not 0<len(p.stdout)<=512*1024:raise ValueError("reflection_bound")
    return reflection_schema(json.loads(p.stdout))

def chain(raw,group,temp,run=command,read_module=module,read_reflection=reflect):
    if version_tokens(raw)!=[{"shader_stage_code":5,"shader_model":[5,0]}]:
        return PHASES[0]
    dxbc=temp/"original.dxbc";direct=temp/"direct.spv";hlsl=temp/"converted.comp.hlsl";rt=temp/"roundtrip.spv"
    dxbc.write_bytes(raw)
    if not run(["vkd3d-compiler","-x","dxbc-tpf","-b","spirv-binary","-o",str(direct),str(dxbc)]):
        return PHASES[1]
    if not run(["spirv-val","--target-env","vulkan1.1",str(direct)]):return PHASES[2]
    try:
        p=read_module(direct)
    except (OSError,ValueError):return PHASES[2]
    if not is_compute(p,group):return PHASES[3]
    try:
        a=read_reflection(direct)
    except (OSError,ValueError,subprocess.TimeoutExpired):return PHASES[4]
    if not run(["spirv-cross",str(direct),"--hlsl","--shader-model","50","--output",str(hlsl)]):
        return PHASES[5]
    if not hlsl.is_file() or hlsl.is_symlink() or not 0<hlsl.stat().st_size<=1024*1024:
        return PHASES[5]
    if not run(["glslangValidator","-V","-D","-S","comp","-e","main","-o",str(rt),str(hlsl)]):
        return PHASES[6]
    if not run(["spirv-val","--target-env","vulkan1.1",str(rt)]):return PHASES[7]
    try:
        p=read_module(rt)
    except (OSError,ValueError):return PHASES[7]
    if not is_compute(p,group):return PHASES[8]
    try:
        b=read_reflection(rt)
    except (OSError,ValueError,subprocess.TimeoutExpired):return PHASES[9]
    return PHASES[11] if a==b else PHASES[10]

def census(root,scratch):
    import UnityPy
    seen=set();counts=Counter();n=0;objects=0
    if set(p.name for p in root.iterdir())!=set(OWNERS):raise ValueError("owner_population")
    for owner,pin in OWNERS.items():
        if fingerprint(root/owner)!=pin:raise ValueError("owner_digest")
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id))
            if key not in PINS or key in seen:raise ValueError("object_population")
            digest,num=PINS[key];raw=obj.get_raw_data()
            if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("object_digest")
            tree=obj.read_typetree();ks=entries(tree,num);seen.add(key)
            if key==FFT:continue
            previous=classify_object(tree,raw,num)
            if (previous["joined"],previous["typed"],previous["raw_executable"],previous["typed_unmatched"],previous["raw_unmatched"])!=(num,num,num,0,0):
                raise ValueError("prior_multiset_gate")
            objects+=1
            for k in ks:
                binary,group=exact_program(k)
                with tempfile.TemporaryDirectory(prefix="compute-private-",dir=scratch) as d:
                    counts[chain(binary,group,Path(d))]+=1
                n+=1
        del env
    if seen!=set(PINS) or objects!=8 or n!=22 or sum(counts.values())!=22:raise ValueError("population")
    for owner,pin in OWNERS.items():
        if fingerprint(root/owner)!=pin:raise ValueError("owner_rehash")
    return {"status":"COMPLETE_NONFFT_COMPUTE_TRANSLATION_DIAGNOSTIC","objects":objects,"entries":n,
            "source_owners":3,"source_bytes":sum(x[0] for x in OWNERS.values()),
            "historical_object_sha_verified":9,"fft_entries_not_replayed":20,
            "phase_counts":[counts[k] for k in PHASES],
            "translated_direct":sum(counts[k] for k in PHASES[2:]),
            "direct_vulkan_validation_and_parse_passed":sum(counts[k] for k in PHASES[3:]),
            "direct_workgroup_matched":sum(counts[k] for k in PHASES[4:]),
            "hlsl_generated":sum(counts[k] for k in PHASES[6:]),
            "roundtrip_vulkan_validation_and_parse_passed":sum(counts[k] for k in PHASES[8:]),
            "roundtrip_workgroup_matched":sum(counts[k] for k in PHASES[9:]),
            "structural_descriptor_match":counts[PHASES[11]],
            "source_rehash_verified":True,"same_export_guid_verified":False,"semantic_or_numeric_parity":False,
            "kernel6_restored":False,"production":False,"unity":False,"device":False,"XAPK":False}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("scratch",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        if a.output.exists() or a.output.is_relative_to(a.root) or a.scratch.is_relative_to(a.root):
            raise ValueError("output_scope")
        result=census(a.root,a.scratch)
        text=json.dumps(result,sort_keys=True)
        if len(text)>4096:raise ValueError("report_bound")
        a.output.write_text(text+"\n");print("GT_NONFFT_TRANSLATION "+text)
    except Exception:
        print("GT_NONFFT_TRANSLATION_INCONCLUSIVE");raise SystemExit(2)
