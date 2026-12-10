#!/usr/bin/env python3
"""Strict own-process log and shell read of the same authored witness."""
import hashlib
import json
import re
import sys
from pathlib import Path

LINE = re.compile(r'\d\d-\d\d \d\d:\d\d:\d\d\.\d+\s+(\d+)\s+\d+\s+I\s+QAObbOwner\s*:\s*(.*)')
PASS = re.compile(r'QA_OBB_OWNER run=([0-9]+-[0-9]+) status=PASS bytes=4096 available_bytes=([0-9]{1,19})')
FAIL = re.compile(r'QA_OBB_OWNER run=([0-9]+-[0-9]+) status=FAIL stage=(directory|capacity|fresh|write|read)')
REMOTE = '/sdcard/Android/obb/org.raft.qa.transport/qa-owner-witness.bin'
HASH = hashlib.sha256(bytes((i*37+13)&255 for i in range(4096))).hexdigest()


def owner(log, run, before, after):
    rows = []
    stable = bool(re.fullmatch(r'[1-9][0-9]*', before) and before == after)
    for line in log.splitlines():
        m = LINE.fullmatch(line.strip())
        if m and stable and m[1] == before and m[2].startswith('QA_OBB_OWNER'):
            rows.append(m[2])
    a = PASS.fullmatch(rows[0]) if len(rows)==1 else None
    ok = bool(a and a[1]==run and 8192<=int(a[2])<2**63)
    f = FAIL.fullmatch(rows[0]) if len(rows)==1 else None
    return dict(app_owned_witness_exact=ok, pid_stable=stable, owner_rows=len(rows),
                app_available_bytes=int(a[2]) if ok else None,
                app_failure_stage=f[2] if f and f[1]==run else None)


def shell(rc, stdout, stderr):
    if len(stdout)>4096 or len(stderr)>4096:
        return 'OUTPUT_LIMIT'
    if rc == 0 and not stderr and stdout == f'4096\n{HASH}  {REMOTE}\n'.encode():
        return 'EXACT_READ'
    if rc != 0 and b'permission denied' in (stdout+stderr).lower():
        return 'PERMISSION_DENIED'
    return 'UNAVAILABLE_OR_MISMATCH'


def self_test():
    line='12-10 07:00:00.000 42 43 I QAObbOwner: QA_OBB_OWNER run=123-1 status=PASS bytes=4096 available_bytes=3000000000'
    cases=[(line,'123-1','42','42',True),(line,'123-2','42','42',False),
           (line,'123-1','42','43',False),(line,'123-1','41','41',False),
           (line+'\n'+line,'123-1','42','42',False),(line+' X','123-1','42','42',False),
           (line.replace('3000000000','1'),'123-1','42','42',False)]
    for log,run,b,a,ok in cases: assert owner(log,run,b,a)['app_owned_witness_exact'] is ok
    exact=f'4096\n{HASH}  {REMOTE}\n'.encode()
    for rc,o,e,want in [(0,exact,b'','EXACT_READ'),(1,b'',b'Permission denied','PERMISSION_DENIED'),
                        (1,exact,b'','UNAVAILABLE_OR_MISMATCH'),(0,exact,b'warn','UNAVAILABLE_OR_MISMATCH'),
                        (0,exact.replace(b'4096',b'4097',1),b'','UNAVAILABLE_OR_MISMATCH'),
                        (0,b'x'*4097,b'','OUTPUT_LIMIT')]: assert shell(rc,o,e)==want
    print('QA_OBB_OWNER_AUTHORED_CONTROLS=13')


if __name__ == '__main__':
    if sys.argv[1:]==['--self-test']:
        self_test()
    elif len(sys.argv)==9:
        log,run,before,after,rc,stdout,stderr,out=sys.argv[1:]
        q=owner(Path(log).read_text(errors='replace'),run,before,after)
        q.update(run_id=run,shell_read_status=shell(int(rc),Path(stdout).read_bytes(),Path(stderr).read_bytes()),shell_read_rc=int(rc),fixture_only=True,full_length_transfer_verified=False,adb_push_verified=False,unity_open_verified=False,original_game=False)
        Path(out).write_text(json.dumps(q,sort_keys=True)+'\n')
        print('QA_OBB_OWNER_RECEIPT '+json.dumps(q,sort_keys=True))
        sys.exit(0 if q['app_owned_witness_exact'] else 1)
    else:
        raise SystemExit('invalid arguments')
