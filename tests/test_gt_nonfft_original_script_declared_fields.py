import unittest
from scripts.gt_nonfft_original_script_declared_fields import provider_name,compressed_uint,direct_class_typeref,classify_field_names

class Controls(unittest.TestCase):
    def test_exact_provider_names(self):
        self.assertEqual(provider_name("Fixture"),"Fixture.dll")
        self.assertEqual(provider_name("Fixture.dll"),"Fixture.dll")
    def test_reject_path_escape(self):
        for x in ("../Fixture","x\\y","x:y","x\ny","",".",".."):
            self.assertIsNone(provider_name(x))
    def test_compressed_integer(self):
        for raw,n in ((b"\x7f",127),(b"\x80\x80",128),(b"\xc0\x00\x40\x00",16384)):
            self.assertEqual(compressed_uint(raw),n)
    def test_reject_noncanonical_or_truncated(self):
        for raw in (b"",b"\x80",b"\x80\x01",b"\xc0\x00\x00\x01",b"\xe0\x00\x00\x00",b"\x01\x02"):
            self.assertIsNone(compressed_uint(raw))
    def test_direct_typeref(self):
        self.assertEqual(direct_class_typeref(b"\x06\x12\x05"),1)
        self.assertEqual(direct_class_typeref(b"\x06\x12\x80\x81"),32)
    def test_reject_wrong_kind(self):
        for raw in (b"\x06\x12\x04",b"\x06\x12\x06",b"\x06\x12\x01",b"\x06\x1d\x12\x05",b"\x06\x12\x05\x00"):
            self.assertIsNone(direct_class_typeref(raw))
    def test_field_partition(self):
        self.assertEqual(classify_field_names(["a","A","b","c"],["a","b","b","c"]),[1,1,2])
