"""Explicit original descriptor to Vulkan binding witness, two disjoint maps."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,reflection_schema,KINDS
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_zip2_payloads import fingerprint,safe

def expected(d,mode):
    need(mode in ("A","B") and len(d)<=128 and len(d)==len(set(d)))
    need(all(c<5 and s==0 and n==1 and 0<=i<=65535 for c,s,i,n in d))
    ds=sorted(d);n=len(ds)
    return {j if mode=="A" else 128+n-1-j:r[0] for j,r in enumerate(ds)}

def allowed(cls,kind):
    # Broad representation classes only, not type/format parity.
    return kind in (("ubos",),("ssbos","separate_images"),("separate_images",),("ssbos","images"),("separate_samplers",))[cls]

def partition(want,j):
    reflection_schema(j)
    seen={}
    for kind in KINDS:
        for r in j.get(kind,[]):
            k=(r.get("set"),r.get("binding"))
            seen.setdefault(k,[]).append((kind,r.get("array",[])))
    matched=missing=wrong=0
    for b,cls in want.items():
        rows=seen.get((0,b),[])
        if not rows:missing+=1
        elif len(rows)==1 and not rows[0][1] and allowed(cls,rows[0][0]):matched+=1
        else:wrong+=1
    extra=sum(len(v) for k,v in seen.items() if k[0]!=0 or k[1] not in want)
    return [matched,missing,wrong,extra]

def attempt(raw,group,d,helper,mode,tmp):
    want=expected(d,mode)
    p=subprocess.run([str(helper),mode],input=raw,capture_output=True,timeout=35,check=False)
    if p.returncode or not 20<=len(p.stdout)<=8*1024*1024:return 0,[0,0,0,0]
    path=tmp/(mode+".spv");path.write_bytes(p.stdout)
    v=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(path)],capture_output=True,timeout=30,check=False)
    if v.returncode:return 1,[0,0,0,0]
    try:
        if not is_compute(module(path),group):return 2,[0,0,0,0]
        r=subprocess.run(["spirv-cross",str(path),"--reflect"],capture_output=True,timeout=30,check=False)
        if r.returncode or not 0<len(r.stdout)<=512*1024:return 3,[0,0,0,0]
        a=partition(want,json.loads(r.stdout))
    except (ValueError,OSError,KeyError,TypeError):return 3,[0,0,0,0]
    return (5 if a==[len(d),0,0,0] else 4),a

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];counts=[0,0]
    statuses=[[[0]*6 for _ in range(2)] for _ in range(2)]
    reflected=[[[0]*4 for _ in range(2)] for _ in range(2)]
    both=[0,0];expected_reflected=[[0]*2 for _ in range(2)]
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
                binary,group=exact_program(k);need(rdef_category(binary)==0)
                d=scan(binary,helper);need(d is not None)
                points=resource_points(k);a,b=compare(points,d)
                need(all(row[0]==len(points[j]) and sum(row[1:])==0 for j,row in enumerate(a)))
                need(all(sum(row[1:])==0 for j,row in enumerate(b) if j!=4))
                need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
                t=k["variantMap"][0][1]["textures"];f,r=sampler_census(t,d)
                need(f[0]==[0,len(t)-b[4][2],0,b[4][2],0,0] and r[0]==[0,b[4][2],0])
                i=int(num!=1);cohort[i]+=1;counts[i]+=len(d)
                results=[]
                with tempfile.TemporaryDirectory(prefix="gt-explicit-",dir=scratch) as td:
                    for j,mode in enumerate(("A","B")):
                        phase,part=attempt(binary,group,d,compiler,mode,Path(td))
                        statuses[i][j][phase]+=1;results.append(phase)
                        if phase>=4:expected_reflected[i][j]+=len(d)
                        for z in range(4):reflected[i][j][z]+=part[z]
                both[i]+=int(results==[5,5])
        del env
    need(seen==set(PINS) and cohort==[4,18] and counts==[20,60])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    return dict(status="COMPLETE_NONFFT_EXPLICIT_BINDING_WITNESS",source_owners=3,source_bytes=236709884,original_objects=9,
        nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,cohort_entries=cohort,original_descriptors=counts,
        mapping_order=["A","B"],phase_order=["compile_failed","validation_failed","workgroup_mismatch","reflection_failed","binding_drift","exact"],
        phase_counts=statuses,reflection_category_order=["matched","missing","wrong_or_ambiguous","extra"],reflection_counts=reflected,
        reflection_expected_counts=expected_reflected,both_maps_exact=both,source_rehash_verified=True,
        original_resource_bindings_verified=False,semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output"):p.add_argument(k,type=Path)
    a=p.parse_args()
    try:
        safe(a.root);safe(a.output);safe(a.scratch)
        need(all(x.is_file() and not x.is_symlink() for x in (a.helper,a.compiler)) and not a.output.exists())
        need(not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        for mode in ("A","B"):
            r=subprocess.run([str(a.compiler),mode],input=b"DXBC"+bytes(40),capture_output=True,timeout=30)
            need(r.returncode!=0 and not r.stdout)
        r=census(a.root,a.helper,a.compiler,a.scratch);r["invalid_container_rejected"]=True
        s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_EXPLICIT_BINDINGS "+s,flush=True)
    except Exception:
        print("GT_NONFFT_EXPLICIT_BINDINGS_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
