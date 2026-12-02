import hashlib
import unittest
import yaml
from tools.gt_terrain_height_values import audit as a

def fields(s):
    return a.payload.node_mapping(yaml.compose(s,Loader=yaml.BaseLoader))

def fixture(values=(0,1,-1,-32768)):
    return {"m_Heightmap":{"m_Resolution":2,"m_Heights":list(values),
                          "m_Scale":{"x":1.25,"y":2.5,"z":3.75}}}

def passing():
    return {"terrain_documents_compared":33,"source_sample_count":132,
            "height_sample_states":{"height_sample_sha256_equal":33},
            "resolution_states":{"resolution_equal":33},
            "scale_field_states":{k:{"float32_equal":33} for k in a.AXES},
            "height_arrays_equal":33,"resolution_values_equal":33,"scale_values_equal":99}

class Controls(unittest.TestCase):
    def test_exact_plan(self):
        counts,rows=a.plan()
        self.assertEqual(len(rows),32)
        self.assertEqual(sum(counts.values()),33)
    def test_signed_little_endian(self):
        q=a.source_height(fixture())
        self.assertEqual(q["sha256"],hashlib.sha256(bytes.fromhex("00000100ffff0080")).digest())
        self.assertEqual(a.export_samples(fields("m_Heights: 00000100ffff0080"),q),"height_sample_sha256_equal")
    def test_sample_order_and_byte_drift(self):
        q=a.source_height(fixture())
        self.assertEqual(a.export_samples(fields("m_Heights: 01000000ffff0080"),q),"height_sample_bytes_drift")
        self.assertEqual(a.export_samples(fields("m_Heights: 00000100ffff0000"),q),"height_sample_bytes_drift")
    def test_sample_bounds_and_shape(self):
        for vals in ((1,2,3),(0,1,2,32768),(0,1,2,-32769),(0,1,2,True)):
            with self.assertRaises(Exception):a.source_height(fixture(vals))
        q=a.source_height(fixture())
        self.assertEqual(a.export_samples(fields("m_Heights: 00000100"),q),"height_sample_count_drift")
        for raw in ("[0, 1, -1, -32768]","00000","00000100ffff008z"):
            self.assertEqual(a.export_samples(fields("m_Heights: "+raw),q),"height_hex_shape_unproven")
    def test_resolution(self):
        q=a.source_height(fixture())
        self.assertEqual(a.export_resolution(fields("m_Resolution: 2"),q),"resolution_equal")
        self.assertEqual(a.export_resolution(fields("m_Resolution: 3"),q),"resolution_drift")
        self.assertEqual(a.export_resolution(fields("m_Resolution: true"),q),"resolution_shape_unproven")
    def test_exact_scale(self):
        q=a.source_height(fixture())
        self.assertEqual(a.export_scale(fields("m_Scale: {x: 1.25, y: 2.5, z: 3.75}"),q),{k:"float32_equal" for k in a.AXES})
        self.assertEqual(a.export_scale(fields("m_Scale: {x: 1.5, y: 2.5, z: 3.75}"),q)["x"],"float32_drift")
        self.assertEqual(a.export_scale(fields("m_Scale: {x: .nan, y: 2.5, z: 3.75}"),q)["x"],"float32_shape_unproven")
    def test_strict_gate(self):
        self.assertTrue(a.qualified(passing()))
        for k in ("terrain_documents_compared","height_arrays_equal","resolution_values_equal","scale_values_equal"):
            q=passing();q[k]-=1
            self.assertFalse(a.qualified(q))
        q=passing();q["height_sample_states"]={"height_sample_sha256_equal":32,"height_sample_bytes_drift":1}
        self.assertFalse(a.qualified(q))
