import os, pathlib, subprocess, tempfile, hashlib, json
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
    path.write_bytes(b'authored fixture\x00\xff\n')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    env=dict(os.environ,PATH=str(d)+':'+os.environ['PATH'],QA_FILE=str(path))
    cases=[]
    def test(name,mode,expected,sz=None,sha=None,pkg='org.raft.qa.transport',version='1'):
        p=subprocess.run(['bash',str(script),pkg,version,str(sz if sz is not None else path.stat().st_size),sha or digest],env=dict(env,QA_MODE=mode),capture_output=True,text=True,timeout=30)
        assert (p.returncode==0)==expected,(name,p.returncode,p.stdout,p.stderr)
        assert p.stdout.count('RAFT_OBB_VERIFY status=')==1 and digest not in p.stdout and str(path) not in p.stdout
        cases.append({'case':name,'accepted':expected,'exit':p.returncode,'marker':p.stdout.strip()})
    test('small_exact','exact',True)
    path.write_bytes(b'X'+path.read_bytes()[1:])
    test('same_length_changed_byte','exact',False)
    path.write_bytes(b'authored fixture\x00\xff\n')
    test('wrong_size','exact',False,sz=path.stat().st_size+1)
    test('remote_nonzero_with_exact_bytes','nonzero',False)
    test('stderr_with_exact_bytes','stderr',False)
    test('wrong_destination','wrong_path',False)
    test('crlf','crlf',False)
    test('missing','missing',False)
    test('legacy_shell_status','legacy_status',False)
    test('bounded_output','overflow',False)
    test('invalid_package','exact',False,pkg='org.raft.qa.transport;id')
    test('invalid_version','exact',False,version='1;id')
    print(json.dumps({'status':'LOCAL_OBB_VERIFY_PASS','controls':len(cases),'large_full_hash_test':'not_admitted_outer_timeout','actual_host_file_io':True,'simulated_adb':True,'actual_android':False,'original_game':False,'cases':cases},indent=2))
