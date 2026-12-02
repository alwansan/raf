"""Interpret only authenticated BC1/BC3 detail texture mip ranges."""
import argparse
import contextlib
import json
import os
import tempfile
from pathlib import Path
from tools.gt_terrain_detail_inline_snapshot import audit as previous, snapshot as snap
from tools.gt_top_engine_cohort_payload import mip_census as mip
from . import layout

ROOT = Path('clients/GT/sessions/20261202-terrain-source')
PASS = layout.PASS
require = layout.require
manifest_sizes = previous.manifest_sizes
collect = previous.collect
descriptor = previous.descriptor
summarize = previous.summarize


def plan(dep, detail, provider):
    prior = previous.plan(dep, detail, provider)
    receipt = dep.c.pinned_json(ROOT / 'terrain-detail-texture-inline-snapshot-actual-46966245503.json', '871e50d081e89c6054c641cf2df74ed32a2df22a')
    scope = dep.c.pinned_json(ROOT / 'terrain-detail-same-instance-comparison-next-scope.json', '1c8dc628c496112db3782fdf9025e43d1fd33b5d')
    q = receipt['observed']
    require(receipt['run'] == 46966245503 and receipt['conclusion'] == 'success'
            and q['status'] == snap.PASS and q['source_commit'] == detail.PIN
            and q['private_snapshots_observed'] == q['distinct_payload_digest_count'] == 13
            and q['source_inline_payload_bytes_total'] == 1179808 and q['integer_fields_observed'] == 78
            and q['distinct_format_count'] == 1 and q['mip_count_states'] == {'multiple': 6, 'single': 7}
            and q['image_count_states'] == {'single': 13} and q['dimension_states'] == {'positive': 13}
            and q['complete_image_size_relation'] == {'equal_length': 13}
            and q['weighted_snapshot_states'] == {'snapshot_observed': 196}
            and q['stream_providers_admitted'] == 0 and q['source_unchanged'] is True
            and q['texture_payload_verified'] is False and q['all_mip_payload_layout_verified'] is False
            and q['verified_serialized_owners'] == 33 and q['verified_serialized_bytes'] == provider.TOTAL
            and scope['status'] == 'PREPARED_COMBINED_DETAIL_SAME_INSTANCE_COMPARISON_SCOPE_ONLY'
            and scope['source_commit'] == detail.PIN and scope['actual_format_layout_verified'] is False
            and scope['scope'] == {'serialized_owners': 33, 'serialized_bytes': provider.TOTAL,
                                  'split_parts': 3, 'terrain_documents': 33, 'detail_entries': 196,
                                  'detail_field_shapes': 4312, 'texture_candidates': 13,
                                  'weighted_links': 196, 'stream_providers_admitted': 0}
            and mip.FORMATS == {10: (8, b'DXT1'), 12: (16, b'DXT5')})
    return (*prior, q)


def run(source):
    import UnityPy
    from tools.gt_terrain_data_dependencies import audit as dep
    from tools.gt_terrain_detail_scope import audit as detail
    from tools.gt_terrain_detail_texture_provider import audit as provider
    counts, rows, catalog, prior_lists, prior, extra, accepted, storage, accepted_snapshot = plan(dep, detail, provider)
    dep.r.authenticate_manifest(source)
    manifest = manifest_sizes(source)
    owner = provider.OWNER
    pins = {**rows, owner: extra}
    root = dep.scene.safe(source / 'Raft/Raft_Data', True)
    require({p.name for p in root.iterdir()} == set(pins))
    require({p.name for p in (root / owner).iterdir()} == {p['name'] for p in extra['parts']})
    private, observations, records, layouts = {}, {}, {}, {}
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
                    data = obj.read_typetree(check_read=True)
                    state = descriptor(data, manifest)
                    require(state == ('inline_only', None))
                    record = snap.snapshot(data)
                    result[key] = (state, record, layout.observe(data, record, mip.layout))
                except Exception:
                    raise ValueError('source_snapshot_unresolved') from None
            return result
        for name in sorted({k[0] for k in targets}):
            for key, (state, record, chain) in read_owner(name, lambda env: inspect_targets(env, name)).items():
                require(key not in observations and key not in records and key not in layouts)
                observations[key] = state
                records[key] = record
                layouts[key] = chain
        for name, pin in pins.items():
            dep.r.verify_payload(source, {'provider': name, 'pin': pin})
    previous = {**summarize(targets, observations, manifest), 'source_commit': detail.PIN,
                'verified_serialized_owners': 33, 'verified_serialized_bytes': provider.TOTAL,
                'verified_additional_chunks': 3, 'prior_census_reproduced': True,
                'prior_candidate_header_report_reproduced': True, 'source_unchanged': True,
                'stream_providers_admitted': 0}
    require(previous == storage)
    snapshot = {**snap.summarize(targets, records), 'source_commit': detail.PIN,
                'verified_serialized_owners': 33, 'verified_serialized_bytes': provider.TOTAL,
                'verified_additional_chunks': 3, 'prior_census_reproduced': True,
                'prior_candidate_header_report_reproduced': True, 'prior_descriptor_report_reproduced': True,
                'source_unchanged': True, 'stream_providers_admitted': 0}
    require(snapshot == accepted_snapshot)
    return {**layout.summarize(targets, records, layouts), 'source_commit': detail.PIN,
            'verified_serialized_owners': 33, 'verified_serialized_bytes': provider.TOTAL,
            'verified_additional_chunks': 3, 'prior_census_reproduced': True,
            'prior_candidate_header_report_reproduced': True, 'prior_descriptor_report_reproduced': True,
            'prior_snapshot_report_reproduced': True, 'source_unchanged': True,
            'stream_providers_admitted': 0}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    try:
        q = run(args.source)
    except Exception:
        q = {'status': 'INCONCLUSIVE_DETAIL_TEXTURE_MIP_LAYOUT', 'stream_payload_read': False,
             'texture_payload_verified': False, 'actual_export': False, 'production_integration': False, 'XAPK': False}
    args.output.write_text(json.dumps(q, sort_keys=True, indent=2) + '\n')
    print('GT_DETAIL_TEXTURE_MIP_LAYOUT ' + json.dumps(q, sort_keys=True, separators=(',', ':')))
    raise SystemExit(0 if q['status'] == PASS else 2)
