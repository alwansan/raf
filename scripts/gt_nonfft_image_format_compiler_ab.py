"""Test an actual HLSL compiler route for source-reference storage image formats.

No binary mutation: the same private SPIRV-Cross HLSL is recompiled with
glslang --no-storage-format. Accept only full static reference/ABI equality.
No runtime device format, feature support, or numerical equivalence inferred.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,command,reflection_schema
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_constant_buffer_layout import chain,signature,layout_category
from scripts.gt_nonfft_resource_names import reflect_raw
from scripts.gt_nonfft_image_type_format import image_slots,category,verify_reflection,CLASS_ORDER,CATEGORIES
from scripts.gt_nonfft_image_format_restore import population_index
from scripts.gt_nonfft_image_format_capability_ab import capabilities,mask,validate
from scripts.gt_nonfft_singleton_editor import read
from scripts.gt_zip2_payloads import fingerprint,safe

OUTCOMES=("baseline_already_exact","compile_rejected","validator_rejected",
    "reflection_or_workgroup_rejected","image_or_capability_drift","source_candidate_exact")
CALIBRATION=("baseline_inconclusive","flag_compile_rejected","flag_validator_rejected",
    "flag_no_exact_formatless_write","formatless_write_exact")

def compile_hlsl(src,out,flag=False):
    args=["glslangValidator","-V","-D","-S","comp","-e","main"]
    if flag:args.append("--no-storage-format")
    return command(args+["-o",str(out),str(src)]) and out.is_file() and not out.is_symlink() and 20<=out.stat().st_size<=8*1024*1024

def slot_categories(a,b):
    need(set(a)==set(b))
    return [category(a[k],b[k]) for k in sorted(a)]

def caps_exact(reference,baseline,candidate):
    # Only the two formatless capability bits may differ from baseline.
    return mask(candidate)==mask(reference) and (candidate-{55,56})==(baseline-{55,56})

def calibrate(scratch):
    hlsl="""RWTexture2D<float4> target : register(u0);
[numthreads(1,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
    target[id.xy] = float4(1.0,2.0,3.0,4.0);
}
"""
    with tempfile.TemporaryDirectory(prefix="gt-nsf-control-",dir=scratch) as td:
        p=Path(td);src=p/"control.comp.hlsl";src.write_text(hlsl,encoding="utf-8")
        a,b=p/"baseline.spv",p/"flag.spv"
        if not compile_hlsl(src,a) or validate(a)!=0:return 0
        ar=a.read_bytes();sa=image_slots(ar);ca=capabilities(ar)[0]
        if set(sa)!={0} or category(sa[0],sa[0])!=1 or mask(ca)!=0:return 0
        if not compile_hlsl(src,b,True):return 1
        if validate(b)!=0:return 2
        br=b.read_bytes();sb=image_slots(br);cb=capabilities(br)[0]
        if set(sb)!={0} or category(sa[0],sb[0])!=3 or sb[0][1]!=0 or mask(cb)!=2:return 3
        if not (is_compute(module(a),[1,1,1]) and is_compute(module(b),[1,1,1])):return 3
        if reflection_schema(reflect_raw(a))!=reflection_schema(reflect_raw(b)):return 3
        if (ca-{55,56})!=(cb-{55,56}):return 3
        return 4

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];cb=[0,0];descriptors=[0,0]
    layouts=[[0]*5 for _ in range(2)];counts=[[[0]*8 for _ in range(5)] for _ in range(2)]
    image_population=[[[0]*3 for _ in range(2)] for _ in range(2)]
    outcomes=[[0]*6 for _ in range(2)];resolved=[[[0]*6 for _ in range(5)] for _ in range(2)]
    candidate_counts=[[[0]*8 for _ in range(5)] for _ in range(2)]
    comparable=[0,0];cap_masks=[[0]*4 for _ in range(2)];cap_exact=[0,0]
    collateral=[0,0];restored=[0,0]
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
                    changed=[slot for slot in sa if category(sa[slot],sb[slot])==3]
                    need(all(x in (0,1,2,3) for x in slot_categories(sa,sb)))
                    result=0
                    if changed:
                        direct_caps=capabilities(direct)[0];base_caps=capabilities(rt)[0]
                        need(mask(direct_caps)==2 and mask(base_caps)==0)
                        target=tmp/"formatless-compiler.spv"
                        if not compile_hlsl(tmp/"converted.comp.hlsl",target,True):result=1
                        elif validate(target)!=0:result=2
                        else:
                            try:
                                candidate=target.read_bytes();sc=image_slots(candidate);jc=reflect_raw(target)
                                need(set(sc)==set(sa) and is_compute(module(target),group))
                                need(reflection_schema(jc)==reflection_schema(jb))
                                verify_reflection(sc,jc)
                                need(all(signature(jb,slot)==signature(jc,slot) for slot,desc in enumerate(sorted(d)) if desc[0]==0))
                                cc=capabilities(candidate)[0]
                            except (ValueError,TypeError,KeyError,OSError):
                                result=3
                            else:
                                comparable[i]+=1;cap_masks[i][mask(cc)]+=1
                                exact_caps=caps_exact(direct_caps,base_caps,cc)
                                cap_exact[i]+=int(exact_caps)
                                for slot,desc in enumerate(sorted(d)):
                                    q=category(sa[slot],sc[slot]);candidate_counts[i][desc[0]][q]+=1
                                    if slot not in changed and q not in (0,1,2):collateral[i]+=1
                                    if slot in changed and q in (1,2):restored[i]+=1
                                result=5 if sc==sa and exact_caps else 4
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
    need([row[0] for row in outcomes]==[4,4] and sum(outcomes[1][1:])==14)
    return dict(status="COMPLETE_NONFFT_IMAGE_FORMAT_COMPILER_AB",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,constant_buffer_rows=cb,
        direct_roundtrip_layout_counts=layouts,descriptor_class_order=list(CLASS_ORDER),
        original_image_category_order=list(CATEGORIES),original_image_counts=counts,
        outcome_order=list(OUTCOMES),entry_outcomes=outcomes,drift_descriptor_outcomes=resolved,
        comparable_candidate_entries=comparable,candidate_image_counts=candidate_counts,
        candidate_capability_masks=cap_masks,candidate_exact_capabilities=cap_exact,
        candidate_collateral_drift=collateral,candidate_restored_drift=restored,
        source_rehash_verified=True,binary_mutation=False,original_resource_bindings_verified=False,
        original_runtime_image_format_verified=False,device_feature_support_verified=False,
        semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior_actual"):p.add_argument(k,type=Path)
    a=p.parse_args();phase="prior_receipt_and_paths"
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        prior=read(a.prior_actual,65536);need(prior["actual_run"]==47203994554 and prior["conclusions"]["actual"]=="success" and prior["private_cleanup_success"])
        o=prior["observed"];need(o["capability_retry_outcomes"]==[[4,0,0,0,0],[4,0,0,0,14]] and o["added_capability_masks"]==[[0,0,0,0],[0,0,14,0]])
        need(o["synthetic_calibration"] and o["source_rehash_verified"])
        phase="synthetic_calibration";cal=calibrate(a.scratch)
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        phase="source_census";r=census(a.root,a.helper,a.compiler,a.scratch)
        r["synthetic_calibration_order"]=list(CALIBRATION);r["synthetic_calibration_category"]=cal;r["invalid_container_rejected"]=True
        phase="aggregate_write";s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_IMAGE_FORMAT_COMPILER_AB "+s,flush=True)
    except Exception as exc:
        kinds=(NameError,ValueError,TypeError,KeyError,OSError,AssertionError,RuntimeError)
        kind=next((k.__name__ for k in kinds if type(exc) is k),"Other")
        print("GT_NONFFT_IMAGE_FORMAT_COMPILER_AB_INCONCLUSIVE phase="+phase+" kind="+kind,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
