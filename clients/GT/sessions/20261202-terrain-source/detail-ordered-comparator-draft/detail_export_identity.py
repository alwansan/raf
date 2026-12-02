"""Draft adapter for same-instance TerrainData and Texture2D trace joins.
Uses the reviewed YAML/trace helper interface; never reads original assets.
Only aggregate observations may be retained, not the private return maps.
"""
from collections import Counter
import re

from detail_ordered_comparator import identity, require

GUID = re.compile(r'[0-9a-f]{32}')
ROUTES = {(10, 0, 0): 'bc1_color_linear', (10, 0, 1): 'bc1_color_srgb',
          (12, 0, 0): 'bc3_color_linear', (12, 0, 1): 'bc3_color_srgb',
          (12, 3, 0): 'bc3_normal_linear'}
FIELDS = ('m_TextureFormat', 'm_LightmapFormat', 'm_ColorSpace')
OUTPUTS = {'native_texture_document', 'png_texture_importer', 'other_output_unproven',
           'output_unproven', 'missing_trace'}


def candidate(data):
    """Use only the retained layout contract, not inferred exporter semantics."""
    if type(data) is not dict or not all(k in data for k in FIELDS):
        return 'unproven', 'field_missing'
    values = tuple(data[k] for k in FIELDS)
    if any(type(v) is not int for v in values):
        return 'unproven', 'field_type_unproven'
    route = ROUTES.get(values)
    return (route, 'recognized_tuple') if route else ('unproven', 'tuple_unproven')


def typed_rows(trace, cls, wanted, parse_pointer, exact=False):
    out, seen, aliases = {}, set(), Counter()
    require(type(trace.get('objects')) is list)
    for row in trace['objects']:
        require(type(row) is dict and type(row.get('class_id')) is int and row['class_id'] == cls)
        src = row.get('source')
        require(type(src) is dict and set(src) == {'owner', 'path_id'})
        key = identity((src['owner'], src['path_id']))
        require(key not in seen)
        seen.add(key)
        require(not exact or key in wanted)
        ptr = parse_pointer(row['export'])
        require(type(ptr) is tuple and len(ptr) == 3 and type(ptr[0]) is str
                and GUID.fullmatch(ptr[0]) and ptr[0] != '0'*32
                and type(ptr[1]) is int and -(2**63) <= ptr[1] < 2**63 and ptr[1] != 0
                and type(ptr[2]) is int and ptr[2] in (2, 3))
        aliases[ptr[:2]] += 1
        if key in wanted:
            out[key] = ptr
    require(all(aliases[p[:2]] == 1 for p in out.values()))
    require(not exact or set(out) == wanted)
    return out, aliases


def join(terrain, w1, textures, terrain_ids, texture_ids, helper):
    """Private maps. Missing B02 rows are unproven, never presumed nonexportable."""
    helper.same_instance(terrain, w1, textures)
    require(all(type(x.get('schema_version')) is int and x['schema_version'] == 1
                for x in (terrain, w1, textures)))
    require(type(terrain.get('nonexportable_terrain_data_objects_skipped')) is int
            and terrain['nonexportable_terrain_data_objects_skipped'] == 0)
    require(type(textures.get('nonexportable_texture_objects_skipped')) is int
            and textures['nonexportable_texture_objects_skipped'] >= 0)
    a, aa = typed_rows(terrain, 156, terrain_ids, helper.trace_pointer, exact=True)
    b, bb = typed_rows(textures, 28, texture_ids, helper.trace_pointer)
    require(not (set(aa) & set(bb)))
    return a, b


def output_kind(project, pointer, helper, read_meta):
    """Require actual file/meta identity and typed native document or PNG importer.
    read_meta must be a strict bounded duplicate-rejecting YAML reader.
    A PNG signature is not pixel validation or proof of Unity import.
    """
    try:
        path = helper.file_for_guid(project, pointer[0], {'.asset', '.png', '.tga', '.jpg', '.jpeg', '.dds', '.exr'})
        if path.stat().st_size <= 0:
            return 'output_unproven'
        if path.suffix == '.asset':
            helper.doc_body(path, 28, pointer[1], 'Texture2D')
            return 'native_texture_document'
        if path.suffix != '.png':
            return 'other_output_unproven'
        require(pointer[1:] == (2800000, 3))
        meta = read_meta(path)
        require(type(meta) is dict and meta.get('guid') == pointer[0]
                and type(meta.get('TextureImporter')) is dict and 'NativeFormatImporter' not in meta)
        with path.open('rb') as f:
            require(f.read(8) == b'\x89PNG\r\n\x1a\n')
        return 'png_texture_importer'
    except Exception:
        return 'output_unproven'


def normalize_target(raw, terrain_ptr, texture_map, helper):
    """Reverse exact serialized pointer, not basename/name or ordinal equality."""
    p = helper.export_pointer(raw)
    require(p is not None)
    hits = [key for key, want in texture_map.items() if
            (p == ('local', want[1], 0) and want[0] == terrain_ptr[0]) or p == want]
    require(len(hits) == 1)
    return hits[0]


def report(source, texture_map, probe):
    """source maps private typed target to (link weight, source descriptor)."""
    require(set(texture_map) <= set(source))
    states, weighted, routes, reasons, joint = (Counter() for _ in range(5))
    for key, (weight, data) in source.items():
        require(type(weight) is int and weight > 0)
        route, reason = candidate(data)
        try:
            state = probe(texture_map[key]) if key in texture_map else 'missing_trace'
            require(state in OUTPUTS - {'missing_trace'} or key not in texture_map)
        except Exception:
            state = 'output_unproven'
        states[state] += 1
        weighted[state] += weight
        routes[route] += 1
        reasons[reason] += 1
        joint[route + '__' + state] += 1
    require(sum(states.values()) == sum(routes.values()) == sum(joint.values()) == len(source))
    require(sum(weighted.values()) == sum(w for w, _ in source.values()))
    return {'output_states': dict(states), 'weighted_output_states': dict(weighted),
            'source_candidate_routes': dict(routes), 'source_candidate_reasons': dict(reasons),
            'candidate_output_partition': dict(joint), 'actual_export': False,
            'exporter_settings_verified': False, 'texture_payload_verified': False,
            'detail_payload_verified': False, 'production_integration': False,
            'unity': False, 'device': False, 'XAPK': False}
