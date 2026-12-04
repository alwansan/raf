"""Authored report-path regression for pinned GT workflow step.
The resource restorer is a stub: no original files, GitHub runner, exporter.
"""
import json, os, subprocess, tempfile
from pathlib import Path

STEP = r'''set -euo pipefail
python3 -m scripts.gt_zip2_export_resources \
  --zip2-checkout zip2-original \
  --input-root "$RUNNER_TEMP/b21-original/Raft_Data" \
  --profile full \
  --byte-budget 10000000000 \
  --report "$RUNNER_TEMP/gt-full-b46-source-safe.json"
python3 - <<'INNER'
import json,os
from pathlib import Path
p=Path(os.environ["RUNNER_TEMP"])/"gt-export-original-restore.json"
result=json.loads(p.read_text())
assert result["original_resources_verified"]==134
assert result["original_bytes_materialized_or_reused"]==7532909297
assert result["git_lfs_used"] is False
assert result["original_payload_sha256_and_size_verified"]
print("GT_REAL_EXPORT_INPUT_READY originalFiles=134 originalBytes=7532909297 managed=true LFS=false")
INNER
'''
STUB = '''import argparse,json,os
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('zip2-checkout','input-root','profile','byte-budget','report'):p.add_argument('--'+k,required=True)
a=p.parse_args()
assert a.profile=='full' and a.byte_budget=='10000000000'
mode=os.environ['CASE_MODE']
if mode=='exit':raise SystemExit(7)
if mode=='missing':raise SystemExit(0)
report=dict(original_resources_verified=134,original_bytes_materialized_or_reused=7532909297,git_lfs_used=False,original_payload_sha256_and_size_verified=True)
if mode=='wrong_count':report['original_resources_verified']=133
if mode=='wrong_extent':report['original_bytes_materialized_or_reused']-=1
if mode=='lfs':report['git_lfs_used']=True
if mode=='sha':report['original_payload_sha256_and_size_verified']=False
if mode=='malformed':Path(a.report).write_text('{');raise SystemExit(0)
Path(a.report).write_text(json.dumps(report))
'''

def run(mode,fix,stale=False):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);(root/'scripts').mkdir();(root/'scripts/__init__.py').touch()
        (root/'scripts/gt_zip2_export_resources.py').write_text(STUB)
        rt=root/'runner temp';rt.mkdir()
        if stale:(rt/'gt-export-original-restore.json').write_text(json.dumps(dict(original_resources_verified=134,original_bytes_materialized_or_reused=7532909297,git_lfs_used=False,original_payload_sha256_and_size_verified=True)))
        step=STEP.replace('gt-export-original-restore.json','gt-full-b46-source-safe.json') if fix else STEP
        proc=subprocess.run(['bash','-c',step],cwd=root,env=dict(os.environ,RUNNER_TEMP=str(rt),CASE_MODE=mode),capture_output=True,text=True,timeout=10)
        return dict(exit=proc.returncode,ready='GT_REAL_EXPORT_INPUT_READY' in proc.stdout,missing='FileNotFoundError' in proc.stderr,assertion='AssertionError' in proc.stderr)

def main():
    controls=[('original_missing_path','valid',False,False,False),('corrected_valid','valid',True,False,True),('wrong_count','wrong_count',True,False,False),('wrong_extent','wrong_extent',True,False,False),('lfs','lfs',True,False,False),('bad_sha','sha',True,False,False),('missing_report','missing',True,False,False),('malformed','malformed',True,False,False),('producer_exit','exit',True,False,False),('old_stale_report_admits_wrong_count','wrong_count',False,True,True),('corrected_ignores_stale','wrong_count',True,True,False)]
    rows=[]
    for name,mode,fix,stale,expected in controls:
        got=run(mode,fix,stale)
        passed=(got['exit']==0)==expected and got['ready']==expected
        if name=='original_missing_path':passed=passed and got['missing']
        rows.append(dict(name=name,passed=passed,**got))
    assert all(r['passed'] for r in rows),rows
    print(json.dumps(dict(tests=len(rows),passed=sum(r['passed'] for r in rows),rows=rows),sort_keys=True))
if __name__=='__main__':main()
