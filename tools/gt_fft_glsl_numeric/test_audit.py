import unittest
from pathlib import Path
from tools.gt_fft_glsl_numeric import audit as a

class NumericTests(unittest.TestCase):
    def test_historical(self):
        for fmt in a.FORMATS:
            r=a.historical(fmt)
            self.assertEqual(len(r["oracle_commitments"]),10)
            self.assertEqual(len(r["oracle_module_pins"]),4)
    def test_bindings(self):
        rows=[dict(set=0,binding=i,sampled_enum=1 if i<2 else 2,format_enum=0 if i<2 else 7) for i in range(3)]
        a.binding_contract(rows,7)
        with self.assertRaises(ValueError):a.binding_contract(rows,2)
        bad=[dict(x) for x in rows];bad[1]["binding"]=3
        with self.assertRaises(ValueError):a.binding_contract(bad,7)
    def test_host(self):
        s=a.host_source(Path("scripts/a1_fft_two_pass_vulkan.cpp").read_text())
        self.assertIn("enabled.shaderStorageImageExtendedFormats=VK_TRUE;",s)
        self.assertIn('t==1?selectFormat(imageFormat.componentBytes==2?"rgba16f":"rgba32f"):imageFormat',s)
        self.assertIn("size_t(w)*imageFormat.stride()",s)
if __name__=="__main__":unittest.main()
