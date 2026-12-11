"""Authored bytes exercise selected-table -> parsed blob -> UBO census.
No Unity, original data or GPU execution. Router selection is a fixture stub.
"""
import hashlib
import struct
import unittest
from types import SimpleNamespace


def ints(*words):
    return struct.pack('<' + 'i' * len(words), *words)


def string(text):
    raw = text.encode('utf-8')
    return ints(len(raw)) + raw + b'\0' * (-len(raw) % 4)


def group(name, size, *, nested=False):
    out = string(name) + ints(size, int(bool(name)))
    if name:
        out += string('Vector') + ints(0, 1, 4, 0, 0, 0)
    out += ints(int(nested))
    if nested:
        out += string('Struct') + ints(16, 0, 16, 1)
        out += string('Member') + ints(0, 1, 4, 0, 0, 0)
    return out


def resource(name, kind, word, extra=0):
    return string(name) + ints(kind, word, extra) + (ints(4) if kind == 0 else b'')


def blob(fragment_word=0x08010000):
    return (ints(202012090, 3) + group('', 0) + group('FixtureVertex', 16)
            + group('FixtureFragment', 32, nested=True) + ints(5)
            + resource('FixtureVertex', 1, 0x04010001)
            + resource('FixtureFragment', 1, fragment_word)
            + resource('Image', 0, 0x08000002, 0x08000000)
            + resource('Sampler', 4, 0x08000000)
            + resource('Storage', 2, 0x08020000))


def router_fixture():
    # Only selection routing is stubbed. The real selected_tables function
    # still follows each bucket/ordinal's blob index and calls the real parser.
    return SimpleNamespace(stage_variants=lambda p: p['rows'],
                           original_name_registry=lambda x: x,
                           base=SimpleNamespace(lookup=lambda r, n, e: {frozenset(r[0][2]['key']): True}),
                           strip=SimpleNamespace(projected=lambda lane, k: k - {'fixed'}))


def run(metadata, coordinate_candidates, parser):
    class Controls(unittest.TestCase):
        def setUp(self):
            self.saved_router = metadata.router
            metadata.router = router_fixture()
            self.addCleanup(setattr, metadata, 'router', self.saved_router)
            self.entries = [(None, x) for x in (blob(), blob(), blob(0x08010003), b'bad')]
            self.pas = dict(m_NameIndices={0: 'FixtureFragment', 1: 'Bias'},
                            progVertex=dict(rows=[(0, 0, dict(key=['target'])), (1, 0, dict(key=['target', 'fixed'])),
                                                  (2, 0, dict(key=['target'])), (2, 1, dict(key=['other']))],
                                            m_ParameterBlobIndices=[[0], [1], [2, 3]],
                                            m_CommonParameters=dict(m_ConstantBuffers=[dict(m_NameIndex=0, m_Size=32,
                                                m_IsPartialCB=True, m_VectorParams=[dict(m_NameIndex=1, m_Index=16)])])),
                            progFragment=dict(rows=[]))
            self.refs = {'Vertex': dict(ubos=[dict(set=1, binding=1, block_size=16)]),
                         'Fragment': dict(ubos=[dict(set=1, binding=0, block_size=32), dict(set=1, binding=3, block_size=32)])}

        def select(self, stage):
            ds = []
            tables, fallback = metadata.selected_tables(self.pas, {}, ['target'], [], self.entries, stage, blob_digests=ds)
            return tables, fallback, ds

        def test_binary_parser_and_variant_filter(self):
            private = {}; q = parser(blob(), private_layout=private)
            self.assertEqual((q['constant_buffer_binding_count'], q['texture_count'], q['explicit_sampler_binding_count'], q['structured_buffer_binding_count']), (2, 1, 1, 1))
            self.assertEqual(q['struct_numeric_member_count'], 1)
            groups, bindings = metadata.blob_groups(private)
            self.assertEqual(len(bindings), 2)
            self.assertEqual(groups[2]['nested'], 1)
            self.assertEqual(groups[0]['name'], '')

        def test_selected_buckets_and_fallback(self):
            v, vf, vd = self.select('Vertex'); f, ff, fd = self.select('Fragment')
            self.assertFalse(vf); self.assertTrue(ff); self.assertEqual(v, f)
            self.assertEqual(vd, fd); self.assertEqual(len(v), 3)
            self.assertEqual(vd, [hashlib.sha256(e[1]).hexdigest() for e in self.entries[:3]])
            self.assertEqual(len(set(vd)), 2)
            for t in v:
                self.assertEqual(t['common_bindings'], [])
                self.assertTrue(t['blob_parsed'])
                self.assertTrue(t['common'][0]['partial'])
                self.assertEqual(len(t['variant_bindings']), 2)

        def test_stage_hypotheses_and_partial_ambiguity(self):
            v, _, _ = self.select('Vertex'); f, _, _ = self.select('Fragment')
            for t in v:
                q = coordinate_candidates('Vertex', self.refs['Vertex'], t)
                r = q['origins']['variant']
                self.assertEqual(r['opposite_stage_prefix'], 1)
                self.assertEqual(r['size_candidate_in_observed_domain'], 1)
                self.assertFalse(q['descriptor_coordinates_calibrated'])
            for i, t in enumerate(f):
                q = coordinate_candidates('Fragment', self.refs['Fragment'], t); r = q['origins']['variant']
                self.assertEqual(r['opposite_stage_prefix'], 1)
                self.assertEqual(r['group_provenance_ambiguous'], 1)
                self.assertEqual(r['exact_gt_observed_coordinate_hypothesis' if i < 2 else 'other_binding_in_observed_set'], 1)
                self.assertNotIn('unique_coordinate_and_retained_size_candidate', r)
                self.assertNotIn('FixtureFragment', str(q))

        def test_selected_truncation_rejected(self):
            self.entries[1] = (None, blob()[:-1])
            with self.assertRaises(ValueError): self.select('Vertex')

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from tools.white_mesh_batch import wm02_case2_uniform_metadata as metadata
    from tools.white_mesh_batch.wm02_ubo_coordinate_candidates import coordinate_candidates
    raise SystemExit(run(metadata, coordinate_candidates, parse_parameter_blob))
