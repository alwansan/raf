"""Try the default compiler with semantic-only syntax after its measured error.
Only known matching Vulkan-location attributes are removed. A diagnostic
candidate must preserve both independent SPIR-V modules exactly, either
directly or after an explicitly verified interface-location-only remap.
Remapped modules are never used as the actual Unity candidate or admitted
as a recovered shader. Actual Unity IO remains an independent strict gate.
"""
import json,re,struct
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_compiler_switch as prior
from tools.white_mesh_batch import wm01_direct_multi_unity_stage_guard as guard
from scripts.gt_original_921_shaderlab import unity_varying_semantics

BAD=(2,6)

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47442919430.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47442919430 and a["job"]==145425022894 and a["head"]=="7e0fe48cee186b2a6dd21d3a599f16b447a66c0a" and a["conclusion"]=="success" and a["authored_controls"]==132 and a["artifact"]["id"]==15897913309
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_compiler_switch_staged"] is True
        and s["multi_unity_compiler_switch_default_passes"]==[2,6] and s["multi_unity_compiler_switch_explicit_dxc_passes"]==[0,1,3,4,5]
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["full_sample_bundle_built"] is False and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2 and q["isolation_interstage_compatible"]==5
        and q["multi_unity_compiler_switch_default_passes"]==[2,6] and q["multi_unity_compiler_switch_actual_backend_verified"] is False and q["full_compiler_diagnostics"]["compiler_errors"]==2
        and all(q[k] is False for k in ("multi_unity_compiler_switch_production_authorized","game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered")),"multi_unity_semantic_default_history")
    for i in BAD:
        v=q["isolation_per_pass"][i];d=v["compiler_detail"]["detail_records"]
        direct.need(v["ordinal"]==i and v["compiler_failure_observed"] is True and len(d)==1 and d[0]["validator_diagnostic_class"]=="other" and "syntax error" in d[0]["phrases"] and "unexpected token" in d[0]["phrases"],"multi_unity_semantic_default_history")

def interfaces(reflection):
    out={}
    for side in ("inputs","outputs"):
        rows=reflection.get(side,[])
        direct.need(type(rows) is list,"multi_unity_semantic_default_prepare")
        for r in rows:
            name=r.get("name");loc=r.get("location");typ=r.get("type")
            direct.need(type(name) is str and bool(name) and type(loc) is int and loc>=0 and type(typ) is str and (side,name) not in out,"multi_unity_semantic_default_prepare")
            out[side,name]=(typ,tuple(r.get("array",[])),loc)
        locs=[r[2] for k,r in out.items() if k[0]==side]
        direct.need(len(locs)==len(set(locs)),"multi_unity_semantic_default_prepare")
    return out

def remap_locations(binary,before,after):
    """Patch only candidate OpDecorate Location words by exact reflected name,
    storage class and old location. Require a complete unique interface map.
    This comparison-only copy is never a build input."""
    b=interfaces(before);a=interfaces(after)
    direct.need(set(b)==set(a) and all(b[k][:2]==a[k][:2] for k in b),"multi_unity_semantic_default_prepare")
    direct.need(len(binary)%4==0 and len(binary)>=20,"multi_unity_semantic_default_prepare")
    w=list(struct.unpack("<"+"I"*(len(binary)//4),binary))
    direct.need(w[0]==0x07230203,"multi_unity_semantic_default_prepare")
    names={};storage={};locations={};i=5
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535
        direct.need(n>0 and i+n<=len(w),"multi_unity_semantic_default_prepare")
        if op==5 and n>=3:
            name=struct.pack("<"+"I"*(n-2),*w[i+2:i+n]).split(b"\0",1)[0].decode("utf-8")
            direct.need(w[i+1] not in names,"multi_unity_semantic_default_prepare")
            names[w[i+1]]=name
        elif op==59 and n in (4,5):
            storage[w[i+2]]=w[i+3]
        elif op==71 and n==4 and w[i+2]==30:
            direct.need(w[i+1] not in locations,"multi_unity_semantic_default_prepare")
            locations[w[i+1]]=i+3
        i+=n
    found=set();changed=0
    for ident,index in locations.items():
        side={1:"inputs",3:"outputs"}.get(storage.get(ident))
        key=(side,names.get(ident))
        direct.need(key in a and key not in found and w[index]==a[key][2],"multi_unity_semantic_default_prepare")
        found.add(key);new=b[key][2]
        if new!=w[index]:
            w[index]=new;changed+=1
    direct.need(found==set(a),"multi_unity_semantic_default_prepare")
    return struct.pack("<"+"I"*len(w),*w),changed

def normalize(path,dst):
    from scripts.w1_recover_graphics_programs import command
    direct.need(command(["spirv-opt","--strip-debug","--compact-ids",str(path),"-o",str(dst)]),"multi_unity_semantic_default_prepare")
    return dst.read_bytes()

def probe(source,folder,pi):
    from scripts.w1_recover_graphics_programs import command
    from scripts.t3_spirv_interface_name_drift import read_reflection
    row=dict(ordinal=pi,applied=False)
    if pi not in BAD:return source,row
    try:
        candidate=unity_varying_semantics(source);n=source.count("[[vk::location(")
        row["removed_location_attributes"]=n
        direct.need(n>0 and candidate!=source and "[[vk::location" not in candidate,"multi_unity_semantic_default_prepare")
        base=guard.binary_identity(candidate,folder,"semantic-default")
        row["direct_binary_comparison"]=base
        if base["accepted"]:
            row.update(applied=True,mode="direct_exact",direct_binary_identity=True,comparison_only_location_remap=False)
            return candidate,row
        row["direct_binary_identity"]=False
        if "vert_normalized_binary_exact" not in base or "frag_normalized_binary_exact" not in base:
            row["failure_phase"]="independent_compile_or_validation";return source,row
        results=[]
        for suffix in ("vert","frag"):
            old=folder/(suffix+".spv");new=folder/("semantic-default-"+suffix+".spv")
            old_ref=read_reflection(old);new_ref=read_reflection(new)
            if base[suffix+"_normalized_binary_exact"]:
                results.append(dict(stage=suffix,location_words_changed=0,binary_exact=True));continue
            data,changed=remap_locations(new.read_bytes(),old_ref,new_ref)
            patched=folder/("semantic-default-"+suffix+"-comparison.spv");patched.write_bytes(data)
            direct.need(command(["spirv-val","--target-env","vulkan1.1",str(patched)]),"multi_unity_semantic_default_prepare")
            exact=normalize(old,folder/("semantic-"+suffix+"-old-norm.spv"))==normalize(patched,folder/("semantic-"+suffix+"-comparison-norm.spv"))
            results.append(dict(stage=suffix,location_words_changed=changed,binary_exact=exact))
        row["comparison_only_location_results"]=results
        if all(x["binary_exact"] for x in results):
            row.update(applied=True,mode="comparison_only_location_remap",comparison_only_location_remap=True)
            return candidate,row
        row["failure_phase"]="nonlocation_binary_drift"
    except Exception as e:
        row.update(failure_phase="private_semantic_candidate_rejected",failure_type=type(e).__name__ if type(e).__name__ in {"ValueError","OSError","KeyError","TypeError","IndexError","UnicodeDecodeError"} else "other")
    return source,row

def check_semantic_modes(raw,applied):
    blocks=re.findall(rb"(?m)^\s*HLSLPROGRAM[^\S\n]*\n([\s\S]*?)^\s*ENDHLSL",raw)
    direct.need(len(blocks)==7 and set(applied)<=set(BAD),"multi_unity_semantic_default_prepare")
    for i in applied:
        direct.need(b"[[vk::location" not in blocks[i],"multi_unity_semantic_default_prepare")
