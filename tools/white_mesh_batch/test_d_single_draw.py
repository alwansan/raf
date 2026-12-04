import unittest
from copy import deepcopy
from tools.white_mesh_batch.d_single_draw import select

class Selection(unittest.TestCase):
    def setUp(self):
        self.p={"selected":[{"material":["o",i],"material_refs":[["o",i]]} for i in range(1,6)]}
        self.p["selected"][-1]["material_refs"]=[["o",5],["x",8],["y",9]]
        self.c={"candidate":{"material":["o",2]}}
    def test_exact_three_new_single_materials(self):
        self.assertEqual([q["material"][1] for q in select(self.p,self.c)],[1,3,4])
    def test_no_repeat_or_fake_single_for_multi(self):
        self.c["candidate"]["material"]=["o",5]
        with self.assertRaisesRegex(ValueError,"D_draw_target_population"):select(self.p,self.c)
    def test_population_drift(self):
        p=deepcopy(self.p);p["selected"][-1]["material_refs"]=[["o",5]]
        with self.assertRaisesRegex(ValueError,"D_draw_target_population"):select(p,self.c)
