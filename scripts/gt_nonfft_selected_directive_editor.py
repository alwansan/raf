"""Apply the proven directive to exactly two of 22 isolated candidates."""
import argparse,json
from pathlib import Path
from scripts.gt_nonfft_joint_editor import stage,calibrate,verify as joint_verify
from scripts.gt_nonfft_dxc_directive_ab import variant
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write
from scripts.gt_zip2_payloads import fingerprint

def selected(rows):
    need(type(rows) is list and len(rows)==22)
    need(all(type(x["repeated"]) is bool and type(x["formatFlag"]) is bool and type(x["route"]) is int and 0<=x["route"]<=2 for x in rows))
    need(sum(not x["repeated"] for x in rows)==10 and sum(x["formatFlag"] for x in rows)==14)
    ids=[i for i,x in enumerate(rows) if x["formatFlag"] and not x["repeated"]]
    need(len(ids)==2 and all(rows[i]["route"]==0 for i in ids))
    return ids

def admit_receipt(r):
    need(r["actual_run"]==47214930851 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"] is True and r["independent_verifier_passed"] is True)
    o=r["observed"]
    need(o["pairs"]==2 and o["pair_counts"]==[0,0,2,0] and o["default_exact"]==0 and o["directive_exact"]==2 and o["imported"]==4)
    need(all(o[k] is True for k in ("calibration_verified","directive_only_reversible","historical_two_missing_reproduced","source_rehash_verified","private_inputs_unchanged")))
    need(o["api_counts"]==[[[0,0,0,0,0],[0,0,0,0,2]],[[0,0,0,2,0],[0,0,0,0,0]]])
    need(all(o[k] is False for k in ("actual_compiler_backend_verified","dispatch_executed","production","device","XAPK")))

def prepare(a):
    need(RUN.fullmatch(a.run) and not a.private.exists() and not a.state.exists())
    admit_receipt(read(a.prior,65536))
    need(calibrate(a.scratch)==4)
    metrics=stage(a.root,a.helper,a.compiler,a.scratch,a.private)
    query=read(a.private/"query.json",65536)
    rows=query["rows"];ids=selected(rows)
    before={x["file"]:list(fingerprint(a.private/x["file"])) for x in rows}
    need(len(before)==22 and all(x["file"]==str(i)+".compute" and before[x["file"]][1]==x["sha"] for i,x in enumerate(rows)))
    for i in ids:
        x=rows[i];p=a.private/x["file"];p.write_bytes(variant(p.read_bytes()));x["sha"]=fingerprint(p)[1]
    need(all((list(fingerprint(a.private/x["file"]))!=before[x["file"]])==(i in ids) for i,x in enumerate(rows)))
    (a.private/"query.json").write_text(json.dumps(query,sort_keys=True)+"\n",encoding="utf-8")
    metrics.update(directive_only_selected=2,unmodified_entries=20)
    write(a.state,(json.dumps(dict(run=a.run,inputs={p.name:list(fingerprint(p)) for p in a.private.iterdir()},metrics=metrics),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_SELECTED_DIRECTIVE_STAGE_PASS selected=2 unchanged=20",flush=True)

def verify(a):
    saved=read(a.state,65536)
    need(saved["metrics"]["directive_only_selected"]==2 and saved["metrics"]["unmodified_entries"]==20)
    joint_verify(a)
    result=read(a.output,65536)
    result["status"]="COMPLETE_NONFFT_SELECTED_DIRECTIVE_EDITOR"
    result["all22_exact"]=all(result[k]==22 for k in ("imported","importerMatches","hasKernel","findIndexZero","workgroupReturned","workgroupExact"))
    result["actual_compiler_backend_verified"]=False
    a.output.write_text(json.dumps(result,sort_keys=True)+"\n",encoding="utf-8")
    print("GT_NONFFT_SELECTED_DIRECTIVE_EDITOR "+json.dumps(result,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("root","private","state","prior","scratch","editor","output","helper","compiler"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a)
        else:verify(a)
    except Exception as exc:
        kinds=(NameError,ValueError,TypeError,KeyError,OSError,AssertionError,RuntimeError)
        kind=next((k.__name__ for k in kinds if type(exc) is k),"Other")
        print("GT_NONFFT_SELECTED_DIRECTIVE_INCONCLUSIVE mode="+a.mode+" kind="+kind,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
