import unittest
from tools.white_mesh_batch.wm01_authored_descriptor_census import history,source,projection,characterize,exact_rows
class AuthoredDescriptorCensus(unittest.TestCase):
    def test_history(self):history()
    def test_cases(self):
        for mode in ("dxc","default"):
            a=source(mode,"base");b=source(mode,"reversed_cb")
            self.assertIn(b"Hidden/WM01/AuthoredDescriptor/",a)
            self.assertEqual(b"#pragma use_dxc vulkan" in b,mode=="dxc")
            self.assertIn(b"cbuffer CalV",b);self.assertIn(b"cbuffer CalF",b)
            self.assertLess(b.index(b"TextureCube<float4>"),b.index(b"Texture2D<float4>"))
            self.assertIn(b"_CalF*0.125",b)
    def test_projections(self):
        self.assertEqual(projection(0x00030207,"low8"),7)
        self.assertEqual(projection(0x00030207,"bits8_8"),2)
        self.assertEqual(projection(0x00030207,"bits16_8"),3)
    def test_no_direct_packing_assumption(self):
        q=characterize([dict(image_index=0x0307,image_binding=7,image_set=3,sampler_index=0x0308,sampler_binding=8,sampler_set=3)])
        self.assertEqual(q["image_binding_projections"],["low8"])
        self.assertIn("bits8_8",q["image_set_bit_projections"])
    def test_authored_oracle_rejects_unknown_names(self):
        imgs=[dict(kind="separate_images",type=t,set=2,binding=b,array=[]) for t,b in (("texture2D",2),("texture3D",4),("textureCube",6))]
        sams=[dict(kind="separate_samplers",type="sampler",set=2,binding=b,array=[]) for b in (3,5,7)]
        mod=dict(descriptors=imgs+sams,sampled_pairs=dict(pairs=[[[2,b],[2,b+1]] for b in (2,4,6)],unknown=0,total=3))
        table={0x102:("_Cal2D",0x103),0x104:("_Cal3D",0x105),0x106:("_CalCube",0x107)}
        self.assertEqual(len(exact_rows([table],[mod])),3)
        table[0x102]=("unknown",0x103)
        with self.assertRaises(ValueError):exact_rows([table],[mod])
