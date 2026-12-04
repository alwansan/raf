#!/usr/bin/env python3
"""Authored lab: bounded, redacted window-focus snapshot classification."""
import argparse
import json
import re
from pathlib import Path

PKG = 'org.raft.qa.wm01native'
TARGET = re.compile(r'(?<![A-Za-z0-9_.])' + re.escape(PKG) + r'/(?:(?:com\.unity3d\.player\.)?UnityPlayerActivity|\.UnityPlayerActivity)(?![A-Za-z0-9_.$])')
FOCUS = re.compile(r'^[ \t]*mCurrentFocus[ \t]*[:=][ \t]*([^\r\n]*)\r?$', re.M)
RESUMED = re.compile(r'^[ \t]*(?:topResumedActivity|mResumedActivity|ResumedActivity)[ \t]*[:=][ \t]*([^\r\n]*)\r?$', re.M)


def state(text, pattern):
    rows = pattern.findall(text)
    if not rows:
        return 'missing'
    kinds = set()
    for row in rows:
        row = row.strip()
        if row.lower() in ('null', 'none'):
            kinds.add('null')
        elif TARGET.search(row):
            kinds.add('target')
        elif re.search(r'\b(?:Window|ActivityRecord)\{[^}]+\}', row):
            kinds.add('other_or_unknown')
        else:
            kinds.add('unparsed')
    return next(iter(kinds)) if len(kinds) == 1 else 'mixed'


def classify(samples):
    if not isinstance(samples, list) or len(samples) > 128:
        raise ValueError('invalid sample count')
    counts = {k: 0 for k in ('target', 'null', 'missing', 'other_or_unknown', 'unparsed', 'mixed', 'capture_failed')}
    pairs = 0
    last = -1
    for s in samples:
        seq = s['sequence']
        if type(seq) is not int or seq <= last:
            raise ValueError('invalid sample order')
        last = seq
        for k in ('activity', 'window'):
            if not isinstance(s[k]['text'], str) or len(s[k]['text']) > 1024 * 1024 or type(s[k]['exit']) is not int:
                raise ValueError('invalid snapshot')
        w = state(s['window']['text'], FOCUS) if s['window']['exit'] == 0 else 'capture_failed'
        a = state(s['activity']['text'], RESUMED) if s['activity']['exit'] == 0 else 'capture_failed'
        counts[w] += 1
        pairs += int(a == w == 'target')
    return {'samples': len(samples), 'window_focus_counts': counts, 'same_sequence_resumed_and_focused': pairs, 'simultaneous_proof': False, 'rendered_frame_proven': False}


def self_test():
    t = PKG + '/com.unity3d.player.UnityPlayerActivity'
    w = 'mCurrentFocus=Window{42 u0 ' + t + '}'
    a = 'topResumedActivity=ActivityRecord{42 u0 ' + t + '}'
    def sample(i, activity='', window='', ae=0, we=0):
        return {'sequence': i, 'activity': {'text': activity, 'exit': ae}, 'window': {'text': window, 'exit': we}}
    assert classify([sample(1, a, w)])['same_sequence_resumed_and_focused'] == 1
    assert classify([sample(1, a, ''), sample(2, '', w)])['same_sequence_resumed_and_focused'] == 0
    assert classify([sample(1, a, 'mCurrentFocus=null')])['window_focus_counts']['null'] == 1
    assert classify([sample(1, a, w.replace(PKG + '/', PKG + '.other/'))])['window_focus_counts']['other_or_unknown'] == 1
    assert classify([sample(1, a, w, we=124)])['window_focus_counts']['capture_failed'] == 1
    assert classify([sample(1, a, w + '\nmCurrentFocus=null')])['window_focus_counts']['mixed'] == 1
    assert classify([sample(1, a, 'mCurrentFocus=unexpected')])['window_focus_counts']['unparsed'] == 1
    assert classify([sample(1, a, '')])['window_focus_counts']['missing'] == 1
    assert classify([sample(1, a, 'mCurrentFocus=\n' + w)])['window_focus_counts']['mixed'] == 1
    assert not classify([sample(1, a, w)])['rendered_frame_proven']
    try:
        classify([sample(1), sample(1)])
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate sequence admitted')
    print('PASS: 11 authored focus controls; no actual guest data')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('private_json', nargs='?', type=Path)
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test and a.private_json is None:
        self_test()
    elif a.private_json is not None and not a.self_test:
        if a.private_json.stat().st_size > 16 * 1024 * 1024:
            raise ValueError('input too large')
        print(json.dumps(classify(json.loads(a.private_json.read_bytes())), sort_keys=True))
    else:
        p.error('choose private_json or --self-test')


if __name__ == '__main__':
    main()
