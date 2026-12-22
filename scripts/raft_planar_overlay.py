"""Opt-in scratch ILSpy edit. Never touch installed applications or source binaries."""
from pathlib import Path
import sys
from scripts.raft_planar_stage import digest, OWNER, replace, DEPTH, patch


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
    data = patch(raw.decode('utf-8')).encode()
    if data.count(DEPTH.encode()) != 1 or data.replace(DEPTH.encode(), b'0') != raw:
        raise ValueError('unexpected camera edit')
    replace(path, data)
    try:
        if path.read_bytes() != data:
            raise ValueError('camera verification')
    except BaseException:
        replace(path, raw)
        raise
    print('RAFT_PLANAR_OVERLAY staged 16')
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
    for invalid in (expected, raw+b'\n'):
        owner.write_bytes(invalid)
        try:
            stage(source)
        except ValueError:
            assert owner.read_bytes() == invalid
        else:
            raise AssertionError('changed source accepted')
    assert path.read_bytes() == raw
    print('RAFT_PLANAR_OVERLAY_PASS cases 4 rejections 2')


if __name__ == '__main__':
    if sys.argv[1] == 'apply' and len(sys.argv) == 3:
        stage(Path(sys.argv[2]))
    elif sys.argv[1] == 'test' and len(sys.argv) == 4:
        test(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        raise SystemExit(2)
