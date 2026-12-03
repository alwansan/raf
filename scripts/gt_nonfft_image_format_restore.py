"""Private format-only restoration candidate for authenticated nonFFT SPIR-V.

The direct DXBC translation is a reference, not a guarantee of original
runtime image formats. Change only OpTypeImage format words in roundtrip
modules, reject conflicting shared types, validate Vulkan 1.1 independently,
and keep all candidate binaries private and temporary.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,command,reflection_schema
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_constant_buffer_layout import chain,signature,layout_category
from scripts.gt_nonfft_resource_names import reflect_raw
from scripts.gt_nonfft_image_type_format import image_slots,category,verify_reflection,CLASS_ORDER,CATEGORIES,UNSUPPORTED
from scripts.gt_nonfft_singleton_editor import read
from scripts.gt_zip2_payloads import fingerprint,safe

OUTCOMES=("already_exact","shared_type_conflict","unsafe_type_scope","validator_rejected",
    "reflection_or_workgroup_rejected","format_only_candidate_exact")
TRANSITIONS=("unknown_to_concrete","concrete_to_unknown","concrete_to_concrete")

def layout(raw):
    need(type(raw) is bytes and 20<=len(raw)<=8*1024*1024 and len(raw)%4==0)
    w=list(struct.unpack("<"+"I"*(len(raw)//4),raw))
    need(w[0]==0x07230203 and 0<w[3]<=2**24)
    types={};variables={};decorations={};images={};pos=5
    while pos<len(w):
        n=w[pos]>>16;op=w[pos]&65535
        need(1<=n<=len(w)-pos);v=w[pos:pos+n]
        if op in (19,20,21,22,23,24,25,26,27,28,29,30,31,32,33):
            need(n>=2 and 0<v[1]<w[3] and v[1] not in types)
            types[v[1]]=(op,v[2:])
            if op==25:
                need(n in (9,10));images[v[1]]=pos+8
        elif op==59:
            need(n in (4,5) and v[2] not in variables)
            variables[v[2]]=(v[1],v[3])
        elif op==71 and n>=3 and v[2] in (33,34):
            need(n==4);d=decorations.setdefault(v[1],{});need(v[2] not in d);d[v[2]]=v[3]
        pos+=n
    slots={};all_image_variables={}
    for variable,(ptr,storage) in variables.items():
        if ptr not in types or types[ptr][0]!=32:continue
        p=types[ptr][1];need(len(p)==2 and p[0]==storage)
        tid=p[1]
        if tid in types and types[tid][0]==27:
            need(len(types[tid][1])==1);tid=types[tid][1][0]
        if tid not in images:continue
        all_image_variables[variable]=tid
        if variable not in decorations:continue
        d=decorations[variable]
        need(set(d)=={33,34} and d[34]==0 and d[33] not in slots)
        slots[d[33]]=tid
    return w,images,slots,all_image_variables,decorations

def make_candidate(direct,roundtrip):
    a=image_slots(direct);b=image_slots(roundtrip)
    need(set(a)==set(b) and all(category(a[k],b[k]) in (0,1,2,3) for k in a))
    changed=[k for k in a if category(a[k],b[k])==3]
    if not changed:return 0,roundtrip,0
    w,images,slots,variables,decorations=layout(roundtrip)
    need(set(slots)=={k for k,v in b.items() if v is not None})
    desired={}
    for k,tid in slots.items():
        fmt=a[k][1]
        if tid in desired and desired[tid]!=fmt:return 1,None,0
        desired[tid]=fmt
    edits={images[tid]:fmt for tid,fmt in desired.items() if w[images[tid]]!=fmt}
    need(edits and len(edits)<=len(changed))
    changed_types={tid for tid in desired if images[tid] in edits}
    # An image variable outside the known descriptor set may share a changed
    # type. Do not alter its format through a global type declaration.
    if any(tid in changed_types and variable not in decorations for variable,tid in variables.items()):
        return 2,None,0
    original=w[:]
    for pos,fmt in edits.items():w[pos]=fmt
    need({i for i,(x,y) in enumerate(zip(original,w)) if x!=y}==set(edits))
    candidate=struct.pack("<"+"I"*len(w),*w)
    need(image_slots(candidate)==a)
    for pos in edits:w[pos]=original[pos]
    need(struct.pack("<"+"I"*len(w),*w)==roundtrip)
    return 5,candidate,len(edits)

def transition(a,b):
    need(category(a,b)==3)
    return 0 if a[1]==0 else 1 if b[1]==0 else 2

def population_index(sig):
    """Classify exactly the same three states as the prior image census."""
    return 0 if sig is None else 2 if sig==UNSUPPORTED else 1

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];cb=[0,0];descriptors=[0,0]
    layouts=[[0]*5 for _ in range(2)];counts=[[[0]*8 for _ in range(5)] for _ in range(2)]
    image_population=[[[0]*3 for _ in range(2)] for _ in range(2)]
    outcomes=[[0]*6 for _ in range(2)];resolved=[[[0]*6 for _ in range(5)] for _ in range(2)]
    transitions=[[[0]*3 for _ in range(5)] for _ in range(2)];edit_words=[0,0]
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
                    direct=(tmp/"direct.spv").read_bytes();rt=(tmp/"roundtrip.spv").read_bytes()
                    sa=image_slots(direct);sb=image_slots(rt)
                    need(set(sa)==set(sb)==set(range(len(d))))
                    verify_reflection(sa,ja);verify_reflection(sb,jb)
                    result,candidate,edits=make_candidate(direct,rt)
                    if result==5:
                        target=tmp/"format-only.spv";target.write_bytes(candidate)
                        if not command(["spirv-val","--target-env","vulkan1.1",str(target)]):
                            result=3
                        else:
                            try:
                                jc=reflect_raw(target)
                                need(is_compute(module(target),group) and reflection_schema(jc)==reflection_schema(jb))
                                verify_reflection(image_slots(candidate),jc)
                                need(image_slots(candidate)==sa)
                                need(all(signature(jb,slot)==signature(jc,slot) for slot,desc in enumerate(sorted(d)) if desc[0]==0))
                            except (ValueError,TypeError,KeyError,OSError):
                                result=4
                        if result==5:edit_words[i]+=edits
                    outcomes[i][result]+=1
                    for slot,desc in enumerate(sorted(d)):
                        if category(sa[slot],sb[slot])==3:
                            transitions[i][desc[0]][transition(sa[slot],sb[slot])]+=1
                            resolved[i][desc[0]][result]+=1
                        counts[i][desc[0]][category(sa[slot],sb[slot])]+=1
                        for variant,sig in enumerate((sa[slot],sb[slot])):
                            image_population[i][variant][population_index(sig)]+=1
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
    need(sum(row[3] for g in counts for row in g)==22)
    need(counts[1][1][3]==6 and counts[1][3][3]==16 and all(not any(row[4:]) for g in counts for row in g))
    need(image_population==[[[7,13,0],[7,13,0]],[[16,44,0],[16,44,0]]])
    return dict(status="COMPLETE_NONFFT_IMAGE_FORMAT_RESTORE_CANDIDATE",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,constant_buffer_rows=cb,
        direct_roundtrip_layout_counts=layouts,descriptor_class_order=list(CLASS_ORDER),
        original_image_category_order=list(CATEGORIES),original_image_counts=counts,
        outcome_order=list(OUTCOMES),entry_outcomes=outcomes,drift_descriptor_outcomes=resolved,
        transition_order=list(TRANSITIONS),format_transitions=transitions,
        validated_format_words_changed=edit_words,source_rehash_verified=True,
        format_only_reversible_candidate_verified=True,original_resource_bindings_verified=False,
        original_runtime_image_format_verified=False,semantic_or_numeric_parity=False,
        production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior_image"):p.add_argument(k,type=Path)
    a=p.parse_args()
    phase="prior_receipt_and_paths"
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        r=read(a.prior_image,65536);need(r["actual_run"]==47198702070 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"])
        o=r["observed"];need(o["image_counts"][1][1][3]==6 and o["image_counts"][1][3][3]==16)
        need(sum(row[3] for g in o["image_counts"] for row in g)==22 and o["reflection_image_presence_crosscheck"])
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        phase="source_census"
        r=census(a.root,a.helper,a.compiler,a.scratch);r["invalid_container_rejected"]=True
        phase="aggregate_write"
        s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_IMAGE_FORMAT_RESTORE_CANDIDATE "+s,flush=True)
    except Exception as exc:
        # Emit only a fixed phase and allowlisted exception category, never raw messages.
        kinds=(NameError,ValueError,TypeError,KeyError,OSError,AssertionError,RuntimeError)
        kind=next((k.__name__ for k in kinds if type(exc) is k),"Other")
        print("GT_NONFFT_IMAGE_FORMAT_RESTORE_CANDIDATE_INCONCLUSIVE phase="+phase+" kind="+kind,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
