"""Read-only texture-row sampler reference census against original DXBC declarations."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_zip2_payloads import fingerprint,safe

KEYS=("samplerBindPoint","samplerIndex","samplerSlot","samplerRegister","samplerRegisterIndex")
CATEGORIES=("absent","sentinel","unsupported","unique_scalar_declaration","ambiguous_or_nonscalar","no_declaration")

def classify(row,key,d):
    if key not in row:return 0
    value=row[key]
    if type(value) is not int:return 2
    if value in (-1,4294967295):return 1
    if not 0<=value<=65535:return 2
    matches=[x for x in d if x[:3]==(4,0,value)]
    if matches==[(4,0,value,1)]:return 3
    return 4 if matches else 5

def sampler_census(textures,descriptors):
    need(type(textures) is list and len(textures)<=128 and all(type(t) is dict for t in textures))
    samplers=[x for x in descriptors if x[0]==4]
    need(all(s[1]==0 and s[3]==1 and 0<=s[2]<=65535 for s in samplers))
    need(len(samplers)==len(set(samplers)))
    forward=[[0]*6 for _ in KEYS];reverse=[[0]*3 for _ in KEYS]
    for j,key in enumerate(KEYS):
        matched=Counter()
        for row in textures:
            c=classify(row,key,descriptors)
            forward[j][c]+=1
            if c==3:matched[row[key]]+=1
        for _,_,index,_ in samplers:
            n=matched[index]
            reverse[j][min(n,2)]+=1
    return forward,reverse

def census(root,helper):
    import UnityPy
    seen=set();cohort=[0,0];tex_count=[0,0];sampler_count=[0,0]
    forward=[[[0]*6 for _ in KEYS] for _ in range(2)]
    reverse=[[[0]*3 for _ in KEYS] for _ in range(2)]
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in PINS and key not in seen)
            seen.add(key);digest,num=PINS[key];raw=obj.get_raw_data()
            need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree();ks=entries(tree,num)
            if key==FFT:continue
            old=classify_object(tree,raw,num)
            need(tuple(old[x] for x in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            for k in ks:
                binary,_=exact_program(k);need(rdef_category(binary)==0)
                d=scan(binary,helper);need(d is not None)
                points=resource_points(k);a,b=compare(points,d)
                # Preserve independently observed declaration correspondence.
                need(all(row[0]==len(points[j]) and sum(row[1:])==0 for j,row in enumerate(a)))
                need(all(sum(row[1:])==0 for j,row in enumerate(b) if j!=4))
                need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
                t=k["variantMap"][0][1]["textures"]
                i=int(num!=1);cohort[i]+=1;tex_count[i]+=len(t);sampler_count[i]+=b[4][2]
                f,r=sampler_census(t,d)
                for j in range(len(KEYS)):
                    for z in range(6):forward[i][j][z]+=f[j][z]
                    for z in range(3):reverse[i][j][z]+=r[j][z]
        del env
    need(seen==set(PINS) and cohort==[4,18] and tex_count==[7,18] and sampler_count==[3,4])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    return dict(status="COMPLETE_NONFFT_TEXTURE_SAMPLER_REFERENCE_CENSUS",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,texture_rows=tex_count,unmatched_sampler_declarations=sampler_count,
        candidate_key_order=list(KEYS),forward_category_order=list(CATEGORIES),
        reverse_category_order=["no_matching_texture_row","one_matching_texture_row","multiple_matching_texture_rows"],
        forward_counts=forward,reverse_counts=reverse,prior_declaration_gate_verified=True,source_rehash_verified=True,
        sampler_runtime_semantics_verified=False,original_resource_bindings_verified=False,
        semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path);p.add_argument("helper",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        safe(a.root);safe(a.output)
        need(a.helper.is_file() and not a.helper.is_symlink() and not a.output.exists()
             and not a.output.resolve().is_relative_to(a.root.resolve()))
        r=census(a.root,a.helper);s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_TEXTURE_SAMPLERS "+s,flush=True)
    except Exception:
        print("GT_NONFFT_TEXTURE_SAMPLERS_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
