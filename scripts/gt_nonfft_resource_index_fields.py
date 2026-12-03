"""Read-only census of DXBC reflection-chunk presence and typed resource index-field evidence.

No assumption that a Unity numeric field equals a DXBC register or a Vulkan binding.
Only fixed aggregate categories leave private source scope.
"""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program
from scripts.gt_nonfft_resource_names import FIELDS
from scripts.gt_zip2_payloads import fingerprint,safe
from scripts.probe_directx_shader_bridge import inspect

KEYS=("bindPoint","bindIndex","index","registerIndex","bindCount","registerCount","samplerIndex","textureIndex")
def need(b):
    if not b:
        raise ValueError("contract")

def category(row,key):
    if key not in row:
        return 0
    v=row[key]
    if type(v) is not int:
        return 3
    if 0<=v<=65535:
        return 1
    if v==-1:
        return 2
    return 4

def shapes(p):
    supported=[0]*len(FIELDS)
    rows=[0]*len(FIELDS)
    counts=[[[0]*5 for _ in KEYS] for _ in FIELDS]
    for i,field in enumerate(FIELDS):
        group=p.get(field)
        if not isinstance(group,list) or len(group)>128:
            continue
        if any(type(row) is not dict or type(row.get("name")) is not str
               or not 0<len(row["name"])<=256 for row in group):
            continue
        supported[i]=1
        rows[i]=len(group)
        for row in group:
            for j,key in enumerate(KEYS):
                counts[i][j][category(row,key)]+=1
    return supported,rows,counts

def rdef_category(raw):
    p=inspect(raw)
    need(p["container"]=="DXBC" and p["executable_shader_chunk"])
    n=p["chunk_tags"].get("RDEF",0)
    need(type(n) is int and n>=0)
    return min(n,2)

def census(root):
    import UnityPy
    seen=set()
    groups=[0,0]
    objects=0
    supported=[[0]*5 for _ in range(2)]
    rows=[[0]*5 for _ in range(2)]
    counts=[[[[0]*5 for _ in KEYS] for _ in FIELDS] for _ in range(2)]
    rdef=[[0]*3 for _ in range(2)]
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":
                continue
            key=(owner,int(obj.path_id))
            need(key in PINS and key not in seen)
            seen.add(key)
            digest,num=PINS[key]
            raw=obj.get_raw_data()
            need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree()
            ks=entries(tree,num)
            if key==FFT:
                continue
            old=classify_object(tree,raw,num)
            need(tuple(old[x] for x in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            objects+=1
            for k in ks:
                program,_=exact_program(k)
                i=int(num!=1)
                groups[i]+=1
                rdef[i][rdef_category(program)]+=1
                s,r,c=shapes(k["variantMap"][0][1])
                for a in range(5):
                    supported[i][a]+=s[a]
                    rows[i][a]+=r[a]
                    for b in range(len(KEYS)):
                        for d in range(5):
                            counts[i][a][b][d]+=c[a][b][d]
        del env
    need(seen==set(PINS) and objects==8 and groups==[4,18])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    # Retain exact occurrence cohort from the prior name census.
    need(supported==[[4]*5,[18]*5] and rows==[[4,0,7,6,0],[12,6,18,20,0]])
    return dict(status="COMPLETE_NONFFT_RESOURCE_INDEX_FIELD_CENSUS",
                source_owners=3,source_bytes=sum(p[0] for p in OWNERS.values()),
                original_objects=9,nonfft_objects=8,fft_entries_not_replayed=20,
                nonfft_entries=22,cohort_entries=groups,resource_field_order=list(FIELDS),
                key_order=list(KEYS),category_order=["absent","bounded_int","minus_one","non_int","other_int"],
                rdef_category_order=["absent","one","multiple"],rdef_counts=rdef,
                supported_field_entries=supported,resource_rows=rows,field_counts=counts,
                source_rehash_verified=True,resource_register_mapping_verified=False,
                original_resource_bindings_verified=False,semantic_or_numeric_parity=False,
                production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        safe(a.root)
        safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()))
        report=json.dumps(census(a.root),sort_keys=True)
        need(len(report)<8192)
        with a.output.open("x",encoding="utf-8") as f:
            f.write(report+"\n")
        print("GT_NONFFT_RESOURCE_INDEX_FIELDS "+report,flush=True)
    except Exception:
        print("GT_NONFFT_RESOURCE_INDEX_FIELDS_INCONCLUSIVE",flush=True)
        return 2
    return 0
if __name__=="__main__":
    raise SystemExit(main())
