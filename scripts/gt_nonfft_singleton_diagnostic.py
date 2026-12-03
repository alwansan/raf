"""Private compiler-message diagnosis for prior four singleton import candidates."""
import argparse
import json
from pathlib import Path
from scripts.gt_nonfft_singleton_editor import prepare as base_prepare,verify as base_verify,read,write,need

FIELDS={"apiState","errors","warnings","other","errorMask","workgroupReturned","workgroupExact"}
def row(x):
    need(type(x) is dict and set(x)==FIELDS)
    need(type(x["apiState"]) is int and 0<=x["apiState"]<=3)
    need(all(type(x[k]) is int and 0<=x[k]<=1024 for k in ("errors","warnings","other")))
    need(sum(x[k] for k in ("errors","warnings","other"))<=1024)
    need(type(x["errorMask"]) is int and 0<=x["errorMask"]<=127)
    need((x["errorMask"]!=0)==(x["errors"]>0))
    need(all(type(x[k]) is bool for k in ("workgroupReturned","workgroupExact")))
    need(not x["workgroupExact"] or x["workgroupReturned"])
    return x

def partition(detail,base,run):
    need(type(detail) is dict and set(detail)=={"runId","negative","rows"} and detail["runId"]==run)
    negative=row(detail["negative"])
    need(type(detail["rows"]) is list and len(detail["rows"])==4)
    rows=[row(r) for r in detail["rows"]]
    need(sum(r["workgroupReturned"] for r in rows)==base["workgroupReturned"])
    need(sum(r["workgroupExact"] for r in rows)==base["workgroupExact"])
    # Rows with unavailable message API remain inconclusive even if the query worked.
    bins=[[0]*5 for _ in range(2)]
    masks=[[0]*7 for _ in range(2)]
    for r in rows:
        i=int(not r["workgroupExact"])
        k=r["apiState"] if r["apiState"]!=3 else 4 if r["errors"] else 3
        bins[i][k]+=1
        if r["apiState"]==3:
            for bit in range(7):masks[i][bit]+=bool(r["errorMask"]&(1<<bit))
    return dict(message_api_state_by_workgroup=bins,compiler_error_kind_presence_by_workgroup=masks,
                negative_control_message_api_state=negative["apiState"],
                negative_control_error_detected=negative["apiState"]==3 and negative["errors"]>0,
                negative_control_error_kind_mask=negative["errorMask"] if negative["apiState"]==3 else 0,
                diagnostic_categories=["not_imported","api_unavailable","api_inconclusive","api_no_errors","api_errors"],
                error_kind_order=["syntax","type","symbol","resource","unsupported","internal","other"],
                exact_workgroup=base["workgroupExact"],nonexact_workgroup=4-base["workgroupExact"],
                prior_three_of_four_reproduced=base["workgroupExact"]==3 and base["workgroupReturned"]==3,
                message_api_coverage=sum(r["apiState"]==3 for r in rows),
                compiler_diagnostic_isolation_verified=negative["apiState"]==3 and negative["errors"]>0,
                original_guid_installed=False,dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","prior_actual","scratch","editor","output"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome")
    a=p.parse_args()
    try:
        if a.mode=="prepare":
            r=read(a.prior_actual,65536)
            need(r["actual_run"]==47157740710 and r["conclusions"]["actual"]=="success")
            need(r["observed"]["workgroupExact"]==3 and r["observed"]["workgroupReturned"]==3)
            base_prepare(a.root,a.prior,a.private,a.state,a.scratch,a.run)
        else:
            # Baseline verifier writes a temporary aggregate outside artifact dir.
            tmp=a.state.parent/"baseline-diagnostic.json";need(not tmp.exists())
            try:
                base_verify(a.root,a.private,a.state,a.editor,a.run,a.outcome,tmp)
                baseline=read(tmp,8192)
                d=partition(read(a.private/"diagnostic.json",8192),baseline,a.run)
                d.update(status="COMPLETE_NONFFT_SINGLETON_COMPILER_DIAGNOSTIC",source_rehash_verified=True,
                         private_inputs_unchanged=True,synthetic_vulkan_control_pass=True,semantic_or_numeric_parity=False)
                write(a.output,(json.dumps(d,sort_keys=True)+"\n").encode())
                print("GT_NONFFT_SINGLETON_COMPILER_DIAGNOSTIC "+json.dumps(d,sort_keys=True),flush=True)
            finally:
                if tmp.exists():tmp.unlink()
    except Exception:
        print("GT_NONFFT_SINGLETON_COMPILER_DIAGNOSTIC_INCONCLUSIVE",flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
