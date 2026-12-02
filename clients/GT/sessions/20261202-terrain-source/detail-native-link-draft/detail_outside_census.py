"""Read-only, source-free-testable class156 outside-reference census draft.

Inputs are private authenticated export bytes and existing exact plan offsets.
Reports contain fixed categories and counts only; no paths, GUIDs or values.
No reference is changed or declared a proven Unity consumer.
"""
from collections import Counter
import re
import yaml

HEADER = re.compile(r'(?m)^--- !u!(\d{1,10}) &(-?\d{1,19})(?: stripped)?[ \t]*\r?$')
GUID = re.compile(r'[0-9a-f]{32}')
BASE = ('TerrainData', 'm_DetailDatabase', 'm_DetailPrototypes')
CATEGORIES = ('prototype_other_field', 'detail_database_other_field',
              'terrain_root_field', 'terrain_other_nested')
MAX_BYTES = 128 * 1024**2
MAX_NODES = 1000000


def need(ok):
    if not ok:
        raise ValueError('outside_census_rejected')


def fields(node):
    need(isinstance(node, yaml.MappingNode))
    out = {}
    for k, v in node.value:
        need(isinstance(k, yaml.ScalarNode) and k.tag == 'tag:yaml.org,2002:str' and k.value not in out)
        out[k.value] = v
    return out


def category(path):
    if path[:3] == BASE:
        return CATEGORIES[0]
    if path[:2] == BASE[:2]:
        return CATEGORIES[1]
    return CATEGORIES[2] if len(path) == 2 else CATEGORIES[3]


def census(raw, selected, planned_offsets, expected_outside):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES)
    need(type(selected) is set and 0 < len(selected) <= 13 and all(type(g) is str and GUID.fullmatch(g) and g != '0'*32 for g in selected))
    need(type(planned_offsets) is tuple and len(set(planned_offsets)) == len(planned_offsets) and all(type(x) is int and 0 <= x < len(raw) for x in planned_offsets))
    need(type(expected_outside) is int and 0 <= expected_outside <= 100000)
    bom = 3 if raw.startswith(b'\xef\xbb\xbf') else 0
    text = raw.decode('utf-8-sig')
    need(text.startswith('%YAML') and text.encode('utf-8') == raw[bom:])
    heads = list(HEADER.finditer(text))
    need(bool(heads) and len({int(h[2]) for h in heads}) == len(heads))
    planned = set(planned_offsets)
    observed, classes, shapes = set(), Counter(), set()
    paired = unmatched = missing = docs = paired_docs = 0
    for i, h in enumerate(heads):
        if int(h[1]) != 156:
            continue
        need('stripped' not in h[0])
        docs += 1
        start = h.end()
        end = heads[i+1].start() if i+1 < len(heads) else len(text)
        root = yaml.compose(text[start:end], Loader=yaml.SafeLoader)
        need(set(fields(root)) == {'TerrainData'})
        stack = [(root, ())]
        seen, a, b = set(), Counter(), Counter()
        while stack:
            node, path = stack.pop()
            need(id(node) not in seen and len(seen) < MAX_NODES and len(path) <= 64)
            seen.add(id(node))
            if isinstance(node, yaml.MappingNode):
                f = fields(node)
                if set(f) == {'fileID', 'guid', 'type'}:
                    g = f['guid']
                    if isinstance(g, yaml.ScalarNode) and g.value.lower() in selected:
                        # Outside candidates are admitted only as exact canonical
                        # tokens, not as a guarantee of valid runtime semantics.
                        t, fid = f['type'], f['fileID']
                        need(all(isinstance(v, yaml.ScalarNode) and v.style is None for v in (g,t,fid)))
                        need(g.value in selected and g.tag == 'tag:yaml.org,2002:str' and t.tag == fid.tag == 'tag:yaml.org,2002:int' and (fid.value,t.value) == ('2800000','3'))
                        off = bom + len(text[:start+t.start_mark.index].encode('utf-8'))
                        need(raw[off:off+1] == b'3')
                        is_detail = len(path) == 5 and path[:3] == BASE and type(path[3]) is int and path[4] == 'prototypeTexture'
                        need(is_detail == (off in planned))
                        if is_detail:
                            need(off not in observed)
                            observed.add(off); a[g.value] += 1
                        else:
                            classes[category(path)] += 1; b[g.value] += 1
                            shapes.add(tuple(None if type(p) is int else p for p in path))
                stack.extend((v, path+(k,)) for k,v in f.items())
            elif isinstance(node, yaml.SequenceNode):
                stack.extend((v, path+(j,)) for j,v in enumerate(node.value))
        paired += sum((a & b).values())
        unmatched += sum((b-a).values())
        missing += sum((a-b).values())
        paired_docs += int(bool(a) and a == b)
    need(docs > 0 and observed == planned and sum(classes.values()) == expected_outside)
    need(paired+unmatched == expected_outside and paired+missing == len(planned))
    return {'terrain_documents':docs, 'selected_detail_links':len(planned),
            'outside_candidates':expected_outside, 'outside_categories':{k:classes[k] for k in CATEGORIES},
            'distinct_outside_path_shapes':len(shapes), 'same_document_target_pairs':paired,
            'unmatched_outside':unmatched, 'unmatched_selected':missing,
            'documents_with_equal_nonempty_target_multisets':paired_docs,
            'semantic_consumer_identity_proven':False, 'patch_applied':False}
