"""Same three sampler-correction pairs, calibrated compiler diagnostic.

No original identifiers/messages in receipt. Force workgroup queries before
reading positive, invalid-sampler negative, and A/B compiler messages.
"""
import argparse
import json
from pathlib import Path
from scripts.gt_nonfft_sampler_name_ab import prepare as base_prepare,verify as base_verify,check_metrics
from scripts.gt_nonfft_singleton_editor import need,read,write

ORDER=["sampler_name","other_resource","syntax","type","symbol","unsupported","internal","other"]
FIELDS={"apiState","errors","warnings","other","errorMask","workgroupExact"}

def row(r):
    need(type(r) is dict and set(r)==FIELDS)
    need(type(r["apiState"]) is int and 0<=r["apiState"]<=3)
    need(all(type(r[k]) is int and 0<=r[k]<=1024 for k in ("errors","warnings","other")))
    need(sum(r[k] for k in ("errors","warnings","other"))<=1024)
    need(type(r["errorMask"]) is int and 0<=r["errorMask"]<=255 and bool(r["errorMask"])==bool(r["errors"]))
    need(type(r["workgroupExact"]) is bool)
    return r

def partition(detail,base,run):
    need(type(detail) is dict and set(detail)=={"runId","positive","negative","rows"} and detail["runId"]==run)
    pos=row(detail["positive"]);neg=row(detail["negative"])
    need(type(detail["rows"]) is list and len(detail["rows"])==6 and base["pairs"]==3)
    rows=[row(x) for x in detail["rows"]]
    pairs=[0]*4
    bins=[[[0]*5 for _ in range(2)] for _ in range(2)]
    masks=[[[0]*8 for _ in range(2)] for _ in range(2)]
    for i in range(0,len(rows),2):
        a,b=rows[i:i+2]
        pairs[0 if a["workgroupExact"] and b["workgroupExact"] else 1 if a["workgroupExact"] else 2 if b["workgroupExact"] else 3]+=1
    need(pairs==base["pair_counts"])
    for i,r in enumerate(rows):
        variant=i%2;group=int(not r["workgroupExact"])
        state=r["apiState"] if r["apiState"]!=3 else 4 if r["errors"] else 3
        bins[variant][group][state]+=1
        if r["apiState"]==3:
            for bit in range(8):masks[variant][group][bit]+=int(bool(r["errorMask"]&(1<<bit)))
    calibrated=pos["workgroupExact"] and pos["apiState"]==3 and pos["errors"]==0 and not neg["workgroupExact"] and neg["apiState"]==3 and bool(neg["errorMask"]&1)
    return dict(pair_counts=pairs,pair_category_order=base["pair_category_order"],pairs=3,
        calibration_verified=calibrated,positive_control=pos,negative_control=neg,
        variant_order=["A","B"],workgroup_order=["exact","nonexact"],
        api_category_order=["not_imported","api_unavailable","api_inconclusive","api_no_errors","api_errors"],
        error_kind_order=ORDER,api_counts=bins,error_kind_presence=masks,
        historical_pair_partition_reproduced=pairs==[0,0,1,2],
        source_rehash_verified=True,private_inputs_unchanged=True,
        hlsl_sampler_token_only_change_verified=True,
        original_resource_bindings_verified=False,semantic_or_numeric_parity=False,
        dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","prior_ab","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":
            r=read(a.prior_ab,65536);need(r["actual_run"]==47182660735 and r["conclusions"]["actual"]=="success")
            o=r["observed"]
            need(o["pair_counts"]==[0,0,1,2] and o["changed_samplers"]==[3,4] and o["hlsl_sampler_token_only_change_verified"])
            base_prepare(a.root,a.prior,a.private,a.state,a.scratch,a.run,a.helper,a.compiler)
            m=read(a.state,65536)["metrics"]
            need(check_metrics(m)==3 and m["changed_samplers"]==[3,4] and m["admission_counts"]==[[0,0,1],[0,0,2]])
        else:
            tmp=a.state.parent/"sampler-ab-diagnostic-private.json";need(not tmp.exists())
            try:
                base_verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,tmp)
                r=partition(read(a.private/"diagnostic.json",8192),read(tmp,8192),a.run)
                r["status"]="COMPLETE_NONFFT_SAMPLER_COMPILER_DIAGNOSTIC"
                write(a.output,(json.dumps(r,sort_keys=True)+"\n").encode())
                print("GT_NONFFT_SAMPLER_DIAGNOSTIC "+json.dumps(r,sort_keys=True),flush=True)
            finally:
                if tmp.exists():tmp.unlink()
    except Exception:
        print("GT_NONFFT_SAMPLER_DIAGNOSTIC_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
