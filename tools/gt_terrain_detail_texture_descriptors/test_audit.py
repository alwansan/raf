import json
import unittest
from collections import Counter
import audit as a

NAME = 'resources.assets.resS'
MANIFEST = {NAME: 100}


def tree(inline=b'', path='', offset=0, size=0):
    return {'image data': inline, 'm_StreamData': {'path': path, 'offset': offset, 'size': size}}


class Controls(unittest.TestCase):
    def test_inline_and_empty(self):
        self.assertEqual(a.descriptor(tree(b'x'), MANIFEST), ('inline_only', None))
        self.assertEqual(a.descriptor(tree(), MANIFEST), ('empty_inline_and_stream', None))
        self.assertEqual(a.descriptor(tree(b'x', NAME, 0, 2), MANIFEST), ('mixed_inline_and_stream', None))
        self.assertEqual(a.descriptor({'image data': b'x'}, MANIFEST), ('stream_descriptor_absent_or_unknown', None))

    def test_extent_and_path(self):
        for path in (NAME, 'archive:/synthetic/' + NAME):
            self.assertEqual(a.descriptor(tree(path=path, offset=90, size=10), MANIFEST), (a.BOUNDED, NAME))
        cases = [(tree(path=NAME, offset=90, size=11), 'stream_extent_outside_manifest'),
                 (tree(path=NAME, offset=-1, size=1), 'stream_extent_or_path_invalid'),
                 (tree(path=NAME, size=True), 'stream_field_type_unknown'),
                 (tree(path='archive:/../' + NAME, size=1), 'stream_path_shape_unknown'),
                 (tree(path='/private/' + NAME, size=1), 'stream_path_shape_unknown'),
                 (tree(path='private_name', size=1), 'stream_provider_outside_fixed_scope'),
                 (tree(path='sharedassets1.assets.resS', size=1), 'stream_provider_manifest_missing'),
                 (tree(path='', size=1), 'stream_extent_or_path_invalid')]
        for data, state in cases:
            self.assertEqual(a.descriptor(data, MANIFEST), (state, None))

    def test_shape_and_budget(self):
        for data, expected in [(None, 'tree_shape_unknown'), ({}, 'inline_field_absent'),
                               (tree(inline='x'), 'inline_shape_unknown')]:
            self.assertEqual(a.descriptor(data, MANIFEST), (expected, None))
        old = a.MAX_BYTES
        try:
            a.MAX_BYTES = 2
            self.assertEqual(a.descriptor(tree(b'xxx'), MANIFEST), ('inline_budget_exceeded', None))
        finally:
            a.MAX_BYTES = old

    def test_weighted_partition_and_no_leak(self):
        t = Counter({('private_owner', 987654321000+i): 15 for i in range(13)})
        t[next(iter(t))] += 1
        o = {k: ('inline_only', None) for k in t}
        o[next(iter(t))] = (a.BOUNDED, NAME)
        q = a.summarize(t, o, MANIFEST)
        self.assertEqual(q['status'], a.PASS)
        self.assertEqual(q['unique_target_states'], {a.BOUNDED: 1, 'inline_only': 12})
        self.assertEqual(q['weighted_link_states'], {a.BOUNDED: 16, 'inline_only': 180})
        self.assertEqual(q['manifest_stream_candidate_link_counts'], {NAME: 16})
        self.assertFalse(q['texture_payload_verified'])
        self.assertNotIn('private_owner', json.dumps(q))
        self.assertNotIn('987654321000', json.dumps(q))
        for state in [(a.BOUNDED, 'private'), ('inline_only', NAME), ('arbitrary', None)]:
            z = dict(o); z[next(iter(z))] = state
            with self.assertRaises(ValueError):
                a.summarize(t, z, MANIFEST)
        z = dict(o); z.pop(next(iter(z)))
        with self.assertRaises(ValueError):
            a.summarize(t, z, MANIFEST)
        z = dict(o); z[next(iter(z))] = ('strict_reader_unresolved', None)
        self.assertNotEqual(a.summarize(t, z, MANIFEST)['status'], a.PASS)

    def test_private_targets(self):
        owner = 'resources.assets'
        targets = [(owner, i) for i in range(1, 4)] + [('local', i) for i in range(4, 14)]
        entries = [t for t in targets[:3] for _ in range(5)] + [t for t in targets[3:] for _ in range(18)] + [targets[3]]
        rows = {'local': {'entries': [({}, {'prototype': ('exact_null', None), 'prototypeTexture': ('external_candidate', t)}, {}) for t in entries]}}
        headers = {'local': set(range(4, 14))}
        table = {i: (i, ('Texture2D', 28)) for i in range(1, 4)}
        native = lambda obj, ident, kind: obj == (ident, kind)
        self.assertEqual(len(a.collect(rows, owner, headers, native, table)), 13)
        table[1] = (1, ('GameObject', 1))
        with self.assertRaises(ValueError):
            a.collect(rows, owner, headers, native, table)


if __name__ == '__main__':
    unittest.main()
