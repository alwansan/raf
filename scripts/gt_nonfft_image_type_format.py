"""Private descriptor-image shape/format census of direct and roundtrip SPIR-V.

Inspect actual OpTypeImage and scalar type operands, not textual names.
Unknown format is recorded separately from concrete format equality.
No original resource or runtime format equivalence inferred.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_constant_buffer_layout import chain,signature,layout_category
from scripts.gt_nonfft_singleton_editor import read
from scripts.gt_zip2_payloads import fingerprint,safe

CATEGORIES=("not_image_both","exact_concrete_format","exact_unknown_format","format_only_drift",
    "shape_only_drift","shape_and_format_drift","image_presence_drift","unsupported")
CLASS_ORDER=("CBV","SRV_buffer","SRV_texture","UAV","sampler")
IMAGE_KINDS={"images","separate_images","textures","subpass_inputs"}
UNSUPPORTED=("unsupported",)

def image_slots(raw):
    need(type(raw) is bytes and 20<=len(raw)<=8*1024*1024 and len(raw)%4==0)
    words=struct.unpack("<"+"I"*(len(raw)//4),raw)
    need(words[0]==0x07230203 and 0<words[3]<=2**24)
    bound=words[3];types={};vars={};dec={};i=5
    def valid(x):return 0<x<bound
    while i<len(words):
        n=words[i]>>16;op=words[i]&65535
        need(1<=n<=len(words)-i);w=words[i:i+n];i+=n
        # Relevant types and variables; other instruction meanings are not inferred.
        if op in (19,20,21,22,23,24,25,26,27,28,29,30,31,32,33):
            need(n>=2 and valid(w[1]) and w[1] not in types)
            types[w[1]]=(op,w[2:])
        elif op==59:
            need(n in (4,5) and valid(w[1]) and valid(w[2]) and w[2] not in vars)
            vars[w[2]]=(w[1],w[3])
        elif op==71 and n>=3 and w[2] in (33,34):
            need(n==4 and valid(w[1]))
            d=dec.setdefault(w[1],{});need(w[2] not in d);d[w[2]]=w[3]
    out={}
    for target,d in dec.items():
        need(set(d)=={33,34} and d[34]==0 and target in vars and d[33] not in out)
        pointer,storage=vars[target]
        need(pointer in types and types[pointer][0]==32)
        p=types[pointer][1];need(len(p)==2 and p[0]==storage and p[1] in types)
        op,args=types[p[1]]
        combined=False
        if op==27:
            need(len(args)==1 and args[0] in types and types[args[0]][0]==25)
            op,args=types[args[0]];combined=True
        if op!=25:
            # Descriptor arrays are not admitted by the upstream scalar join.
            out[d[33]]=UNSUPPORTED if op in (28,29) else None
            continue
        need(len(args) in (7,8) and args[0] in types)
        scalar,t=types[args[0]]
        if scalar==22 and len(t)==1 and t[0] in (16,32,64):
            data=("float",t[0])
        elif scalar==21 and len(t)==2 and t[0] in (8,16,32,64) and t[1] in (0,1):
            data=("int" if t[1] else "uint",t[0])
        else:
            out[d[33]]=UNSUPPORTED;continue
        _,dim,depth,arrayed,ms,sampled,fmt,*access=args
        if not (storage==0 and 0<=dim<=6 and depth in (0,1,2) and arrayed in (0,1) and ms in (0,1)
                and sampled in (0,1,2) and 0<=fmt<=41 and (not access or access[0] in (0,1,2))):
            out[d[33]]=UNSUPPORTED;continue
        out[d[33]]=((data,dim,depth,arrayed,ms,sampled,tuple(access),combined),fmt)
    need(len(out)<=128)
    return out

def category(a,b):
    if a==UNSUPPORTED or b==UNSUPPORTED:return 7
    if a is None and b is None:return 0
    if a is None or b is None:return 6
    shape=a[0]!=b[0];fmt=a[1]!=b[1]
    return 5 if shape and fmt else 4 if shape else 3 if fmt else 2 if a[1]==0 else 1

def reflection_image_slots(j):
    out=set()
    for kind in IMAGE_KINDS:
        for r in j.get(kind,[]):
            need(r.get("set")==0 and type(r.get("binding")) is int and r["binding"] not in out)
            out.add(r["binding"])
    return out

def verify_reflection(slots,j):
    # Independent reflection is a cross-check for image presence, not format semantics.
    expected=reflection_image_slots(j)
    seen={k for k,v in slots.items() if v is not None and v!=UNSUPPORTED}
    unknown={k for k,v in slots.items() if v==UNSUPPORTED}
    need(seen<=expected<=seen|unknown)

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];cb=[0,0];descriptors=[0,0]
    layouts=[[0]*5 for _ in range(2)];counts=[[[0]*8 for _ in range(5)] for _ in range(2)]
    image_population=[[[0]*3 for _ in range(2)] for _ in range(2)]
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    for owner,pin in OWNERS.items():
        need(fingerprint(root/owner)==pin)
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id));need(key in PINS and key not in seen);seen.add(key)
            digest,num=PINS[key];raw=obj.get_raw_data();need(hashlib.sha256(raw).hexdigest()==digest)
            tree=obj.read_typetree();ks=entries(tree,num)
            if key==FFT:continue
            old=classify_object(tree,raw,num)
            need(tuple(old[k] for k in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            for k in ks:
                binary,group=exact_program(k);need(rdef_category(binary)==0)
                d=scan(binary,helper);need(d is not None)
                points=resource_points(k);a,b=compare(points,d)
                need(all(r[0]==len(points[j]) and sum(r[1:])==0 for j,r in enumerate(a)))
                need(all(sum(r[1:])==0 for j,r in enumerate(b) if j!=4))
                t=k["variantMap"][0][1]["textures"];f,rev=sampler_census(t,d);n=b[4][2]
                need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
                need(f[0]==[0,len(t)-n,0,n,0,0] and rev[0]==[0,n,0])
                i=int(num!=1);cohort[i]+=1;descriptors[i]+=len(d)
                rows=k["variantMap"][0][1]["cbs"]
                with tempfile.TemporaryDirectory(prefix="gt-cb-layout-",dir=scratch) as td:
                    tmp=Path(td);ja,jb=chain(binary,group,d,compiler,tmp)
                    sa=image_slots((tmp/"direct.spv").read_bytes());sb=image_slots((tmp/"roundtrip.spv").read_bytes())
                    need(set(sa)==set(sb)==set(range(len(d))))
                    verify_reflection(sa,ja);verify_reflection(sb,jb)
                    for slot,desc in enumerate(sorted(d)):
                        counts[i][desc[0]][category(sa[slot],sb[slot])]+=1
                        for variant,sig in enumerate((sa[slot],sb[slot])):
                            image_population[i][variant][0 if sig is None else 2 if sig==UNSUPPORTED else 1]+=1
                slots={v:j for j,v in enumerate(sorted(d))}
                for row in rows:
                    slot=slots[(0,0,row["bindPoint"],1)]
                    sa,sb=signature(ja,slot),signature(jb,slot)
                    layouts[i][layout_category(sa,sb)]+=1;cb[i]+=1

        del env
    need(seen==set(PINS) and cohort==[4,18] and descriptors==[20,60] and cb==[4,12])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    need(layouts==[[4,0,0,0,0],[12,0,0,0,0]])
    need([[sum(row) for row in g] for g in counts]==[[4,0,7,6,3],[12,6,18,20,4]])
    return dict(status="COMPLETE_NONFFT_IMAGE_TYPE_FORMAT",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,constant_buffer_rows=cb,
        direct_roundtrip_layout_counts=layouts,descriptor_class_order=list(CLASS_ORDER),
        image_category_order=list(CATEGORIES),image_counts=counts,
        image_population_order=["not_image","image","unsupported"],variant_order=["direct","roundtrip"],
        image_population=image_population,source_rehash_verified=True,reflection_image_presence_crosscheck=True,
        original_resource_bindings_verified=False,original_image_format_verified=False,semantic_or_numeric_parity=False,
        production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior_extent","prior_auto"):p.add_argument(k,type=Path)
    a=p.parse_args()
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        r=read(a.prior_extent,65536);need(r["actual_run"]==47194976616 and r["conclusions"]["actual"]=="success")
        o=r["observed"];need(o["original_cb_declaration_slot_join_verified"] and o["extent_counts"]==[[[0,0,4,0,0,0],[0,0,0,0,0,0]],[[0,0,11,0,0,0],[0,0,1,0,0,0]]])
        r=read(a.prior_auto,65536);need(r["actual_run"]==47196937486 and r["conclusions"]["actual"]=="success")
        o=r["observed"];need(o["pair_counts"]==[1,0,0,2] and o["synthetic_register_pair_exact"] and o["sampler_category_calibration"])
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        r=census(a.root,a.helper,a.compiler,a.scratch);r["invalid_container_rejected"]=True
        s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_IMAGE_TYPE_FORMAT "+s,flush=True)
    except Exception:
        print("GT_NONFFT_IMAGE_TYPE_FORMAT_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
