"""NonFFT constant-buffer layout comparison on the authenticated explicit A map.

Ignore names and module-local type IDs, but retain reflected block size,
ordered member types, offsets, array and matrix strides and major order.
Unsupported layouts are counted, never equated. Source size-key presence
is an observation, not proof that a metadata value is a byte size.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,reflection_schema,command
from scripts.gt_nonfft_resource_names import reflect_raw
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_explicit_bindings import expected,partition
from scripts.gt_nonfft_resource_index_fields import need,rdef_category
from scripts.gt_nonfft_singleton_editor import read
from scripts.gt_zip2_payloads import fingerprint,safe

SIZE_KEYS=("size","byteSize","bufferSize","dataSize","sizeInBytes","byteCount","m_Size")
MEMBER_KEYS=("params","parameters","members","variables")
SIZE_CATS=("absent","invalid","reflection_size_unavailable","both_equal","direct_only_equal","roundtrip_only_equal","neither_equal")
LAYOUT_CATS=("exact","size_drift","member_layout_drift","both_drift","unsupported")
TYPE=re.compile(r"(?:bool|int|uint|float|double|half|[iu]nt(?:8|16|32|64)_t|[biudfh]?vec[2-4]|[dfh]?mat[2-4](?:x[2-4])?)\Z")
MATRIX=re.compile(r"[dfh]?mat[2-4](?:x[2-4])?\Z")
LIMIT=16*1024*1024

def bounded(v,minimum=0,maximum=LIMIT):
    need(type(v) is int and minimum<=v<=maximum)
    return v

def optional_size(row):
    n=row.get("block_size")
    return n if type(n) is int and 0<=n<=LIMIT else None

def shape(types,key,active=(),budget=None):
    if budget is None:budget=[0]
    need(type(key) is str and len(key)<=128 and len(active)<=12 and key not in active)
    if key not in types:
        need(TYPE.fullmatch(key) is not None)
        return ("primitive",key)
    t=types[key];need(type(t) is dict and type(t.get("members")) is list and len(t["members"])<=256)
    out=[]
    for m in t["members"]:
        budget[0]+=1;need(budget[0]<=2048 and type(m) is dict)
        # Unknown layout-bearing decorations must not be silently treated as equal.
        need(set(m)<={"name","type","offset","array","array_size_is_literal","array_stride","matrix_stride","row_major","column_major"})
        ty=m.get("type");off=bounded(m.get("offset"))
        arr=m.get("array",[]);lit=m.get("array_size_is_literal",[])
        need(type(arr) is list and len(arr)<=8 and type(lit) is list and len(arr)==len(lit))
        need(all(type(x) is int and 1<=x<=LIMIT for x in arr) and all(x is True for x in lit))
        astr=m.get("array_stride");mstr=m.get("matrix_stride")
        need((not arr and astr is None) or (bool(arr) and bounded(astr,1)>0))
        matrix=type(ty) is str and MATRIX.fullmatch(ty) is not None
        need((not matrix and mstr is None) or (matrix and bounded(mstr,1)>0))
        rm=m.get("row_major",False);cm=m.get("column_major",False)
        need(type(rm) is bool and type(cm) is bool and not (rm and cm) and (matrix or not (rm or cm)))
        out.append((off,tuple(arr),astr,mstr,rm,shape(types,ty,active+(key,),budget)))
    return ("struct",tuple(out))

def signature(j,slot):
    rows=[r for r in j.get("ubos",[]) if (r.get("set"),r.get("binding"))==(0,slot)]
    need(len(rows)==1)
    row=rows[0];size=optional_size(row)
    try:
        types=j.get("types");need(type(types) is dict and len(types)<=4096)
        need(size is not None and row.get("type") in types)
        return size,shape(types,row["type"])
    except (ValueError,TypeError,KeyError):
        return size,None

def layout_category(a,b):
    if a[0] is None or b[0] is None or a[1] is None or b[1] is None:return 4
    size=a[0]!=b[0];members=a[1]!=b[1]
    return 3 if size and members else 1 if size else 2 if members else 0

def size_category(row,key,a,b):
    if key not in row:return 0
    n=row[key]
    if type(n) is not int or not 0<=n<=LIMIT:return 1
    if a is None or b is None:return 2
    return 3 if n==a==b else 4 if n==a else 5 if n==b else 6

def member_category(row,key):
    if key not in row:return 0
    v=row[key]
    if type(v) is not list or len(v)>2048 or any(type(x) is not dict for x in v):return 1
    return 2 if not v else 3

def chain(raw,group,d,compiler,tmp):
    want=expected(d,"A")
    p=subprocess.run([str(compiler),"A"],input=raw,capture_output=True,timeout=35,check=False)
    need(p.returncode==0 and 20<=len(p.stdout)<=8*1024*1024)
    a=tmp/"direct.spv";a.write_bytes(p.stdout);h=tmp/"converted.comp.hlsl";b=tmp/"roundtrip.spv"
    need(command(["spirv-val","--target-env","vulkan1.1",str(a)]) and is_compute(module(a),group))
    ja=reflect_raw(a);need(partition(want,ja)==[len(d),0,0,0])
    need(command(["spirv-cross",str(a),"--hlsl","--shader-model","50","--output",str(h)]))
    need(h.is_file() and not h.is_symlink() and 0<h.stat().st_size<=1024*1024)
    need(command(["glslangValidator","-V","-D","-S","comp","-e","main","-o",str(b),str(h)]))
    need(command(["spirv-val","--target-env","vulkan1.1",str(b)]) and is_compute(module(b),group))
    jb=reflect_raw(b);need(partition(want,jb)==[len(d),0,0,0] and reflection_schema(ja)==reflection_schema(jb))
    return ja,jb

def census(root,helper,compiler,scratch):
    import UnityPy
    seen=set();cohort=[0,0];cb=[0,0];descriptors=[0,0]
    layouts=[[0]*5 for _ in range(2)];sizes=[[[0]*7 for _ in SIZE_KEYS] for _ in range(2)]
    members=[[[0]*4 for _ in MEMBER_KEYS] for _ in range(2)]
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
                    ja,jb=chain(binary,group,d,compiler,Path(td))
                slots={v:j for j,v in enumerate(sorted(d))}
                for row in rows:
                    slot=slots[(0,0,row["bindPoint"],1)]
                    sa,sb=signature(ja,slot),signature(jb,slot)
                    layouts[i][layout_category(sa,sb)]+=1;cb[i]+=1
                    for j,key in enumerate(SIZE_KEYS):sizes[i][j][size_category(row,key,sa[0],sb[0])]+=1
                    for j,key in enumerate(MEMBER_KEYS):members[i][j][member_category(row,key)]+=1
        del env
    need(seen==set(PINS) and cohort==[4,18] and descriptors==[20,60] and cb==[4,12])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    return dict(status="COMPLETE_NONFFT_CONSTANT_BUFFER_LAYOUT",source_owners=3,source_bytes=236709884,
        original_objects=9,nonfft_objects=8,nonfft_entries=22,fft_entries_not_replayed=20,
        cohort_entries=cohort,original_descriptors=descriptors,constant_buffer_rows=cb,structural_roundtrip_match=22,
        layout_category_order=list(LAYOUT_CATS),layout_counts=layouts,source_size_key_order=list(SIZE_KEYS),
        size_category_order=list(SIZE_CATS),source_size_counts=sizes,source_member_key_order=list(MEMBER_KEYS),
        member_category_order=["absent","invalid","empty_list","nonempty_dict_list"],source_member_counts=members,
        source_rehash_verified=True,original_resource_bindings_verified=False,original_constant_buffer_layout_verified=False,
        semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("root","helper","compiler","scratch","output","prior","prior_register"):p.add_argument(k,type=Path)
    a=p.parse_args()
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        r=read(a.prior,65536);need(r["actual_run"]==47168989443 and r["conclusions"]["actual"]=="success" and r["observed"]["both_maps_exact"]==[4,18])
        r=read(a.prior_register,65536);need(r["actual_run"]==47191515445 and r["conclusions"]["actual"]=="success")
        need(r["observed"]["pair_counts"]==[1,0,0,2] and r["observed"]["synthetic_register_pair_exact"])
        need(scan(b"DXBC"+bytes(40),a.helper) is None)
        r=census(a.root,a.helper,a.compiler,a.scratch);r["invalid_container_rejected"]=True
        s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_CONSTANT_BUFFER_LAYOUT "+s,flush=True)
    except Exception:
        print("GT_NONFFT_CONSTANT_BUFFER_LAYOUT_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
