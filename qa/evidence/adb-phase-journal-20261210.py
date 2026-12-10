"""Source-free crash-recovery journal; no ADB or Android execution."""
import copy, hashlib, json, os, re, signal, subprocess, sys, tempfile
from pathlib import Path

STAGES = ('abi_list', 'install', 'fresh_storage', 'package_identity',
          'logcat_clear', 'transport_begin', 'launch', 'transport_end', 'uninstall')
RESULTS = ('ok', 'nonzero', 'deadline', 'stdout_limit', 'stderr_limit')
MAX = 8192


def require(ok):
    if not ok:
        raise ValueError('invalid_phase_journal')


def validate(obj, run):
    require(type(run) is str and re.fullmatch(r'[1-9][0-9]{0,19}-[1-9][0-9]{0,5}', run))
    require(type(obj) is dict and set(obj) == {'schema', 'run', 'rows'})
    require(type(obj['schema']) is int and obj['schema'] == 1 and obj['run'] == run)
    rows = obj['rows']
    require(type(rows) is list and len(rows) <= len(STAGES))
    for i, row in enumerate(rows):
        require(type(row) is dict and set(row) == {'stage', 'result', 'exit'})
        require(row['stage'] == STAGES[i])
        result, rc = row['result'], row['exit']
        require(type(result) is str and result in ('started', *RESULTS))
        require((result == 'ok' and type(rc) is int and rc == 0) or
                (result == 'nonzero' and type(rc) is int and -255 <= rc <= 255 and rc != 0) or
                (result in ('started', 'deadline', 'stdout_limit', 'stderr_limit') and rc is None))
        require(result == 'ok' or i == len(rows)-1)
    last = rows[-1] if rows else None
    state = 'not_started' if last is None else ('interrupted_or_active' if last['result'] == 'started' else
             'stage_failed' if last['result'] != 'ok' else 'completed' if len(rows) == len(STAGES) else 'between_stages')
    return {'state': state, 'last_stage': last['stage'] if last else None,
            'confirmed_ok': sum(x['result']=='ok' for x in rows), 'actual_android': False,
            'component_verified': False, 'game_repair_verified': False}


def unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        require(k not in obj)
        obj[k] = v
    return obj


def load(path, run):
    with open(path, 'rb') as f:
        raw = f.read(MAX+1)
    require(len(raw) <= MAX)
    obj = json.loads(raw, object_pairs_hook=unique_pairs)
    validate(obj, run)
    return obj


def save(path, obj, run, before_replace=None):
    validate(obj, run)
    raw = (json.dumps(obj, sort_keys=True, separators=(',', ':'))+'\n').encode('ascii')
    require(len(raw) <= MAX)
    fd, temp = tempfile.mkstemp(prefix='.phase-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(raw); f.flush(); os.fsync(f.fileno())
        if before_replace:
            before_replace()
        os.replace(temp, path)
        d = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(d)
        finally: os.close(d)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def begin(obj, stage, run):
    state = validate(obj, run)['state']
    require(state in ('not_started', 'between_stages') and stage == STAGES[len(obj['rows'])])
    out = copy.deepcopy(obj); out['rows'].append({'stage': stage, 'result': 'started', 'exit': None})
    validate(out, run); return out


def finish(obj, stage, result, rc, run):
    require(validate(obj, run)['state'] == 'interrupted_or_active')
    require(obj['rows'][-1]['stage'] == stage and result in RESULTS)
    out = copy.deepcopy(obj); out['rows'][-1].update(result=result, exit=rc)
    validate(out, run); return out


def child(path, run, mode):
    obj = load(path, run)
    obj = begin(obj, 'install', run)
    if mode == 'before_replace':
        save(path, obj, run, lambda: (print('READY', flush=True), signal.pause()))
    else:
        save(path, obj, run)
        print('READY', flush=True); signal.pause()


def main():
    run = '48468112570-1'
    empty = {'schema': 1, 'run': run, 'rows': []}
    first = finish(begin(empty, 'abi_list', run), 'abi_list', 'ok', 0, run)
    controls = []
    def check(name, cond):
        assert cond, name
        controls.append(name)
    def reject(name, fn):
        try: fn()
        except (ValueError, IndexError, TypeError): controls.append(name)
        else: raise AssertionError(name)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)/'journal.json'
        save(p, empty, run); check('empty', validate(load(p, run), run)['state']=='not_started')
        for mode, expected, count in [('before_replace','between_stages',1), ('after_replace','interrupted_or_active',1)]:
            save(p, first, run)
            proc = subprocess.Popen([sys.executable, __file__, 'child', str(p), run, mode], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                import select
                assert select.select([proc.stdout], [], [], 5)[0] and proc.stdout.readline()==b'READY\n'
                proc.kill(); assert proc.wait(timeout=5)==-signal.SIGKILL
            finally:
                if proc.poll() is None: proc.kill(); proc.wait(timeout=5)
                proc.stdout.close(); proc.stderr.close()
            state = validate(load(p, run), run)
            check('sigkill_'+mode, state['state']==expected and state['confirmed_ok']==count and
                  state['last_stage']==('abi_list' if mode=='before_replace' else 'install'))
        obj = first
        for stage in STAGES[1:]:
            obj = begin(obj, stage, run); save(p, obj, run)
            check('pending_'+stage, validate(load(p, run), run)['state']=='interrupted_or_active')
            obj = finish(obj, stage, 'ok', 0, run); save(p, obj, run)
        check('complete', validate(load(p, run), run)['state']=='completed')
        for outcome, rc in [('deadline',None),('nonzero',124),('stdout_limit',None),('stderr_limit',None)]:
            failed = finish(begin(first,'install',run),'install',outcome,rc,run)
            save(p,failed,run); check('terminal_'+outcome,validate(load(p,run),run)['state']=='stage_failed')
            reject('continue_after_'+outcome,lambda:begin(failed,'fresh_storage',run))
        reject('wrong_run',lambda:load(p,'48468112570-2'))
        reject('skip_stage',lambda:begin(first,'launch',run))
        reject('second_pending',lambda:begin(begin(first,'install',run),'fresh_storage',run))
        reject('wrong_finish',lambda:finish(begin(first,'install',run),'launch','ok',0,run))
        reject('bool_exit',lambda:finish(begin(first,'install',run),'install','ok',False,run))
        reject('false_timeout_exit',lambda:finish(begin(first,'install',run),'install','deadline',124,run))
        bad=copy.deepcopy(first); bad['rows'][0]['stdout']='private raw data'
        reject('extra_field',lambda:validate(bad,run))
        bad=copy.deepcopy(first); bad['rows'].append(copy.deepcopy(bad['rows'][0]))
        reject('duplicate_stage',lambda:validate(bad,run))
        bad=copy.deepcopy(first); bad['schema']=True
        reject('bool_schema',lambda:validate(bad,run))
        for name, raw in [('duplicate_key',b'{"schema":1,"schema":1}'),('truncated',b'{"schema":'),('oversize',b'x'*(MAX+1))]:
            p.write_bytes(raw); reject(name,lambda:load(p,run))
    print(json.dumps({'status':'RAFT_PHASE_JOURNAL_AUTHORED_PASS','controls':controls,'control_count':len(controls),
        'actual_sigkill_children':2,'actual_local_filesystem':True,'actual_adb':False,'actual_android':False,
        'component_verified':False,'game_repair_verified':False,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},sort_keys=True,indent=2))

if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child': child(Path(sys.argv[2]),sys.argv[3],sys.argv[4])
    else: main()
