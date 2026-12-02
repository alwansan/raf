"""Recover the authenticated PostFX histogram kernel and its Resources identity."""
import argparse
import hashlib
from pathlib import Path
import re
from scripts.restore_postfx_shaders import download, PREFIX, INCLUDES
from scripts.restore_tmp_shaders import rewrite_includes, _require_safe_vendor_asset_path

PIN = '6ae7e4dde5a2c01ea982d6b780dd4951c9cd22b6'
GUID = re.compile(r'^guid: ([a-f0-9]{32})$', re.M)


def verified_source(raw):
    if len(raw) != 2516 or hashlib.sha1(b'blob 2516\0' + raw).hexdigest() != PIN:
        raise ValueError('EyeHistogram vendor blob fingerprint mismatch')
    text = raw.decode('utf-8-sig')
    if re.findall(r'^#pragma kernel (\w+)', text, re.M) != ['KEyeHistogram', 'KEyeHistogramClear']:
        raise ValueError('Histogram kernel contract changed')
    return text


def _require_unlinked_path(path):
    # Check the lexical route before resolving it; resolve() alone hides links.
    if any(candidate.is_symlink() for candidate in (path, *path.parents)):
        raise ValueError('Unsafe symlinked histogram project or backup path')


def restore(project, backup, raw):
    project, backup = Path(project).absolute(), Path(backup).absolute()
    _require_unlinked_path(project)
    _require_unlinked_path(backup)
    project, backup = project.resolve(), backup.resolve()
    if backup == project or project in backup.parents:
        raise ValueError('Backup must be outside imported project')
    source = verified_source(raw)
    assets = project/'Assets'
    _require_safe_vendor_asset_path(assets, assets)
    targets = list(assets.rglob('EyeHistogram.asset'))
    if len(targets) != 1:
        raise ValueError('Expected exactly one original EyeHistogram compute asset')
    old = targets[0]
    meta = Path(str(old)+'.meta')
    if old.is_symlink() or meta.is_symlink() or not old.is_file() or not meta.is_file():
        raise ValueError('Original compute asset and meta must be regular files')
    _require_safe_vendor_asset_path(assets, old)
    _require_safe_vendor_asset_path(assets, meta)
    original, original_meta = old.read_bytes(), meta.read_bytes()
    text = original.decode().replace('\r\n', '\n').replace('\r', '\n')
    if not re.search(r'^--- !u!72 &7200000\s*$', text, re.M) or not re.search(r'^  m_Name: EyeHistogram\s*$', text, re.M):
        raise ValueError('Unexpected original ComputeShader identity/fileID')
    match = GUID.search(original_meta.decode().replace('\r\n', '\n').replace('\r', '\n'))
    if not match:
        raise ValueError('Missing original compute GUID')
    includes = {}
    for name in ('Common.cginc', 'EyeAdaptation.cginc'):
        p = project/INCLUDES/name
        _require_safe_vendor_asset_path(assets, p)
        if not p.is_file():
            raise ValueError('Restore authenticated PostFX includes first')
        includes[name] = p.read_text()
    if not all(re.search(r'^#define\s+'+key+r'\s+'+value+r'\s*$', includes['EyeAdaptation.cginc'], re.M)
               for key, value in [('HISTOGRAM_BINS','64'), ('HISTOGRAM_THREAD_X','16'), ('HISTOGRAM_THREAD_Y','16')]):
        raise ValueError('Original CSharp histogram dimensions do not match vendor include')
    output = project/'Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute'
    output_meta = Path(str(output)+'.meta')
    _require_safe_vendor_asset_path(assets, output)
    _require_safe_vendor_asset_path(assets, output_meta)
    resource_conflicts = [p for p in assets.rglob('EyeHistogram.*')
                          if p.suffix != '.meta' and '/Resources/Shaders/' in p.as_posix() and p != old]
    if output.exists() or output_meta.exists() or resource_conflicts:
        raise ValueError('Conflicting histogram Resources identity')
    destination = backup/old.relative_to(project)
    saved_meta = Path(str(destination)+'.meta')
    _require_unlinked_path(destination)
    _require_unlinked_path(saved_meta)
    if destination.exists() or saved_meta.exists():
        raise ValueError('Refusing to overwrite original backup')
    # Preserve the complete original serialized object and importer sidecar.
    # Prepare all replacement bytes before mutation. Use exclusive opens so
    # rollback does not remove an unrelated file that appeared after preflight.
    program = rewrite_includes(source, includes, INCLUDES).encode('utf-8')
    importer = ('fileFormatVersion: 2\nguid: '+match[1]+'\nComputeShaderImporter:\n  externalObjects: {}\n  currentAPIMask: 4\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n').encode('utf-8')
    saved = []
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        for target, payload in ((destination, original), (saved_meta, original_meta)):
            _require_unlinked_path(target)
            with target.open('xb') as stream:
                saved.append(target)
                stream.write(payload)
        if destination.read_bytes() != original or saved_meta.read_bytes() != original_meta:
            raise OSError('Histogram backup byte verification failed')
    except BaseException:
        for target in reversed(saved):
            target.unlink(missing_ok=True)
        raise
    created = []
    removed = []
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        for target, payload in ((output, program), (output_meta, importer)):
            _require_safe_vendor_asset_path(assets, target)
            with target.open('xb') as stream:
                created.append(target)
                stream.write(payload)
        if output.read_bytes() != program or output_meta.read_bytes() != importer:
            raise OSError('Histogram output byte verification failed')
        if old.read_bytes() != original or meta.read_bytes() != original_meta:
            raise ValueError('Original histogram changed during migration')
        # Both complete backups and both new files must exist before deletion.
        old.unlink()
        removed.append((old, destination))
        meta.unlink()
        removed.append((meta, saved_meta))
    except BaseException:
        # Restore only originals removed by this transaction. Keep unrelated
        # pre-existing/late-arriving output files and the verified backups.
        for target, stored in removed:
            if not target.exists():
                with target.open('xb') as stream:
                    stream.write(stored.read_bytes())
        for target in reversed(created):
            target.unlink(missing_ok=True)
        raise
    print('RAFT_POSTFX_COMPUTE_RESTORED kernels=2 originalGUIDPreserved=true mainFileID=7200000 resource=Shaders/EyeHistogram deviceVerified=false')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path)
    parser.add_argument('--backup', type=Path)
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    raw = download(PREFIX+'EyeHistogram.compute')
    verified_source(raw)
    if args.verify_only:
        print('RAFT_OFFICIAL_HISTOGRAM_SOURCE gitBlobHashVerified=true kernels=2')
        return
    if not args.project or not args.backup:
        raise ValueError('Project and external backup required')
    restore(args.project, args.backup, raw)


if __name__ == '__main__':
    main()
