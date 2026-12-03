"""Test whether source-declared formatless writes are statically required.

Remove only the source's own capability 56 in a reversible private A/B.
In a separate private A/B add only that source-declared capability to the
already image-exact HLSL output. Neither test authorizes device features.
No original programs or shader payloads are published.
"""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path
import tempfile
import subprocess
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,command,reflection_schema,KINDS
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_constant_buffer_layout import chain,signature,layout_category
from scripts.gt_nonfft_resource_names import reflect_raw,hlsl_tokens,IDENT
from scripts.gt_nonfft_original_names import rename,original_names,observed_names,names_and_slots
from scripts.gt_nonfft_sampler_name_ab import paired_names
from scripts.gt_nonfft_image_type_format import image_slots,category,verify_reflection,CLASS_ORDER,CATEGORIES
from scripts.gt_nonfft_image_format_restore import population_index
from scripts.gt_nonfft_image_format_capability_ab import capabilities,mask,validate,add_reference_caps
from scripts.gt_nonfft_image_format_compiler_ab import caps_exact,slot_categories,calibrate
from scripts.gt_nonfft_joint_reconstruction import OUTCOMES,outcome,compile_named
from scripts.gt_nonfft_singleton_editor import read,rename_entry
from scripts.gt_zip2_payloads import fingerprint,safe

CAP_CAUSE=("mask_only","other_baseline_only","both")
TRIAL=("compile_rejected","validator_rejected","structural_rejected","image_drift","capability_drift","name_drift","exact")
NAME_CAUSE=("variable_name_missing","variable_exact_reflected_type","variable_exact_other_reflection","reflection_exact_hlsl_or_final")
NAME_TRIAL=("not_admitted","compile_rejected","validator_rejected","structural_rejected","image_or_capability_drift","name_drift","source_and_final_exact")

def cap_cause(ref,base,candidate):
    a=mask(ref)!=mask(candidate);b=(base-{55,56})!=(candidate-{55,56})
    need(a or b)
    return 2 if a and b else 0 if a else 1

def reflected_row(j,slot):
    rows=[r for k in KINDS for r in j.get(k,[]) if (r.get("set"),r.get("binding"))==(0,slot)]
    need(len(rows)==1)
    return rows[0]

def name_cause(raw,j,slot,wanted):
    _,_,names,slots=names_and_slots(raw)
    row=reflected_row(j,slot)
    if row.get("name")==wanted:return 3
    if names.get(slots[slot])!=wanted:return 0
    typ=j.get("types",{}).get(row.get("type"),{})
    return 1 if type(typ) is dict and row.get("name") and typ.get("name")==row.get("name") else 2

def cbuffer_repair(source,old,wanted):
    if not (isinstance(old,str) and isinstance(wanted,str) and IDENT.fullmatch(old) and IDENT.fullmatch(wanted) and old!=wanted):
        return None
    tok=hlsl_tokens(source)
    if tok[old]!=1 or tok[wanted]!=0:return None
    pattern=r"(?m)^([ \t]*cbuffer[ \t]+)"+re.escape(old)+r"(?=[ \t]*:[ \t]*register[ \t]*\([ \t]*b[0-9]+[ \t]*\))"
    if len(re.findall(pattern,source))!=1:return None
    text=re.sub(pattern,lambda m:m.group(1)+wanted,source,count=1)
    if hlsl_tokens(text)!=tok-Counter({old:1})+Counter({wanted:1}):return None
    return text

def trial_compile(h,target,k,group,flag,sa,ja,jb,d,ref,base,admitted,sm):
    if not compile_named(h,target,k["name"],flag):return 0,None
    if validate(target)!=0:return 1,None
    try:
        raw=target.read_bytes();sc=image_slots(raw);jc=reflect_raw(target)
        need(set(sc)==set(sa) and is_compute(module(target),group))
        need(reflection_schema(jc)==reflection_schema(jb))
        verify_reflection(sc,jc)
        need(all(signature(jb,slot)==signature(jc,slot) for slot,desc in enumerate(sorted(d)) if desc[0]==0))
        cc=capabilities(raw)[0]
    except (ValueError,TypeError,KeyError,OSError):return 2,None
    if sc!=sa:return 3,jc
    if not caps_exact(ref,base,cc):return 4,jc
    tok=hlsl_tokens(h.read_text(encoding="utf-8"))
    if (observed_names(jc,admitted)!=len(admitted) or observed_names(jc,sm)!=len(sm)
        or any(not tok[v] for v in list(admitted.values())+list(sm.values()))):return 5,jc
    return 6,jc


CAP_TEST=("validator_required","validator_other","abi_or_names_drift","static_exact","tool_error")

def remove_write_capability(raw):
    caps,end=capabilities(raw)
    need(56 in caps)
    needle=struct.pack("<II",(2<<16)|17,56)
    positions=[pos for pos in range(20,end,8) if raw[pos:pos+8]==needle]
    need(len(positions)==1)
    pos=positions[0];out=raw[:pos]+raw[pos+8:]
    need(out[:pos]+needle+out[pos:]==raw)
    need(capabilities(out)[0]==caps-{56} and image_slots(out)==image_slots(raw))
    return out

def compare_variant(raw,path,group,before,slots,d,expected_caps):
    path.write_bytes(raw);v=validate(path)
    if v!=0:return 0 if v in (2,3) else 4 if v==5 else 1
    try:
        j=reflect_raw(path)
        need(capabilities(raw)[0]==expected_caps and image_slots(raw)==slots)
        need(is_compute(module(path),group) and reflection_schema(j)==reflection_schema(before))
        verify_reflection(slots,j)
        need(all(signature(before,i)==signature(j,i) for i,x in enumerate(sorted(d)) if x[0]==0))
        # Compare reflected names of all descriptor rows, not just admitted names.
        need(all(reflected_row(before,i).get("name")==reflected_row(j,i).get("name") for i in slots))
    except (ValueError,TypeError,KeyError,OSError):return 2
    return 3

def control(scratch):
    # Authored controls distinguish an actually formatless write from a
    # concrete write whose capability is declared but not needed by spirv-val.
    src="""OpCapability Shader
OpCapability StorageImageWriteWithoutFormat
OpMemoryModel Logical GLSL450
OpEntryPoint GLCompute %main "main"
OpExecutionMode %main LocalSize 1 1 1
OpDecorate %image DescriptorSet 0
OpDecorate %image Binding 0
%void = OpTypeVoid
%fn = OpTypeFunction %void
%float = OpTypeFloat 32
%int = OpTypeInt 32 1
%v2 = OpTypeVector %int 2
%v4 = OpTypeVector %float 4
%im = OpTypeImage %float 2D 0 0 0 2 FORMAT
%ptr = OpTypePointer UniformConstant %im
%image = OpVariable %ptr UniformConstant
%zero = OpConstant %int 0
%f = OpConstant %float 1
%coord = OpConstantComposite %v2 %zero %zero
%color = OpConstantComposite %v4 %f %f %f %f
%main = OpFunction %void None %fn
%label = OpLabel
%loaded = OpLoad %im %image
OpImageWrite %loaded %coord %color
OpReturn
OpFunctionEnd
"""
    with tempfile.TemporaryDirectory(prefix="gt-cap-necessity-control-",dir=scratch) as td:
        p=Path(td);out=[]
        for fmt in ("Unknown","Rgba32f"):
            asm=p/"control.spvasm";spv=p/"control.spv";asm.write_text(src.replace("FORMAT",fmt),encoding="utf-8")
            need(command(["spirv-as","--target-env","vulkan1.1",str(asm),"-o",str(spv)]) and validate(spv)==0)
            raw=spv.read_bytes();edited=remove_write_capability(raw);spv.write_bytes(edited)
            out.append(validate(spv))
            restored,m=add_reference_caps(raw,edited)
            need(m==2 and image_slots(restored)==image_slots(raw) and capabilities(restored)[0]==capabilities(raw)[0])
            spv.write_bytes(restored);need(validate(spv)==0)
        need(out==[2,0])
    return True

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
    causes=[[0]*3 for _ in range(2)];mask_pairs=[[[0]*4 for _ in range(4)] for _ in range(2)]
    cap_trials=[[0]*7 for _ in range(2)];name_causes=[[0]*4 for _ in range(5)];name_trials=[0]*7
    necessity=[[0]*5 for _ in range(2)];addition=[[0]*5 for _ in range(2)];name_preserved=[0,0];pair_counts=[[[0]*5 for _ in range(5)] for _ in range(2)]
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
                            if result==3:
                                need(sc==sa and not exact_caps and not flag)
                                rc=capabilities(direct)[0];bc=capabilities(rt)[0]
                                causes[i][cap_cause(rc,bc,cc)]+=1
                                mask_pairs[i][mask(rc)][mask(cc)]+=1
                                # Prior actual rejected the global format flag on all five.
                                # Do not repeat that experiment; test declaration necessity instead.
                                need(mask(rc)==2 and mask(cc)==0 and cap_cause(rc,bc,cc)==0)
                                r=compare_variant(remove_write_capability(direct),tmp/"minimal-reference.spv",group,ja,sa,d,rc-{56})
                                necessity[i][r]+=1
                                edited,m=add_reference_caps(direct,candidate);need(m==2)
                                q=compare_variant(edited,tmp/"source-declared-candidate.spv",group,jc,sa,d,cc|{56})
                                addition[i][q]+=1;pair_counts[i][r][q]+=1
                                if q==3:
                                    need(caps_exact(rc,bc,capabilities(edited)[0]))
                                    if dn==hn==fn==len(admitted) and ds==hs==fs==len(sm):name_preserved[i]+=1
                            elif result==4:
                                need(exact_caps and sc==sa and ds==hs==fs==len(sm))
                                missing=[slot for slot,name in admitted.items() if observed_names(jn,{slot:name})!=1 or not tokens[name] or observed_names(jc,{slot:name})!=1]
                                need(len(missing)==1)
                                slot=missing[0];wanted=admitted[slot];cl=sorted(d)[slot][0]
                                cause=name_cause(named,jn,slot,wanted);name_causes[cl][cause]+=1
                                fixed=None
                                if cl==0 and cause==1:
                                    fixed=cbuffer_repair(source,reflected_row(jn,slot).get("name"),wanted)
                                if fixed is None:name_trials[0]+=1
                                else:
                                    src=tmp/"cbuffer-repaired.comp.hlsl";src.write_text(fixed,encoding="utf-8")
                                    tr,_=trial_compile(src,tmp/"cbuffer-repaired.spv",k,group,flag,sa,ja,jb,d,capabilities(direct)[0],capabilities(rt)[0],admitted,sm)
                                    # TRIAL image/capability categories share one name-trial bucket.
                                    name_trials[(1,2,3,4,4,5,6)[tr]]+=1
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
    need(outcomes==[[0,0,0,1,1,2],[0,0,0,4,0,14]])
    need([sum(x) for x in causes]==[1,4] and [sum(x) for x in necessity]==[1,4] and [sum(x) for x in addition]==[1,4])
    need(sum(sum(x) for x in name_causes)==sum(name_trials)==1)
    return dict(status="COMPLETE_NONFFT_CAPABILITY_NECESSITY_AB",source_owners=3,source_bytes=236709884,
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
        capability_cause_order=list(CAP_CAUSE),capability_causes=causes,capability_reference_candidate_mask_pairs=mask_pairs,
        capability_test_order=list(CAP_TEST),reference_removal_outcomes=necessity,candidate_addition_outcomes=addition,
        paired_removal_addition_outcomes=pair_counts,candidate_addition_joint_names_exact=name_preserved,
        name_cause_order=list(NAME_CAUSE),name_causes_by_descriptor_class=name_causes,
        name_trial_order=list(NAME_TRIAL),name_source_repair_trials=name_trials,
        source_rehash_verified=True,private_capability_declaration_mutation_only=True,original_resource_bindings_verified=False,
        original_runtime_image_format_verified=False,device_feature_support_verified=False,
        original_runtime_indices_verified=False,multi_entry_object_assembly_verified=False,
        semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior_actual","prior_names","prior_samplers","prior_joint","prior_residual"):p.add_argument(k,type=Path)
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
        r=read(a.prior_joint,65536);need(r["actual_run"]==47207599103 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"])
        o=r["observed"];need(o["entry_outcomes"]==[[0,0,0,1,1,2],[0,0,0,4,0,14]] and o["candidate_exact_capabilities"]==[3,14])
        r=read(a.prior_residual,65536);need(r["actual_run"]==47209291564 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"])
        o=r["observed"];need(o["capability_causes"]==[[1,0,0],[4,0,0]] and o["capability_alternate_flag_trials"]==[[0,0,0,1,0,0,0],[0,0,0,4,0,0,0]] and o["name_source_repair_trials"]==[0,0,0,0,0,0,1])
        phase="synthetic_calibration";need(calibrate(a.scratch)==4 and control(a.scratch))
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        phase="source_census";r=census(a.root,a.helper,a.compiler,a.scratch)
        r["synthetic_compiler_calibration"]=True;r["synthetic_capability_necessity_calibration"]=True;r["invalid_container_rejected"]=True
        phase="aggregate_write";s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_CAPABILITY_NECESSITY_AB "+s,flush=True)
    except Exception as exc:
        kinds=(NameError,ValueError,TypeError,KeyError,OSError,AssertionError,RuntimeError)
        kind=next((k.__name__ for k in kinds if type(exc) is k),"Other")
        print("GT_NONFFT_CAPABILITY_NECESSITY_AB_INCONCLUSIVE phase="+phase+" kind="+kind,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
