import unittest
from tools.gt_distinct_rank_candidate.audit import typed_material,value_observations,condition,remap_block,same_other_groups
from scripts.gt_original_921_keyword_routes import routed_stage
class CandidateTests(unittest.TestCase):
    def test_typed_material_preserves_number_types(self):
        x=typed_material("Material:\n  m_SavedProperties:\n    m_Floats:\n      - _F: 0.25\n    m_Ints:\n      - _I: 7\n    m_Colors:\n      - _C: {r: 1, g: 0, b: 0, a: 1}\n")
        self.assertIs(type(x["m_SavedProperties"]["m_Floats"][0]["_F"]),float)
        a={"m_SavedProperties":{"m_Floats":[["_F",.25]],"m_Ints":[["_I",7]],"m_Colors":[["_C",{"r":1,"g":0,"b":0,"a":1}]]}}
        self.assertTrue(all(v["status"]=="MATCH" for v in value_observations(a,x).values()))
    def test_duplicate_yaml_keys_rejected(self):
        with self.assertRaises(ValueError):typed_material("Material:\n  m_Floats: []\n  m_Floats: []\n")
    def test_isolated_container_failure(self):
        a={"m_SavedProperties":{"m_Floats":[["x",1]],"m_Ints":[],"m_Colors":[]}}
        b={"m_SavedProperties":{"m_Floats":{"x":"bad"},"m_Ints":[],"m_Colors":[]}}
        r=value_observations(a,b);self.assertEqual(r["float"]["status"],"value_schema_unresolved");self.assertEqual(r["color"]["status"],"MATCH")
    def test_remap_original_keyword_predicates_preserves_bodies(self):
        ns=["A","B","C"];keys=[[n for bit,n in enumerate(ns) if i&(1<<bit)] for i in range(8)]
        sel=["GT_ORIGINAL_921_P0_V%d"%i for i in range(1,8)]
        code="#pragma multi_compile __ "+" ".join(sel)+"\n"+routed_stage(
            [{"enabled":[sel[i-1]] if i else [],"program":i} for i in range(8)],sel,{i:"BODY%d"%i for i in range(8)})
        row={"keyword_universe":[{"name":n} for n in ns],"routes":[{"enabled":k} for k in keys]}
        out=remap_block(code,row,0)
        self.assertNotIn("GT_ORIGINAL_921_",out);self.assertEqual(out.count("#error Unmapped_original_keyword_set"),1)
        for i,k in enumerate(keys):
            self.assertIn(("#if " if not i else "#elif ")+condition(ns,k)+"\nBODY%d"%i,out)
        with self.assertRaises(ValueError):remap_block(code.replace("#error Unmapped_original_keyword_set","BODY0"),row,0)
    def test_other_groups_compare_ignores_only_exclusive_classification(self):
        g={"material_documents":1,"renderer_slots":2,"scene_slots":1,"prefab_slots":1,"other_slots":0,"renderer_objects":2,"exclusive_dummy_renderer_objects":0}
        self.assertTrue(same_other_groups([("a",g),("b",g)],[("b",dict(g,exclusive_dummy_renderer_objects=1))],"a"))
        self.assertFalse(same_other_groups([("a",g),("b",g)],[("b",dict(g,renderer_slots=3))],"a"))
if __name__=="__main__":unittest.main()
