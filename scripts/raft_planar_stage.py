"""Disposable source staging checks. No writes to the original export."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
from scripts.raft_planar_depth_trial import PIN, DEPTH, patch

OWNER = '8a8df0f074bf9cb63c4bc9abb11fbba5f29e748279fa88511013f2b114c4e63d'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        stream.write(data)
    try:
        tmp.chmod(path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def stage(project, original, check):
    candidates = [p for p in (project/'Assets').rglob('PlanarReflection.cs')
                  if 'Assembly-CSharp' in p.parts]
    if len(candidates) != 1:
        raise ValueError('owner count')
    path = candidates[0]
    meta = path.with_suffix('.cs.meta')
    if any(p.is_symlink() for p in (path, meta, *path.parents)):
        raise ValueError('link')
    identity = meta.read_bytes()
    raw = path.read_bytes()
    if not identity or raw != original:
        raise ValueError('source or metadata drift')
    text = raw.decode('utf-8')
    modified = patch(text)
    if modified.count(DEPTH) != 1 or modified.replace(DEPTH, '0') != text:
        raise ValueError('unexpected changes')
    data = modified.encode('utf-8')
    replace(path, data)
    try:
        check(path)
        if path.read_bytes() != data or meta.read_bytes() != identity:
            raise ValueError('verification')
    except BaseException:
        replace(path, raw)
        raise
    return path


def test(dll, owner, export, sandbox):
    if digest(dll.read_bytes()) != PIN or digest(owner.read_bytes().decode('utf-8-sig').encode()) != OWNER:
        raise ValueError('source pin')
    originals = list(export.rglob('PlanarReflection.cs'))
    print('RAFT_PLANAR_STAGE owners', len(originals), flush=True)
    original, = originals
    raw = original.read_bytes()
    print('RAFT_PLANAR_STAGE export', digest(raw), flush=True)
    target = sandbox/'Assets/Scripts/Assembly-CSharp/UltimateWater/PlanarReflection.cs'
    target.parent.mkdir(parents=True)
    target.write_bytes(raw)
    meta = target.with_suffix('.cs.meta')
    identity = b'fileFormatVersion: 2\nguid: 672b2124d11940109c1516703d586e96\n'
    meta.write_bytes(identity)

    def reject(path):
        if DEPTH not in path.read_text():
            raise ValueError('not staged')
        raise RuntimeError('injected post-write rejection')

    try:
        stage(sandbox, raw, reject)
    except RuntimeError as exc:
        assert str(exc) == 'injected post-write rejection'
    else:
        raise AssertionError('rollback skipped')
    assert target.read_bytes() == raw and meta.read_bytes() == identity
    print('RAFT_PLANAR_STAGE rollback ok', flush=True)

    def blocked():
        before = target.read_bytes()
        try:
            stage(sandbox, raw, lambda _: None)
        except ValueError:
            assert target.read_bytes() == before
            return
        raise AssertionError('unsafe input accepted')

    target.write_bytes(raw + b'\n')
    blocked()
    target.write_bytes(raw)
    duplicate = target.parent/'Other'/target.name
    duplicate.parent.mkdir()
    duplicate.write_bytes(raw)
    blocked()
    duplicate.unlink()
    meta.write_bytes(b'')
    blocked()
    meta.write_bytes(identity)
    result = stage(sandbox, raw, lambda _: None)
    blocked()
    assert result.read_bytes().replace(DEPTH.encode(), b'0', 1) == raw
    assert meta.read_bytes() == identity and original.read_bytes() == raw
    print('RAFT_PLANAR_STAGE_PASS controls 4 rollback 1 metadata unchanged')


if __name__ == '__main__':
    test(*map(Path, sys.argv[1:]))
