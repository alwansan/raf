"""Private Unity sampler-name correction A/B on source-proven associations only.

Unity 2021.3 ComputeShader documentation specifies sampler + TextureName.
No invented filter/wrap mode. B differs from A only by sampler identifier tokens.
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
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute,reflection_schema
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_explicit_bindings import expected,partition
from scripts.gt_nonfft_original_names import rename,original_names,reflection,observed_names,run,MAX
from scripts.gt_nonfft_resource_names import IDENT
from scripts.gt_nonfft_resource_index_fields import rdef_category
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write,rename_entry
from scripts.gt_zip2_payloads import fingerprint,safe

def paired_names(textures,d,j):
    slot={x:i for i,x in enumerate(sorted(d))}
    out={};old_to_new={}
    for t in textures:
        s=t["samplerBindPoint"]
        if s in (-1,4294967295):continue
        ts=slot[(2,0,t["bindPoint"],1)];ss=slot[(4,0,s,1)]
        tr=[r for r in j.get("separate_images",[]) if (r.get("set"),r.get("binding"))==(0,ts)]
        sr=[r for r in j.get("separate_samplers",[]) if (r.get("set"),r.get("binding"))==(0,ss)]
        need(len(tr)==len(sr)==1 and ss not in out)
        name=t["name"];old=sr[0].get("name");new="sampler"+name
        if not (IDENT.fullmatch(name) and tr[0].get("name")==name and isinstance(old,str)
                and IDENT.fullmatch(old) and IDENT.fullmatch(new)):
            return None
        if old==new:continue
        need(old not in old_to_new)
        out[ss]=new;old_to_new[old]=new
    if len(set(old_to_new.values()))!=len(old_to_new) or set(old_to_new)&set(old_to_new.values()):return None
    return out,old_to_new

def token_substitution(a,b,mapping):
    if not mapping:return False
    pattern=r"\b(?:"+"|".join(re.escape(k) for k in sorted(mapping))+r")\b"
    counts=Counter()
    def sub(m):
        counts[m.group()]+=1
        return mapping[m.group()]
    return re.sub(pattern,sub,a)==b and set(counts)==set(mapping) and all(n>=1 for n in counts.values())

def make_hlsl(data,group,k,tmp,label,baseline):
    spv=tmp/(label+".spv");spv.write_bytes(data)
    need(run(["spirv-val","--target-env","vulkan1.1",str(spv)]).returncode==0)
    j=reflection(spv);need(is_compute(module(spv),group) and reflection_schema(j)==baseline)
    h=tmp/(label+".comp.hlsl")
    need(run(["spirv-cross",str(spv),"--hlsl","--shader-model","50","--output",str(h)]).returncode==0)
    need(h.is_file() and 0<h.stat().st_size<=1024*1024)
    text=rename_entry(h.read_text(encoding="utf-8"),k["name"])
    h.write_text(text,encoding="utf-8")
    rt=tmp/(label+".rt.spv")
    need(run(["glslangValidator","-V","-D","-S","comp","-e",k["name"],"-o",str(rt),str(h)]).returncode==0)
    need(run(["spirv-val","--target-env","vulkan1.1",str(rt)]).returncode==0)
    final=reflection(rt);need(is_compute(module(rt),group) and reflection_schema(final)==baseline)
    return text,j,final

def candidate(raw,group,k,d,compiler,tmp):
    p=subprocess.run([str(compiler),"A"],input=raw,capture_output=True,timeout=35,check=False)
    need(p.returncode==0 and 20<=len(p.stdout)<=MAX)
    orig=tmp/"orig.spv";orig.write_bytes(p.stdout)
    need(run(["spirv-val","--target-env","vulkan1.1",str(orig)]).returncode==0)
    base=reflection(orig);need(is_compute(module(orig),group) and partition(expected(d,"A"),base)==[len(d),0,0,0])
    a,_=rename(p.stdout,original_names(k,d))
    atext,aj,_=make_hlsl(a,group,k,tmp,"a",reflection_schema(base))
    plan=paired_names(k["variantMap"][0][1]["textures"],d,aj)
    if plan is None:return "unsupported",0,None
    names,mapping=plan
    if not names:return "already_named",0,None
    b,c=rename(a,names)
    if any(v!=2 for v in c.values()):return "unsupported",0,None
    btext,bj,br=make_hlsl(b,group,k,tmp,"b",reflection_schema(base))
    if observed_names(bj,names)!=len(names) or observed_names(br,names)!=len(names) or not token_substitution(atext,btext,mapping):
        return "unsupported",0,None
    prefix="#pragma kernel "+k["name"]+"\n#pragma only_renderers vulkan\n#pragma target 5.0\n"
    return "paired",len(names),[(prefix+atext).encode(),(prefix+btext).encode()]

def prepare(root,prior,private,state,scratch,run_id,helper,compiler):
    import UnityPy
    need(RUN.fullmatch(run_id) and not private.exists() and not state.exists())
    r=read(prior,65536);need(r["actual_run"]==47179493000 and r["conclusions"]["actual"]=="success")
    o=r["observed"];need(o["workgroupExact"]==16 and o["uniqueExact"]==4 and o["repeatedExact"]==12)
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    private.mkdir(mode=0o700);seen=set();cohort=[0,0];samplers=[0,0];rows=[]
    counts=[[0]*3 for _ in range(2)];changed=[0,0];total=[0,0]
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
            a=classify_object(tree,raw,num)
            need(tuple(a[k] for k in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            for k in ks:
                binary,group=exact_program(k);need(rdef_category(binary)==0)
                d=scan(binary,helper);need(d is not None)
                points=resource_points(k);a,b=compare(points,d)
                need(all(row[0]==len(points[j]) and sum(row[1:])==0 for j,row in enumerate(a)))
                need(all(sum(row[1:])==0 for j,row in enumerate(b) if j!=4))
                t=k["variantMap"][0][1]["textures"];f,rev=sampler_census(t,d)
                n=b[4][2]
                need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
                need(f[0]==[0,len(t)-n,0,n,0,0] and rev[0]==[0,n,0])
                i=int(num!=1);cohort[i]+=1;samplers[i]+=n
                if not n:continue
                total[i]+=1
                with tempfile.TemporaryDirectory(prefix="gt-sampler-ab-",dir=scratch) as td:
                    status,m,sources=candidate(binary,group,k,d,compiler,Path(td))
                counts[i][("unsupported","already_named","paired").index(status)]+=1
                if status!="paired":continue
                need(1<=m<=n and len(sources)==2);changed[i]+=m
                for source in sources:
                    file=str(len(rows))+".compute";write(private/file,source)
                    rows.append(dict(file=file,name=k["name"],x=group[0],y=group[1],z=group[2],sha=fingerprint(private/file)[1]))
        del env
    need(seen==set(PINS) and cohort==[4,18] and samplers==[3,4])
    need(0<len(rows)<=14 and len(rows)==2*sum(c[2] for c in counts))
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    metrics=dict(sampler_declarations=samplers,sampler_programs=total,admission_counts=counts,changed_samplers=changed)
    check_metrics(metrics)
    write(private/"query.json",(json.dumps({"rows":rows},sort_keys=True)+"\n").encode())
    write(state,(json.dumps(dict(run=run_id,inputs={p.name:list(fingerprint(p)) for p in private.iterdir()},metrics=metrics),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_SAMPLER_AB_STAGE_PASS pairs="+str(len(rows)//2),flush=True)

def check_metrics(m):
    need(type(m) is dict and set(m)=={"sampler_declarations","sampler_programs","admission_counts","changed_samplers"})
    need(m["sampler_declarations"]==[3,4])
    need(all(type(m[k]) is list and len(m[k])==2 for k in m))
    for i,n in enumerate([3,4]):
        a=m["admission_counts"][i];t=m["sampler_programs"][i];c=m["changed_samplers"][i]
        need(type(a) is list and len(a)==3 and all(type(x) is int and x>=0 for x in a))
        need(type(t) is int and type(c) is int and 1<=t<=n and sum(a)==t and a[2]<=c<=n)
    p=sum(a[2] for a in m["admission_counts"]);need(1<=p<=7)
    return p

def partition_result(r,p,run_id):
    need(type(r) is dict and set(r)=={"runId","unityVersion","phase","guardVerified","vulkan","controlPass","targetsRemoved","dispatchExecuted","gamePlayerBuilt","deviceTested","admitted","imported","sourceUnchanged","pairs","bothExact","onlyA","onlyB","neitherExact"})
    need(r["runId"]==run_id and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete")
    yes=("guardVerified","vulkan","controlPass","targetsRemoved");no=("dispatchExecuted","gamePlayerBuilt","deviceTested")
    need(all(r[k] is True for k in yes) and all(r[k] is False for k in no))
    need(all(type(r[k]) is int for k in ("admitted","imported","sourceUnchanged","pairs","bothExact","onlyA","onlyB","neitherExact")))
    need(r["admitted"]==r["sourceUnchanged"]==2*p and r["pairs"]==p and 0<=r["imported"]<=2*p)
    vals=[r[k] for k in ("bothExact","onlyA","onlyB","neitherExact")]
    need(all(0<=v<=p for v in vals) and sum(vals)==p and 2*vals[0]+vals[1]+vals[2]<=r["imported"])
    return vals

def verify(root,private,state,editor,run_id,outcome,output):
    saved=read(state,65536);need(saved["run"]==run_id and RUN.fullmatch(run_id));m=saved["metrics"];p=check_metrics(m)
    need(all(fingerprint(root/n)==v for n,v in OWNERS.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run_id and outcome=="success")
    need(not (editor/"Assets/Probe").exists() and not (editor/"Assets/Probe.meta").exists())
    need(not any((editor/"Assets").rglob("*.compute")))
    v=partition_result(read(private/"result.json",8192),p,run_id)
    r=dict(status="COMPLETE_NONFFT_SAMPLER_NAME_AB",**m,pairs=p,pair_category_order=["both_exact","only_A_exact","only_B_exact","neither_exact"],pair_counts=v,
        source_rehash_verified=True,private_inputs_unchanged=True,hlsl_sampler_token_only_change_verified=True,
        original_resource_bindings_verified=False,semantic_or_numeric_parity=False,dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)
    write(output,(json.dumps(r,sort_keys=True)+"\n").encode());print("GT_NONFFT_SAMPLER_NAME_AB "+json.dumps(r,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a.root,a.prior,a.private,a.state,a.scratch,a.run,a.helper,a.compiler)
        else:verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,a.output)
    except Exception:
        print("GT_NONFFT_SAMPLER_NAME_AB_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
