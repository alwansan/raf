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
        self.assertIn("if(images[i].layout!=VK_IMAGE_LAYOUT_UNDEFINED&&images[i].layout!=layout)",s)
        self.assertIn("if(!all){fail(102);return;}",s)
        self.assertIn("infos[i].imageLayout=requested[i]",s)
        self.assertIn("GTObserve",s)

    def test_observer_records_only_actual_barriers(self):
        source=Path("tools/gt_fft_live_module/layer.cpp").read_text()
        out=layer(source)
        self.assertIn('downstream<PFN_vkCmdPipelineBarrier>(d,"vkCmdPipelineBarrier")(c,src,dst,flags',out)
        self.assertIn("d->barriers.erase(c)",out)
        self.assertIn("GTFFTBarrierSelfTest",out)
        self.assertIn("GTFFTBarrierEvidence",out)
        self.assertIn("e.oldLayout!=VK_IMAGE_LAYOUT_UNDEFINED",out)
        self.assertNotIn("half_patch",out)
