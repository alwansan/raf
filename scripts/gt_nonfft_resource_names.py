"""Private census: original typed resource names vs generated shader identifiers.
No binding inference from Vulkan binding numbers to DXBC registers.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,chain,PHASES,reflection_schema,KINDS
from scripts.gt_zip2_payloads import fingerprint,safe

FIELDS=("cbs","inBuffers","textures","outBuffers","builtinSamplers")
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,255}\Z")
def need(b):
    if not b:raise ValueError("contract")

def typed_names(k):
    p=k["variantMap"][0][1]
    out=[]
    for field in FIELDS:
        rows=p.get(field)
        if not isinstance(rows,list) or len(rows)>128:
            out.append(None);continue
        names=[]
        for row in rows:
            n=row.get("name") if type(row) is dict else None
            if type(n) is not str or not 0<len(n)<=256:
                names=None;break
            names.append(n)
        out.append(names)
    return out

def reflect_raw(path):
    p=subprocess.run(["spirv-cross",str(path),"--reflect"],capture_output=True,timeout=25,check=False)
    need(p.returncode==0 and 0<len(p.stdout)<=512*1024)
    j=json.loads(p.stdout);reflection_schema(j)
    return j

def reflected_names(j):
    rows=[]
    for kind in KINDS:
        for r in j.get(kind,[]):
            n=r.get("name")
            if type(n) is str and IDENT.fullmatch(n):rows.append(n)
    return Counter(rows)

def hlsl_tokens(s):
    need(type(s) is str and 0<len(s)<=1024*1024)
    # Strip strings/comments before exact token comparison; tokens are not
    # declarations, and exact presence is not a proven resource binding.
    s=re.sub(r'/\*[\s\S]*?\*/|//[^\r\n]*|"(?:\\.|[^"\\])*"',' ',s)
    return Counter(re.findall(r"[A-Za-z_][A-Za-z0-9_]*",s))

def classify_name(n,direct,roundtrip,tokens):
    # 0 unrepresentable, 1 absent, 2 token only, 3 direct only,
    # 4 roundtrip only, 5 both reflected but absent HLSL, 6 both + token,
    # 7 duplicate reflected name (ambiguous).
    if not IDENT.fullmatch(n):return 0
    a,b=direct[n],roundtrip[n];h=tokens[n]>0
    if a>1 or b>1:return 7
    if a and b:return 6 if h else 5
    if a:return 3
    if b:return 4
    return 2 if h else 1

def compare(k,direct,rt,hlsl):
    names=typed_names(k);d=reflected_names(direct);r=reflected_names(rt);h=hlsl_tokens(hlsl)
    counts=[[0]*8 for _ in FIELDS];support=[0]*len(FIELDS)
    for i,ns in enumerate(names):
        if ns is None:continue
        support[i]=1
        for n in ns:counts[i][classify_name(n,d,r,h)]+=1
    return support,counts

def main_census(root,scratch):
    import UnityPy
    seen=set();objects=0;total=0
    support=[[0]*5 for _ in range(2)]
    counts=[[[0]*8 for _ in FIELDS] for _ in range(2)]
    group_entries=[0,0]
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
            objects+=1
            for k in ks:
                binary,group=exact_program(k)
                with tempfile.TemporaryDirectory(prefix="gt-resource-names-",dir=scratch) as td:
                    t=Path(td);need(chain(binary,group,t)==PHASES[11])
                    s,c=compare(k,reflect_raw(t/"direct.spv"),reflect_raw(t/"roundtrip.spv"),
                                (t/"converted.comp.hlsl").read_text(encoding="utf-8"))
                i=int(num!=1);group_entries[i]+=1;total+=1
                for a in range(5):
                    support[i][a]+=s[a]
                    for b in range(8):counts[i][a][b]+=c[a][b]
        del env
    need(seen==set(PINS) and objects==8 and total==22 and group_entries==[4,18])
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    return dict(status="COMPLETE_NONFFT_TYPED_RESOURCE_NAME_CENSUS",source_owners=3,
                source_bytes=sum(p[0] for p in OWNERS.values()),original_objects=9,nonfft_objects=8,
                fft_entries_not_replayed=20,nonfft_entries=22,cohort_entries=group_entries,
                resource_field_order=list(FIELDS),
                name_category_order=["not_identifier","absent","hlsl_token_only","direct_reflection_only",
                    "roundtrip_reflection_only","both_reflections_no_token","both_reflections_and_token","duplicate_reflection_name"],
                supported_field_entries=support,name_category_counts=counts,
                source_rehash_verified=True,structural_roundtrip_match=22,
                resource_register_mapping_verified=False,original_resource_bindings_verified=False,
                semantic_or_numeric_parity=False,production=False,unity=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("scratch",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        safe(a.root);safe(a.scratch);safe(a.output)
        need(not a.output.exists() and not a.output.resolve().is_relative_to(a.root.resolve()) and not a.scratch.resolve().is_relative_to(a.root.resolve()))
        r=main_census(a.root,a.scratch);s=json.dumps(r,sort_keys=True);need(len(s)<8192)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_NONFFT_RESOURCE_NAMES "+s,flush=True)
    except Exception:
        print("GT_NONFFT_RESOURCE_NAMES_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
