"""Original DXBC declaration comparison, no Vulkan slot inference or runtime claim."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess

from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program
from scripts.gt_nonfft_resource_index_fields import rdef_category,need,FIELDS
from scripts.gt_zip2_payloads import fingerprint,safe

def scan(raw,helper):
    p=subprocess.run([str(helper)],input=raw,capture_output=True,timeout=30,check=False)
    if p.returncode or len(p.stdout)>8192:
        return None
    out=[]
    for line in p.stdout.splitlines():
        cols=line.split()
        need(len(cols)==4 and all(x.isdigit() and len(x)<=10 for x in cols))
        cls,space,index,count=map(int,cols)
        need(0<=cls<=5 and all(0<=x<=4294967295 for x in (space,index,count)))
        out.append((cls,space,index,count))
    need(len(out)<=128)
    return out

def resource_points(k):
    p=k["variantMap"][0][1]
    out=[]
    for f in FIELDS:
        v=p.get(f)
        need(isinstance(v,list) and len(v)<=128)
        points=[]
        for r in v:
            need(type(r) is dict and type(r.get("bindPoint")) is int and 0<=r["bindPoint"]<=65535)
            points.append(r["bindPoint"])
        out.append(points)
    return out

def compare(points,descriptors):
    # Strict single declared descriptor, register space zero, same class,
    # exact original register_index. Do not infer array members or collapse aliases.
    c=[[0]*5 for _ in FIELDS]
    reverse=[[0]*4 for _ in range(6)]
    if descriptors is None:
        for cls,rows in enumerate(points):
            c[cls][4]=len(rows)
        return c,reverse
    for cls,rows in enumerate(points):
        for index in rows:
            exact=[d for d in descriptors if d==(cls,0,index,1)]
            same=[d for d in descriptors if d[:3]==(cls,0,index)]
            other=[d for d in descriptors if d[1:3]==(0,index)]
            if len(exact)==len(same)==1 and rows.count(index)==1:
                bucket=0
            elif same:
                bucket=1
            elif other:
                bucket=2
            else:
                bucket=3
            c[cls][bucket]+=1
    for cls,space,index,count in descriptors:
        if cls==5 or space!=0 or count!=1 or index>65535:
            bucket=3
        elif points[cls].count(index)==1 and descriptors.count((cls,space,index,count))==1 and sum(d[:3]==(cls,space,index) for d in descriptors)==1:
            bucket=0
        elif index in points[cls]:
            bucket=1
        else:
            bucket=2
        reverse[cls][bucket]+=1
    return c,reverse

def census(root,helper):
    import UnityPy
    seen=set()
    cohort=[0,0]
    scan_count=[[0]*2 for _ in range(2)]
    counts=[[[0]*5 for _ in FIELDS] for _ in range(2)]
    rev=[[[0]*4 for _ in range(6)] for _ in range(2)]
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
            if key==FFT:continue
            old=classify_object(tree,raw,num)
            need(tuple(old[x] for x in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            for k in ks:
                binary,_=exact_program(k)
                need(rdef_category(binary)==0)
                i=int(num!=1)
                cohort[i]+=1
                d=scan(binary,helper)
                scan_count[i][int(d is None)]+=1
                a,b=compare(resource_points(k),d)
                for cls in range(5):
                    for j in range(5):counts[i][cls][j]+=a[cls][j]
                for cls in range(6):
                    for j in range(4):rev[i][cls][j]+=b[cls][j]
        del env
    need(seen==set(PINS) and cohort==[4,18])
    need([[sum(row) for row in g] for g in counts]==[[4,0,7,6,0],[12,6,18,20,0]])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    return dict(status="COMPLETE_NONFFT_DXBC_DESCRIPTOR_CENSUS",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,scan_status_order=["success","failed"],scan_status_counts=scan_count,
        source_field_order=list(FIELDS),source_category_order=["unique_exact","ambiguous_or_nonscalar","other_class_same_index","no_same_index","scan_failed"],
        source_category_counts=counts,descriptor_class_order=["CBV","SRV_buffer","SRV_texture_candidate","UAV","sampler","unsupported"],
        descriptor_category_order=["unique_exact","ambiguous","no_same_class_metadata","unsupported_shape"],descriptor_category_counts=rev,
        source_rehash_verified=True,resource_register_mapping_verified=False,original_resource_bindings_verified=False,
        semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path);p.add_argument("helper",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        safe(a.root);safe(a.output)
        need(a.helper.is_file() and not a.helper.is_symlink() and not a.output.exists()
             and not a.output.resolve().is_relative_to(a.root.resolve()))
        # API rejection must be observed on a synthetic malformed container.
        need(scan(b"DXBC"+b"\\0"*40,a.helper) is None)
        r=census(a.root,a.helper)
        r["invalid_container_rejected"]=True
        s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_DXBC_DESCRIPTORS "+s,flush=True)
    except Exception:
        print("GT_NONFFT_DXBC_DESCRIPTORS_INCONCLUSIVE",flush=True)
        return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
