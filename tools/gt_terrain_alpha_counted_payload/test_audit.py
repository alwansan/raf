import unittest
import yaml
from tools.gt_terrain_alpha_counted_payload import audit as a

def fields(s):
    return a.prev.node_mapping(yaml.compose(s,Loader=yaml.BaseLoader))

def passing():
    return {"native_alpha_documents_compared":66,"payload_states":{"serialized_bytes_sha256_equal":66},
            "serialized_alpha_payloads_equal":66,"integer_observations_equal":396,
            "integer_field_states":{k:{"integer_equal":66} for k in a.FIELDS},
            "representation_states":{"counted_hex_length_verified":66}}

class Controls(unittest.TestCase):
    def test_exact_pinned_plan(self):
        counts,rows,_,_=a.plan()
        self.assertEqual(len(rows),32)
        self.assertEqual(sum(counts.values()),33)
    def test_preserve_leading_zero_and_numeric_only_hex(self):
        s=a.prev.snapshot({"image data":b"\x00\x12\x34"})
        self.assertEqual(a.compare_bytes(s,fields("image data: 3\n_typelessdata: 001234")),
                         ("counted_hex_length_verified","serialized_bytes_sha256_equal"))
    def test_wrong_count(self):
        for count in ("1","4"):
            self.assertEqual(a.counted_bytes(fields(f"image data: {count}\n_typelessdata: 001234")),
                             ("declared_count_hex_length_drift",None))
    def test_invalid_counts(self):
        for raw in ("0","-1","03","3.0","true","67108865","9999999999","[3]"):
            state,data=a.counted_bytes(fields(f"image data: {raw}\n_typelessdata: 001234"))
            self.assertIsNone(data)
    def test_invalid_hex_or_missing_fields(self):
        for raw in ("image data: 3","_typelessdata: 001234","image data: 3\n_typelessdata: [0, 18, 52]",
                    "image data: 3\n_typelessdata: 00123","image data: 3\n_typelessdata: '00 1234'",
                    "image data: 3\n_typelessdata: 00123z","image data: 001234"):
            self.assertIsNone(a.counted_bytes(fields(raw))[1])
    def test_byte_mismatch_and_length_mismatch(self):
        s=a.prev.snapshot({"image data":b"\x00\x12\x34"})
        self.assertEqual(a.compare_bytes(s,fields("image data: 3\n_typelessdata: 001235"))[1],"serialized_bytes_drift")
        self.assertEqual(a.compare_bytes(s,fields("image data: 2\n_typelessdata: 0012"))[1],"byte_length_drift")
    def test_prior_direct_rejection_unchanged(self):
        s=a.prev.snapshot({"image data":b"\x00\x12\x34"})
        self.assertEqual(a.prev.compare_bytes(s,fields("image data: 3\n_typelessdata: 001234")),"counted_representation_unproven")
    def test_gate_not_weakened(self):
        self.assertTrue(a.qualified(passing()))
        for k in ("native_alpha_documents_compared","serialized_alpha_payloads_equal","integer_observations_equal"):
            q=passing();q[k]-=1
            self.assertFalse(a.qualified(q))
        q=passing();q["representation_states"]={"counted_hex_length_verified":65,"declared_count_hex_length_drift":1}
        self.assertFalse(a.qualified(q))
