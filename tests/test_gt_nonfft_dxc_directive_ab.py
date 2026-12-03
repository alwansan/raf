import unittest
from scripts.gt_nonfft_dxc_directive_ab import variant,row,DIRECTIVE

BASE=b"#pragma kernel Kernel\n#pragma only_renderers vulkan\n#pragma target 5.0\n[numthreads(1,1,1)] void Kernel(){}\n"
class Controls(unittest.TestCase):
    def test_reversible(self):
        b=variant(BASE);self.assertEqual(b.replace(DIRECTIVE,b"",1),BASE)
    def test_existing_directive_rejected(self):
        with self.assertRaises(ValueError):variant(BASE+DIRECTIVE)
    def test_wrong_renderer_rejected(self):
        with self.assertRaises(ValueError):variant(BASE.replace(b"vulkan",b"d3d11"))
    def test_valid_row(self):
        r=dict(apiState=3,errors=1,warnings=0,other=0,errorMask=2,fineMask=8,workgroupExact=False)
        self.assertEqual(row(r),r)
    def test_unlinked_fine_mask_rejected(self):
        with self.assertRaises(ValueError):row(dict(apiState=3,errors=0,warnings=0,other=0,errorMask=0,fineMask=8,workgroupExact=True))
