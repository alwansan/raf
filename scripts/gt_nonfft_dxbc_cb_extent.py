"""Read original SM5.0 DXBC constant-buffer declaration extents, not member semantics.

Public format reference: Microsoft DirectX-Headers,
include/directx/D3D12TokenizedProgramFormat.hpp, SM4/5 constant buffer
declaration and custom-data instruction formats. DCL_CONSTANT_BUFFER=89,
CUSTOMDATA=53. Size is a count of 16-byte vectors; zero means unknown.
Only ordinary immediate 2D declarations are admitted. No shader bytes,
indices, sizes, names or private reflection details leave the runner.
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
from scripts.probe_directx_shader_bridge import inspect_dxbc

DCL=89
CUSTOM=53
CATEGORIES=("unknown_zero_extent","reflected_size_unavailable","exact_both","both_smaller","both_larger","mixed")

def declarations_words(words):
    need(len(words)>=2 and len(words)<=4*1024*1024)
    need(words[0]==0x00050050 and words[1]==len(words))
    out={};i=2
    while i<len(words):
        tok=words[i];opcode=tok&0x7ff
        if opcode==CUSTOM:
            need(i+1<len(words));n=words[i+1];need(n>=2)
        else:
            n=(tok>>24)&0x7f;need(n>=1)
        need(i+n<=len(words))
        if opcode==DCL:
            need(n==4 and (tok&0x80fff000)==0)
            operand,slot,count=words[i+1:i+4]
            # type CONSTANT_BUFFER=8, dimension 2, both indices immediate32;
            # no extension. Component selection bits do not affect declaration extent.
            need((operand>>12)&0xff==8 and (operand>>20)&3==2 and operand>>22==0)
            need(0<=slot<=65535 and 0<=count<=4096 and slot not in out)
            out[slot]=(count,bool(tok&0x800))
            need(len(out)<=128)
        i+=n
    need(i==len(words))
    return out

def declarations(raw):
    need(inspect_dxbc(raw)["container"]=="DXBC")
    count=struct.unpack_from("<I",raw,28)[0]
    offsets=struct.unpack_from("<"+"I"*count,raw,32)
    chunks=[]
    for off in offsets:
        if raw[off:off+4] in (b"SHDR",b"SHEX"):
            size=struct.unpack_from("<I",raw,off+4)[0]
            need(size>=8 and size%4==0)
            chunks.append(struct.unpack_from("<"+"I"*(size//4),raw,off+8))
    need(len(chunks)==1)
    return declarations_words(chunks[0])

def extent_category(vectors,a,b):
    need(type(vectors) is int and 0<=vectors<=4096)
    if vectors==0:return 0
    if a is None or b is None:return 1
    n=vectors*16
    if a==b==n:return 2
    if a<n and b<n:return 3
    if a>n and b>n:return 4
    return 5

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];cb=[0,0];descriptors=[0,0]
    layouts=[[0]*5 for _ in range(2)];extents=[[[0]*6 for _ in range(2)] for _ in range(2)]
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
                declared=declarations(binary)
                need(set(declared)==set(points[0])=={r[2] for r in d if r[0]==0})
                with tempfile.TemporaryDirectory(prefix="gt-cb-layout-",dir=scratch) as td:
                    ja,jb=chain(binary,group,d,compiler,Path(td))
                slots={v:j for j,v in enumerate(sorted(d))}
                for row in rows:
                    slot=slots[(0,0,row["bindPoint"],1)]
                    sa,sb=signature(ja,slot),signature(jb,slot)
                    layouts[i][layout_category(sa,sb)]+=1;cb[i]+=1
                    vectors,dynamic=declared[row["bindPoint"]]
                    extents[i][int(dynamic)][extent_category(vectors,sa[0],sb[0])]+=1
        del env
    need(seen==set(PINS) and cohort==[4,18] and descriptors==[20,60] and cb==[4,12])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    need(layouts==[[4,0,0,0,0],[12,0,0,0,0]])
    return dict(status="COMPLETE_NONFFT_DXBC_CB_EXTENT",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,constant_buffer_rows=cb,
        original_cb_declaration_slot_join_verified=True,direct_roundtrip_layout_counts=layouts,
        access_pattern_order=["immediate_indexed","dynamic_indexed"],extent_category_order=list(CATEGORIES),
        extent_counts=extents,source_rehash_verified=True,original_resource_bindings_verified=False,
        original_constant_buffer_member_layout_verified=False,semantic_or_numeric_parity=False,
        production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior_layout"):p.add_argument(k,type=Path)
    a=p.parse_args()
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        r=read(a.prior_layout,65536);need(r["actual_run"]==47193324917 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"])
        o=r["observed"];need(o["layout_counts"]==[[4,0,0,0,0],[12,0,0,0,0]] and o["source_rehash_verified"])
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        r=census(a.root,a.helper,a.compiler,a.scratch);r["invalid_container_rejected"]=True
        s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_DXBC_CB_EXTENT "+s,flush=True)
    except Exception:
        print("GT_NONFFT_DXBC_CB_EXTENT_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
