#!/usr/bin/env python3
"""Bounded capacity preflight for the lab's fresh external OBB destination."""
import json
import os
import re
import resource
import subprocess
import sys
import tempfile
import time

PARENT = '/sdcard/Android/obb/org.raft.qa.transport'
REMOTE = PARENT + '/main.1.org.raft.qa.transport.obb'
MIN_BYTES = 2600000 * 1024
LIMIT = 4096
COMMANDS = {
    'directory': f"mkdir -p '{PARENT}' && test -d '{PARENT}' && test ! -e '{REMOTE}'",
    'df': f"df -k '{PARENT}'",
    'statfs': f"stat -f -c '%a %S' '{PARENT}'",
}


def call(stage):
    def cap():
        resource.setrlimit(resource.RLIMIT_FSIZE, (8192, 8192))
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            p = subprocess.run(['timeout', '-k', '2s', '8s', 'adb', 'shell', '-T', COMMANDS[stage]],
                               stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                               timeout=12, preexec_fn=cap, check=False)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = 124
        except OSError:
            rc = 125
        out.seek(0); err.seek(0)
        return rc, out.read(LIMIT + 1), err.read(LIMIT + 1)


def classify(rc, out, err):
    if len(out) > LIMIT or len(err) > LIMIT:
        return 'oversize'
    if rc in (124, 137, -9):
        return 'deadline_or_kill'
    if rc != 0:
        msg = (out + err).lower()
        for needle, label in ((b'permission denied', 'permission_denied'),
                              (b'no such file', 'not_found'),
                              (b'not supported', 'unsupported'),
                              (b'unknown option', 'unsupported'),
                              (b'invalid option', 'unsupported'),
                              (b'no space left', 'no_space')):
            if needle in msg:
                return label
        return 'nonzero'
    return 'unexpected_stderr' if err else 'ok'


def capacity(stage, output):
    try:
        s = output.decode('ascii').strip()
        if stage == 'df':
            lines = s.splitlines()
            if len(lines) != 2 or not re.fullmatch(r'Filesystem\s+(?:1K|1024)-blocks\s+Used\s+Available\s+Use%\s+Mounted on', lines[0]):
                return None
            m = re.fullmatch(r'\S+\s+(\d{1,15})\s+(\d{1,15})\s+(\d{1,15})\s+\d{1,3}%\s+/\S*', lines[1])
            if not m:
                return None
            total, used, avail = map(int, m.groups())
            if total <= 0 or used + avail > total:
                return None
            value = avail * 1024
        elif stage == 'statfs':
            m = re.fullmatch(r'(\d{1,15})\s+(\d{1,8})', s)
            if not m:
                return None
            blocks, unit = map(int, m.groups())
            if not 512 <= unit <= 65536 or unit & (unit - 1):
                return None
            value = blocks * unit
        else:
            return None
        return value if 0 <= value < 2**63 else None
    except (UnicodeError, ValueError):
        return None


def check(invoke=call, pause=time.sleep):
    rows = []
    def result(status, method=None, available=None):
        return dict(status=status, admitted=status == 'CAPACITY_EXACT', method=method,
                    available_bytes=available, minimum_bytes=MIN_BYTES, observations=rows,
                    actual_obb_transfer=False, unity_open_verified=False)
    for attempt in range(1, 5):
        for stage in ('directory', 'df', 'statfs'):
            rc, out, err = invoke(stage)
            kind = classify(rc, out, err)
            n = None
            if kind == 'ok':
                if stage == 'directory':
                    if out:
                        kind = 'malformed_output'
                else:
                    n = capacity(stage, out)
                    if n is None:
                        kind = 'malformed_output'
            rows.append(dict(attempt=attempt, stage=stage, rc=rc, classification=kind))
            if stage == 'directory' and kind != 'ok':
                break
            if stage != 'directory' and kind == 'ok':
                return result('CAPACITY_EXACT' if n >= MIN_BYTES else 'INSUFFICIENT_CAPACITY', stage, n)
        if attempt != 4:
            pause(2)
    return result('CAPACITY_UNAVAILABLE')


def self_test():
    good = b'Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/fuse 6000000 1000000 4900000 17% /storage/emulated\n'
    low = good.replace(b'4900000', b'1000')
    ok = (0, b'', b'')
    bad = (1, b'', b'Permission denied\n')
    stat = (0, b'1000000 4096\n', b'')
    tests = [
        ('df_exact', [ok, (0, good, b'')], 'CAPACITY_EXACT', 'df'),
        ('df_low_no_fallback', [ok, (0, low, b'')], 'INSUFFICIENT_CAPACITY', 'df'),
        ('statfs_fallback', [ok, bad, stat], 'CAPACITY_EXACT', 'statfs'),
        ('nonzero_valid_df_rejected', [ok, (1, good, b''), stat], 'CAPACITY_EXACT', 'statfs'),
        ('malformed_df_fallback', [ok, (0, b'4900000\n', b''), stat], 'CAPACITY_EXACT', 'statfs'),
        ('storage_retry', [bad, ok, (0, good, b'')], 'CAPACITY_EXACT', 'df'),
        ('directory_never_ready', [bad]*4, 'CAPACITY_UNAVAILABLE', None),
        ('both_unavailable', [ok, bad, bad]*4, 'CAPACITY_UNAVAILABLE', None),
        ('statfs_low', [ok, bad, (0, b'1 4096\n', b'')], 'INSUFFICIENT_CAPACITY', 'statfs'),
        ('stderr_rejected', [ok, (0, good, b'warning'), stat], 'CAPACITY_EXACT', 'statfs'),
        ('overflow_rejected', [ok, (0, b'x'*(LIMIT+1), b''), stat], 'CAPACITY_EXACT', 'statfs'),
        ('bad_statfs_unit', [ok, bad, (0, b'1000000 3\n', b'')]*4, 'CAPACITY_UNAVAILABLE', None),
        ('deadline_retry', [(124, b'', b''), ok, (0, good, b'')], 'CAPACITY_EXACT', 'df'),
        ('existing_file_or_dir_test_failed', [(1, b'', b'')]*4, 'CAPACITY_UNAVAILABLE', None),
    ]
    for name, values, want, method in tests:
        seq = iter(values)
        q = check(lambda _: next(seq), lambda _: None)
        assert q['status'] == want and q['method'] == method, (name, q)
        assert next(seq, None) is None, name
        assert not q['actual_obb_transfer'] and not q['unity_open_verified']
    print(json.dumps(dict(status='STORAGE_GATE_AUTHORED_PASS', controls=len(tests), actual_android=False)))


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    elif sys.argv[1:] == ['--check']:
        q = check()
        print('QA_OBB_STORAGE ' + json.dumps(q, sort_keys=True), flush=True)
        sys.exit(0 if q['admitted'] else 1)
    else:
        raise SystemExit('use --check or --self-test')
