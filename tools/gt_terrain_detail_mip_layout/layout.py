"""Bounded BC1/BC3 source-chain extent interpretation, no image decode."""
import hashlib
from collections import Counter

MAX_BYTES = 64 * 1024**2
PASS = 'OBSERVED_SCOPED_DETAIL_TEXTURE_MIP_LAYOUT'
PARTIAL = 'PARTIAL_SCOPED_DETAIL_TEXTURE_MIP_LAYOUT'
STATES = frozenset(('extent_equal', 'unsupported_format', 'descriptor_unproven',
                    'stripped_mips_unproven', 'extent_mismatch'))


def require(ok):
    if not ok:
        raise ValueError('detail_mip_contract')


def observe(data, record, extent):
    n, digest, f = record
    fmt = f['m_TextureFormat']
    w, h, m = (f[k] for k in ('m_Width', 'm_Height', 'm_MipCount'))
    stripped = data.get('m_MipsStripped', 0)
    strip_state = 'absent' if 'm_MipsStripped' not in data else 'zero' if type(stripped) is int and stripped == 0 else 'unproven'
    dim = data.get('m_TextureDimension')
    usage = data.get('m_LightmapFormat')
    color = data.get('m_ColorSpace')
    route = {(10, 0, 0): 'bc1_color_linear', (10, 0, 1): 'bc1_color_srgb',
             (12, 0, 0): 'bc3_color_linear', (12, 0, 1): 'bc3_color_srgb',
             (12, 3, 0): 'bc3_normal_linear'}.get((fmt, usage, color), 'unproven') if type(usage) is int and type(color) is int else 'unproven'
    def result(state, levels=()):
        return state, strip_state, route, levels
    if fmt not in (10, 12):
        return result('unsupported_format')
    if strip_state == 'unproven':
        return result('stripped_mips_unproven')
    if type(dim) is not int or dim != 2 or f['m_ImageCount'] != 1 or not (0 < w <= 16384 and 0 < h <= 16384 and 0 < m <= max(w,h).bit_length()):
        return result('descriptor_unproven')
    if not 0 < n <= MAX_BYTES or f['m_CompleteImageSize'] != n:
        return result('extent_mismatch')
    rows = extent(w, h, m, fmt)
    block = 8 if fmt == 10 else 16
    require(len(rows) == m)
    cursor = 0
    for i, (mw, mh, off, size) in enumerate(rows):
        require((mw, mh) == (max(1,w >> i), max(1,h >> i)) and off == cursor
                and size == ((mw+3)//4)*((mh+3)//4)*block)
        cursor += size
    if cursor != n:
        return result('extent_mismatch')
    raw = bytes(data['image data'])
    require(len(raw) == n and hashlib.sha256(raw).digest() == digest)
    levels = tuple((size, hashlib.sha256(raw[off:off+size]).digest()) for _,_,off,size in rows)
    require(sum(size for size,_ in levels) == n)
    return result('extent_equal', levels)


def summarize(targets, records, observations):
    require(len(targets) == 13 and set(targets) == set(records) == set(observations)
            and sum(targets.values()) == 196 and all(type(v) is int and v > 0 for v in targets.values()))
    states, weighted, strips, routes = Counter(), Counter(), Counter(), Counter()
    levels = lower = total = lower_bytes = 0
    for key, (state, strip, route, chain) in observations.items():
        n, _, f = records[key]
        require(state in STATES and strip in ('absent','zero','unproven') and route in ('bc1_color_linear','bc1_color_srgb','bc3_color_linear','bc3_color_srgb','bc3_normal_linear','unproven'))
        states[state] += 1; weighted[state] += targets[key]; strips[strip] += 1; routes[route] += 1
        if state == 'extent_equal':
            require(len(chain) == f['m_MipCount'] and len(chain) > 0 and sum(s for s,_ in chain) == n
                    and all(type(s) is int and s > 0 and type(h) is bytes and len(h) == 32 for s,h in chain))
            levels += len(chain); lower += len(chain)-1; total += n; lower_bytes += sum(s for s,_ in chain[1:])
        else:
            require(chain == ())
    require(sum(states.values()) == sum(strips.values()) == sum(routes.values()) == 13 and sum(weighted.values()) == 196)
    ok = states == {'extent_equal': 13}
    return {'status': PASS if ok else PARTIAL, 'distinct_texture_candidates': 13,
            'weighted_texture_links': 196, 'extent_states': dict(states), 'weighted_extent_states': dict(weighted),
            'stripped_field_states': dict(strips), 'conversion_candidate_routes': dict(routes),
            'bounded_chain_candidates': states['extent_equal'], 'interpreted_levels': levels,
            'interpreted_lower_levels': lower, 'interpreted_payload_bytes': total,
            'interpreted_lower_bytes': lower_bytes, 'private_level_digests_computed': levels,
            'format_extent_interpretation_complete': ok, 'native_mip_order_independently_proven': False,
            'all_mip_export_parity_verified': False, 'texture_payload_verified': False,
            'detail_payload_verified': False, 'raw_values_or_digests_published': False,
            'external_provider_identity_independently_proven': False, 'full_dependency_closure_proven': False,
            'stream_payload_read': False, 'actual_export': False, 'Unity_import_verified': False,
            'production_integration': False, 'device': False, 'XAPK': False}
