"""Bounded detail texture storage descriptor observation; no stream reads."""
import argparse
import contextlib
import csv
import json
import os
import re
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path('clients/GT/sessions/20261202-terrain-source')
PASS = 'OBSERVED_SCOPED_DETAIL_TEXTURE_STORAGE_DESCRIPTORS'
MAX_BYTES = 64 * 1024**2
NAME = re.compile(r'(?:sharedassets(?:[0-9]|[1-3][0-9])\.assets|resources\.assets|globalgamemanagers\.assets)\.resS|(?:sharedassets(?:[0-9]|[1-3][0-9])|resources)\.resource')
BOUNDED = 'stream_extent_within_manifest_not_staged'
STATES = frozenset(('tree_shape_unknown', 'inline_field_absent', 'inline_shape_unknown',
                    'inline_budget_exceeded', 'inline_only', 'stream_descriptor_absent_or_unknown',
                    'stream_field_type_unknown', 'empty_inline_and_stream', 'mixed_inline_and_stream',
                    'stream_extent_or_path_invalid', 'stream_path_shape_unknown',
                    'stream_provider_outside_fixed_scope', 'stream_provider_manifest_missing',
                    'stream_extent_outside_manifest', BOUNDED, 'strict_reader_unresolved'))


def require(ok):
    if not ok:
        raise ValueError('detail_descriptor_contract')


def descriptor(data, manifest):
    if not isinstance(data, dict):
        return 'tree_shape_unknown', None
    if 'image data' not in data:
        return 'inline_field_absent', None
    inline = data['image data']
    if not isinstance(inline, (bytes, bytearray, memoryview, list, tuple)):
        return 'inline_shape_unknown', None
    if len(inline) > MAX_BYTES:
        return 'inline_budget_exceeded', None
    s = data.get('m_StreamData')
    if not isinstance(s, dict):
        return 'stream_descriptor_absent_or_unknown', None
    path, offset, size = (s.get(k) for k in ('path', 'offset', 'size'))
    if type(path) is not str or type(offset) is not int or type(size) is not int:
        return 'stream_field_type_unknown', None
    if not path and offset == size == 0:
        return ('inline_only' if len(inline) else 'empty_inline_and_stream'), None
    if len(inline):
        return 'mixed_inline_and_stream', None
    if not path or offset < 0 or not 0 < size <= MAX_BYTES or len(path) > 4096 or any(ord(ch) < 32 or ord(ch) == 127 for ch in path):
        return 'stream_extent_or_path_invalid', None
    parts = path.replace(chr(92), '/').split('/')
    if not all(p and p not in ('.', '..') for p in parts) or (len(parts) != 1 and parts[0] != 'archive:'):
        return 'stream_path_shape_unknown', None
    name = parts[-1]
    if not NAME.fullmatch(name):
        return 'stream_provider_outside_fixed_scope', None
    if name not in manifest:
        return 'stream_provider_manifest_missing', None
    if offset + size > manifest[name]:
        return 'stream_extent_outside_manifest', None
    return BOUNDED, name


def manifest_sizes(source):
    result = {}
    with (source / 'RAFT_FILE_MANIFEST.tsv').open(newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        require(reader.fieldnames == ['kind', 'bytes', 'sha256', 'mode', 'relative_path_under_Raft'])
        for row in reader:
            rel = row['relative_path_under_Raft']
            if not rel.startswith('Raft_Data/'):
                continue
            name = rel[len('Raft_Data/'):]
            if not NAME.fullmatch(name):
                continue
            require(name not in result and row['kind'] in ('plain', 'split')
                    and re.fullmatch(r'[1-9][0-9]*', row['bytes'])
                    and re.fullmatch(r'[0-9a-f]{64}', row['sha256']))
            result[name] = int(row['bytes'])
    return result


def collect(private, owner, headers, native_id, table):
    targets = Counter()
    for row in private.values():
        for _, pointers, _ in row['entries']:
            require(pointers['prototype'] == ('exact_null', None))
            state, target = pointers['prototypeTexture']
            require(state in ('local_candidate', 'external_candidate') and isinstance(target, tuple)
                    and len(target) == 2 and type(target[1]) is int and target[1] != 0)
            targets[target] += 1
    require(len(targets) == 13 and sum(targets.values()) == 196)
    for (name, ident), weight in targets.items():
        require(type(weight) is int and weight > 0)
        if name == owner:
            require(ident in table and native_id(table[ident], ident, ('Texture2D', 28)))
        else:
            require(name in headers and ident in headers[name])
    require(sum(v for (k, _), v in targets.items() if k == owner) == 15
            and sum(k == owner for k, _ in targets) == 3)
    return targets


def summarize(targets, observations, manifest):
    require(len(targets) == 13 and sum(targets.values()) == 196 and set(targets) == set(observations))
    states, weighted, providers, provider_links = Counter(), Counter(), Counter(), Counter()
    for target, (state, name) in observations.items():
        n = targets[target]
        require(state in STATES and type(n) is int and n > 0)
        if state == BOUNDED:
            require(type(name) is str and NAME.fullmatch(name) and name in manifest)
            providers[name] += 1
            provider_links[name] += n
        else:
            require(name is None)
        states[state] += 1
        weighted[state] += n
    require(sum(states.values()) == 13 and sum(weighted.values()) == 196
            and sum(providers.values()) == states[BOUNDED] and sum(provider_links.values()) == weighted[BOUNDED])
    decoded = 13 - states['strict_reader_unresolved']
    return {'status': PASS if decoded == 13 else 'PARTIAL_DETAIL_TEXTURE_STORAGE_DESCRIPTORS',
            'distinct_texture_candidates': 13, 'weighted_texture_links': 196, 'strict_decoded': decoded,
            'unique_target_states': dict(states), 'weighted_link_states': dict(weighted),
            'manifest_stream_candidate_target_counts': dict(providers),
            'manifest_stream_candidate_link_counts': dict(provider_links),
            'stream_payload_read': False, 'texture_payload_verified': False,
            'detail_payload_verified': False, 'external_provider_identity_independently_proven': False,
            'full_dependency_closure_proven': False, 'actual_export': False,
            'Unity_import_verified': False, 'device': False, 'production_integration': False, 'XAPK': False}


def plan(dep, detail, provider):
    counts, rows, catalog, prior_lists, prior, extra = provider.plan(dep, detail)
    receipt = dep.c.pinned_json(ROOT / 'terrain-detail-texture-provider-actual-46956801616.json', 'd583e74cd06c2a3260192f5d62c5f9df4c3a6909')
    scope = dep.c.pinned_json(ROOT / 'terrain-detail-texture-descriptor-next-scope.json', 'a8f4896b3f1491125def75283f5f2453cc4c974c')
    q = receipt['observed']
    require(receipt['run'] == 46956801616 and receipt['conclusion'] == 'success'
            and q['status'] == provider.PASS and q['source_commit'] == detail.PIN
            and q['all_13_basename_candidate_headers_matched'] is True and q['prior_census_reproduced'] is True
            and q['additional_typed_links'] == 15 and q['additional_typed_targets'] == 3
            and q['verified_serialized_owners'] == 33 and q['verified_serialized_bytes'] == provider.TOTAL
            and q['verified_additional_chunks'] == 3 and q['source_unchanged'] is True
            and q['external_provider_identity_independently_proven'] is False and q['texture_payload_verified'] is False
            and scope['status'] == 'PREPARED_DETAIL_TEXTURE_DESCRIPTOR_SCOPE_METADATA_ONLY'
            and scope['source_commit'] == detail.PIN and scope['actual_descriptor_read'] is False
            and scope['scope'] == {'serialized_owners': 33, 'serialized_bytes': provider.TOTAL,
                                  'additional_split_parts': 3, 'distinct_texture_candidates': 13,
                                  'weighted_links': 196, 'streams_admitted': 0})
    return counts, rows, catalog, prior_lists, prior, extra, q


def run(source):
    import UnityPy
    from tools.gt_terrain_data_dependencies import audit as dep
    from tools.gt_terrain_detail_scope import audit as detail
    from tools.gt_terrain_detail_texture_provider import audit as provider
    counts, rows, catalog, prior_lists, prior, extra, accepted = plan(dep, detail, provider)
    dep.r.authenticate_manifest(source)
    manifest = manifest_sizes(source)
    owner = provider.OWNER
    pins = {**rows, owner: extra}
    root = dep.scene.safe(source / 'Raft/Raft_Data', True)
    require({p.name for p in root.iterdir()} == set(pins))
    require({p.name for p in (root / owner).iterdir()} == {p['name'] for p in extra['parts']})
    private, observations = {}, {}
    with tempfile.TemporaryDirectory(prefix='gt-detail-descriptor-') as td, open(os.devnull, 'w') as quiet:
        def read_owner(name, reader):
            pin = pins[name]
            dep.r.verify_payload(source, {'provider': name, 'pin': pin})
            with tempfile.TemporaryDirectory(dir=td) as sub:
                dest = Path(sub)
                result = dep.stage(source, dest, {'Raft_Data/' + name: (pin['bytes'], pin['sha256'])})
                require(result['verified_bytes'] == pin['bytes'] and len(result['owners']) == 1 and not result['lfs_used'])
                path = dest / 'Raft_Data' / name
                dep.safe(path)
                require(dep.fingerprint(path) == (pin['bytes'], pin['sha256']))
                with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                    env = UnityPy.load(str(path))
                    require(env.file.unity_version == detail.VERSION and isinstance(env.file.objects, dict)
                            and len(env.file.objects) <= dep.scene.MAX_OBJECTS)
                    result = reader(env)
                    del env
                require(dep.fingerprint(path) == (pin['bytes'], pin['sha256']))
            dep.r.verify_payload(source, {'provider': name, 'pin': pin})
            return result

        for name in rows:
            private[name] = read_owner(name, lambda env: detail.inspect(env, name, catalog, dep))
            require(private[name]['terrain_count'] == counts[name] and private[name]['lists'] == prior_lists[name])
        require(detail.summarize(private, counts, prior_lists, catalog) == prior)
        headers = {k: v['headers'][('Texture2D', 28)] for k, v in private.items()}
        def extra_targets(env):
            links = provider.pending_targets(private)
            report = provider.header_report(links, env.file.objects, dep.prior.native_id)
            require(all(accepted[k] == v for k, v in report.items()))
            return collect(private, owner, headers, dep.prior.native_id, env.file.objects)
        targets = read_owner(owner, extra_targets)
        del private, headers
        def inspect_targets(env, name):
            result = {}
            for key in targets:
                if key[0] != name:
                    continue
                obj = env.file.objects.get(key[1])
                require(obj is not None and dep.prior.native_id(obj, key[1], ('Texture2D', 28)))
                try:
                    result[key] = descriptor(obj.read_typetree(check_read=True), manifest)
                except Exception:
                    result[key] = ('strict_reader_unresolved', None)
            return result
        for name in sorted({k[0] for k in targets}):
            observations.update(read_owner(name, lambda env: inspect_targets(env, name)))
        for name, pin in pins.items():
            dep.r.verify_payload(source, {'provider': name, 'pin': pin})
    return {**summarize(targets, observations, manifest), 'source_commit': detail.PIN,
            'verified_serialized_owners': 33, 'verified_serialized_bytes': provider.TOTAL,
            'verified_additional_chunks': 3, 'prior_census_reproduced': True,
            'prior_candidate_header_report_reproduced': True, 'source_unchanged': True,
            'stream_providers_admitted': 0}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    try:
        q = run(args.source)
    except Exception:
        q = {'status': 'INCONCLUSIVE_DETAIL_TEXTURE_STORAGE_DESCRIPTORS', 'stream_payload_read': False,
             'texture_payload_verified': False, 'actual_export': False, 'production_integration': False, 'XAPK': False}
    args.output.write_text(json.dumps(q, sort_keys=True, indent=2) + '\n')
    print('GT_DETAIL_TEXTURE_DESCRIPTORS ' + json.dumps(q, sort_keys=True, separators=(',', ':')))
    raise SystemExit(0 if q['status'] == PASS else 2)
