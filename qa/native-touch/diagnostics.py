"""Extract numeric diagnostics from the clean emulator before it is discarded."""
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import t1_fft_dispatch_pair_audit as fft

ROOT = '/sdcard/Android/data/com.alwansan.raft.androidtest/files/raft-logs'
FILE = re.compile(r'raft-(\d{8}T\d{9}-[a-f0-9]{8})-\d{4}\.jsonl')
FIELDS = {
    ('water','active_shader_passes'): 'sceneIndex quality depth fft spectrum foam blur volumetric',
    ('water','loaded_compute_shader_snapshot'): 'loaded_total inspected valid_objects',
    ('render','scene_shader_snapshot'): 'visible_renderers_sampled material_slots null_materials null_shaders unsupported_shaders zero_pass_materials internal_error_shaders missing_mesh_assets',
}
FAULTS = {
    'pass': r'invalid pass|pass index out of range',
    'kernel': r'kernel .*not found|kernel at index .*invalid|invalid kernel',
    'shader': r'shader error|shader .*not supported|hidden/internalerrorshader',
}


def dispatch_summary(events):
    report = fft.audit(events)
    counts = {key: report[key] for key in ('before_count','paired_count','synchronous_thrown_count')}
    counts['invalid'] = len(report['errors'])
    counts['incomplete'] = len(report['unresolved_no_terminal_sequences'])
    counts['gpu_execution_proven'] = False
    counts['runtime_kernel_identity_proven'] = False
    return counts


def summarize(lines, session, events=None):
    counts = Counter()
    snapshots = []
    for line in lines:
        if len(line) > 131072:
            continue
        try:
            row = json.loads(line, object_pairs_hook=fft.reject_duplicate_json_keys)
        except (ValueError, RecursionError):
            continue
        if not isinstance(row,dict) or row.get('session') != session:
            continue
        if events is not None and row.get('operation') in (fft.BEFORE, fft.AFTER, fft.THREW):
            if len(events) >= 32 or len(line) > 4096:
                raise ValueError('dispatch_trace_limit')
            events.append(row)
        detail = row.get('detail')
        if not isinstance(detail,str):
            continue
        key = (str(row.get('area')), str(row.get('operation')))
        if key == ('unity','Log'):
            foam = re.fullmatch(r'RAFT_FOAM_PAIR ([0-9]{1,2}) ([0-9]{1,2}) ([0-9]{1,2})',
                                detail.partition('\n')[0].rstrip('\r'))
            if foam:
                pairs, swaps, supported = map(int,foam.groups())
                if pairs <= 12 and swaps <= max(0,pairs-1) and supported <= 12:
                    snapshots.append('foam_pairs=%d adjacent_exchanges=%d supported_global=%d draw_proven=false'
                                     % (pairs,swaps,supported))
            route = re.fullmatch(r'RAFT_DEPTH_ROUTE (module|deferred) ([0-9]{1,3}) ([0-9]{1,3})',
                                 detail.partition('\n')[0].rstrip('\r'))
            if route:
                path, fmt, passes = route[1], int(route[2]), int(route[3])
                # Original DepthModule.Process draws 0+1 or 3+4, and
                # WaterCamera.RenderWaterDeferred draws 2 or 5.
                last = (1 if path == 'module' else 2) + (3 if fmt == 1 else 0)
                snapshots.append('depth_route=%s format=%d passes=%d required_index=%d compatible=%d draw_proven=false'
                                 % (path,fmt,passes,last,int(passes > last)))
        if key in FIELDS:
            fields = dict(part.partition('=')[::2] for part in detail.split('; '))
            data = []
            for name in FIELDS[key].split():
                value = fields.get(name,'')
                if re.fullmatch(r'[0-9]{1,8}|not_loaded|unsupported|ambiguous',value):
                    data.append(name+'='+value)
            if data:
                snapshots.append(key[1]+' '+' '.join(data))
        if key[1] in ('Error','Exception','Warning','Assert'):
            for category, pattern in FAULTS.items():
                if re.search(pattern,detail[:2048],re.I):
                    counts[category] += 1
        m = re.match(r'RAFT_TOUCH_BINDING scene=-?\d+ state=([A-Z_]{2,40})(?:\n|$)',detail)
        if m:
            counts['binding_'+m[1]] += 1
    return snapshots,counts


def adb(*args):
    return subprocess.check_output(['adb','-s','emulator-5554','exec-out',*args],
                                    timeout=12,stderr=subprocess.DEVNULL).decode(errors='replace')


def collect():
    files = sorted(x for x in adb('ls',ROOT).splitlines() if FILE.fullmatch(x))
    sessions = {FILE.fullmatch(x)[1] for x in files}
    if len(sessions) != 1 or len(files)>12:
        raise ValueError('session')
    session, = sessions
    counts = Counter()
    snapshots = []
    events = []
    for file in files:
        content = adb('head','-c','4325376',ROOT+'/'+file)
        rows, totals = summarize(content.splitlines(),session,events)
        snapshots.extend(rows)
        counts.update(totals)
    for row in snapshots[-24:]:
        print('NATIVE_DIAGNOSTIC',row)
    print('NATIVE_DIAGNOSTIC segments=%d snapshots=%d sampled_only=true' % (len(files),len(snapshots)),
          json.dumps(counts,sort_keys=True))
    dispatch = dispatch_summary(events)
    print('NATIVE_FFT_DISPATCH',json.dumps(dispatch,sort_keys=True))
    if dispatch['synchronous_thrown_count'] or dispatch['invalid']:
        raise SystemExit('original_fft_dispatch_fault')
    if any(counts[k] for k in FAULTS):
        raise SystemExit('render_fault_observed')


if __name__ == '__main__':
    try:
        collect()
    except (ValueError, OSError, subprocess.SubprocessError):
        raise SystemExit('native_diagnostics_unavailable')
