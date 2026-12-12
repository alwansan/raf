"""Verify safe B46 normal semantic report, without source assets or GPU execution."""
import copy
import hashlib
import json
import sys
import zipfile
from pathlib import Path

PINS = {
    16637464335: (2201, 'fb309ef0726846744c0502e2884551c78ff7055cec48480f9b1641ce06e89506'),
    16638918254: (3064, '6c687b54411a1e7fd77c7d88ca4477a6d3ec7f38d45dd3539805a762ed17e53a'),
    16641120834: (3579, '15236f96647d864ec33cf40c1a930db32357921cae36df2b10b1085abc0d1ac5'),
    16640918770: (2870, '9bc1d7c35d29cf8119080cbfe00b46dcc122d62d69b6b99bcdeeb32ed495d95e'),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def pairs(rows):
    d = dict(rows)
    need(len(d) == len(rows), 'duplicate JSON key')
    return d


def nonfinite(s):
    raise ValueError('nonfinite JSON constant')


def load(raw):
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)


def read(folder, aid):
    raw = (folder / f'github-actions-artifact-{aid}.zip').read_bytes()
    need((len(raw), hashlib.sha256(raw).hexdigest()) == PINS[aid], 'archive pin')
    with zipfile.ZipFile(__import__('io').BytesIO(raw)) as z:
        info = z.infolist()
        need(len(info) == (3 if aid == 16637464335 else 4), 'member count')
        need(len({i.filename for i in info}) == len(info), 'duplicate member')
        need(all(i.filename == Path(i.filename).name and i.filename.endswith('.json') and 0 < i.file_size <= 16384 for i in info), 'member shape')
        need(z.testzip() is None, 'CRC')
        out = {i.filename: z.read(i) for i in info}
        for v in out.values():
            load(v)
        return out


def validate(n, residual, inline, provider):
    need(n['status'] == 'OBSERVED_B46_NORMAL_SEMANTIC_CENSUS' and n['phase'] == 'complete' and n['prior_exact'] is True, 'report admission')
    need(n['source_population'] == residual['source_usage_counts'] == {'0': 227, '3': 53, '6': 3}, 'source population')
    need(sum(n['source_population'].values()) == provider['source_candidate_count'] == 283, 'source total')
    need(residual['pixel_modes'] == {'exact': 230, 'rgb_and_alpha': 53} and residual['format_usage_importer_pixel_groups']['12|3|1|rgb_and_alpha|dual_exact'] == 53, 'prior raw difference')
    need(n['normal_targets'] == n['dual_source_decoder_exact'] == n['independent_transform_exact'] == 53, 'normal target coverage')
    need(n['raw_modes'] == {'rgb_and_alpha': 53} and n['semantic_states'] == {'exact_semantic_rgba': 53}, 'normal parity')
    need(n['source_consumer_slots'] == 146 and n['semantic_consumer_slots'] == {'exact_semantic_rgba': 146} and n['source_consumer_slots'] <= provider['source_candidate_slots'] == 559, 'consumer scope')
    need(n['source_color_space'] == {'0': 53} and n['importer_settings'] == {'0|3|None|1': 53} and n['sampler_states'] == {'exact': 6 * 53}, 'importer observations')
    need(n['source_capture_batches'] == 1 and n['source_capture_bytes'] == 86159408 < residual['source_capture_bytes'], 'capture scope')
    need(n['transformed_pixel_coordinates'] == 64618496 and n['transformed_rgb_mismatch_pixels'] == n['transformed_alpha_mismatch_pixels'] == 0, 'pixel comparisons')
    need(n['b46_full_pass_from_prior_not_reexecuted'] is True and inline['zero_source_structural_arm']['b46_structural_pass'] is True, 'separate B46 receipt')
    need(n['source_provider_unchanged'] is True and all(n[k] is False for k in ('asset_writes_performed', 'asset_install_performed', 'normal_runtime_sampling_verified', 'device', 'game', 'unity_executed', 'production', 'guard_relaxed', 'white_mesh_repair_verified', 'original_identifiers_exported', 'original_payload_exported', 'XAPK')), 'nonclaims')


def main(folder):
    a = {i: read(folder, i) for i in PINS}
    base = a[16637464335]
    need(all(all(f.get(k) == v for k, v in base.items()) for f in a.values()), 'common member replay')
    raw = a[16640918770]['gt-b46-normal-safe.json']
    n = load(raw)
    r = load(a[16638918254]['gt-b46-residual-safe.json'])
    b = load(a[16641120834]['gt-b46-inline-storage-safe.json'])
    p = load(base['gt-b46-provider-reexport-safe.json'])
    validate(n, r, b, p)
    mutations = [('normal_targets', 52), ('semantic_states', {'exact_semantic_rgba': 52, 'semantic_mismatch': 1}), ('source_consumer_slots', 145), ('transformed_alpha_mismatch_pixels', 1), ('sampler_states', {'exact': 317}), ('normal_runtime_sampling_verified', True), ('asset_writes_performed', True), ('b46_full_pass_from_prior_not_reexecuted', False)]
    for k, v in mutations:
        bad = copy.deepcopy(n)
        bad[k] = v
        try:
            validate(bad, r, b, p)
        except ValueError:
            pass
        else:
            raise ValueError('negative accepted: ' + k)
    print(json.dumps({'status': 'PASS', 'archives': 4, 'json_members': sum(map(len, a.values())), 'common_byte_matches': 9, 'negative_controls': len(mutations), 'report_bytes': len(raw), 'report_sha256': hashlib.sha256(raw).hexdigest(), 'canonical_sha256': hashlib.sha256(json.dumps(n, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
