"""Check the exact safe original-player archive, not original GPU execution."""
import copy
import hashlib
import json
import sys
import zipfile
from pathlib import Path

SIZE = 14047
DIGEST = 'eb4842be123d816c81ea980684b8342dffc069a926b7ee60ae93e65c5a752f44'
RUN = '49013930776-1'
STAGES = ('PRE_BEGIN', 'POST_BEGIN', 'PRE_END', 'POST_END')


def need(ok, label):
    if not ok:
        raise ValueError(label)


def pairs(rows):
    d = dict(rows)
    need(len(d) == len(rows), 'duplicate key')
    return d


def nonfinite(value):
    raise ValueError('nonfinite JSON')


def archive(path):
    raw = path.read_bytes()
    need((len(raw), hashlib.sha256(raw).hexdigest()) == (SIZE, DIGEST), 'archive pin')
    with zipfile.ZipFile(path) as z:
        info = z.infolist()
        need(len(info) == len({i.filename for i in info}) == 30, 'member count')
        need(all(i.filename == Path(i.filename).name and i.filename.endswith('.json') and 0 < i.file_size <= 262144 for i in info), 'member shape')
        need(z.testzip() is None, 'CRC')
        return {i.filename: json.loads(z.read(i), object_pairs_hook=pairs, parse_constant=nonfinite) for i in info}


def validate(a):
    n = a['native-player-safe.json']
    p = a['package-safe.json']
    b = a['receiver-build-safe.json']
    g = a['guest-environment-safe.json']
    r = a['runtime-safe.json']
    s = a['scene-watch-safe.json']
    c = a['continuous-runtime-safe.json']
    t = a['touch-dispatch-safe.json']
    m = a['menu-progression-safe.json']
    u = a['pointer-runtime-safe.json']
    v = a['receiver-runtime-safe.json']
    need(n['android_native_result_success'] is True and n['exit_code'] == 0 and n['compiler_error_codes'] == {} and n['gate_failure_codes'] == [], 'native build')
    need(all(n[k] is True for k in ('editor_entered', 'prebuild', 'postbuild', 'sdk_validation', 'build_copy_target')), 'native gates')
    need(p['signature_verified'] is True and p['arm64_unity_il2cpp_present'] is True and p['private_package'] is True and p['delivery_authorized'] is False, 'package scope')
    need(b['exact_receiver_compiler_scope'] is True and b['exact_receiver_final'] is True and b['exact_receiver_applied'] is True and b['gate_codes'] == [], 'receiver installation')
    need(b['receiver_compiler_scope_details'] == [{'compiler_admitted': 189, 'compiler_attempts': 1, 'compiler_duplicates': 0, 'compiler_excluded': 23, 'compiler_graph_exact': 1, 'compiler_hits': 1, 'compiler_overlap': 0, 'compiler_rows': 212}], 'actual compiler resolver')
    x = b['receiver_resolver_details'][0]
    y = b['receiver_report_scope_details'][0]
    need(x == {'cached': 19, 'hits': 3, 'identity_mismatch': 0, 'missing': 0, 'read_failures': 0, 'rejected': 0, 'requests': 22} and x['cached'] + x['hits'] == x['requests'], 'resolver counts')
    need(y['sibling_hits'] == 2 and y['report_hits'] == 0 and y['token_mismatch'] == 1 and y['sibling_hits'] + y['report_hits'] + b['receiver_compiler_scope_details'][0]['compiler_hits'] == x['hits'], 'resolver source partition')
    need(g['android_api'] == 30 and g['guest_primary_abi'] == 'x86_64' and g['installed_primary_abi'] == 'arm64-v8a' and g['arm64_translated_guest'] is True and g['package_rehash_exact'] is True, 'translated guest')
    need(r['original_game_started'] is True and r['unity_process_log_observed'] is True and r['package_pid_stable_across_snapshot'] is True and r['process_fatal_log_count'] == 0, 'game startup')
    need(s['admitted'] is True and s['vulkan_observed'] is True and s['game_camera_callback_frames'] == 2160 and s['sample_count'] == 19 and s['latest']['camera_frames'] == 2160 and s['target_scene_seen'] is False, 'scene scope')
    need(all(s[k] == 0 for k in ('peak_active', 'peak_enabled', 'peak_exact', 'peak_observers', 'peak_target_scenes')), 'target absence')
    need(c['original_history_admitted'] is True and c['capture_complete'] is True and c['barriers_exact'] is True and c['retention_counts_exact'] is True and c['same_pid'] is True and c['barrier_count'] == 62 and c['selected_rows'] == 708, 'history')
    need(all(q['run_id'] == RUN and q['dispatch_attempts'] == 1 for q in (c, t, m, u, v)), 'single touch run')
    need(t['tap_transport_success'] is True and t['point_admitted'] is True and m['unity_touch_began'] is True and m['unity_touch_ended'] is True and m['began_exact_hit'] is True and m['ended_exact_hit'] is True and m['unity_touch_canceled'] is False, 'touch witness')
    need(m['status'] == 'EXACT_TOUCH_PHASES_NO_OBSERVED_UI_STATE_CHANGE' and m['after_samples'] == len(m['after']) == 6 and m['idle_samples'] == 3 and m['baseline']['selectable'] == 12 and all(x == m['baseline'] for x in m['after']) and m['last_idle'] == m['baseline'] and m['ui_state_changed'] is False, 'menu did not progress')
    need(u['admitted'] is True and u['status'] == 'POINTER_CACHE_UNSUPPORTED_OR_UNAVAILABLE' and u['cache_available'] is False and len(u['states']) == 4 and u['complete_count'] == 1, 'pointer visibility')
    flags = ('cache','drag_target','dragging','eligible','enter_exact','hit_exact','input_override','left','present','press_exact','raw_exact')
    need(all(q == dict(stage=stage, module='OTHER', **{k: False for k in flags}) for stage, q in zip(STAGES, u['states'])), 'OTHER opaque states')
    need(v['admitted'] is True and v['status'] == 'NO_TARGET_RECEIVER_ENTRY_OBSERVED' and v['entries'] == [] and v['target_entries'] == v['other_receiver_entries'] == v['exact_after_end'] == 0, 'receiver absence')
    need(all(q[k] is False for q in (r,s,c,t,m,u,v) for k in ('actual_gpu_draw_verified','pixel_proof','white_mesh_repair_verified')), 'no graphics proof')
    need(all(q['world_entry_verified'] is False for q in (s,c,t,m,u,v)) and all(q['original_menu_handler_executed'] is False for q in (t,m,u,v)) and n['APK_delivered'] is False and n['XAPK'] is False, 'no world or delivery claim')


def main(path):
    a = archive(path)
    validate(a)
    mutations = [('receiver-build-safe.json','exact_receiver_compiler_scope',False), ('native-player-safe.json','exit_code',1), ('scene-watch-safe.json','target_scene_seen',True), ('menu-progression-safe.json','ui_state_changed',True), ('pointer-runtime-safe.json','cache_available',True), ('receiver-runtime-safe.json','target_entries',1), ('runtime-safe.json','pixel_proof',True), ('touch-dispatch-safe.json','dispatch_attempts',2)]
    for member, field, value in mutations:
        b = copy.deepcopy(a)
        b[member][field] = value
        try:
            validate(b)
        except ValueError:
            pass
        else:
            raise ValueError('negative accepted: ' + field)
    print(json.dumps({'status':'PASS','members':len(a),'negative_controls':len(mutations),'compiler_hits':1,'camera_callbacks':2160,'target_scene_seen':False,'module_category':'OTHER','runtime_click_verified':False,'white_mesh_repair_verified':False,'receipt_sha256':hashlib.sha256(json.dumps(a,sort_keys=True,separators=(',',':')).encode()).hexdigest()},sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
