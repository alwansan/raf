"""Read-only bounded class72 program census; emit fixed aggregates, never program bytes."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
from scripts.gt_zip2_payloads import fingerprint
from scripts.probe_directx_shader_bridge import inspect_dxbc, MAX_SHADER_BYTES
from scripts.probe_original_compute_containers import scan_blob

# Historical full 134-input source run 43124662931, official job 130873582388.
# Exact owner identity and original typed object digest, not guessed by name.
OWNERS = {
    "resources.assets": (111533516, "87493249f1adfc0c5eb8b82e4e199e208cd2c95eabe9796cab82116c4838595c"),
    "sharedassets0.assets": (115978112, "0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3"),
    "sharedassets29.assets": (9198256, "1d1e3e9047e5d67df2dade7f85e32ff2873f1d07dc75611ade3e7d4be2bd8e8e"),
}
PINS = {
    ("resources.assets",905): ("f1e78e6dd6a069481444892f8d63c7b88850b789714ce8ebb136846b0c672f62",12),
    ("resources.assets",906): ("a5671034efe61004ede2a4674db4f6a15523644ab47537d748d606ed2820de28",1),
    ("resources.assets",907): ("1b5eec3c582df99b338cba4bc6505e9811c46be6abfa9db75264c879d8daa237",2),
    ("resources.assets",908): ("45279d50767afad9382a6c77a3397149a48a01ad1a884c4d49b2e4ce7e768252",1),
    ("resources.assets",909): ("12159882457e5727366713a089519dd6fb0e7031d5a12b004becd395e293b0ec",2),
    ("resources.assets",910): ("5fa325fbb5dd07af4e5c37ecdb7dcd07d12a459607492abfdd1141c3cae081a9",2),
    ("resources.assets",911): ("c235077cbfb059684dc2fe06ce7be4a247636d294d9f67692d8e69f7c49742a9",1),
    ("sharedassets0.assets",2456): ("9d934f5c99183c6df5cf2f1fefc9d3e5ec4bce5da5f96a86e4c02910d5322247",20),
    ("sharedassets29.assets",577): ("3c4307f852785a8564f90d68256cebfed575876e70c5c5fda8fd7da77d74cfff",1),
}
FFT = ("sharedassets0.assets",2456)
CLASSES = ("exact_one_executable", "missing_direct_program", "ambiguous_direct_program", "invalid_container", "unsupported_map_shape")
GROUPS = ("exact_one_bounded_triplet", "missing_triplet", "ambiguous_triplet", "unsupported_map_shape")

def entries(tree, expected):
    variants = tree.get("variants") if isinstance(tree, dict) else None
    if not isinstance(variants, list) or len(variants)!=1 or not isinstance(variants[0],dict):
        raise ValueError("variant_population")
    ks = variants[0].get("kernels")
    if not isinstance(ks,list) or len(ks)!=expected:
        raise ValueError("kernel_population")
    for k in ks:
        if not isinstance(k,dict) or not isinstance(k.get("name"),str) or not 0<len(k["name"])<=256:
            raise ValueError("kernel_identity")
        vm=k.get("variantMap")
        if not isinstance(vm,list) or len(vm)!=1:
            raise ValueError("variant_map_population")
    return ks

def program_blob(v):
    if isinstance(v,(bytes,bytearray)):
        if len(v)>MAX_SHADER_BYTES: raise ValueError("oversize_direct_value")
        return bytes(v) if v[:4]==b"DXBC" else None
    if isinstance(v,(list,tuple)) and len(v)>=4 and tuple(v[:4])==(68,88,66,67):
        if len(v)>MAX_SHADER_BYTES or any(type(x) is not int or not 0<=x<=255 for x in v):
            raise ValueError("invalid_byte_sequence")
        return bytes(v)
    return None

def classify(k):
    row=k["variantMap"][0]
    if not isinstance(row,(tuple,list)) or len(row)!=2 or not isinstance(row[1],dict) or len(row[1])>128:
        return CLASSES[4],GROUPS[3],None
    vals=row[1].values()
    groups=[v for v in vals if isinstance(v,(tuple,list)) and len(v)==3 and
            all(type(x) is int and 1<=x<=1024 for x in v) and math.prod(v)<=1024]
    gc=GROUPS[0] if len(groups)==1 else GROUPS[1] if not groups else GROUPS[2]
    try:
        binaries=[b for v in vals if (b:=program_blob(v)) is not None]
    except ValueError:
        return CLASSES[3],gc,None
    if not binaries:return CLASSES[1],gc,None
    if len(binaries)!=1:return CLASSES[2],gc,None
    try:
        r=inspect_dxbc(binaries[0])
        if not r["executable_shader_chunk"]:raise ValueError("no_executable")
    except ValueError:
        return CLASSES[3],gc,None
    return CLASSES[0],gc,(r["claimed_sha256"],r["bytes"])

def classify_object(tree,raw,expected):
    ks=entries(tree,expected)
    categories=Counter();groups=Counter();typed=Counter()
    for k in ks:
        c,g,d=classify(k);categories[c]+=1;groups[g]+=1
        if d is not None:typed[d]+=1
    scan=scan_blob(raw)
    raw_exec=Counter((x["binary_sha256"],x["bytes"]) for x in scan["valid_dxbc_containers"]
                     if x["executable_shader_chunk"])
    joined=sum((typed & raw_exec).values())
    return {"classes":categories,"groups":groups,"typed":sum(typed.values()),
            "raw_executable":sum(raw_exec.values()),"joined":joined,
            "typed_unmatched":sum((typed-raw_exec).values()),
            "raw_unmatched":sum((raw_exec-typed).values()),
            "unique_names":len(set(k["name"] for k in ks))}

def census(root):
    import UnityPy
    seen=set();counts=Counter();groups=Counter();totals=Counter();verified=0
    if set(p.name for p in root.iterdir())!=set(OWNERS):raise ValueError("owner_population")
    for owner,pin in OWNERS.items():
        if fingerprint(root/owner)!=pin:raise ValueError("owner_digest")
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id))
            if key not in PINS or key in seen:raise ValueError("object_population")
            digest,n=PINS[key];raw=obj.get_raw_data()
            if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("object_digest")
            tree=obj.read_typetree();entries(tree,n)
            seen.add(key);verified+=n
            if key==FFT:continue
            result=classify_object(tree,raw,n)
            counts.update(result["classes"]);groups.update(result["groups"])
            totals.update({k:v for k,v in result.items() if k not in ("classes","groups")})
        del env
    if seen!=set(PINS) or verified!=42:raise ValueError("historical_population")
    if sum(counts.values())!=22 or sum(groups.values())!=22:raise ValueError("partition")
    if (totals["joined"]+totals["typed_unmatched"]!=totals["typed"] or
        totals["joined"]+totals["raw_unmatched"]!=totals["raw_executable"]):raise ValueError("join_partition")
    for owner,pin in OWNERS.items():
        if fingerprint(root/owner)!=pin:raise ValueError("owner_rehash")
    return {"status":"PASS_ORIGINAL_COMPUTE_TYPED_PROGRAM_CENSUS","source_owners":3,
            "source_bytes":sum(x[0] for x in OWNERS.values()),"historical_objects_verified":9,
            "historical_compiled_entries_verified":42,"fft_entries_retained_not_rescanned":20,
            "other_objects":8,"other_compiled_entries":22,
            "program_classes":[counts[k] for k in CLASSES],
            "triplet_classes":[groups[k] for k in GROUPS],
            "typed_executable_entries":totals["typed"],"raw_executable_containers":totals["raw_executable"],
            "digest_multiset_matches":totals["joined"],"typed_unmatched":totals["typed_unmatched"],
            "raw_unmatched":totals["raw_unmatched"],"per_object_distinct_name_sum":totals["unique_names"],
            "source_rehash_verified":True,"runtime_kernel_indices_verified":False,
            "same_export_guid_verified":False,"original_kernel6_restored":False,
            "production":False,"unity":False,"device":False,"XAPK":False}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        if a.output.exists() or a.output.is_relative_to(a.root):raise ValueError("output_scope")
        result=census(a.root)
        text=json.dumps(result,sort_keys=True)
        if len(text)>4096:raise ValueError("report_bound")
        a.output.write_text(text+"\n");print("GT_COMPUTE_TYPED_CENSUS "+text)
    except Exception:
        print("GT_COMPUTE_TYPED_CENSUS_INCONCLUSIVE");raise SystemExit(2)
