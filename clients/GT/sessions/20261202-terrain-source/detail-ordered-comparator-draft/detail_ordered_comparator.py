"""Source-free draft: compare normalized DetailPrototype documents.

No file/asset reader, export, decoder, or production integration. The future
adapter must independently authenticate same-instance trace and typed identities.
All public results are fixed aggregate counts or a fixed rejection code.
"""
import math
import struct
from collections import Counter

COLORS = ('dryColor', 'healthyColor')
CHANNELS = ('a', 'b', 'g', 'r')
FLOATS = ('holeTestRadius', 'maxHeight', 'maxWidth', 'minHeight', 'minWidth', 'noiseSpread')
INTS = ('noiseSeed', 'renderMode', 'useInstancing', 'usePrototypeMesh')
FIELDS = set(COLORS + FLOATS + INTS + ('prototype', 'prototypeTexture'))
MAX_DOCS, MAX_PER_DOC, MAX_ENTRIES = 4096, 4096, 65536


def require(ok):
    if not ok:
        raise ValueError('detail_order_contract')


def identity(value):
    require(type(value) is tuple and len(value) == 2)
    owner, ident = value
    require(type(owner) is str and 0 < len(owner) <= 512 and type(ident) is int
            and -(2**63) <= ident < 2**63 and ident != 0)
    return value


def binary32(value):
    require(type(value) is float and math.isfinite(value))
    try:
        out = struct.pack('<f', value)
    except (OverflowError, struct.error):
        raise ValueError('detail_order_contract') from None
    require(math.isfinite(struct.unpack('<f', out)[0]))
    return out


def entry(row):
    require(type(row) is dict and set(row) == FIELDS)
    f = []
    for color in COLORS:
        require(type(row[color]) is dict and set(row[color]) == set(CHANNELS))
        f.extend(binary32(row[color][c]) for c in CHANNELS)
    f.extend(binary32(row[k]) for k in FLOATS)
    integers = tuple(row[k] for k in INTS)
    require(all(type(v) is int for v in integers))
    # The admitted cohort has null GameObject prototypes. No guessed fallback.
    require(row['prototype'] is None)
    return tuple(f), integers, identity(row['prototypeTexture'])


def documents(rows):
    require(type(rows) is list and 0 < len(rows) <= MAX_DOCS)
    result, count = {}, 0
    for row in rows:
        require(type(row) is tuple and len(row) == 2)
        key = identity(row[0])
        values = row[1]
        require(key not in result and type(values) is list and len(values) <= MAX_PER_DOC)
        count += len(values)
        require(count <= MAX_ENTRIES)
        result[key] = tuple(entry(x) for x in values)
    return result, count


def compare(source, exported, admitted_targets):
    """Compare normalized source IDs; exported IDs must come from a verified adapter.

    A synthetic PASS only certifies this pure function's input equality. The
    caller cannot infer actual trace identity, exported texture route or parity.
    """
    try:
        require(type(admitted_targets) is list and 0 < len(admitted_targets) <= MAX_ENTRIES)
        targets = {identity(x) for x in admitted_targets}
        require(len(targets) == len(admitted_targets))
        left, n = documents(source)
        right, m = documents(exported)
        require({x[2] for values in left.values() for x in values} == targets)
        require(all(x[2] in targets for values in right.values() for x in values))
        totals = Counter()
        totals['source_documents'] = len(left)
        totals['export_documents'] = len(right)
        totals['source_entries'] = n
        totals['export_entries'] = m
        totals['missing_documents'] = len(left.keys() - right.keys())
        totals['extra_documents'] = len(right.keys() - left.keys())
        totals['source_empty_documents'] = sum(not v for v in left.values())
        totals['export_empty_documents'] = sum(not v for v in right.values())
        for key in left.keys() & right.keys():
            a, b = left[key], right[key]
            if len(a) != len(b):
                totals['count_mismatch_documents'] += 1
                continue  # never align a shifted list by matching values or a set
            totals['equal_length_documents'] += 1
            for x, y in zip(a, b):
                totals['ordered_pairs'] += 1
                f, i, t = x
                g, j, u = y
                totals['float32_equal'] += sum(v == w for v, w in zip(f, g))
                totals['integer_equal'] += sum(v == w for v, w in zip(i, j))
                totals['typed_target_equal'] += int(t == u)
                totals['null_prototype_equal'] += 1
                totals['mapping_shape_equal'] += 2
                totals['entry_equal'] += int(x == y)
        ok = (not totals['missing_documents'] and not totals['extra_documents']
              and not totals['count_mismatch_documents'] and n == m
              and totals['ordered_pairs'] == totals['entry_equal'] == n
              and totals['float32_equal'] == 14*n and totals['integer_equal'] == 4*n
              and totals['typed_target_equal'] == totals['null_prototype_equal'] == n
              and totals['mapping_shape_equal'] == 2*n)
        return {'status': 'NORMALIZED_EQUAL' if ok else 'NORMALIZED_DIFFERENT',
                'counts': dict(totals), 'actual_export': False,
                'detail_payload_verified': False, 'texture_payload_verified': False,
                'production_integration': False, 'unity': False, 'device': False, 'XAPK': False}
    except (ValueError, OverflowError, TypeError, KeyError, struct.error):
        return {'status': 'REJECTED_NORMALIZED_CONTRACT', 'actual_export': False,
                'detail_payload_verified': False, 'texture_payload_verified': False,
                'production_integration': False, 'unity': False, 'device': False, 'XAPK': False}


def selftest():
    import copy
    import json
    import unittest
    a, b = ('synthetic_owner', 101), ('synthetic_owner', 102)
    t, u = ('synthetic_texture', 201), ('synthetic_texture', 202)
    def fixture(target, value):
        d = {k: value for k in FLOATS}
        d.update({k: 0 for k in INTS})
        d.update({k: {c: value for c in CHANNELS} for k in COLORS})
        d.update(prototype=None, prototypeTexture=target)
        return d
    original = [(a, [fixture(t, 0.0), fixture(u, 0.5)]), (b, [])]
    targets = [t, u]
    class Controls(unittest.TestCase):
        def outcome(self, edit, expected):
            draft = copy.deepcopy(original)
            edit(draft)
            self.assertEqual(compare(original, draft, targets)['status'], expected)
        def test_equal(self):
            q = compare(original, copy.deepcopy(original), targets)
            self.assertEqual(q['status'], 'NORMALIZED_EQUAL')
            self.assertEqual(q['counts']['float32_equal'], 28)
            self.assertEqual(q['counts']['integer_equal'], 8)
            self.assertEqual(q['counts']['mapping_shape_equal'], 4)
            self.assertEqual(q['counts']['source_empty_documents'], 1)
            self.assertFalse(q['detail_payload_verified'])
        def test_document_order_independent(self):
            self.outcome(lambda v: v.reverse(), 'NORMALIZED_EQUAL')
        def test_entry_order(self):
            self.outcome(lambda v: v[0][1].reverse(), 'NORMALIZED_DIFFERENT')
        def test_shift_between_documents(self):
            self.outcome(lambda v: v[1][1].append(v[0][1].pop()), 'NORMALIZED_DIFFERENT')
        def test_missing_empty(self):
            self.outcome(lambda v: v.pop(), 'NORMALIZED_DIFFERENT')
        def test_extra_empty(self):
            self.outcome(lambda v: v.append((('synthetic_owner', 103), [])), 'NORMALIZED_DIFFERENT')
        def test_duplicate_document(self):
            self.outcome(lambda v: v.append(v[0]), 'REJECTED_NORMALIZED_CONTRACT')
        def test_missing_field(self):
            self.outcome(lambda v: v[0][1][0].pop('noiseSeed'), 'REJECTED_NORMALIZED_CONTRACT')
        def test_extra_field(self):
            self.outcome(lambda v: v[0][1][0].update(secret_marker=1), 'REJECTED_NORMALIZED_CONTRACT')
        def test_color_shape(self):
            self.outcome(lambda v: v[0][1][0]['dryColor'].pop('a'), 'REJECTED_NORMALIZED_CONTRACT')
        def test_signed_zero(self):
            self.outcome(lambda v: v[0][1][0].update(maxWidth=-0.0), 'NORMALIZED_DIFFERENT')
        def test_float_rounding(self):
            self.outcome(lambda v: v[0][1][1].update(maxWidth=0.50000000001), 'NORMALIZED_EQUAL')
        def test_nonfinite(self):
            self.outcome(lambda v: v[0][1][0].update(maxWidth=float('nan')), 'REJECTED_NORMALIZED_CONTRACT')
        def test_overflow(self):
            self.outcome(lambda v: v[0][1][0].update(maxWidth=1e100), 'REJECTED_NORMALIZED_CONTRACT')
        def test_wrong_float_type(self):
            self.outcome(lambda v: v[0][1][0].update(maxWidth=0), 'REJECTED_NORMALIZED_CONTRACT')
        def test_bool_integer(self):
            self.outcome(lambda v: v[0][1][0].update(useInstancing=False), 'REJECTED_NORMALIZED_CONTRACT')
        def test_integer_difference(self):
            self.outcome(lambda v: v[0][1][0].update(noiseSeed=1), 'NORMALIZED_DIFFERENT')
        def test_wrong_null(self):
            self.outcome(lambda v: v[0][1][0].update(prototype=t), 'REJECTED_NORMALIZED_CONTRACT')
        def test_wrong_admitted_target(self):
            self.outcome(lambda v: v[0][1][0].update(prototypeTexture=u), 'NORMALIZED_DIFFERENT')
        def test_unadmitted_target(self):
            self.outcome(lambda v: v[0][1][0].update(prototypeTexture=('secret_marker', 999)), 'REJECTED_NORMALIZED_CONTRACT')
        def test_duplicate_target(self):
            self.assertEqual(compare(original, original, [t, u, t])['status'], 'REJECTED_NORMALIZED_CONTRACT')
        def test_report_no_private_values(self):
            draft = copy.deepcopy(original)
            draft[0][1][0]['secret_marker'] = '/private/path/999'
            q = json.dumps(compare(original, draft, targets))
            self.assertNotIn('secret_marker', q)
            self.assertNotIn('/private/path', q)
            self.assertNotIn('synthetic_owner', json.dumps(compare(original, original, targets)))
        def test_full_synthetic_population(self):
            ts = [('synthetic_texture', 1000+i) for i in range(13)]
            rows = [(('synthetic_owner', i+1), []) for i in range(33)]
            for i in range(196):
                rows[i%27][1].append(fixture(ts[i%13], i/256.0))
            q = compare(rows, copy.deepcopy(rows), ts)
            self.assertEqual(q['status'], 'NORMALIZED_EQUAL')
            self.assertEqual(q['counts']['source_empty_documents'], 6)
            self.assertEqual(q['counts']['float32_equal'], 2744)
            self.assertEqual(q['counts']['integer_equal'], 784)
            self.assertEqual(q['counts']['typed_target_equal'], 196)
    result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(selftest())
