"""Opt-in scratch ILSpy edit. Never touch installed applications or source binaries."""
from pathlib import Path
import sys
import re
from scripts.raft_planar_state import patch_state, FIELDS, executable_only
from scripts.raft_planar_stage import digest, OWNER, replace, DEPTH, patch


def combined(raw):
    text = raw.decode('utf-8')
    owner, = re.finditer(r'\bclass\s+PlanarReflection\b[^;{}]*\{', executable_only(text))
    edited = patch_state(patch(text))
    pos = owner.end()
    if edited[:pos] != text[:pos]:
        raise ValueError('owner prefix drift')
    edited = edited[:pos] + FIELDS + edited[pos:]
    if edited.count(DEPTH) != 1 or edited.count(FIELDS) != 1:
        raise ValueError('camera edit count')
    # All six additions must disappear outside the Android player. Compare
    # the whole resulting file, preserving original line endings and BOM.
    without_depth = edited.replace(DEPTH, '0', 1)
    restored, count = re.subn(r'\n#if UNITY_ANDROID && !UNITY_EDITOR\n(?:(?!\n#).)*\n#endif\n',
                              '', without_depth, flags=re.S)
    if count != 6 or restored.encode() != raw:
        raise ValueError('non-player source drift')
    return edited.encode()


def stage(export):
    owners = list(export.rglob('PlanarReflection.cs'))
    if len(owners) != 1:
        raise ValueError('owner count')
    path = owners[0]
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('linked source')
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    if digest(text.encode()) != OWNER:
        raise ValueError('camera digest')
    data = combined(raw)
    replace(path, data)
    try:
        if path.read_bytes() != data:
            raise ValueError('camera verification')
    except BaseException:
        replace(path, raw)
        raise
    print('RAFT_PLANAR_OVERLAY staged depth 16 state 6')
    return data


def test(export, sandbox):
    from scripts.overlay_ilspy_gameplay import map_sources
    workflow = Path('.github/workflows/raft-unity-editor-android-import.yml').read_text()
    gate = "inputs.build_lane == 'experiment' && !inputs.publish_early_test && contains(github.event.head_commit.message, '[raft-planar-depth]')"
    command = 'python3 -B -m scripts.raft_planar_overlay apply "$RUNNER_TEMP/ilspy-src"'
    assert workflow.count(command) == 1
    assert workflow.split(command)[0].splitlines()[-3].strip() == 'if: $' + '{{ ' + gate + ' }}'
    assert workflow.index(command) < workflow.index('python3 scripts/overlay_ilspy_gameplay.py')
    path, = export.rglob('PlanarReflection.cs')
    raw = path.read_bytes()
    source = sandbox/'ilspy'
    source.mkdir(parents=True)
    owner = source/path.name
    owner.write_bytes(raw)
    for enabled in (False, True):
        expected = stage(source) if enabled else raw
        for linked in (False, True):
            project = sandbox/str(enabled)/str(linked)
            target = project/'Assets/Scripts/Assembly-CSharp/UltimateWater/PlanarReflection.cs'
            target.parent.mkdir(parents=True)
            target.write_text('namespace UltimateWater\n{\n public class PlanarReflection {}\n}\n')
            meta = target.with_suffix('.cs.meta')
            identity = b'fileFormatVersion: 2\nguid: 672b2124d11940109c1516703d586e96\n'
            if linked:
                meta.write_bytes(identity)
            report = map_sources(project, source, True, recover_unqualified_stubs=True,
                                 recover_unlinked_decompiled=True)
            assert report['replacements'] == 1
            assert target.read_bytes() == expected
            assert meta.exists() == linked and (not linked or meta.read_bytes() == identity)
            print('RAFT_PLANAR_OVERLAY case', int(enabled), int(linked), 'ok')
    assert expected.count(b'raftMirrors.Remove(') == 1
    assert expected.count(b'raftMirrors.Clear()') == 1
    assert expected.count(b'raftMirrors.TryGetValue(') == 1
    assert expected.count(b'raftMirrors[waterCamera.CameraComponent]') == 1
    depth_only = patch(raw.decode('utf-8')).encode()
    for invalid in (expected, depth_only, raw+b'\n'):
        owner.write_bytes(invalid)
        try:
            stage(source)
        except ValueError:
            assert owner.read_bytes() == invalid
        else:
            raise AssertionError('changed source accepted')
    assert path.read_bytes() == raw
    owner.write_bytes(raw)
    from unittest.mock import patch as mock
    write_original = replace
    def corrupt(path, data):
        write_original(path, data)
        if data == expected:
            path.write_bytes(data+b' ')
    with mock(__name__+'.replace', side_effect=corrupt):
        try:
            stage(source)
        except ValueError as error:
            assert str(error) == 'camera verification'
        else:
            raise AssertionError('corrupted write accepted')
    assert owner.read_bytes() == raw
    print('RAFT_PLANAR_OVERLAY_PASS cases 4 rejections 3 rollback 1')


if __name__ == '__main__':
    if sys.argv[1] == 'apply' and len(sys.argv) == 3:
        stage(Path(sys.argv[2]))
    elif sys.argv[1] == 'test' and len(sys.argv) == 4:
        test(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        raise SystemExit(2)
