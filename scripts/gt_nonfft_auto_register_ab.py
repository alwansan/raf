"""Isolated Unity A/B: retain versus remove explicit HLSL register annotations.
Only exact source-validated annotations are removed; all other bytes and
resource names are unchanged. Unity automatic allocation is not original
binding parity and is not admitted to production by this witness.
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

from scripts.gt_nonfft_original_register_ab import rewrite as verify_original_register_map, ANY

ANNOTATION=re.compile(r"[ \t]*:[ \t]*register[ \t]*\([ \t]*[btus][0-9]{1,5}[ \t]*\)(?=[ \t]*(?:[;{]|\r?$))",re.M)

def strip_registers(source,d):
    # Validate full original class/index join and reversible numeric map first.
    _,totals,_=verify_original_register_map(source,d)
    text=source.decode("utf-8")
    matches=list(ANNOTATION.finditer(text))
    need(len(matches)==len(list(ANY.finditer(text)))==len(d))
    kept=[];removed=[];cursor=0;length=0
    for m in matches:
        before=text[cursor:m.start()]
        # Do not strip from comment or string; generated declarations occupy
        # their own line, with the annotation following an identifier.
        prefix=text[text.rfind("\n",0,m.start())+1:m.start()]
        need(re.search(r"[A-Za-z_][A-Za-z0-9_]*(?:[ \t]*\[[0-9]+\])?[ \t]*$",prefix) is not None)
        need(not any(x in prefix for x in ("//","/*","*/",'"',"'")))
        kept.append(before);length+=len(before)
        removed.append((length,m.group()));cursor=m.end()
    kept.append(text[cursor:]);revised="".join(kept)
    need(not ANY.search(revised) and revised!=text)
    rebuilt=revised
    for offset,fragment in reversed(removed):rebuilt=rebuilt[:offset]+fragment+rebuilt[offset:]
    need(rebuilt==text)
    return revised.encode(),totals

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

def check_latest(prior_register,prior_extent):
    r=read(prior_register,65536);need(r["actual_run"]==47191515445 and r["conclusions"]["actual"]=="success")
    o=r["observed"];need(o["pair_counts"]==[1,0,0,2] and o["synthetic_register_pair_exact"] and o["sampler_category_calibration"])
    r=read(prior_extent,65536);need(r["actual_run"]==47194976616 and r["conclusions"]["actual"]=="success")
    o=r["observed"];need(o["original_cb_declaration_slot_join_verified"] and o["extent_counts"]==[[[0,0,4,0,0,0],[0,0,0,0,0,0]],[[0,0,11,0,0,0],[0,0,1,0,0,0]]])

def check_metrics(m):
    need(type(m) is dict and set(m)=={"admission_counts","sampler_declarations","sampler_changes","register_declarations","register_annotations_removed"})
    need(m["admission_counts"]==[[0,0,1],[0,0,2]] and m["sampler_declarations"]==m["sampler_changes"]==[3,4])
    need(m["register_declarations"]==[3,0,7,6,7])
    changes=m["register_annotations_removed"]
    need(type(changes) is list and len(changes)==5 and all(type(c) is int and 0<=c<=n for c,n in zip(changes,m["register_declarations"])))
    need(changes==m["register_declarations"] and sum(changes)==23)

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
                with tempfile.TemporaryDirectory(prefix="gt-auto-register-ab-",dir=scratch) as td:
                    status,m,sources=candidate(binary,group,k,d,compiler,Path(td))
                counts[i][("unsupported","already_named","paired").index(status)]+=1
                if status!="paired":continue
                need(1<=m<=n and len(sources)==2);changed_s[i]+=m
                baseline=sources[1]
                revised,tt=strip_registers(baseline,d);cc=tt;need(revised!=baseline)
                totals=[a+b for a,b in zip(totals,tt)];changes=[a+b for a,b in zip(changes,cc)]
                for source in (baseline,revised):
                    file=str(len(rows))+".compute";write(private/file,source)
                    rows.append(dict(file=file,name=k["name"],x=group[0],y=group[1],z=group[2],sha=fingerprint(private/file)[1]))
        del env
    need(seen==set(PINS) and cohort==[4,18] and len(rows)==6)
    need(all(fingerprint(root/n)==p for n,p in OWNERS.items()))
    metrics=dict(admission_counts=counts,sampler_declarations=samplers,sampler_changes=changed_s,register_declarations=totals,register_annotations_removed=changes)
    check_metrics(metrics)
    write(private/"query.json",(json.dumps({"rows":rows},sort_keys=True)+"\n").encode())
    write(state,(json.dumps(dict(run=run_id,inputs={p.name:list(fingerprint(p)) for p in private.iterdir()},metrics=metrics),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_AUTO_REGISTER_AB_STAGE_PASS pairs=3",flush=True)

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
    return dict(pair_counts=pairs,pair_category_order=["both_exact","only_global_exact","only_automatic_exact","neither_exact"],
        variant_order=["global_register_map","automatic_no_annotations"],workgroup_order=["exact","nonexact"],
        baseline_exact=pairs[0]+pairs[1],automatic_exact=pairs[0]+pairs[2],historical_baseline_exact_count_reproduced=pairs[0]+pairs[1]==1,
        api_category_order=["not_imported","api_unavailable","api_inconclusive","api_no_errors","api_errors"],
        api_counts=bins,error_kind_order=ORDER,error_kind_presence=masks,
        sampler_category_calibration=calibration,positive_control=pos,negative_control=neg,
        synthetic_global_register_control=g,synthetic_automatic_register_control=l,synthetic_register_pair_exact=control_pass)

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
    r=dict(status="COMPLETE_NONFFT_AUTO_REGISTER_AB",**m,**result,pairs=3,
        source_rehash_verified=True,private_inputs_unchanged=True,register_annotation_only_reversible_removal_verified=True,
        baseline_original_register_join_verified=True,original_resource_bindings_verified=False,
        automatic_variant_external_roundtrip_verified=False,semantic_or_numeric_parity=False,
        dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)
    write(output,(json.dumps(r,sort_keys=True)+"\n").encode())
    print("GT_NONFFT_AUTO_REGISTER_AB "+json.dumps(r,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","prior_ab","prior_diag","prior_link","prior_register","prior_extent","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":
            check_prior(a.prior,a.prior_ab,a.prior_diag,a.prior_link)
            check_latest(a.prior_register,a.prior_extent)
            prepare(a.root,a.private,a.state,a.scratch,a.run,a.helper,a.compiler)
        else:verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,a.output)
    except Exception:
        print("GT_NONFFT_AUTO_REGISTER_AB_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
