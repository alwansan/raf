"""Private Unity directive-only A/B on unique-name entries with format drift.

Recreate the admitted HLSL source once, retain only the intersection that
contains both historical workgroup failures, compare default and use_dxc.
Directive acceptance is not proof of the actual compiler backend.
"""
import argparse
import json
from pathlib import Path
import re
import tempfile
from scripts.gt_nonfft_joint_editor import stage,calibrate
from scripts.gt_nonfft_singleton_editor import RUN,need,read,write
from scripts.gt_compute_typed_program_census import OWNERS
from scripts.gt_zip2_payloads import fingerprint

DIRECTIVE=b"#pragma use_dxc\n"
ORDER=("sampler_name","other_resource","syntax","type","symbol","unsupported","internal","other")
DETAIL=("typed_buffer","structured_buffer","image_format","register_binding","unrecognized_resource","compiler_failure","dxc_lexical","hlslcc_or_fxc_lexical")

def variant(raw):
    need(type(raw) is bytes and 0<len(raw)<=1024*1024+512)
    need(re.match(rb"#pragma kernel [A-Za-z_][A-Za-z0-9_]*\n#pragma only_renderers vulkan\n#pragma target 5\.0\n",raw) is not None)
    need(not re.search(rb"(?m)^[ \t]*#[ \t]*pragma[ \t]+(?:never_use_dxc|use_dxc)\b",raw))
    pos=raw.index(b"\n",raw.index(b"#pragma target 5.0"))+1
    out=raw[:pos]+DIRECTIVE+raw[pos:]
    need(out[:pos]+out[pos+len(DIRECTIVE):]==raw)
    return out

def row(r):
    need(type(r) is dict and set(r)=={"apiState","errors","warnings","other","errorMask","fineMask","workgroupExact"})
    need(type(r["apiState"]) is int and 0<=r["apiState"]<=3)
    need(all(type(r[k]) is int and 0<=r[k]<=1024 for k in ("errors","warnings","other")))
    need(sum(r[k] for k in ("errors","warnings","other"))<=1024)
    need(all(type(r[k]) is int and 0<=r[k]<=255 for k in ("errorMask","fineMask")))
    need(bool(r["errorMask"])==bool(r["errors"]) and (not r["fineMask"] or r["errors"]>0))
    need(type(r["workgroupExact"]) is bool)
    return r

def partition(detail,r,n,run):
    need(type(detail) is dict and set(detail)=={"runId","positive","negative","registerGlobal","registerLocal","rows"} and detail["runId"]==run)
    controls=[row(detail[k]) for k in ("positive","negative","registerGlobal","registerLocal")]
    pos,neg,base,dxc=controls
    calibrated=pos["workgroupExact"] and pos["apiState"]==3 and pos["errors"]==0 and not neg["workgroupExact"] and neg["apiState"]==3 and bool(neg["errorMask"]&1)
    need(calibrated)
    need(type(detail["rows"]) is list and len(detail["rows"])==2*n)
    rows=[row(x) for x in detail["rows"]]
    pairs=[0]*4;bins=[[[0]*5 for _ in range(2)] for _ in range(2)];masks=[[[0]*8 for _ in range(2)] for _ in range(2)];fine=[[[0]*8 for _ in range(2)] for _ in range(2)]
    for i in range(0,len(rows),2):
        a,b=rows[i:i+2];pairs[0 if a["workgroupExact"] and b["workgroupExact"] else 1 if a["workgroupExact"] else 2 if b["workgroupExact"] else 3]+=1
    need(pairs==[r[k] for k in ("bothExact","onlyA","onlyB","neitherExact")])
    for i,x in enumerate(rows):
        v=i%2;g=int(not x["workgroupExact"]);s=x["apiState"] if x["apiState"]!=3 else 4 if x["errors"] else 3
        bins[v][g][s]+=1
        if x["apiState"]==3:
            for bit in range(8):
                masks[v][g][bit]+=int(bool(x["errorMask"]&(1<<bit)));fine[v][g][bit]+=int(bool(x["fineMask"]&(1<<bit)))
    need(sum(pairs)==n)
    a=pairs[0]+pairs[1];b=pairs[0]+pairs[2]
    return dict(pairs=n,pair_category_order=["both_exact","only_default_exact","only_directive_exact","neither_exact"],pair_counts=pairs,default_exact=a,directive_exact=b,
        historical_two_missing_reproduced=(n-a==2),calibration_verified=True,positive_control=pos,negative_control=neg,synthetic_default_control=base,synthetic_directive_control=dxc,
        variant_order=["default","use_dxc_directive"],workgroup_order=["exact","nonexact"],
        api_category_order=["not_imported","api_unavailable","api_inconclusive","api_no_errors","api_errors"],error_kind_order=list(ORDER),fine_error_kind_order=list(DETAIL),
        api_counts=bins,error_kind_presence=masks,fine_error_kind_presence=fine)

def prepare(a):
    need(RUN.fullmatch(a.run) and not a.private.exists() and not a.state.exists())
    r=read(a.prior,65536);need(r["actual_run"]==47213063867 and r["conclusions"]["actual"]=="success" and r["private_cleanup_success"])
    o=r["observed"];need(o["imported"]==o["hasKernel"]==o["findIndexZero"]==22 and o["workgroupExact"]==o["workgroupReturned"]==20)
    need(o["flagExact"]==12 and o["uniqueExact"]==8 and o["repeatedExact"]==12 and o["route0Exact"]==14)
    need(calibrate(a.scratch)==4)
    a.private.mkdir(mode=0o700);rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-dxc-stage-",dir=a.scratch) as td:
        p=Path(td)/"base";m=stage(a.root,a.helper,a.compiler,a.scratch,p)
        q=read(p/"query.json",65536);need(len(q["rows"])==22)
        for x in q["rows"]:
            if not x["formatFlag"] or x["repeated"]:continue
            need(x["route"]==0)
            src=p/x["file"];raw=src.read_bytes();need(fingerprint(src)[1]==x["sha"])
            for payload in (raw,variant(raw)):
                file=str(len(rows))+".compute";write(a.private/file,payload)
                rows.append(dict(file=file,name=x["name"],x=x["x"],y=x["y"],z=x["z"],sha=fingerprint(a.private/file)[1]))
    n=len(rows)//2;need(2<=n<=6 and len(rows)==2*n)
    write(a.private/"query.json",(json.dumps({"rows":rows},sort_keys=True)+"\n").encode())
    write(a.state,(json.dumps(dict(run=a.run,inputs={p.name:list(fingerprint(p)) for p in a.private.iterdir()},pairs=n),sort_keys=True)+"\n").encode())
    print("GT_NONFFT_DXC_DIRECTIVE_STAGE_PASS pairs="+str(n),flush=True)

def verify(a):
    s=read(a.state,65536);need(s["run"]==a.run and RUN.fullmatch(a.run));n=s["pairs"];need(type(n) is int and 2<=n<=6)
    need(all(fingerprint(a.root/k)==v for k,v in OWNERS.items()))
    need(all(list(fingerprint(a.private/k))==v for k,v in s["inputs"].items()))
    need((a.private/"editor-output-private").read_text().strip()==a.run and a.outcome=="success")
    need(not (a.editor/"Assets/Probe").exists() and not (a.editor/"Assets/Probe.meta").exists() and not any((a.editor/"Assets").rglob("*.compute")))
    r=read(a.private/"result.json",8192)
    yes=("guardVerified","vulkan","controlPass","targetsRemoved");no=("dispatchExecuted","gamePlayerBuilt","deviceTested")
    counts=("admitted","imported","sourceUnchanged","pairs","bothExact","onlyA","onlyB","neitherExact")
    need(type(r) is dict and set(r)=={"runId","unityVersion","phase",*yes,*no,*counts})
    need(r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and r["phase"]=="complete")
    need(all(r[k] is True for k in yes) and all(r[k] is False for k in no))
    need(all(type(r[k]) is int and 0<=r[k]<=2*n for k in counts))
    need(r["admitted"]==r["sourceUnchanged"]==2*n and r["pairs"]==n)
    need(2*r["bothExact"]+r["onlyA"]+r["onlyB"]<=r["imported"])
    d=partition(read(a.private/"diagnostic.json",32768),r,n,a.run)
    out=dict(status="COMPLETE_NONFFT_DXC_DIRECTIVE_AB",**d,imported=r["imported"],
        directive_only_reversible=True,private_inputs_unchanged=True,source_rehash_verified=True,
        actual_compiler_backend_verified=False,unity_compiled_image_or_capability_verified=False,
        original_resource_bindings_verified=False,original_runtime_indices_verified=False,
        semantic_or_numeric_parity=False,dispatch_executed=False,production=False,unity=True,device=False,XAPK=False)
    write(a.output,(json.dumps(out,sort_keys=True)+"\n").encode());print("GT_NONFFT_DXC_DIRECTIVE_AB "+json.dumps(out,sort_keys=True),flush=True)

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
        print("GT_NONFFT_DXC_DIRECTIVE_INCONCLUSIVE mode="+a.mode+" kind="+kind,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
