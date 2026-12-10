"""Lab-only command-status bridge. Never admits Android, Component or game proof."""
import fcntl, hashlib, importlib.util, json, os, stat, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def pinned(name, digest):
    path = ROOT / name
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('dependency_drift')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


J = pinned('adb-phase-journal-20261210.py', '425716c645d476b557c9c993f608ec097d998f641e551a840c3d460679ef4d41')
W = pinned('adb-phase-watchdog-20261210.py', '4756ab09b179bc1450216c7c25079ecbc68fa473f93b6fc114d569ddc3c1e655')
assert J.STAGES == W.STAGES


def emit(event, run, **fields):
    print('RAFT_PHASE_BRIDGE ' + json.dumps(dict(event=event, run=run, **fields), sort_keys=True), flush=True)


def private_dir(path):
    s = path.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid != os.geteuid() or s.st_mode & 0o077:
        raise ValueError('not_private_directory')


def main(args):
    if len(args) < 3:
        return 2
    action, directory, run = args[:3]
    path = Path(directory)
    empty = {'schema': 1, 'run': run, 'rows': []}
    J.validate(empty, run)
    if action == 'init' and len(args) == 3:
        path.mkdir(mode=0o700, exist_ok=False)
        J.save(path / 'journal.json', empty, run)
        emit('initialized', run)
        return 0
    private_dir(path)
    # Single cooperative writer; no untrusted directory or adversarial path races.
    fd = os.open(path / 'lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        journal = path / 'journal.json'
        s = journal.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid != os.geteuid() or s.st_nlink != 1 or s.st_mode & 0o077:
            raise ValueError('not_private_journal')
        obj = J.load(journal, run)
        if action == 'status' and len(args) == 3:
            emit('status', run, **J.validate(obj, run))
            return 0
        if action != 'run' or len(args) < 8 or args[6] != '--':
            return 2
        stage, seconds, cap = args[3], float(args[4]), int(args[5])
        if not 0 < seconds <= 120 or not 0 < cap <= 1048576:
            raise ValueError('invalid_budget')
        obj = J.begin(obj, stage, run)
        J.save(journal, obj, run)
        emit('started', run, stage=stage)
        # Counts only. The command must perform its own semantic checks.
        row = W.supervise(stage, args[7:], seconds, cap)
        obj = J.finish(obj, stage, row['outcome'], row['exit'], run)
        J.save(journal, obj, run)
        emit('finished', run, **row)
        return 0 if row['outcome'] == 'ok' else 1
    finally:
        os.close(fd)


if __name__ == '__main__':
    try:
        code = main(sys.argv[1:])
    except (OSError, ValueError, RuntimeError, IndexError, TypeError):
        # Do not print arbitrary argv, paths or private command errors.
        print('RAFT_PHASE_BRIDGE_WRAPPER_REJECTED', file=sys.stderr, flush=True)
        code = 2
    sys.exit(code)
