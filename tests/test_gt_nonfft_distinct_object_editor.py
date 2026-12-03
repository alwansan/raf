import unittest
from scripts.gt_nonfft_distinct_object_editor import assemble,body,admit
def raw(n):return ("#pragma kernel "+n+"\n#pragma only_renderers vulkan\n#pragma target 5.0\n[numthreads(1,1,1)] void "+n+"(){}\n").encode()
class Controls(unittest.TestCase):
    def test_assembly(self):
        p,d,c=assemble([("A",raw("A"),False),("B",raw("B"),False)])
        self.assertIn(b"#pragma kernel A GT_OBJECT_SLOT_0\n",p);self.assertIn(b"#pragma kernel B GT_OBJECT_SLOT_1\n",p)
        self.assertIn(body(raw("A"),"A"),p);self.assertFalse(d);self.assertEqual(c,0)
    def test_file_scope(self):
        p,d,c=assemble([("A",raw("A"),True),("B",raw("B"),False)])
        self.assertTrue(d);self.assertEqual(c,1);self.assertEqual(p.count(b"#pragma use_dxc\n"),1)
    def test_repeat_rejected(self):
        with self.assertRaises(ValueError):assemble([("A",raw("A"),False)]*2)
    def test_wrong_header(self):
        with self.assertRaises(ValueError):body(raw("A"),"B")
    def test_reserved_macro(self):
        with self.assertRaises(ValueError):assemble([("A",raw("A")+b"GT_OBJECT_SLOT_1",False)])
    def test_embedded_pragma(self):
        with self.assertRaises(ValueError):body(raw("A")+b"#pragma target 4.0\n","A")
    def test_wrong_prior(self):
        with self.assertRaises(ValueError):admit({"actual_run":0})
