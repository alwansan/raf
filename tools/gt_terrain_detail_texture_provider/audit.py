"""Resolve the remaining bounded detail texture header candidates, not payloads."""
import argparse
import contextlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path('clients/GT/sessions/20261202-terrain-source')
OWNER = 'resources.assets'
EXTRA_BYTES = 111533516
TOTAL = 344782252
PASS = 'PASS_SCOPED_DETAIL_TEXTURE_CANDIDATE_HEADERS'
PARTIAL = 'PARTIAL_SCOPED_DETAIL_TEXTURE_CANDIDATE_HEADERS'


def require(ok):
    if not ok:
        raise ValueError('detail_provider_contract')


def pending_targets(private):
    links = Counter()
    count = 0
    require(len(private) == 32 and OWNER not in private)
    for row in private.values():
        for _, pointers, _ in row['entries']:
            require(pointers['prototype'] == ('exact_null', None))
            state, target = pointers['prototypeTexture']
            require(state in ('local_candidate', 'external_candidate') and isinstance(target, tuple)
                    and len(target) == 2 and type(target[1]) is int and target[1] != 0
                    and -(2**63) <= target[1] < 2**63)
            count += 1
            if target[0] not in private:
                require(state == 'external_candidate' and target[0] == OWNER)
                links[target[1]] += 1
    require(count == 196 and sum(links.values()) == 15 and len(links) == 3)
    return links


def header_report(links, table, native_id):
    require(len(links) == 3 and sum(links.values()) == 15 and all(type(k) is int and k != 0 and type(v) is int and v > 0 for k, v in links.items()))
    states, link_states = Counter(), Counter()
    for ident, count in links.items():
        obj = table.get(ident)
        if obj is None:
            state = 'target_missing'
        elif native_id(obj, ident, ('Texture2D', 28)):
            state = 'typed_header_candidate_match'
        else:
            state = 'target_class_or_identity_unproven'
        states[state] += 1
        link_states[state] += count
    ok = states == {'typed_header_candidate_match': 3} and link_states == {'typed_header_candidate_match': 15}
    return {'status': PASS if ok else PARTIAL, 'additional_candidate_targets': 3,
            'additional_candidate_links': 15, 'target_states': dict(states), 'link_states': dict(link_states),
            'additional_typed_targets': states['typed_header_candidate_match'],
            'additional_typed_links': link_states['typed_header_candidate_match'],
            'all_13_basename_candidate_headers_matched': ok,
            'external_provider_identity_independently_proven': False,
            'full_dependency_closure_proven': False, 'texture_payload_verified': False,
            'detail_payload_verified': False, 'actual_export': False, 'production_integration': False,
            'Unity_import_verified': False, 'device': False, 'XAPK': False}


def plan(dep, detail):
    counts, rows, catalog, prior_lists = detail.plan(dep)
    actual = dep.c.pinned_json(ROOT / 'terrain-detail-source-scope-actual-46953079273.json', 'e0f50156ac2f94fea2f14a1771d52019d45f04c0')
    scope = dep.c.pinned_json(ROOT / 'terrain-detail-texture-provider-next-scope.json', 'c21c8add3012986c0dfac4fc83b5d7d0fb6afa5d')
    prior = actual['observed']
    extra = catalog[OWNER]
    require(actual['run'] == 46953079273 and actual['conclusion'] == 'success'
            and prior['status'] == detail.PASS and prior['source_commit'] == detail.PIN
            and prior['detail_entries_observed'] == 196 and prior['source_unchanged'] is True
            and prior['pointer_states'] == {'prototype': {'exact_null': 196}, 'prototypeTexture': {'catalog_basename_candidate_outside_admitted_owners': 15, 'external_basename_candidate_typed_header': 171, 'local_typed_header': 10}}
            and prior['distinct_candidate_targets'] == {'prototype': 0, 'prototypeTexture': 13}
            and prior['distinct_candidate_typed_targets'] == {'prototype': 0, 'prototypeTexture': 10}
            and prior['outside_scope_catalog_owner_counts'] == {'prototype': {}, 'prototypeTexture': {OWNER: 15}}
            and prior['detail_payload_verified'] is False and prior['actual_export'] is False
            and scope['status'] == 'PREPARED_SINGLE_DETAIL_TEXTURE_PROVIDER_METADATA_SCOPE_ONLY'
            and scope['source_commit'] == detail.PIN and scope['candidate_owner'] == OWNER
            and scope['provider_pin'] == extra and scope['actual_additional_provider_read'] is False
            and len(rows) == 32 and OWNER not in rows and extra['kind'] == 'split'
            and extra['bytes'] == EXTRA_BYTES and len(extra['parts']) == 3
            and scope['exact_new_sparse_paths'] == ['/Raft/Raft_Data/' + OWNER + '/' + p['name'] for p in extra['parts']]
            and sum(v['bytes'] for v in rows.values()) + extra['bytes'] == TOTAL)
    return counts, rows, catalog, prior_lists, prior, extra


def run(source):
    import UnityPy
    from tools.gt_terrain_data_dependencies import audit as dep
    from tools.gt_terrain_detail_scope import audit as detail
    counts, rows, catalog, prior_lists, prior, extra = plan(dep, detail)
    dep.r.authenticate_manifest(source)
    root = dep.scene.safe(source / 'Raft/Raft_Data', True)
    require({p.name for p in root.iterdir()} == set(rows) | {OWNER})
    require({p.name for p in (root / OWNER).iterdir()} == {p['name'] for p in extra['parts']})
    private = {}
    with tempfile.TemporaryDirectory(prefix='gt-detail-provider-') as td, open(os.devnull, 'w') as quiet:
        def read_owner(owner, pin, reader):
            dep.r.verify_payload(source, {'provider': owner, 'pin': pin})
            with tempfile.TemporaryDirectory(dir=td) as sub:
                dest = Path(sub)
                result = dep.stage(source, dest, {'Raft_Data/' + owner: (pin['bytes'], pin['sha256'])})
                require(result['verified_bytes'] == pin['bytes'] and len(result['owners']) == 1 and not result['lfs_used'])
                path = dest / 'Raft_Data' / owner
                dep.safe(path)
                require(dep.fingerprint(path) == (pin['bytes'], pin['sha256']))
                with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                    env = UnityPy.load(str(path))
                    result = reader(env)
                    del env
                require(dep.fingerprint(path) == (pin['bytes'], pin['sha256']))
            dep.r.verify_payload(source, {'provider': owner, 'pin': pin})
            return result

        # Rehydrate private reference identities from the exact prior read scope.
        for owner, pin in rows.items():
            private[owner] = read_owner(owner, pin, lambda env: detail.inspect(env, owner, catalog, dep))
            require(private[owner]['terrain_count'] == counts[owner] and private[owner]['lists'] == prior_lists[owner])
        require(detail.summarize(private, counts, prior_lists, catalog) == prior)
        links = pending_targets(private)
        del private

        def inspect_extra(env):
            table = env.file.objects
            require(isinstance(table, dict) and len(table) <= dep.scene.MAX_OBJECTS and env.file.unity_version == detail.VERSION)
            return header_report(links, table, dep.prior.native_id)

        q = read_owner(OWNER, extra, inspect_extra)
        for owner, pin in {**rows, OWNER: extra}.items():
            dep.r.verify_payload(source, {'provider': owner, 'pin': pin})
    return {**q, 'source_commit': detail.PIN, 'unity_version': detail.VERSION,
            'prior_census_reproduced': True, 'verified_serialized_owners': 33,
            'verified_serialized_bytes': TOTAL, 'verified_additional_chunks': 3,
            'verified_additional_provider_bytes': EXTRA_BYTES, 'source_unchanged': True,
            'stream_providers_admitted': 0}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    try:
        q = run(args.source)
    except Exception:
        q = {'status': 'INCONCLUSIVE_DETAIL_TEXTURE_PROVIDER', 'actual_export': False,
             'production_integration': False, 'detail_payload_verified': False, 'XAPK': False}
    args.output.write_text(json.dumps(q, sort_keys=True, indent=2) + '\n')
    print('GT_DETAIL_TEXTURE_PROVIDER ' + json.dumps(q, sort_keys=True, separators=(',', ':')))
    raise SystemExit(0 if q['status'] == PASS else 2)
