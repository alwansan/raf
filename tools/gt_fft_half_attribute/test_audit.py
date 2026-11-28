import unittest
from tools.gt_fft_half_attribute import audit as a

class Controls(unittest.TestCase):
    def test_exact_reversal_both_formats(self):
        for fmt,ty in (("RGHalf",b"float2"),("ARGBHalf",b"float4")):
            src=b"RWTexture2D<"+ty+b"> output : register(u2);\n"
            actual=a.annotate(src,fmt,1)
            self.assertEqual(actual,a.attribute(fmt)+src)
            self.assertEqual(actual.replace(a.attribute(fmt),b""),src)
    def test_wrong_storage_declaration_rejected(self):
        with self.assertRaises(ValueError):a.annotate(b"RWTexture2D<float4> output : register(u2);\n","RGHalf",1)
    def test_duplicate_or_missing_rejected(self):
        src=b"RWTexture2D<float4> output : register(u2);\n"
        with self.assertRaises(ValueError):a.annotate(src*2,"ARGBHalf",1)
        with self.assertRaises(ValueError):a.annotate(a.annotate(src,"ARGBHalf",1),"ARGBHalf",1)
    def test_authored_control_has_exact_storage_attribute(self):
        for fmt in a.FORMATS:
            self.assertEqual(a.control(fmt).count(a.attribute(fmt)),1)
            self.assertIn(b"#pragma only_renderers vulkan",a.control(fmt))
if __name__=="__main__":unittest.main()
