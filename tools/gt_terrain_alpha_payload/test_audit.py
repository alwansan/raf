import hashlib
import tempfile
import unittest
from pathlib import Path
import yaml
from tools.gt_terrain_alpha_payload import audit as a

def fields(s):
    return a.node_mapping(yaml.compose(s,Loader=yaml.BaseLoader))

def passing():
    return {"native_alpha_documents_compared":66,"payload_states":{"serialized_bytes_sha256_equal":66},
            "serialized_alpha_payloads_equal":66,"integer_observations_equal":396,
            "integer_field_states":{k:{"integer_equal":66} for k in a.FIELDS}}

class Controls(unittest.TestCase):
    def test_pinned_plan(self):
        counts,rows,_,_=a.plan()
        self.assertEqual(sum(counts.values()),33)
        self.assertEqual(len(rows),32)
    def test_hex_leading_zero_and_digits(self):
        s=a.snapshot({"image data":b"\x00\x12\x34"})
        self.assertEqual(a.compare_bytes(s,fields("image data: 001234")),"serialized_bytes_sha256_equal")
        self.assertEqual(a.compare_bytes(s,fields("image data: 001235")),"serialized_bytes_drift")
        self.assertEqual(a.compare_bytes(s,fields("image data: 0012")),"byte_length_drift")
    def test_unknown_representation(self):
        s=a.snapshot({"image data":b"abc"})
        for raw in ("image data: [1, 2, 3]","image data: 'abc'","image data: 2\n_typelessdata: 616263","other: 1"):
            self.assertNotEqual(a.compare_bytes(s,fields(raw)),"serialized_bytes_sha256_equal")
    def test_source_byte_ranges(self):
        self.assertEqual(a.source_bytes({"image data":[0,255]}),b"\x00\xff")
        for v in ([False],[256],[-1],[],["1"]):
            with self.assertRaises(Exception):a.source_bytes({"image data":v})
    def test_integer_no_coercion(self):
        s=a.snapshot({"image data":b"a","m_Width":32})
        self.assertEqual(a.compare_int(s,fields("m_Width: 32"),"m_Width"),"integer_equal")
        self.assertEqual(a.compare_int(s,fields("m_Width: 33"),"m_Width"),"integer_drift")
        for raw in ("m_Width: true","m_Width: 32.0","m_Width: 032","m_Width: 4294967296"):
            self.assertEqual(a.compare_int(s,fields(raw),"m_Width"),"export_integer_shape_unproven")
    def test_duplicate_alias_and_class(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.asset"
            head="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
            p.write_text(head+"--- !u!28 &7\nTexture2D:\n  image data: 0012\n")
            self.assertEqual(a.export_bytes(a.native_fields(p,28,7,"Texture2D")),("direct_hex_observed",b"\x00\x12"))
            with self.assertRaises(Exception):a.native_fields(p,156,7,"TerrainData")
            p.write_text(head+"--- !u!28 &7\nTexture2D:\n  image data: 0012\n  image data: 0034\n")
            with self.assertRaises(Exception):a.native_fields(p,28,7,"Texture2D")
            p.write_text(head+"--- !u!28 &7\nTexture2D:\n  first: &v 0012\n  image data: *v\n")
            with self.assertRaises(Exception):a.native_fields(p,28,7,"Texture2D")
    def test_fail_closed_qualification(self):
        self.assertTrue(a.qualified(passing()))
        for k in ("native_alpha_documents_compared","serialized_alpha_payloads_equal","integer_observations_equal"):
            q=passing();q[k]-=1
            self.assertFalse(a.qualified(q))
        q=passing();q["integer_field_states"]["m_Width"]={"integer_equal":65,"integer_drift":1}
        self.assertFalse(a.qualified(q))
