import copy
import json
import tempfile
import unittest
from pathlib import Path
from detail_export_identity import candidate, join, normalize_target, output_kind, report

A, B, C = ('synthetic_terrain', 1), ('synthetic_tex', 2), ('synthetic_tex', 3)
G, H, I = 'a'*32, 'b'*32, 'c'*32
P, Q, R = (G, 15600000, 2), (H, 2800000, 3), (I, 2800000, 2)
D = {'m_TextureFormat': 12, 'm_LightmapFormat': 0, 'm_ColorSpace': 1}


def row(key, cls, p):
    return {'class_id': cls, 'source': {'owner': key[0], 'path_id': key[1]},
            'export': dict(zip(('guid', 'file_id', 'type'), p))}


class Helper:
    # Deliberately synthetic implementation of the reviewed helper interface.
    def same_instance(self, t, w, b):
        if not t['export_instance'] == w['export_instance'] == b['export_instance'] or not w['objects']:
            raise ValueError('private marker')
    def trace_pointer(self, p):
        if set(p) != {'guid', 'file_id', 'type'}:
            raise ValueError('pointer')
        return p['guid'], p['file_id'], p['type']
    def export_pointer(self, p):
        if set(p) == {'fileID'}:
            return ('local', p['fileID'], 0) if p['fileID'] else None
        if set(p) != {'guid', 'fileID', 'type'}:
            raise ValueError('pointer')
        return p['guid'], p['fileID'], p['type']
    def file_for_guid(self, root, guid, allowed):
        hits = [p for p in root.iterdir() if p.stem == guid and p.suffix in allowed]
        if len(hits) != 1:
            raise ValueError('private path')
        return hits[0]
    def doc_body(self, path, cid, fid, name):
        if path.read_text() != f'{cid}:{fid}:{name}':
            raise ValueError('private document')
        return {}


class Tests(unittest.TestCase):
    def setUp(self):
        self.h = Helper()
        self.t, self.w, self.b = ({'schema_version': 1, 'export_instance': 'd'*32, 'objects': []} for _ in range(3))
        self.t.update(objects=[row(A, 156, P)], nonexportable_terrain_data_objects_skipped=0)
        self.w['objects'] = [row(A, 21, P)]
        self.b.update(objects=[row(B, 28, Q), row(C, 28, R)], nonexportable_texture_objects_skipped=0)
    def run_join(self):
        return join(self.t, self.w, self.b, {A}, {B, C}, self.h)
    def test_join(self):
        self.assertEqual(self.run_join(), ({A: P}, {B: Q, C: R}))
    def test_missing_texture_is_not_guessed(self):
        self.b['objects'].pop()
        self.assertEqual(self.run_join()[1], {B: Q})
    def test_other_instance(self):
        self.b['export_instance'] = 'e'*32
        with self.assertRaises(ValueError): self.run_join()
    def test_bad_schema(self):
        self.b['schema_version'] = True
        with self.assertRaises(ValueError): self.run_join()
    def test_missing_terrain(self):
        self.t['objects'].clear()
        with self.assertRaises(ValueError): self.run_join()
    def test_duplicate_source(self):
        self.b['objects'].append(self.b['objects'][0])
        with self.assertRaises(ValueError): self.run_join()
    def test_unselected_alias(self):
        self.b['objects'].append(row(('synthetic_other', 4), 28, Q))
        with self.assertRaises(ValueError): self.run_join()
    def test_cross_class_alias(self):
        self.b['objects'][0] = row(B, 28, P)
        with self.assertRaises(ValueError): self.run_join()
    def test_wrong_class(self):
        self.b['objects'][0]['class_id'] = 187
        with self.assertRaises(ValueError): self.run_join()
    def test_terrain_skip(self):
        self.t['nonexportable_terrain_data_objects_skipped'] = 1
        with self.assertRaises(ValueError): self.run_join()
    def test_invalid_pointer(self):
        self.b['objects'][0]['export']['file_id'] = True
        with self.assertRaises(ValueError): self.run_join()
    def test_external_pointer(self):
        self.assertEqual(normalize_target({'guid': H, 'fileID': 2800000, 'type': 3}, P, {B: Q}, self.h), B)
    def test_local_pointer(self):
        self.assertEqual(normalize_target({'fileID': 2800000}, P, {B: (G, 2800000, 2)}, self.h), B)
    def test_local_pointer_wrong_file(self):
        with self.assertRaises(ValueError): normalize_target({'fileID': 2800000}, P, {B: Q}, self.h)
    def test_null_texture(self):
        with self.assertRaises(ValueError): normalize_target({'fileID': 0}, P, {B: Q}, self.h)
    def test_route_candidate(self):
        self.assertEqual(candidate(D), ('bc3_color_srgb', 'recognized_tuple'))
        self.assertEqual(candidate({}), ('unproven', 'field_missing'))
        self.assertEqual(candidate(dict(D, m_ColorSpace=True)), ('unproven', 'field_type_unproven'))
        self.assertEqual(candidate(dict(D, m_ColorSpace=9)), ('unproven', 'tuple_unproven'))
    def test_native_output(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp); (p / (I+'.asset')).write_text('28:2800000:Texture2D')
            self.assertEqual(output_kind(p, R, self.h, None), 'native_texture_document')
            (p / (I+'.asset')).write_text('187:2800000:Texture2DArray')
            self.assertEqual(output_kind(p, R, self.h, None), 'output_unproven')
    def test_png_output(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp); (p / (H+'.png')).write_bytes(b'\x89PNG\r\n\x1a\nfixture')
            meta = lambda _: {'guid': H, 'TextureImporter': {}}
            self.assertEqual(output_kind(p, Q, self.h, meta), 'png_texture_importer')
            self.assertEqual(output_kind(p, Q, self.h, lambda _: {'guid': H, 'NativeFormatImporter': {}}), 'output_unproven')
            self.assertEqual(output_kind(p, (H, 1, 3), self.h, meta), 'output_unproven')
            self.assertEqual(output_kind(p, Q, self.h, lambda _: {'guid': I, 'TextureImporter': {}}), 'output_unproven')
            (p / (H+'.png')).write_bytes(b'not png')
            self.assertEqual(output_kind(p, Q, self.h, meta), 'output_unproven')
    def test_other_and_missing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp); (p / (H+'.dds')).write_bytes(b'fixture')
            self.assertEqual(output_kind(p, Q, self.h, None), 'other_output_unproven')
            self.assertEqual(output_kind(p, R, self.h, None), 'output_unproven')
    def test_weighted_partition(self):
        q = report({B: (10, D), C: (186, {})}, {B: Q}, lambda _: 'png_texture_importer')
        self.assertEqual(q['weighted_output_states'], {'png_texture_importer': 10, 'missing_trace': 186})
        self.assertEqual(q['source_candidate_routes'], {'bc3_color_srgb': 1, 'unproven': 1})
        self.assertFalse(q['texture_payload_verified'])
    def test_no_exception_leak(self):
        def fail(_): raise RuntimeError('/private/path/secret')
        q = report({B: (1, D)}, {B: Q}, fail)
        self.assertEqual(q['output_states'], {'output_unproven': 1})
        self.assertNotIn('private', json.dumps(q)); self.assertNotIn('synthetic', json.dumps(q))
    def test_cohort_shape(self):
        keys = [('synthetic_tex', k+1) for k in range(13)]
        src = {k: (16 if i == 0 else 15, D if i < 6 else {}) for i, k in enumerate(keys)}
        q = report(src, {}, None)
        self.assertEqual(q['source_candidate_routes'], {'bc3_color_srgb': 6, 'unproven': 7})
        self.assertEqual(q['weighted_output_states'], {'missing_trace': 196})


if __name__ == '__main__':
    unittest.main()
