import unittest
from pathlib import Path
from tools.gt_fft_unity_native_half.audit import layer,load_pin

class NativeHalfTests(unittest.TestCase):
    def test_exact_feature_observation(self):
        s=Path("tools/gt_fft_live_module/layer.cpp").read_text()
        out=layer(s)
        self.assertIn("shaderStorageImageExtendedFormats",out)
        self.assertIn("GT_FFT_FEATURE_DIR",out)
        self.assertNotIn("half_patch",out)
        self.assertIn("auto result=downstream<PFN_vkCreateComputePipelines>",out)
    def test_missing_anchor(self):
        with self.assertRaises(ValueError):layer("missing")
    def test_numeric_receipt(self):
        p=load_pin()
        self.assertEqual(p["exact_cases"],8)
        self.assertEqual([x["slot"] for x in p["modules"]],[6,7,16,17])

    def test_native_access_separation(self):
        s=Path("tools/gt_fft_unity_native_half/plugin.cpp").read_text()
        self.assertIn("kUnityVulkanResourceAccess_ObserveOnly",s)
        self.assertIn("AccessRenderBufferTexture",s)
        self.assertIn("if(!accessed){fail(70+i);return;}",s)
        self.assertIn("if(images[i].layout!=layout){fail(90+i);return;}",s)
        self.assertIn("GTObserve",s)
