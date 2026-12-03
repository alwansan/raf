"""Private, source-reference capability-only A/B after format-only rejection.

Only OpCapability 55/56 explicitly present in the validated direct module
may be added. Static validation is not Android feature enablement or parity.
All binaries and validator diagnostics remain temporary and private.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,command,reflection_schema
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_constant_buffer_layout import chain,signature,layout_category
from scripts.gt_nonfft_resource_names import reflect_raw
from scripts.gt_nonfft_image_type_format import image_slots,category,verify_reflection,CLASS_ORDER,CATEGORIES
from scripts.gt_nonfft_image_format_restore import make_candidate,transition,population_index,OUTCOMES,TRANSITIONS
from scripts.gt_nonfft_singleton_editor import read
from scripts.gt_zip2_payloads import fingerprint,safe

CAPS={55,56}  # SPIR-V StorageImageReadWithoutFormat / StorageImageWriteWithoutFormat.
DIAGS=("valid","read_without_format","write_without_format","both_formatless","other","tool_error")
RETRY=("not_applicable","no_reference_capability","validator_rejected","reflection_rejected","static_candidate_valid")

def capabilities(raw):
    need(type(raw) is bytes and 20<=len(raw)<=8*1024*1024 and len(raw)%4==0)
    words=struct.unpack("<"+"I"*(len(raw)//4),raw)
    need(words[0]==0x07230203 and 0<words[3]<=2**24)
    pos=5;end=5;caps=set();prefix=True
    while pos<len(words):
        n=words[pos]>>16;op=words[pos]&65535
        need(1<=n<=len(words)-pos)
        if op==17:
            need(prefix and n==2 and words[pos+1] not in caps)
            caps.add(words[pos+1]);end=pos+n
        else:prefix=False
        pos+=n
    need(1 in caps)
    return caps,end*4

def mask(caps):
    return int(55 in caps)+2*int(56 in caps)

def add_reference_caps(direct,candidate):
    dc,_=capabilities(direct);cc,end=capabilities(candidate)
    delta=sorted((dc-cc)&CAPS)
    if not delta:return candidate,0
    insert=b"".join(struct.pack("<II",(2<<16)|17,x) for x in delta)
    out=candidate[:end]+insert+candidate[end:]
    need(out[:end]+out[end+len(insert):]==candidate)
    need(capabilities(out)[0]==cc|set(delta))
    need(image_slots(out)==image_slots(candidate))
    return out,mask(set(delta))

def diagnostic(code,stderr):
    if code==0:return 0
    if code is None or type(stderr) is not bytes or len(stderr)>512*1024:return 5
    # Only the validator's error headline, not the disassembly or resource names.
    headline=stderr.splitlines()[0] if stderr.splitlines() else b""
    a=b"StorageImageReadWithoutFormat" in headline
    b=b"StorageImageWriteWithoutFormat" in headline
    return 3 if a and b else 1 if a else 2 if b else 4

def validate(path):
    try:
        p=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(path)],capture_output=True,timeout=35,check=False)
        return diagnostic(p.returncode,p.stderr)
    except (OSError,subprocess.TimeoutExpired):return 5

def calibrate(scratch):
    template="""OpCapability Shader
{caps}OpMemoryModel Logical GLSL450
OpEntryPoint GLCompute %main "main"
OpExecutionMode %main LocalSize 1 1 1
OpDecorate %image DescriptorSet 0
OpDecorate %image Binding 0
%void = OpTypeVoid
%fn = OpTypeFunction %void
%float = OpTypeFloat 32
%int = OpTypeInt 32 1
%v2i = OpTypeVector %int 2
%v4f = OpTypeVector %float 4
%it = OpTypeImage %float 2D 0 0 0 2 {fmt}
%ptr = OpTypePointer UniformConstant %it
%image = OpVariable %ptr UniformConstant
%zero = OpConstant %int 0
%coord = OpConstantComposite %v2i %zero %zero
%main = OpFunction %void None %fn
%label = OpLabel
%im = OpLoad %it %image
%val = OpImageRead %v4f %im %coord
OpImageWrite %im %coord %val
OpReturn
OpFunctionEnd
"""
    with tempfile.TemporaryDirectory(prefix="gt-cap-control-",dir=scratch) as td:
        p=Path(td)
        for name,caps,fmt in (("direct","OpCapability StorageImageReadWithoutFormat\nOpCapability StorageImageWriteWithoutFormat\n","Unknown"),("roundtrip","","Rgba32f")):
            src=p/(name+".spvasm");dst=p/(name+".spv")
            src.write_text(template.format(caps=caps,fmt=fmt),encoding="utf-8")
            need(command(["spirv-as","--target-env","vulkan1.1",str(src),"-o",str(dst)]))
            need(validate(dst)==0)
        a=(p/"direct.spv").read_bytes();b=(p/"roundtrip.spv").read_bytes()
        k,raw,n=make_candidate(a,b);need(k==5 and n==1)
        f=p/"format.spv";f.write_bytes(raw);d=validate(f);need(d in (1,2,3))
        corrected,m=add_reference_caps(a,raw);need(m==3)
        f=p/"restored.spv";f.write_bytes(corrected);need(validate(f)==0)
    return True

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];cb=[0,0];descriptors=[0,0]
    layouts=[[0]*5 for _ in range(2)];counts=[[[0]*8 for _ in range(5)] for _ in range(2)]
    image_population=[[[0]*3 for _ in range(2)] for _ in range(2)]
    outcomes=[[0]*6 for _ in range(2)];resolved=[[[0]*6 for _ in range(5)] for _ in range(2)]
    transitions=[[[0]*3 for _ in range(5)] for _ in range(2)];edit_words=[0,0]
    diag=[[0]*6 for _ in range(2)];retry=[[0]*5 for _ in range(2)]
    direct_caps=[[0]*4 for _ in range(2)];roundtrip_caps=[[0]*4 for _ in range(2)];added_caps=[[0]*4 for _ in range(2)]
    retry_diags=[[0]*6 for _ in range(2)];retry_drift=[[[0]*5 for _ in range(5)] for _ in range(2)]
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
                    attempt=0
                    if result==5:
                        target=tmp/"format-only.spv";target.write_bytes(candidate)
                        verdict=validate(target);need(verdict in (1,2,3,4))
                        diag[i][verdict]+=1;result=3
                        da,_=capabilities(direct);db,_=capabilities(rt)
                        direct_caps[i][mask(da)]+=1;roundtrip_caps[i][mask(db)]+=1
                        fixed,added=add_reference_caps(direct,candidate);added_caps[i][added]+=1
                        if not added:attempt=1
                        else:
                            target=tmp/"capability-only.spv";target.write_bytes(fixed)
                            second=validate(target);need(second!=5);retry_diags[i][second]+=1
                            if second:attempt=2
                            else:
                                try:
                                    jc=reflect_raw(target)
                                    need(is_compute(module(target),group) and reflection_schema(jc)==reflection_schema(jb))
                                    verify_reflection(image_slots(fixed),jc)
                                    need(image_slots(fixed)==sa)
                                    need(all(signature(jb,slot)==signature(jc,slot) for slot,desc in enumerate(sorted(d)) if desc[0]==0))
                                except (ValueError,TypeError,KeyError,OSError):
                                    attempt=3
                                else:attempt=4
                    retry[i][attempt]+=1
                    outcomes[i][result]+=1
                    for slot,desc in enumerate(sorted(d)):
                        if category(sa[slot],sb[slot])==3:
                            transitions[i][desc[0]][transition(sa[slot],sb[slot])]+=1
                            resolved[i][desc[0]][result]+=1
                            retry_drift[i][desc[0]][attempt]+=1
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
    need(outcomes==[[4,0,0,0,0,0],[4,0,0,14,0,0]])
    need(sum(diag[1])==14 and sum(added_caps[1])==14 and retry[1][0]==4)
    return dict(status="COMPLETE_NONFFT_IMAGE_FORMAT_CAPABILITY_AB",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,constant_buffer_rows=cb,
        direct_roundtrip_layout_counts=layouts,descriptor_class_order=list(CLASS_ORDER),
        original_image_category_order=list(CATEGORIES),original_image_counts=counts,
        outcome_order=list(OUTCOMES),entry_outcomes=outcomes,drift_descriptor_outcomes=resolved,
        transition_order=list(TRANSITIONS),format_transitions=transitions,
        validated_format_words_changed=edit_words,source_rehash_verified=True,
        diagnostic_order=list(DIAGS),format_only_diagnostics=diag,retry_order=list(RETRY),capability_retry_outcomes=retry,
        capability_mask_order=["neither","read","write","both"],direct_capability_masks=direct_caps,
        roundtrip_capability_masks=roundtrip_caps,added_capability_masks=added_caps,retry_diagnostics=retry_diags,
        retry_drift_descriptor_outcomes=retry_drift,device_feature_support_verified=False,
        format_only_reversible_candidate_verified=True,original_resource_bindings_verified=False,
        original_runtime_image_format_verified=False,semantic_or_numeric_parity=False,
        production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior_actual"):p.add_argument(k,type=Path)
    a=p.parse_args();phase="prior_receipt_and_paths"
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        prior=read(a.prior_actual,65536);need(prior["actual_run"]==47202227317 and prior["conclusions"]["actual"]=="success" and prior["private_cleanup_success"])
        o=prior["observed"];need(o["entry_outcomes"]==[[4,0,0,0,0,0],[4,0,0,14,0,0]] and o["validated_format_words_changed"]==[0,0])
        need(o["format_transitions"][1][1]==[6,0,0] and o["format_transitions"][1][3]==[16,0,0])
        phase="synthetic_calibration";need(calibrate(a.scratch))
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        phase="source_census";r=census(a.root,a.helper,a.compiler,a.scratch)
        r["synthetic_calibration"]=True;r["invalid_container_rejected"]=True
        phase="aggregate_write";s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_IMAGE_FORMAT_CAPABILITY_AB "+s,flush=True)
    except Exception as exc:
        kinds=(NameError,ValueError,TypeError,KeyError,OSError,AssertionError,RuntimeError)
        kind=next((k.__name__ for k in kinds if type(exc) is k),"Other")
        print("GT_NONFFT_IMAGE_FORMAT_CAPABILITY_AB_INCONCLUSIVE phase="+phase+" kind="+kind,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
