#!/usr/bin/env python3
import json,re,sys
from pathlib import Path
SIZE=2328136268
HASH="0fcde8eade9de4ce291e7b40951f3b79724fa5fe3b9413b49c34118776f9b150"
LINE=re.compile(r"\d\d-\d\d \d\d:\d\d:\d\d\.\d+\s+(\d+)\s+\d+\s+I\s+QAObbOwner\s*:\s*(.*)")
PASS=re.compile(r"QA_OBB_TRANSFER run=([0-9]+-[0-9]+) status=PASS bytes=2328136268 stream_hash=true persisted_hash=true")
FAIL=re.compile(r"QA_OBB_TRANSFER run=([0-9]+-[0-9]+) status=FAIL stage=(directory|capacity|fresh|connect|stream|persist|readback)")

def classify(log,run,before,after,host):
    stable=bool(re.fullmatch(r"[1-9][0-9]*",before) and before==after)
    rows=[m[2] for line in log.splitlines() if (m:=LINE.fullmatch(line.strip())) and stable and m[1]==before and m[2].startswith("QA_OBB_TRANSFER")]
    p=PASS.fullmatch(rows[0]) if len(rows)==1 else None
    f=FAIL.fullmatch(rows[0]) if len(rows)==1 else None
    host_exact=isinstance(host,dict) and host==dict(run_id=run,bytes_sent=SIZE,sha256=HASH,complete=True)
    # Python bool is an int subclass; exact type required.
    host_exact=bool(host_exact and type(host["bytes_sent"]) is int and host["complete"] is True)
    ok=bool(p and p[1]==run and host_exact)
    return dict(run_id=run,owner_rows=len(rows),pid_stable=stable,host_stream_exact=host_exact,app_persisted_full_hash_exact=bool(p and p[1]==run),app_owned_full_length_transfer_verified=ok,app_failure_stage=f[2] if f and f[1]==run else None,logical_bytes=SIZE,fixture_only=True,adb_push_verified=False,unity_open_verified=False,original_game=False,actual_gpu_draw_verified=False)

def self_test():
    run="123-1";line="12-10 07:00:00.000 42 43 I QAObbOwner: QA_OBB_TRANSFER run=123-1 status=PASS bytes=2328136268 stream_hash=true persisted_hash=true"
    host=dict(run_id=run,bytes_sent=SIZE,sha256=HASH,complete=True)
    cases=[(line,"42","42",host,True),(line,"42","43",host,False),(line,"41","41",host,False),(line.replace(run,"123-2"),"42","42",host,False),(line+"\n"+line,"42","42",host,False),(line+" X","42","42",host,False),(line,"42","42",dict(host,bytes_sent=SIZE-1),False),(line,"42","42",dict(host,complete=1),False),(line,"42","42",dict(host,sha256="0"*64),False),(line,"42","42",None,False)]
    for log,b,a,h,w in cases:assert classify(log,run,b,a,h)["app_owned_full_length_transfer_verified"] is w
    print("QA_OBB_TRANSFER_AUTHORED_CONTROLS=10")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    elif len(sys.argv)==7:
        log,run,before,after,host,out=sys.argv[1:]
        h=Path(host);q=classify(Path(log).read_text(errors="replace"),run,before,after,json.loads(h.read_text()) if h.is_file() else None)
        Path(out).write_text(json.dumps(q,sort_keys=True)+"\n")
        print("QA_OBB_TRANSFER_RECEIPT "+json.dumps(q,sort_keys=True),flush=True)
        sys.exit(0 if q["app_owned_full_length_transfer_verified"] else 1)
    else:raise SystemExit("invalid arguments")
