"""Read-only class156 structural/lexical exact-offset census.

Inputs are private authenticated export bytes and existing exact plan offsets.
Reports contain fixed categories and counts only; no paths, GUIDs or values.
No reference is changed or declared a proven Unity consumer.
"""
from collections import Counter
import re
import yaml
from bisect import bisect_right
from detail_yaml_adapter import strict_node, mapping, pointer
from detail_consumer_inventory import DOC, PPTR, scan_file, STATES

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
    return mapping(node)


def category(path):
    if path[:3] == BASE:
        return CATEGORIES[0]
    if path[:2] == BASE[:2]:
        return CATEGORIES[1]
    return CATEGORIES[2] if len(path) == 2 else CATEGORIES[3]


def _structural(raw, selected, planned_offsets, expected_outside):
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
    selected_pairs, outside_pairs = set(), set()
    paired = unmatched = missing = docs = paired_docs = 0
    for i, h in enumerate(heads):
        if int(h[1]) != 156:
            continue
        need('stripped' not in h[0])
        docs += 1
        start = h.end()
        end = heads[i+1].start() if i+1 < len(heads) else len(text)
        root = strict_node(text[start:end])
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
                        need(g.value in selected and t.tag == fid.tag == 'tag:yaml.org,2002:int' and (fid.value,t.value) == ('2800000','3'))
                        need(pointer(node) == (g.value, 2800000, 3) and t.end_mark.index == t.start_mark.index+1)
                        off = bom + len(text[:start+t.start_mark.index].encode('utf-8'))
                        need(raw[off:off+1] == b'3')
                        is_detail = len(path) == 5 and path[:3] == BASE and type(path[3]) is int and path[4] == 'prototypeTexture'
                        need(is_detail == (off in planned))
                        if is_detail:
                            need(off not in observed)
                            observed.add(off); a[g.value] += 1
                            selected_pairs.add((off, g.value))
                        else:
                            classes[category(path)] += 1; b[g.value] += 1
                            need((off, g.value) not in outside_pairs)
                            outside_pairs.add((off, g.value))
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
    need(len(selected_pairs) == len(planned) and len(outside_pairs) == expected_outside)
    report = {'terrain_documents':docs, 'selected_detail_links':len(planned),
            'outside_candidates':expected_outside, 'outside_categories':{k:classes[k] for k in CATEGORIES},
            'distinct_outside_path_shapes':len(shapes), 'same_document_target_pairs':paired,
            'unmatched_outside':unmatched, 'unmatched_selected':missing,
            'documents_with_equal_nonempty_target_multisets':paired_docs,
            'semantic_consumer_identity_proven':False, 'patch_applied':False}
    return report, selected_pairs, outside_pairs

def _lexical(raw, selected, planned_offsets):
    # Reuse the retained scanner for the complete GUID occurrence partition.
    # Independently enumerate exact canonical (type byte offset, GUID) pairs.
    counts, seen, owners = scan_file(raw, selected, planned_offsets=planned_offsets)
    need(seen == set(planned_offsets) and not owners)
    need(all(counts[k] == 0 for k in STATES if k not in
             ('selected_detail_proven','other_class156_pointer_candidate')))
    heads = list(DOC.finditer(raw))
    starts = [h.start() for h in heads]
    selected_pairs, outside_pairs = set(), set()
    for m in PPTR.finditer(raw):
        g = m.group('guid').decode('ascii')
        if g not in selected:
            continue
        i = bisect_right(starts, m.start()) - 1
        need(i >= 0 and int(heads[i][1]) == 156
             and m.group('fid') == b'2800000' and m.group('type') == b'3')
        off = m.start('type')
        pair = (off, g)
        bucket = selected_pairs if off in seen else outside_pairs
        need(pair not in bucket)
        bucket.add(pair)
    need(len(selected_pairs) == counts['selected_detail_proven']
         and len(outside_pairs) == counts['other_class156_pointer_candidate'])
    return selected_pairs, outside_pairs


def classify_file(raw, selected, planned_offsets, expected_outside):
    try:
        q, a, b = _structural(raw, set(selected), planned_offsets, expected_outside)
        c, d = _lexical(raw, selected, planned_offsets)
        need(a == c and b == d)
        q['selected_lexical_offsets_rejoined'] = len(a)
        q['outside_lexical_offsets_rejoined'] = len(b)
        return q
    except Exception:
        # No original path, field name, scalar, exception or offset escapes.
        raise ValueError('outside_exact_offset_join_rejected') from None


SUM_KEYS = ('terrain_documents','selected_detail_links','outside_candidates',
            'same_document_target_pairs','unmatched_outside','unmatched_selected',
            'documents_with_equal_nonempty_target_multisets',
            'selected_lexical_offsets_rejoined','outside_lexical_offsets_rejoined')


def classify_cohort(plans, selected, inventory, planned):
    """Consume authenticated in-memory plans and completed bounded inventory.
    Require exact whole-cohort accounting; no filesystem or asset writes.
    """
    try:
        need(type(plans) is dict and 0 < len(plans) <= 4096)
        need(type(selected) is dict and 0 < len(selected) <= 13)
        need(inventory['bounded_export_assets_scan_complete'] is True
             and inventory['selected_meta_owners_exact'] is True
             and inventory['unresolved_guid_occurrences'] == inventory['unmatched_detail_offsets'] == 0)
        states = inventory['occurrence_states']
        need(set(states) == set(STATES)
             and all(type(v) is int and v >= 0 for v in states.values()))
        need(all(states[k] == 0 for k in STATES if k not in
                 ('selected_detail_proven','selected_meta_owner','other_class156_pointer_candidate')))
        need(states['selected_meta_owner'] == len(selected)
             and sum(states.values()) == inventory['selected_guid_occurrences'])
        totals, categories = Counter(), Counter()
        shape_sum = 0
        for p in plans.values():
            q = classify_file(p['before'], selected, p['offsets'],
                              p['outside_selected_reference_count'])
            totals.update({k:q[k] for k in SUM_KEYS})
            categories.update(q['outside_categories'])
            shape_sum += q['distinct_outside_path_shapes']
        need(totals['terrain_documents'] == planned['terrain_documents']
             and totals['selected_detail_links'] == totals['selected_lexical_offsets_rejoined']
             == states['selected_detail_proven'] == inventory['detail_offsets_rejoined']
             == inventory['structurally_planned_detail_links'] == planned['selected_detail_links'])
        need(totals['outside_candidates'] == totals['outside_lexical_offsets_rejoined']
             == sum(categories.values()) == states['other_class156_pointer_candidate']
             == inventory['other_pointer_candidates']
             == planned['outside_selected_reference_count_in_class156'])
        need(totals['same_document_target_pairs']+totals['unmatched_outside'] == totals['outside_candidates']
             and totals['same_document_target_pairs']+totals['unmatched_selected'] == totals['selected_detail_links'])
        return dict(status='OBSERVED_SCOPED_OUTSIDE_EXACT_OFFSET_CLASSIFICATION',
                    **{k:totals[k] for k in SUM_KEYS},
                    outside_categories={k:categories[k] for k in CATEGORIES},
                    per_file_path_shape_count_sum=shape_sum,
                    semantic_consumer_identity_proven=False,
                    full_dependency_closure_proven=False,
                    patch_applied=False,production_integration=False,
                    unity=False,device=False,XAPK=False)
    except Exception:
        raise ValueError('outside_cohort_join_rejected') from None
