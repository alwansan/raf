import unittest
from tools.gt_fire34_compiled_bundle.audit import route_modules,compare,census,NAMES
from tools.gt_fire34_dynamic_numeric.test_audit import FIXTURE
def module(model,id):return dict(model=model,raw=id,canonical=id,counts={})
def tree():
    rows=[dict(m_KeywordIndices=[],m_BlobIndex=0),dict(m_KeywordIndices=[0],m_BlobIndex=1)]
    return dict(m_KeywordNames=["FEATURE"],m_SubShaders=[dict(m_Passes=[dict(m_Type=0,progVertex=dict(m_SubPrograms=rows),progFragment=dict(m_SubPrograms=[]))])])
def data():return [(None,[module(0,"v0"),module(4,"f0")]),(None,[module(0,"v1"),module(4,"f1")])]
class Bundle(unittest.TestCase):
    def test_combined_routes(self):
        x,n,c=route_modules(tree(),data(),"FEATURE",lambda x:x)
        self.assertEqual((len(x),n,c),(4,2,True))
    def test_missing_or_ambiguous_stage(self):
        a=data();a[1][1].pop()
        with self.assertRaisesRegex(ValueError,"missing_or_ambiguous_stage"):route_modules(tree(),a,"FEATURE",lambda x:x)
        a=data();a[1][1].append(module(4,"other"))
        with self.assertRaisesRegex(ValueError,"missing_or_ambiguous_stage"):route_modules(tree(),a,"FEATURE",lambda x:x)
    def test_aba_and_other_route(self):
        a,_,_=route_modules(tree(),data(),"FEATURE",lambda x:x)
        v={k:dict(a) for k in NAMES};v["fixed_reemit"][(True,4)]=module(4,"b")
        q=compare(v,True);self.assertTrue(q["canonical_aba_all_routes_and_stages"])
        self.assertTrue(q["alternate_fragment_canonical_parity"]);self.assertFalse(q["saved_reemit_fragment_canonical_equal"])
        v["fixed_restored"][(True,4)]=module(4,"c")
        self.assertFalse(compare(v,True)["canonical_aba_all_routes_and_stages"])
    def test_load_census(self):
        q=census(FIXTURE);self.assertEqual(q["uniform_loads"],1)
        self.assertEqual(q["sample_operations"],1);self.assertEqual(q["input_loads"],2)
if __name__=="__main__":unittest.main()
