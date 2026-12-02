"""Join ordered detail values to reviewed same-instance YAML identities.

No original reader, exporter, or game build. The caller must authenticate
the source population separately. All returned values are aggregate-only.
"""
import math
import re
import hashlib
from collections import Counter
from pathlib import Path

import yaml
from tools.gt_ambient_level38_same_export import audit as helper
from detail_ordered_comparator import COLORS, CHANNELS, FLOATS, INTS, FIELDS, documents, compare, require
from detail_export_identity import join, output_kind, report

DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
INTEGER = re.compile(r'-?(?:0|[1-9][0-9]*)\Z')
MAX_META = 1024 * 1024
MAX_YAML = 128 * 1024 * 1024


def safe_bytes(path, limit):
    require(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)))
    n = path.stat().st_size
    require(0 < n <= limit)
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    require(len(data) == n)
    return data


def strict_node(text):
    # Never resolve aliases or permit duplicate mapping keys. Bound by the
    # enclosing document size. Reject scalar keys with explicit non-string tags.
    require(not any(isinstance(e, yaml.AliasEvent) for e in yaml.parse(text, Loader=yaml.SafeLoader)))
    return yaml.compose(text, Loader=yaml.SafeLoader)


def mapping(node):
    require(isinstance(node, yaml.MappingNode) and node.tag == 'tag:yaml.org,2002:map')
    out = {}
    for key, value in node.value:
        require(isinstance(key, yaml.ScalarNode) and key.tag == 'tag:yaml.org,2002:str'
                and key.value not in out)
        out[key.value] = value
    return out


def strict_meta(path):
    raw = safe_bytes(Path(str(path) + '.meta'), MAX_META).decode('utf-8-sig')
    node = mapping(strict_node(raw))
    # Validate all nested maps, not just the top-level importer.
    pending = list(node.values())
    while pending:
        n = pending.pop()
        if isinstance(n, yaml.MappingNode):
            # Importer settings may contain numeric keys, so check uniqueness
            # using actual YAML scalar type/value rather than field-name rules.
            keys = set()
            for key, value in n.value:
                require(isinstance(key, yaml.ScalarNode))
                canonical = yaml.safe_load(yaml.serialize(key))
                require(type(canonical) in (str, int, float, bool, type(None)) and canonical not in keys)
                keys.add(canonical)
                pending.append(value)
        elif isinstance(n, yaml.SequenceNode):
            pending.extend(n.value)
    data = yaml.safe_load(raw)
    require(type(data) is dict and set(data) == set(node))
    require(sum(k.endswith('Importer') for k in data) == 1)
    return data


def scalar(node, pattern):
    require(isinstance(node, yaml.ScalarNode) and node.style is None
            and node.tag in ('tag:yaml.org,2002:int', 'tag:yaml.org,2002:float', 'tag:yaml.org,2002:str')
            and len(node.value) <= 128 and pattern.fullmatch(node.value))
    return node.value


def floating(node):
    # The public schema, not YAML implicit typing, determines these 14 fields.
    # Retain lexical signed zero even when PyYAML would read "-0" as int zero.
    value = float(scalar(node, DECIMAL))
    require(math.isfinite(value))
    return value


def integer(node):
    return int(scalar(node, INTEGER))


def pointer(node):
    raw = mapping(node)
    require(set(raw) in ({'fileID'}, {'fileID', 'guid', 'type'}))
    out = {'fileID': integer(raw['fileID'])}
    if 'guid' in raw:
        g = raw['guid']
        require(isinstance(g, yaml.ScalarNode) and g.style is None
                and helper.GUID.fullmatch(g.value.lower()))
        out.update(guid=g.value, type=integer(raw['type']))
    return helper.export_pointer(out)


def resolve_target(node, terrain, textures):
    actual = pointer(node)
    require(actual is not None)
    # Same-file references must use local fileID; external ones must retain type.
    keys = [key for key, ptr in textures.items()
            if actual == (('local', ptr[1], 0) if ptr[0] == terrain[0] else ptr)]
    require(len(keys) == 1)
    return keys[0]


def normalize_row(node, terrain, textures, serialized_version=None):
    row = mapping(node)
    if serialized_version is None:
        require(set(row) == FIELDS)
    else:
        # Only this public walker-injected metadata is projected out. Require
        # exact lexical integer, exact expected version and no other extras.
        require(type(serialized_version) is int and 0 < serialized_version <= 65535)
        require(set(row) == FIELDS | {'serializedVersion'})
        require(integer(row['serializedVersion']) == serialized_version)
    out = {}
    for k in COLORS:
        channels = mapping(row[k])
        require(set(channels) == set(CHANNELS))
        out[k] = {c: floating(channels[c]) for c in CHANNELS}
    out.update({k: floating(row[k]) for k in FLOATS})
    out.update({k: integer(row[k]) for k in INTS})
    require(pointer(row['prototype']) is None)
    out['prototype'] = None
    out['prototypeTexture'] = resolve_target(row['prototypeTexture'], terrain, textures)
    return out


def read_document(project, ptr, textures, serialized_version=None):
    path = helper.file_for_guid(project, ptr[0], {'.asset'})
    raw = safe_bytes(path, MAX_YAML)
    # Reuse the reviewed parser for exact class, non-stripped anchor, duplicate
    # key rejection and root document type. Independently preserve float tokens.
    helper.doc_body(path, 156, ptr[1], 'TerrainData')
    require(safe_bytes(path, MAX_YAML) == raw)
    text = raw.decode('utf-8-sig')
    hs = list(helper.DOC.finditer(text))
    hits = [i for i, h in enumerate(hs) if int(h[2]) == ptr[1]]
    require(len(hits) == 1)
    i = hits[0]
    root = mapping(strict_node(text[hs[i].end():hs[i+1].start() if i+1 < len(hs) else len(text)]))
    require(set(root) == {'TerrainData'})
    body = mapping(root['TerrainData'])
    db = mapping(body['m_DetailDatabase'])
    values = db['m_DetailPrototypes']
    require(isinstance(values, yaml.SequenceNode) and len(values.value) <= 4096)
    return [normalize_row(v, ptr, textures, serialized_version) for v in values.value]


def audit(source, targets, terrain_trace, w1, b02, project, serialized_version=None):
    """Input source is normalized/authenticated by future bounded source adapter.
    Missing data remains partial; never publish identifiers or exception strings.
    """
    flags = dict(actual_export=False, source_authentication_verified=False,
                 exporter_settings_verified=False, texture_payload_verified=False,
                 detail_payload_verified=False, production_integration=False,
                 unity=False, device=False, XAPK=False)
    try:
        original, total = documents(source)
        require(set(targets) == {row[2] for rows in original.values() for row in rows})
        weights = Counter(row[2] for rows in original.values() for row in rows)
        require(all(targets[k][0] == weights[k] for k in targets))
        terrain, textures = join(terrain_trace, w1, b02, set(original), set(targets), helper)
        def probe(ptr):
            # Apply strict metadata checks for native assets as well as PNG.
            path = helper.file_for_guid(project, ptr[0], {'.asset','.png','.tga','.jpg','.jpeg','.dds','.exr'})
            meta = strict_meta(path)
            require(meta.get('guid') == ptr[0])
            return output_kind(project, ptr, helper, strict_meta)
        routes = report(targets, textures, probe)
        physical = {}
        for k, p in textures.items():
            try:
                state = probe(p)
            except Exception:
                state = 'output_unproven'
            if state in ('native_texture_document', 'png_texture_importer'):
                physical[k] = p
        rows, missing = [], 0
        for key, ptr in terrain.items():
            try:
                rows.append((key, read_document(project, ptr, physical, serialized_version)))
            except Exception:
                missing += 1
        q = compare(source, rows, list(targets)) if rows else {'status':'NO_ADMITTED_DOCUMENTS'}
        return {'status':'SCOPED_NORMALIZED_FIXTURE_EQUAL' if q['status']=='NORMALIZED_EQUAL'
                and missing==0 and len(physical)==len(targets) else 'PARTIAL_NORMALIZED_FIXTURE',
                'terrain_documents':len(original),'source_entries':total,
                'documents_unproven':missing,'texture_outputs_admitted':len(physical),
                'ordered_comparison':q,'routes':routes,**flags}
    except Exception:
        return {'status':'REJECTED_SCOPED_FIXTURE_CONTRACT',**flags}
