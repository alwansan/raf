import unittest
from scripts.gt_nonfft_joint_residual_ab import cap_cause,cbuffer_repair

class Controls(unittest.TestCase):
    def test_mask_only(self):
        self.assertEqual(cap_cause({1,56},{1},{1}),0)
    def test_other_only(self):
        self.assertEqual(cap_cause({1},{1,49},{1}),1)
    def test_both(self):
        self.assertEqual(cap_cause({1,56},{1,49},{1}),2)
    def test_identical_rejected(self):
        with self.assertRaises(ValueError):cap_cause({1},{1},{1})
    def test_cbuffer_declaration_only(self):
        x="cbuffer old : register(b0) { float4 member; };\n"
        self.assertEqual(cbuffer_repair(x,"old","original"),x.replace("old","original"))
    def test_cbuffer_collision_rejected(self):
        self.assertIsNone(cbuffer_repair("cbuffer old : register(b0) { float4 original; };","old","original"))
    def test_cbuffer_extra_use_rejected(self):
        self.assertIsNone(cbuffer_repair("cbuffer old : register(b0) { float4 member; };\nfloat old;","old","original"))
    def test_non_cbuffer_rejected(self):
        self.assertIsNone(cbuffer_repair("RWBuffer<float> old : register(u0);","old","original"))
