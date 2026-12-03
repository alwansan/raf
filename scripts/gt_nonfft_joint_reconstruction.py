"""Joint admitted-scope nonFFT reconstruction, retaining each entry separately.

Combine source-proven resource and sampler names with the successful
compiler format route. Never deduplicate conflicting repeated kernels,
invent names, install GUIDs, dispatch, or publish private shader sources.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,command,reflection_schema
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_constant_buffer_layout import chain,signature,layout_category
from scripts.gt_nonfft_resource_names import reflect_raw,hlsl_tokens
from scripts.gt_nonfft_original_names import rename,original_names,observed_names
from scripts.gt_nonfft_sampler_name_ab import paired_names
from scripts.gt_nonfft_image_type_format import image_slots,category,verify_reflection,CLASS_ORDER,CATEGORIES
from scripts.gt_nonfft_image_format_restore import population_index
from scripts.gt_nonfft_image_format_capability_ab import capabilities,validate
from scripts.gt_nonfft_image_format_compiler_ab import caps_exact,slot_categories,calibrate
from scripts.gt_nonfft_singleton_editor import read,rename_entry
from scripts.gt_zip2_payloads import fingerprint,safe

OUTCOMES=("compile_rejected","validator_rejected","structural_rejected",
    "image_or_capability_drift","admitted_name_drift","admitted_scope_exact")

def outcome(images_exact,caps_match,original,samplers):
    if not (images_exact and caps_match):return 3
    return 5 if original and samplers else 4

def compile_named(src,target,name,flag):
    args=["glslangValidator","-V","-D","-S","comp","-e",name]
    if flag:args.append("--no-storage-format")
    return command(args+["-o",str(target),str(src)]) and target.is_file() and not target.is_symlink() and 20<=target.stat().st_size<=8*1024*1024

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];cb=[0,0];descriptors=[0,0]
    layouts=[[0]*5 for _ in range(2)];counts=[[[0]*8 for _ in range(5)] for _ in range(2)]
    image_population=[[[0]*3 for _ in range(2)] for _ in range(2)]
    outcomes=[[0]*6 for _ in range(2)];resolved=[[[0]*6 for _ in range(5)] for _ in range(2)]
    candidate_counts=[[[0]*8 for _ in range(5)] for _ in range(2)]
    comparable=[0,0];cap_exact=[0,0];flag_entries=[0,0]
    name_admission=[[0]*3 for _ in range(2)];samplers=[0,0];samplers_changed=[0,0]
    name_stage=[[0]*4 for _ in range(2)];sampler_stage=[[0]*4 for _ in range(2)]
    name_population=[0,0];sampler_population=[0,0];unique_repeated=[0,0];group_count=0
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
            freq=Counter(k["name"] for k in ks)
            group_count+=sum(v>1 for v in freq.values())
            for k in ks:
                unique_repeated[int(freq[k["name"]]>1)]+=1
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
                    changed=[slot for slot in sa if category(sa[slot],sb[slot])==3]
                    need(all(x in (0,1,2,3) for x in slot_categories(sa,sb)))
                    flag=bool(changed);flag_entries[i]+=int(flag)
                    names=original_names(k,d);named,cat=rename(direct,names)
                    admitted={slot:name for slot,name in names.items() if cat[slot]==2}
                    for v in cat.values():name_admission[i][v]+=1
                    named_path=tmp/"joint-named.spv";named_path.write_bytes(named)
                    need(validate(named_path)==0 and image_slots(named)==sa)
                    jn=reflect_raw(named_path);need(reflection_schema(jn)==reflection_schema(ja))
                    plan=paired_names(t,d,jn);need(plan is not None)
                    sm,mapping=plan;samplers[i]+=n;samplers_changed[i]+=len(sm)
                    need(len(sm)==n)
                    if sm:
                        named,cats=rename(named,sm);need(all(v==2 for v in cats.values()))
                        named_path.write_bytes(named)
                    need(validate(named_path)==0 and image_slots(named)==sa and is_compute(module(named_path),group))
                    jn=reflect_raw(named_path);need(reflection_schema(jn)==reflection_schema(ja))
                    need(all(signature(ja,slot)==signature(jn,slot) for slot,desc in enumerate(sorted(d)) if desc[0]==0))
                    h=tmp/"joint.comp.hlsl";need(command(["spirv-cross",str(named_path),"--hlsl","--shader-model","50","--output",str(h)]))
                    need(h.is_file() and not h.is_symlink() and 0<h.stat().st_size<=1024*1024)
                    source=rename_entry(h.read_text(encoding="utf-8"),k["name"]);h.write_text(source,encoding="utf-8")
                    tokens=hlsl_tokens(source)
                    dn=observed_names(jn,admitted);hn=sum(tokens[x]>0 for x in admitted.values())
                    ds=observed_names(jn,sm);hs=sum(tokens[x]>0 for x in sm.values())
                    name_stage[i][0]+=len(admitted);name_stage[i][1]+=dn;name_stage[i][2]+=hn
                    sampler_stage[i][0]+=len(sm);sampler_stage[i][1]+=ds;sampler_stage[i][2]+=hs
                    target=tmp/"joint.spv"
                    if not compile_named(h,target,k["name"],flag):result=0
                    elif validate(target)!=0:result=1
                    else:
                        try:
                            candidate=target.read_bytes();sc=image_slots(candidate);jc=reflect_raw(target)
                            need(set(sc)==set(sa) and is_compute(module(target),group))
                            need(reflection_schema(jc)==reflection_schema(jb))
                            verify_reflection(sc,jc)
                            need(all(signature(jb,slot)==signature(jc,slot) for slot,desc in enumerate(sorted(d)) if desc[0]==0))
                            cc=capabilities(candidate)[0]
                        except (ValueError,TypeError,KeyError,OSError):
                            result=2
                        else:
                            comparable[i]+=1;exact_caps=caps_exact(capabilities(direct)[0],capabilities(rt)[0],cc)
                            cap_exact[i]+=int(exact_caps)
                            fn=observed_names(jc,admitted);fs=observed_names(jc,sm)
                            name_stage[i][3]+=fn;sampler_stage[i][3]+=fs
                            name_population[i]+=len(admitted);sampler_population[i]+=len(sm)
                            for slot,desc in enumerate(sorted(d)):
                                candidate_counts[i][desc[0]][category(sa[slot],sc[slot])]+=1
                            result=outcome(sc==sa,exact_caps,dn==hn==fn==len(admitted),ds==hs==fs==len(sm))
                    outcomes[i][result]+=1
                    for slot,desc in enumerate(sorted(d)):
                        q=category(sa[slot],sb[slot]);counts[i][desc[0]][q]+=1
                        if q==3:resolved[i][desc[0]][result]+=1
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
    need(flag_entries==[0,14] and unique_repeated==[10,12] and group_count==4)
    need(name_admission==[[3,0,14],[12,0,44]] and samplers==samplers_changed==[3,4])
    return dict(status="COMPLETE_NONFFT_JOINT_RECONSTRUCTION",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,constant_buffer_rows=cb,
        direct_roundtrip_layout_counts=layouts,descriptor_class_order=list(CLASS_ORDER),
        original_image_category_order=list(CATEGORIES),original_image_counts=counts,
        outcome_order=list(OUTCOMES),entry_outcomes=outcomes,drift_descriptor_outcomes=resolved,
        comparable_candidate_entries=comparable,candidate_image_counts=candidate_counts,
        candidate_exact_capabilities=cap_exact,compiler_flag_entries=flag_entries,
        name_admission_order=["nonidentifier","collision","admitted"],name_admission_counts=name_admission,
        name_stage_order=["admitted","direct_reflected","hlsl_token","final_reflected"],original_name_stage_counts=name_stage,
        sampler_name_stage_counts=sampler_stage,original_name_comparable_population=name_population,sampler_name_comparable_population=sampler_population,
        source_sampler_declarations=samplers,source_sampler_names_restored=samplers_changed,
        unique_repeated_entry_counts=unique_repeated,repeated_name_groups=group_count,
        source_rehash_verified=True,non_name_binary_mutation=False,original_resource_bindings_verified=False,
        original_runtime_image_format_verified=False,device_feature_support_verified=False,
        original_runtime_indices_verified=False,multi_entry_object_assembly_verified=False,
        semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior_actual","prior_names","prior_samplers"):p.add_argument(k,type=Path)
    a=p.parse_args();phase="prior_receipt_and_paths"
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        for path,run in ((a.prior_actual,47205973579),(a.prior_names,47171020838),(a.prior_samplers,47182660735)):
            r=read(path,65536);need(r["actual_run"]==run and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"])
        o=read(a.prior_actual,65536)["observed"]
        need(o["entry_outcomes"]==[[4,0,0,0,0,0],[4,0,0,0,0,14]] and o["candidate_restored_drift"]==[0,22] and o["candidate_collateral_drift"]==[0,0] and o["synthetic_calibration_category"]==4)
        o=read(a.prior_names,65536)["observed"];need(o["name_admission_counts"]==[[3,0,14],[12,0,44]])
        o=read(a.prior_samplers,65536)["observed"];need(o["changed_samplers"]==[3,4] and o["pair_counts"]==[0,0,1,2])
        phase="synthetic_calibration";need(calibrate(a.scratch)==4)
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        phase="source_census";r=census(a.root,a.helper,a.compiler,a.scratch)
        r["synthetic_compiler_calibration"]=True;r["invalid_container_rejected"]=True
        phase="aggregate_write";s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_JOINT_RECONSTRUCTION "+s,flush=True)
    except Exception as exc:
        kinds=(NameError,ValueError,TypeError,KeyError,OSError,AssertionError,RuntimeError)
        kind=next((k.__name__ for k in kinds if type(exc) is k),"Other")
        print("GT_NONFFT_JOINT_RECONSTRUCTION_INCONCLUSIVE phase="+phase+" kind="+kind,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
