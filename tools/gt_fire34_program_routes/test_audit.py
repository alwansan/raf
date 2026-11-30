import unittest
from tools.gt_fire34_program_routes.audit import pair_stage_routes,classify_samples
def program(*keys):
    return {"m_PlayerSubPrograms":[[{"m_KeywordIndices":list(key)} for key in keys]]}
class RouteTest(unittest.TestCase):
    def test_exact_pairs_not_list_order(self):
        groups,common,v,f=pair_stage_routes(program((),(1,)),program((1,),()))
        self.assertEqual((len(common),v,f),(2,0,0))
        self.assertEqual(groups[0][common[0]][2],groups[1][common[0]][2])
    def test_unmatched_retained(self):
        _,common,v,f=pair_stage_routes(program((),(1,)),program((),(2,)))
        self.assertEqual((len(common),v,f),(1,1,1))
    def test_duplicate_and_missing_rejected(self):
        with self.assertRaisesRegex(ValueError,"^duplicate_stage_permutation$"):
            pair_stage_routes(program((),()),program(()))
        with self.assertRaisesRegex(ValueError,"^stage_variant_budget$"):
            pair_stage_routes(program(),program(()))
    def test_material_sample_identity(self):
        self.assertEqual(classify_samples([(0,2,69),(1,3,69),(0,2,72)],
            {0:"_Authored",1:"_Other"},{2:"sampler_Authored",3:"sampler_Other"},"_Authored"),2)
        self.assertEqual(classify_samples([(1,3,69)],{1:"_Other"},{3:"sampler_Other"},"_Authored"),0)
        with self.assertRaisesRegex(ValueError,"^sample_binding_mismatch$"):
            classify_samples([(0,2,69)],{0:"_Authored"},{2:"sampler_Other"},"_Authored")
