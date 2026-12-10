"""Source-free POSIX phase watchdog calibration; NOT an actual adb run."""
import hashlib, json, os, selectors, signal, subprocess, sys, time
from pathlib import Path

STAGES = ('abi_list', 'install', 'fresh_storage', 'package_identity',
          'logcat_clear', 'transport_begin', 'launch', 'transport_end', 'uninstall')


def supervise(stage, argv, seconds, cap=1024):
    if stage not in STAGES or not 0 < seconds <= 120 or not 0 < cap <= 1048576:
        raise ValueError('invalid_gate')
    p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         start_new_session=True)
    sel = selectors.DefaultSelector()
    counts = {'stdout': 0, 'stderr': 0}
    deadline = time.monotonic() + seconds
    outcome = 'ok'
    code = None
    try:
        for stream, name in ((p.stdout, 'stdout'), (p.stderr, 'stderr')):
            os.set_blocking(stream.fileno(), False)
            sel.register(stream, selectors.EVENT_READ, name)
        while sel.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                outcome = 'deadline'; break
            for key, _ in sel.select(remaining):
                name = key.data
                data = os.read(key.fd, min(4096, cap + 1 - counts[name]))
                if not data:
                    sel.unregister(key.fileobj); continue
                counts[name] += len(data)
                if counts[name] > cap:
                    outcome = name + '_limit'; break
            if outcome != 'ok':
                break
        if outcome == 'ok':
            try:
                code = p.wait(timeout=max(0, deadline - time.monotonic()))
                if code != 0:
                    outcome = 'nonzero'
            except subprocess.TimeoutExpired:
                outcome = 'deadline'
    finally:
        if outcome not in ('ok', 'nonzero') or p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        p.wait(timeout=3)
        sel.close()
        p.stdout.close(); p.stderr.close()
    return {'stage': stage, 'outcome': outcome, 'exit': code,
            'stdout_bytes': counts['stdout'], 'stderr_bytes': counts['stderr']}


FAKE = r'''
import os, signal, sys, time
mode=sys.argv[1]
if mode=='success': print('authored'); sys.exit(0)
if mode=='exit124': sys.exit(124)
if mode=='exit7': print('fake error',file=sys.stderr); sys.exit(7)
if mode=='hang': time.sleep(30)
if mode=='ignore_term': signal.signal(signal.SIGTERM,signal.SIG_IGN); time.sleep(30)
if mode=='close_then_hang': os.close(1); os.close(2); time.sleep(30)
if mode=='fork_hold':
    if os.fork()==0: time.sleep(30); os._exit(0)
    os._exit(0)
if mode=='large_stdout': os.write(1,b'x'*8192)
if mode=='large_stderr': os.write(2,b'x'*8192)
'''

def run_plan(failed_stage=None, mode='success'):
    rows = []
    for stage in STAGES:
        m = mode if stage == failed_stage else 'success'
        seconds = .8 if m in ('hang', 'ignore_term', 'close_then_hang', 'fork_hold') else 4
        argv = ['/bin/true'] if m == 'success' else (['/bin/sleep','30'] if m == 'hang' else [sys.executable, '-c', FAKE, m])
        row = supervise(stage, argv, seconds)
        rows.append(row)
        if row['outcome'] != 'ok':
            break
    return rows


def main():
    controls = []
    def check(name, rows, last_stage, outcome, count, exit_code=None):
        assert len(rows)==count, (name, rows)
        assert rows[-1]['stage']==last_stage and rows[-1]['outcome']==outcome, (name, rows)
        assert all(r['outcome']=='ok' for r in rows[:-1]), (name, rows)
        assert rows[-1]['exit']==exit_code, (name, rows)
        controls.append({'name':name,'rows':rows})
    check('full_success', run_plan(), STAGES[-1], 'ok', len(STAGES), 0)
    for i, stage in enumerate(STAGES):
        check('hang_'+stage, run_plan(stage,'hang'), stage,'deadline',i+1)
    for mode, expected, rc in [('exit124','nonzero',124),('exit7','nonzero',7),
        ('ignore_term','deadline',None),('close_then_hang','deadline',None),
        ('fork_hold','deadline',None),('large_stdout','stdout_limit',None),
        ('large_stderr','stderr_limit',None)]:
        row = supervise('fresh_storage',[sys.executable,'-c',FAKE,mode],
                        .8 if mode in ('ignore_term','close_then_hang','fork_hold') else 4)
        check(mode,[row],'fresh_storage',expected,1,rc)
    receipt={'schema':1,'status':'RAFT_ADB_PHASE_WATCHDOG_AUTHORED_PASS',
        'controls':controls,'control_count':len(controls),'source_free':True,
        'actual_subprocesses':True,'actual_adb':False,'actual_android':False,
        'actual_gpu':False,'component_verified':False,'game_repair_verified':False,
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    print(json.dumps(receipt,sort_keys=True,indent=2))

if __name__=='__main__': main()
