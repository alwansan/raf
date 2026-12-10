import contextlib, fcntl, hashlib, importlib.util, io, json, os, subprocess, sys, tempfile
from pathlib import Path

base = Path(__file__).resolve().parent
script = base / 'adb-phase-bridge-20261210.py'
run = '48468112570-2'
stages = ('abi_list','install','fresh_storage','package_identity','logcat_clear','transport_begin','launch','transport_end','uninstall')
controls=[]
commands=0
spec=importlib.util.spec_from_file_location("bridge",script)
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)

def call(action, path, *args, rc=0, attempt=run):
    global commands
    commands+=1
    out=io.StringIO()
    with contextlib.redirect_stdout(out):
        try: code=bridge.main([action,str(path),attempt,*args])
        except (OSError,ValueError,RuntimeError,IndexError,TypeError): code=2
    assert code==rc,(action,args,code,out.getvalue())
    assert 'PRIVATE_SENTINEL' not in out.getvalue()
    events=[json.loads(line.removeprefix('RAFT_PHASE_BRIDGE ')) for line in out.getvalue().splitlines()]
    return events

def mark(name, ok):
    assert ok,name
    controls.append(name)

def phase(path, stage, command, rc=0, seconds='3', cap='1024'):
    return call('run',path,stage,seconds,cap,'--',*command,rc=rc)

def status(path):
    return call('status',path)[0]

with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    p=root/'success'
    mark('init',call('init',p)[0]['event']=='initialized')
    call('init',p,rc=2); mark('no_reinit',status(p)['state']=='not_started')
    for i,s in enumerate(stages):
        rows=phase(p,s,['/bin/true'])
        assert [x['event'] for x in rows]==['started','finished']
        assert rows[1]['outcome']=='ok' and rows[1]['exit']==0
        assert status(p)['confirmed_ok']==i+1
    mark('complete_sequence',status(p)['state']=='completed')
    mark('nonclaims',not any(status(p)[k] for k in ('actual_android','component_verified','game_repair_verified')))
    phase(p,'abi_list',['/bin/true'],rc=2);mark('no_replay_completed',status(p)['confirmed_ok']==9)
    for name,cmd,out,seconds,cap in [
        ('nonzero124',['/bin/sh','-c','exit 124'],'nonzero','3','1024'),
        ('timeout',['/bin/sleep','20'],'deadline','.5','1024'),
        ('stdout_limit',[sys.executable,'-c',"print('PRIVATE_SENTINEL'*1024)"],'stdout_limit','3','32'),
        ('stderr_limit',[sys.executable,'-c',"import sys;print('PRIVATE_SENTINEL'*1024,file=sys.stderr)"],'stderr_limit','3','32')]:
        p=root/name;call('init',p);phase(p,'abi_list',['/bin/true'])
        events=phase(p,'install',cmd,rc=1,seconds=seconds,cap=cap)
        mark(name,events[-1]['outcome']==out and status(p)['state']=='stage_failed')
        phase(p,'fresh_storage',['/bin/true'],rc=2);mark('no_continue_'+name,status(p)['confirmed_ok']==1)
    p=root/'spawn';call('init',p);phase(p,'abi_list',['/nonexistent/PRIVATE_SENTINEL'],rc=2)
    mark('spawn_error_pending',status(p)['state']=='interrupted_or_active')
    phase(p,'abi_list',['/bin/true'],rc=2);mark('no_retry_pending',status(p)['confirmed_ok']==0)
    p=root/'locks';call('init',p)
    with (p/'lock').open('w') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        phase(p,'abi_list',['/bin/true'],rc=2)
    mark('concurrent_writer_rejected',status(p)['state']=='not_started')
    call('status',p,rc=2,attempt='48468112570-3');mark('wrong_run_rejected',True)
    phase(p,'install',['/bin/true'],rc=2);mark('wrong_order_rejected',status(p)['state']=='not_started')
    phase(p,'abi_list',['/bin/true'],rc=2,seconds='nan');mark('invalid_budget',status(p)['state']=='not_started')
    q=root/'link';q.symlink_to(p,target_is_directory=True);call('status',q,rc=2);mark('directory_symlink_rejected',True)
    (p/'journal.json').unlink();(p/'journal.json').symlink_to(root/'success'/'journal.json');call('status',p,rc=2);mark('journal_symlink_rejected',True)
print(json.dumps({'status':'RAFT_PHASE_BRIDGE_LOCAL_PASS','controls':controls,'control_count':len(controls),'in_process_main_invocations':commands,'source_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),'actual_adb':False,'actual_android':False,'component_verified':False,'game_repair_verified':False},sort_keys=True,indent=2))
