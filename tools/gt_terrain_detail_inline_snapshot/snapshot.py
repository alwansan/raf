"""Private source texture snapshots; aggregate observations only."""
import hashlib
from collections import Counter

MAX_BYTES = 64 * 1024**2
FIELDS = ('m_Width', 'm_Height', 'm_TextureFormat', 'm_MipCount', 'm_CompleteImageSize', 'm_ImageCount')
PASS = 'OBSERVED_SCOPED_DETAIL_TEXTURE_SOURCE_SNAPSHOTS'


def require(ok):
    if not ok:
        raise ValueError('detail_snapshot_contract')


def snapshot(data):
    require(isinstance(data, dict))
    value = data.get('image data')
    if isinstance(value, memoryview):
        require(value.itemsize == 1 and value.ndim == 1 and value.c_contiguous and value.format in ('B', 'b', 'c'))
        require(0 < value.nbytes <= MAX_BYTES)
    elif type(value) in (bytes, bytearray):
        require(0 < len(value) <= MAX_BYTES)
    else:
        require(type(value) in (list, tuple) and 0 < len(value) <= MAX_BYTES
                and all(type(v) is int and 0 <= v <= 255 for v in value))
    payload = bytes(value)
    require(0 < len(payload) <= MAX_BYTES)
    fields = {k: data[k] for k in FIELDS if k in data}
    require(set(fields) == set(FIELDS) and all(type(v) is int for v in fields.values()))
    # Retain values and digest only in private memory. Do not assume a format
    # enum, block dimensions, complete-image-size semantics or mip layout.
    return len(payload), hashlib.sha256(payload).digest(), fields


def summarize(targets, records):
    require(len(targets) == 13 and set(targets) == set(records)
            and sum(targets.values()) == 196 and all(type(w) is int and w > 0 for w in targets.values()))
    lengths, mips, images, dimensions, complete = Counter(), Counter(), Counter(), Counter(), Counter()
    hashes, formats = set(), set()
    states = Counter()
    total = 0
    for target, record in records.items():
        n, digest, f = record
        require(type(n) is int and 0 < n <= MAX_BYTES and type(digest) is bytes and len(digest) == 32
                and set(f) == set(FIELDS) and all(type(v) is int for v in f.values()))
        total += n
        hashes.add(digest)
        formats.add(f['m_TextureFormat'])
        lengths['nonempty_bounded'] += 1
        m = f['m_MipCount']
        mips['single' if m == 1 else 'multiple' if m > 1 else 'nonpositive'] += 1
        i = f['m_ImageCount']
        images['single' if i == 1 else 'multiple' if i > 1 else 'nonpositive'] += 1
        dimensions['positive' if f['m_Width'] > 0 and f['m_Height'] > 0 else 'nonpositive'] += 1
        c = f['m_CompleteImageSize']
        complete['equal_length' if c == n else 'smaller_than_length' if 0 < c < n else 'larger_than_length' if c > n else 'nonpositive'] += 1
        states['snapshot_observed'] += targets[target]
    require(all(sum(v.values()) == 13 for v in (lengths, mips, images, dimensions, complete)) and sum(states.values()) == 196)
    return {'status': PASS, 'distinct_texture_candidates': 13, 'weighted_texture_links': 196,
            'private_snapshots_observed': 13, 'private_payload_digests_computed': 13,
            'distinct_payload_digest_count': len(hashes), 'distinct_format_count': len(formats),
            'source_inline_payload_bytes_total': total, 'integer_fields_observed': 78,
            'payload_length_states': dict(lengths), 'mip_count_states': dict(mips),
            'image_count_states': dict(images), 'dimension_states': dict(dimensions),
            'complete_image_size_relation': dict(complete), 'weighted_snapshot_states': dict(states),
            'raw_values_or_digests_published': False, 'format_layout_verified': False,
            'all_mip_payload_layout_verified': False, 'texture_payload_verified': False,
            'detail_payload_verified': False, 'external_provider_identity_independently_proven': False,
            'full_dependency_closure_proven': False, 'stream_payload_read': False,
            'actual_export': False, 'Unity_import_verified': False, 'device': False,
            'production_integration': False, 'XAPK': False}
