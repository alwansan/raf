"""Compare corrected-sampler HLSL with original D3D register indices.

The previous exact Vulkan translation uses a disjoint descriptor map A.
Restore only the numeric register annotations from authenticated DXBC scalar
space-zero declarations. Cross-class reuse is legal in D3D but its Unity
Vulkan interpretation is an observation, not a binding or dispatch guarantee.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_texture_samplers import sampler_census
from scripts.gt_nonfft_explicit_bindings import expected
from scripts.gt_nonfft_resource_index_fields import rdef_category
from scripts.gt_nonfft_sampler_name_ab import candidate,partition_result
from scripts.gt_nonfft_sampler_diagnostic import row,ORDER
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write
from scripts.gt_zip2_payloads import fingerprint

NAMESPACE=("b","t","t","u","s")
REG=re.compile(r"\bregister[ \t]*\([ \t]*([btus])([0-9]{1,5})[ \t]*\)")
ANY=re.compile(r"\bregister[ \t]*\(")

def rewrite(source,d):
    need(type(source) is bytes and 0<len(source)<=2*1024*1024)
    text=source.decode("utf-8")
    expected(d,"A")
    ordered=sorted(d)
    maps={(NAMESPACE[c],j):(NAMESPACE[c],i,c) for j,(c,s,i,n) in enumerate(ordered)}
    inverse={(ns,i):(ns,j,c) for (ns,j),(_,i,c) in maps.items()}
    need(len(inverse)==len(maps)==len(d))
    def patch(text,mapping):
        matches=list(REG.finditer(text))
        need(len(matches)==len(list(ANY.finditer(text)))==len(mapping))
        seen=set();totals=[0]*5;changed=[0]*5
        out=[];cursor=0
        for m in matches:
            key=(m[1],int(m[2]))
            need(m[2]==str(key[1]) and key in mapping and key not in seen)
            seen.add(key);ns,index,cls=mapping[key];need(ns==key[0])
            totals[cls]+=1;changed[cls]+=int(index!=key[1])
            out.extend((text[cursor:m.start(2)],str(index)));cursor=m.end(2)
        out.append(text[cursor:]);need(seen==set(mapping))
        return "".join(out),totals,changed
    revised,totals,changed=patch(text,maps)
    reverse,back_totals,back_changed=patch(revised,inverse)
    need(reverse==text and totals==back_totals and changed==back_changed)
    need(sum(totals)==len(d))
    return revised.encode(),totals,changed

def check_prior(prior,prior_ab,prior_diag,prior_link):
    a=read(prior,65536);need(a["actual_run"]==47179493000 and a["conclusions"]["actual"]=="success")
    o=a["observed"];need(o["workgroupExact"]==16 and o["uniqueExact"]==4 and o["repeatedExact"]==12)
    b=read(prior_ab,65536);need(b["actual_run"]==47182660735 and b["conclusions"]["actual"]=="success")
    need(b["observed"]["pair_counts"]==[0,0,1,2] and b["observed"]["changed_samplers"]==[3,4])
    c=read(prior_diag,65536);need(c["actual_run"]==47187782264 and c["conclusions"]["actual"]=="success")
    need(c["observed"]["calibration_verified"] and c["observed"]["pair_counts"]==[0,0,1,2])
    e=read(prior_link,65536);need(e["actual_run"]==47189612681 and e["conclusions"]["actual"]=="success")
    o=e["observed"];need(e["private_cleanup_success"] and o["lexical_self_test"] and not o["sampler_negative_name_link_observed"])
    need(o["groups"][1][1]["unlinked_errors"]==4 and o["groups"][1][1]["linked_errors"]==0)

def check_metrics(m):
    need(type(m) is dict and set(m)=={"admission_counts","sampler_declarations","sampler_changes","register_declarations","register_changes"})
    need(m["admission_counts"]==[[0,0,1],[0,0,2]] and m["sampler_declarations"]==m["sampler_changes"]==[3,4])
    need(m["register_declarations"]==[3,0,7,6,7])
    changes=m["register_changes"]
    need(type(changes) is list and len(changes)==5 and all(type(c) is int and 0<=c<=n for c,n in zip(changes,m["register_declarations"])))
    need(sum(changes)>0)

def prepare(root,private,state,scratch,run_id,helper,compiler):
    import UnityPy
    need(RUN.fullmatch(run_id) and not private.exists() and not state.exists())
    need(set(p.name for p in root.iterdir())==set(OWNERS))
    private.mkdir(mode=0o700)
    seen=set();cohort=[0,0];samplers=[0,0];changed_s=[0,0];rows=[]
    counts=[[0]*3 for _ in range(2)];totals=[0]*5;changes=[0]*5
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
            need(tuple(old[k] for k in ("joined","typed","raw_executable","typed_unmatched","raw_unmatched"))==(num,num,num,0,0))
            for k in ks:
                binary,group=exact_program(k);need(rdef_category(binary)==0)
                d=scan(binary,helper);need(d is not None)
                points=resource_points(k);a,b=compare(points,d)
                need(all(r[0]==len(points[j]) and sum(r[1:])==0 for j,r in enumerate(a)))
                need(all(sum(r[1:])==0 for j,r in enumerate(b) if j!=4))
                t=k["variantMap"][0][1]["textures"];f,rev=sampler_census(t,d)
                n=b[4][2]
                need(not points[4] and b[4][0]==b[4][1]==b[4][3]==0)
                need(f[0]==[0,len(t)-n,0,n,0,0] and rev[0]==[0,n,0])
                i=int(num!=1);cohort[i]+=1;samplers[i]+=n
                if not n:continue
                with tempfile.TemporaryDirectory(prefix="gt-register-ab-",dir=scratch) as td:
                    status,m,sources=candidate(binary,group,k,d,compiler,Path(td))
                counts[i][("unsupported","already_named","paired").index(status)]+=1
                if status!="paired":continue
                need(1<=m<=n and len(sources)==2);changed_s[i]+=m
                baseline=sources[1]
                revised,tt,cc=rewrite(baseline,d);need(revised!=baseline)
                totals=[a+b for a,b in zip(totals,tt)];changes=[a+b for a,b in zip(changes,cc)]
                for source in (baseline,revised):
                    file=str(len(rows))+".compute";write(private/file,source)
                    rows.append(dict(file=file,name=k["name"],x=group[0],y=group[1],z=group[2],sha=fingerprint(private/file)[1]))
        del env
    need(seen==set(PINS) and cohort==[4,18] and len(rows)==6)
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    metrics=dict(admission_counts=counts,sampler_declarations=samplers,sampler_changes=changed_s,register_declarations=totals,register_changes=changes)
    check_metrics(metrics)
    write(private/"query.json",(json.dumps({"rows":rows},sort_keys=True)+"\n").encode())
    write(state,(json.dumps(dict(run=run_id,inputs={p.name:list(fingerprint(p)) for p in private.iterdir()},metrics=metrics),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_REGISTER_AB_STAGE_PASS pairs=3",flush=True)

def summarize(detail,base,run):
    need(type(detail) is dict and set(detail)=={"runId","positive","negative","registerGlobal","registerLocal","rows"} and detail["runId"]==run)
    pos,neg,g,l=(row(detail[k]) for k in ("positive","negative","registerGlobal","registerLocal"))
    need(type(detail["rows"]) is list and len(detail["rows"])==6)
    rows=[row(r) for r in detail["rows"]]
    pairs=[0]*4;bins=[[[0]*5 for _ in range(2)] for _ in range(2)]
    masks=[[[0]*8 for _ in range(2)] for _ in range(2)]
    for a,b in zip(rows[::2],rows[1::2]):
        x,y=a["workgroupExact"],b["workgroupExact"]
        pairs[0 if x and y else 1 if x else 2 if y else 3]+=1
    need(pairs==base)
    for i,r in enumerate(rows):
        variant=i%2;group=int(not r["workgroupExact"])
        state=r["apiState"] if r["apiState"]!=3 else 4 if r["errors"] else 3
        bins[variant][group][state]+=1
        if r["apiState"]==3:
            for bit in range(8):masks[variant][group][bit]+=int(bool(r["errorMask"]&(1<<bit)))
    calibration=pos["workgroupExact"] and pos["apiState"]==3 and pos["errors"]==0 and not neg["workgroupExact"] and neg["apiState"]==3 and bool(neg["errorMask"]&1)
    control_pass=all(r["workgroupExact"] and r["apiState"]==3 and r["errors"]==0 for r in (g,l))
    return dict(pair_counts=pairs,pair_category_order=["both_exact","only_global_exact","only_original_exact","neither_exact"],
        variant_order=["global_register_map","original_dxbc_register_indices"],workgroup_order=["exact","nonexact"],
        baseline_exact=pairs[0]+pairs[1],original_indices_exact=pairs[0]+pairs[2],historical_baseline_exact_count_reproduced=pairs[0]+pairs[1]==1,
        api_category_order=["not_imported","api_unavailable","api_inconclusive","api_no_errors","api_errors"],
        api_counts=bins,error_kind_order=ORDER,error_kind_presence=masks,
        sampler_category_calibration=calibration,positive_control=pos,negative_control=neg,
        synthetic_global_register_control=g,synthetic_local_register_control=l,synthetic_register_pair_exact=control_pass)

def verify(root,private,state,editor,run_id,outcome,output):
    saved=read(state,65536);need(saved["run"]==run_id and RUN.fullmatch(run_id));m=saved["metrics"];check_metrics(m)
    need(set(saved["inputs"])=={"query.json",*(str(i)+".compute" for i in range(6))})
    need(all(fingerprint(root/n)==v for n,v in OWNERS.items()))
    need(all(list(fingerprint(private/n))==v for n,v in saved["inputs"].items()))
    need((private/"editor-output-private").read_text().strip()==run_id and outcome=="success")
    need(not (editor/"Assets/Probe").exists() and not (editor/"Assets/Probe.meta").exists())
    need(not any((editor/"Assets").rglob("*.compute")))
    base=partition_result(read(private/"result.json",8192),3,run_id)
    result=summarize(read(private/"diagnostic.json",8192),base,run_id)
    r=dict(status="COMPLETE_NONFFT_ORIGINAL_REGISTER_AB",**m,**result,pairs=3,
        source_rehash_verified=True,private_inputs_unchanged=True,register_number_only_reversible_change_verified=True,
        original_register_annotations_verified=True,original_resource_bindings_verified=False,
        original_index_variant_external_roundtrip_verified=False,semantic_or_numeric_parity=False,
        dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)
    write(output,(json.dumps(r,sort_keys=True)+"\n").encode())
    print("GT_NONFFT_ORIGINAL_REGISTER_AB "+json.dumps(r,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","prior_ab","prior_diag","prior_link","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":
            check_prior(a.prior,a.prior_ab,a.prior_diag,a.prior_link)
            prepare(a.root,a.private,a.state,a.scratch,a.run,a.helper,a.compiler)
        else:verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,a.output)
    except Exception:
        print("GT_NONFFT_ORIGINAL_REGISTER_AB_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
