"""Private lexical link between compiler errors and admitted HLSL declarations.

Exact case-sensitive tokens are not causal proof, resource identity or complete
HLSL parsing. No original names, declarations or compiler strings leave runner.
"""
import argparse
import json
from pathlib import Path
from scripts.gt_nonfft_sampler_name_ab import prepare as base_prepare, verify as base_verify, check_metrics
from scripts.gt_nonfft_sampler_diagnostic import partition, row
from scripts.gt_nonfft_singleton_editor import need, read, write

CLASSES=["constant_buffer","read_texture","write_texture","sampler","structured_buffer","byte_address_buffer","typed_buffer","other_known"]
FIELDS={"declared","linkedByClass","ambiguousNames","registerLines","unclassifiedRegisterLines","linkedErrors","unlinkedErrors","multiClassErrors"}

def check_resource(r,d):
    d=row(d)
    need(type(r) is dict and set(r)==FIELDS)
    for k in ("declared","linkedByClass"):
        need(type(r[k]) is list and len(r[k])==8)
        need(all(type(v) is int and 0<=v<=1024 for v in r[k]))
    for k in FIELDS-{"declared","linkedByClass"}:
        need(type(r[k]) is int and 0<=r[k]<=2097152)
    l,u,m=r["linkedErrors"],r["unlinkedErrors"],r["multiClassErrors"]
    need(l+u==d["errors"] and 0<=m<=l)
    need(r["unclassifiedRegisterLines"]<=r["registerLines"])
    need(r["ambiguousNames"]<=sum(r["declared"]))
    need(all(v<=l and (not v or n>0) for v,n in zip(r["linkedByClass"],r["declared"])))
    need(sum(r["linkedByClass"])>=l+m)
    return r

def empty_group():
    return dict(rows=0,complete_api=0,declared=[0]*8,linked_by_class=[0]*8,ambiguous_names=0,
        register_lines=0,unclassified_register_lines=0,errors=0,linked_errors=0,unlinked_errors=0,multi_class_errors=0)

def summarize(resource,detail,base,run):
    original=partition(detail,base,run)
    need(type(resource) is dict and set(resource)=={"runId","lexicalSelfTest","positive","negative","rows"})
    need(resource["runId"]==run and resource["lexicalSelfTest"] is True)
    pos=check_resource(resource["positive"],detail["positive"])
    neg=check_resource(resource["negative"],detail["negative"])
    need(pos["declared"]==neg["declared"]==[0,1,0,1,1,0,0,0])
    need(type(resource["rows"]) is list and len(resource["rows"])==6)
    groups=[[empty_group(),empty_group()] for _ in range(2)]
    for i,(r,d) in enumerate(zip(resource["rows"],detail["rows"])):
        r=check_resource(r,d);g=groups[i%2][int(not d["workgroupExact"])]
        g["rows"]+=1
        for k in ("ambiguousNames","registerLines","unclassifiedRegisterLines"):
            g[{"ambiguousNames":"ambiguous_names","registerLines":"register_lines","unclassifiedRegisterLines":"unclassified_register_lines"}[k]]+=r[k]
        g["declared"]=[x+y for x,y in zip(g["declared"],r["declared"])]
        if d["apiState"]!=3:continue
        g["complete_api"]+=1
        g["errors"]+=d["errors"]
        for k,out in (("linkedErrors","linked_errors"),("unlinkedErrors","unlinked_errors"),("multiClassErrors","multi_class_errors")):g[out]+=r[k]
        g["linked_by_class"]=[x+y for x,y in zip(g["linked_by_class"],r["linkedByClass"])]
    return dict(status="COMPLETE_NONFFT_RESOURCE_ERROR_LINK",prior_diagnostic=original,resource_class_order=CLASSES,
        lexical_self_test=True,sampler_negative_name_link_observed=original["calibration_verified"] and neg["linkedByClass"][3]>0,
        positive_resource_counts=pos,negative_resource_counts=neg,groups=groups,
        lexical_link_not_causation=True,complete_hlsl_declaration_census_verified=False,
        original_resource_bindings_verified=False,semantic_or_numeric_parity=False,dispatch_executed=False,
        production=False,unity=True,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","prior_ab","prior_diag","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":
            r=read(a.prior_diag,65536);o=r["observed"]
            need(r["actual_run"]==47187782264 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"])
            need(o["calibration_verified"] and o["pair_counts"]==[0,0,1,2])
            need(o["error_kind_presence"][1][1]==[0,2,0,0,0,0,0,2])
            old=read(a.prior_ab,65536);need(old["actual_run"]==47182660735 and old["conclusions"]["actual"]=="success")
            need(old["observed"]["pair_counts"]==[0,0,1,2] and old["observed"]["changed_samplers"]==[3,4])
            base_prepare(a.root,a.prior,a.private,a.state,a.scratch,a.run,a.helper,a.compiler)
            m=read(a.state,65536)["metrics"]
            need(check_metrics(m)==3 and m["changed_samplers"]==[3,4] and m["admission_counts"]==[[0,0,1],[0,0,2]])
        else:
            tmp=a.state.parent/"resource-link-base-private.json";need(not tmp.exists())
            try:
                base_verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,tmp)
                r=summarize(read(a.private/"resource-detail.json",16384),read(a.private/"diagnostic.json",8192),read(tmp,8192),a.run)
                write(a.output,(json.dumps(r,sort_keys=True)+"\n").encode())
                print("GT_NONFFT_RESOURCE_ERROR_LINK "+json.dumps(r,sort_keys=True),flush=True)
            finally:
                if tmp.exists():tmp.unlink()
    except Exception:
        print("GT_NONFFT_RESOURCE_ERROR_LINK_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
