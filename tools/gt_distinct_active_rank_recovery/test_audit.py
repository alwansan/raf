import unittest
from tools.gt_distinct_active_rank_recovery.audit import choose_rank,compare_map,scalar_map,material_values,check_texture_slot,f32

class DistinctRankTests(unittest.TestCase):
    def rank_fixture(self):
        row=dict(source_rank=2,actual_export_rank=3,source_scene_slots=121,renderer_slots=254,material_documents=14)
        return {("owner",7):({"program_status":"dummy"},row)},dict(rank_rows=[dict(row)])
    def test_exact_distinct_rank_and_fanout(self):
        idx,prior=self.rank_fixture();self.assertEqual(choose_rank(idx,prior)[0],("owner",7))
        idx[("owner",7)][1]["renderer_slots"]=253
        with self.assertRaisesRegex(ValueError,"distinct_rank_shape"):choose_rank(idx,prior)
    def test_no_rank_one_substitute(self):
        idx,prior=self.rank_fixture();idx[("owner",7)][1]["source_rank"]=1
        with self.assertRaisesRegex(ValueError,"distinct_rank_identity"):choose_rank(idx,prior)
    def test_bit_exact_properties(self):
        self.assertEqual(scalar_map([["a",.25]],False),scalar_map({"a":.25},True))
        self.assertEqual(compare_map({"a":f32(.25)},{"a":f32(.5)})["changed"],1)
        self.assertEqual(compare_map({"a":1},{"b":1}),dict(source=1,exported=1,matched=0,missing=1,unexpected=1,changed=0))
    def test_duplicate_nonfinite_integer_rejected(self):
        for data,integer in (([["a",1],["a",2]],False),([["a",float("inf")]],False),([["a",1.25]],True)):
            with self.assertRaises(ValueError):scalar_map(data,False,integer)
    def test_exact_texture_pointer_and_uv(self):
        u=(1.,1.,0.,0.);g="a"*32;tx={(28,"owner",7):(9,g,"3")}
        args=("owner",g,[],tx,lambda k:"Texture2D")
        self.assertEqual(check_texture_slot(((0,7),u),((9,g,3),u),*args),"texture2d_pointer_exact")
        self.assertEqual(check_texture_slot(((0,7),u),((8,g,3),u),*args),"pointer_mismatch")
        self.assertEqual(check_texture_slot(((0,7),u),((9,g,3),(1.,1.,.5,0.)),*args),"uv_mismatch")
    def test_unknown_and_other_class_not_texture_match(self):
        u=(1.,1.,0.,0.);g="a"*32
        self.assertEqual(check_texture_slot(((0,7),u),((9,g,3),u),"owner",g,[],{},lambda k:None),"target_owner_or_class_unverified")
        self.assertEqual(check_texture_slot(((0,7),u),((9,g,3),u),"owner",g,[],{},lambda k:"Texture2DArray"),"other_typed_texture_class_unverified")
        self.assertEqual(check_texture_slot(((0,0),u),((0,"0"*32,0),u),"owner",g,[],{},lambda k:None),"null_exact")
if __name__=="__main__":unittest.main()
