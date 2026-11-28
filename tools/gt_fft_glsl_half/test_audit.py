import unittest
from tools.gt_fft_glsl_half.audit import CANARY, change_layout, require_format, without_storage_format, same_bindings

class LayoutTests(unittest.TestCase):
    def test_four_formats_only_declaration_changes(self):
        for fmt in ("rgba32f","rgba16f","rg32f","rg16f"):
            out,addr=change_layout(CANARY,fmt)
            self.assertEqual(addr,(0,2))
            self.assertEqual(out,CANARY.replace(b"binding=2,rgba32f",b"binding=2,"+fmt.encode()))
    def test_formatless(self):
        raw=CANARY.replace(b",rgba32f",b"")
        out,addr=change_layout(raw,"rg16f")
        self.assertEqual(addr,(0,2))
        self.assertEqual(out,raw.replace(b"binding=2)",b"binding=2, rg16f)"))
    def test_wrong_image_or_duplicate(self):
        for raw in (CANARY.replace(b"image2D Output",b"uimage2D Output"),
                    CANARY.replace(b"void main()",b"layout(set=0,binding=3) uniform writeonly image2D Extra;\nvoid main()"),
                    CANARY.replace(b"binding=2,rgba32f",b"binding=2,binding=3,rgba32f"),
                    CANARY.replace(b"rgba32f",b"r32ui")):
            with self.assertRaises(ValueError):
                change_layout(raw,"rg16f")
    def test_read_rejected(self):
        with self.assertRaises(ValueError):
            change_layout(CANARY.replace(b"texelFetch(A,p,0)",b"imageLoad(Output,p)"),"rg16f")
    def test_negative_formats(self):
        require_format({"format_enum":7},"rg16f")
        require_format({"format_enum":2},"rgba16f")
        for enum,fmt in ((6,"rg16f"),(1,"rgba16f"),(2,"rg16f"),(7,"rgba16f")):
            with self.assertRaises(ValueError):
                require_format({"format_enum":enum},fmt)
    def test_descriptor_abi_controls(self):
        a=dict(set=0,binding=2,sampled_enum=2,dimension_enum=1,arrayed=0,multisampled=0,scalar_kind="float",scalar_bits=32,format_enum=6,depth_enum=2)
        b=dict(a,format_enum=7,depth_enum=0)
        self.assertTrue(same_bindings([a],[b]))
        self.assertFalse(same_bindings([a],[dict(b,binding=3)]))
        self.assertEqual(without_storage_format([a]),without_storage_format([dict(a,format_enum=7)]))
        self.assertNotEqual(without_storage_format([a]),without_storage_format([dict(a,depth_enum=0)]))

if __name__=="__main__":
    unittest.main()
