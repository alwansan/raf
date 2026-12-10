import os, pathlib, subprocess, tempfile, hashlib, json, time
base = pathlib.Path(__file__).resolve().parent
script = base / 'verify-obb.sh'
with tempfile.TemporaryDirectory(dir=base) as td:
    d=pathlib.Path(td)
    adb=d/'adb'
    adb.write_text('''#!/usr/bin/env python3
import os,sys,subprocess,re
assert sys.argv[1:3]==['shell','-T']
cmd=sys.argv[3]; mode=os.environ['QA_MODE']; file=os.environ['QA_FILE']
if cmd.startswith('printf '):
    print('RAFT_OBB_STATUS_CONTROL')
    sys.exit(0 if mode=='legacy_status' else 7)
m=re.fullmatch(r"stat -c %s '([^']+)' && sha256sum '\\1'",cmd)
assert m
path=m[1]
if mode=='missing':sys.exit(1)
if mode=='overflow':sys.stdout.write('x'*65536);sys.exit(0)
size=subprocess.check_output(['stat','-c','%s',file]).decode().strip()
sha=subprocess.check_output(['sha256sum',file]).decode().split()[0]
if mode=='wrong_path':path+='.tmp'
end='\\r\\n' if mode=='crlf' else '\\n'
sys.stdout.write(size+end+sha+'  '+path+end)
if mode=='stderr':sys.stderr.write('warning\\n')
sys.exit(19 if mode=='nonzero' else 0)
''')
    adb.chmod(0o700)
    path=d/'payload'
    with path.open('wb') as f:
        f.truncate(2328136268)
        f.seek(2147483648);f.write(b'RAFT QA ABOVE SIGNED INT32')
        f.seek(-1,2);f.write(b'Z')
    assert path.stat().st_size == 2328136268
    allocated = path.stat().st_blocks * 512
    assert allocated < 1024*1024
    t=time.monotonic()
    with path.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    reference_seconds=round(time.monotonic()-t,3)
    print('REFERENCE_COMPLETE',reference_seconds,flush=True)
    env=dict(os.environ,PATH=str(d)+':'+os.environ['PATH'],QA_FILE=str(path))
    cases=[]
    def test(name,mode,expected,sz=None,sha=None,pkg='org.raft.qa.transport',version='1'):
        t=time.monotonic()
        p=subprocess.run(['bash',str(script),pkg,version,str(sz if sz is not None else path.stat().st_size),sha or digest],env=dict(env,QA_MODE=mode),capture_output=True,text=True,timeout=210)
        assert (p.returncode==0)==expected,(name,p.returncode,p.stdout,p.stderr)
        assert p.stdout.count('RAFT_OBB_VERIFY status=')==1 and digest not in p.stdout and str(path) not in p.stdout
        cases.append({'case':name,'accepted':expected,'exit':p.returncode,'marker':p.stdout.strip(),'seconds':round(time.monotonic()-t,3)})
        print('CASE_COMPLETE',name,cases[-1]['seconds'],flush=True)
    test('actual_sparse_above_2gib','exact',True)
    with path.open('r+b') as f:f.seek(2147483648);f.write(b'X')
    test('actual_same_length_changed_byte','exact',False)
    assert path.stat().st_size == 2328136268
    receipt=dict(status='LOCAL_FULL_LENGTH_OBB_CONTROL_PASS',controls=len(cases),logical_bytes=2328136268,allocated_bytes=allocated,changed_offset=2147483648,reference_seconds=reference_seconds,source_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),real_host_full_file_hash=True,authored_sparse_file=True,simulated_adb=True,real_adb_transfer=False,actual_android=False,original_game=False,unity_open_verified=False,cases=cases)
    (base/'large-receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    print(json.dumps(receipt,sort_keys=True),flush=True)
