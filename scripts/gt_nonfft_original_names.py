"""Private original resource-name restoration experiment on explicitly mapped SPIR-V.

Edit only OpName debug instructions. Verify all other words unchanged and validate
before generating HLSL; measure names by slot, never publish private names.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,reflection_schema,KINDS
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_explicit_bindings import expected,partition
from scripts.gt_nonfft_resource_names import IDENT,FIELDS,hlsl_tokens
from scripts.gt_zip2_payloads import fingerprint,safe

MAX=8*1024*1024

def instructions(raw):
    need(20<=len(raw)<=MAX and len(raw)%4==0)
    words=list(struct.unpack("<%dI"%(len(raw)//4),raw))
    need(words[0]==0x07230203 and 0<words[3]<=2**24)
    out=[];i=5
    while i<len(words):
        n=words[i]>>16
        need(1<=n<=len(words)-i)
        out.append((words[i]&65535,words[i:i+n]));i+=n
    return words[:5],out

def name_decode(words):
    raw=struct.pack("<%dI"%len(words),*words)
    z=raw.find(b"\0")
    need(z>=0 and not any(raw[z:]))
    return raw[:z].decode("utf-8")

def name_op(target,name):
    need(IDENT.fullmatch(name) is not None)
    raw=name.encode("ascii")+b"\0"
    raw+=b"\0"*((-len(raw))%4)
    w=list(struct.unpack("<%dI"%(len(raw)//4),raw))
    return [((len(w)+2)<<16)|5,target]+w

def names_and_slots(raw):
    header,ops=instructions(raw)
    decorations={};names={};variables=set()
    for opcode,w in ops:
        if opcode==5:
            need(len(w)>=3 and 0<w[1]<header[3] and w[1] not in names)
            names[w[1]]=name_decode(w[2:])
        elif opcode==59:
            need(len(w)>=4 and 0<w[2]<header[3] and w[2] not in variables)
            variables.add(w[2])
        elif opcode==71 and len(w)>=3 and w[2] in (33,34):
            need(len(w)==4 and 0<w[1]<header[3])
            d=decorations.setdefault(w[1],{})
            need(w[2] not in d);d[w[2]]=w[3]
    slots={}
    for target,d in decorations.items():
        need(set(d)=={33,34} and target in variables and d[34]==0)
        need(d[33] not in slots)
        slots[d[33]]=target
    return header,ops,names,slots

def rename(raw,by_slot):
    header,ops,names,slots=names_and_slots(raw)
    need(set(by_slot)<=set(slots))
    occurrences=Counter(by_slot.values())
    changes={};categories={}
    for slot,name in by_slot.items():
        target=slots[slot]
        if not IDENT.fullmatch(name):
            categories[slot]=0
        elif occurrences[name]!=1 or any(v==name and k!=target for k,v in names.items()):
            categories[slot]=1
        else:
            categories[slot]=2
            changes[target]=name
    # Remove old names only on selected targets. Put new OpName instructions
    # before annotation/module-processed section. No ID allocation or code edit.
    kept=[];inserted=False
    for op,w in ops:
        if not inserted and op in (330,71,72,73,74,75):
            kept.extend((5,name_op(t,n)) for t,n in sorted(changes.items()))
            inserted=True
        if op==5 and w[1] in changes:continue
        kept.append((op,w))
    need(inserted or not changes)
    out=header+[x for _,w in kept for x in w]
    data=struct.pack("<%dI"%len(out),*out)
    h,b,after,slots_after=names_and_slots(data)
    need(h==header and slots_after==slots and all(after.get(t)==n for t,n in changes.items()))
    need([(o,w) for o,w in ops if o!=5]==[(o,w) for o,w in b if o!=5])
    need(all(after.get(t)==n for t,n in names.items() if t not in changes))
    return data,categories

def original_names(k,d):
    p=k["variantMap"][0][1];lookup={}
    for c,f in enumerate(FIELDS):
        for row in p[f]:
            n=row.get("name")
            need(type(n) is str and 0<len(n)<=256)
            key=(c,0,row["bindPoint"],1)
            need(key not in lookup);lookup[key]=n
    need(set(lookup)<=set(d))
    return {j:lookup[r] for j,r in enumerate(sorted(d)) if r in lookup}

def run(args,timeout=35):
    return subprocess.run(args,capture_output=True,timeout=timeout,check=False)

def reflection(path):
    p=run(["spirv-cross",str(path),"--reflect"])
    need(p.returncode==0 and 0<len(p.stdout)<=512*1024)
    j=json.loads(p.stdout);reflection_schema(j)
    return j

def observed_names(j,admitted):
    out=0
    for slot,name in admitted.items():
        rows=[r for k in KINDS for r in j.get(k,[]) if (r.get("set"),r.get("binding"))==(0,slot)]
        out+=int(len(rows)==1 and rows[0].get("name")==name)
    return out

def observe(raw,group,d,names,compiler,tmp):
    want=expected(d,"A")
    orig=subprocess.run([str(compiler),"A"],input=raw,capture_output=True,timeout=35,check=False)
    need(orig.returncode==0 and 20<=len(orig.stdout)<=MAX)
    path=tmp/"original.spv";path.write_bytes(orig.stdout)
    need(run(["spirv-val","--target-env","vulkan1.1",str(path)]).returncode==0)
    need(is_compute(module(path),group))
    baseline=reflection(path);need(partition(want,baseline)==[len(d),0,0,0])
    changed,cat=rename(orig.stdout,names)
    a=Counter(cat.values());admitted={s:n for s,n in names.items() if cat[s]==2}
    result=[a[i] for i in range(3)]
    # Each stage counts admitted names only if that stage was observed.
    obs=[[0,0] for _ in range(3)]
    named=tmp/"named.spv";named.write_bytes(changed)
    if run(["spirv-val","--target-env","vulkan1.1",str(named)]).returncode!=0:return 0,result,obs
    try:
        direct=reflection(named)
        if not is_compute(module(named),group) or reflection_schema(direct)!=reflection_schema(baseline):return 1,result,obs
        obs[0]=[len(admitted),observed_names(direct,admitted)]
    except (ValueError,OSError,TypeError,KeyError):return 1,result,obs
    hlsl=tmp/"named.comp.hlsl"
    if run(["spirv-cross",str(named),"--hlsl","--shader-model","50","--output",str(hlsl)]).returncode!=0:return 2,result,obs
    if not hlsl.is_file() or not 0<hlsl.stat().st_size<=1024*1024:return 2,result,obs
    tok=hlsl_tokens(hlsl.read_text(encoding="utf-8"))
    obs[1]=[len(admitted),sum(tok[n]>0 for n in admitted.values())]
    rt=tmp/"rt.spv"
    if run(["glslangValidator","-V","-D","-S","comp","-e","main","-o",str(rt),str(hlsl)]).returncode!=0:return 3,result,obs
    if run(["spirv-val","--target-env","vulkan1.1",str(rt)]).returncode!=0:return 4,result,obs
    try:
        r=reflection(rt)
        if not is_compute(module(rt),group) or reflection_schema(r)!=reflection_schema(baseline):return 5,result,obs
        obs[2]=[len(admitted),observed_names(r,admitted)]
    except (ValueError,OSError,TypeError,KeyError):return 5,result,obs
    return 6,result,obs

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];descriptors=[0,0];cats=[[0]*3 for _ in range(2)]
    phases=[[0]*7 for _ in range(2)];obs=[[[0]*2 for _ in range(3)] for _ in range(2)]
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
                t=k["variantMap"][0][1]["textures"];f,r=sampler_census(t,d)
                need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
                need(f[0]==[0,len(t)-b[4][2],0,b[4][2],0,0] and r[0]==[0,b[4][2],0])
                i=int(num!=1);cohort[i]+=1;descriptors[i]+=len(d)
                with tempfile.TemporaryDirectory(prefix="gt-names-",dir=scratch) as td:
                    phase,c,o=observe(binary,group,d,original_names(k,d),compiler,Path(td))
                phases[i][phase]+=1
                for j in range(3):
                    cats[i][j]+=c[j]
                    for z in range(2):obs[i][j][z]+=o[j][z]
        del env
    need(seen==set(PINS) and cohort==[4,18] and descriptors==[20,60])
    need([sum(x) for x in cats]==[17,56] and [x[0] for x in cats]==[3,12])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    return dict(status="COMPLETE_NONFFT_ORIGINAL_NAME_RESTORE_WITNESS",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,name_admission_order=["not_identifier","collision","admitted"],
        name_admission_counts=cats,phase_order=["named_spirv_invalid","named_structure_drift","hlsl_failed","roundtrip_compile_failed",
            "roundtrip_invalid","roundtrip_structure_drift","structural_match"],phase_counts=phases,
        observation_order=["direct_reflection_by_slot","hlsl_exact_token","roundtrip_reflection_by_slot"],
        observation_pair_order=["admitted_observed","exact_name"],observation_counts=obs,
        non_OpName_words_unchanged=True,source_rehash_verified=True,original_resource_bindings_verified=False,
        semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output"):p.add_argument(k,type=Path)
    a=p.parse_args()
    try:
        safe(a.root);safe(a.output);safe(a.scratch)
        need(all(x.is_file() and not x.is_symlink() for x in (a.helper,a.compiler)) and not a.output.exists())
        need(not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        r=census(a.root,a.helper,a.compiler,a.scratch)
        s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_ORIGINAL_NAMES "+s,flush=True)
    except Exception:
        print("GT_NONFFT_ORIGINAL_NAMES_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
