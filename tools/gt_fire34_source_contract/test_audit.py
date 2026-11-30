import unittest
from tools.gt_fire34_source_contract.audit import select,slot_contract,pass_contract,EXPECTED_RANKS

class Fire34Test(unittest.TestCase):
    def fixture(self):
        ranks={i:n for i,n in enumerate(EXPECTED_RANKS)}
        rows=[(s,("private",s,i),2,{tag}) for s,tag in [(1,"fire_like"),(2,"smoke_like")] for i in range(17)]
        return ranks,rows
    def test_select_tied_rank_from_exact_hint_coverage(self):
        ranks,rows=self.fixture()
        self.assertEqual(select(ranks,rows),1)
        self.assertEqual(select(ranks,list(reversed(rows))),1)
    def test_missing_or_duplicate_rejected(self):
        ranks,rows=self.fixture()
        for rr in (rows[:-1],rows+[rows[0]]):
            with self.assertRaises(ValueError):select(ranks,rr)
    def test_mixed_hint_rejected(self):
        ranks,rows=self.fixture()
        s,r,n,_=rows[0];rows[0]=(s,r,n,{"fire_like","smoke_like"})
        with self.assertRaises(ValueError):select(ranks,rows)
    def test_texture_slot_accounting_and_unknown(self):
        m=[("private",{"a":((0,0),None),"b":((0,1),(1.,1.,0.,0.)),
                        "c":((1,2),None),"d":((0,3),None)})]
        def resolve(owner,p):
            return (owner,p[1]),{1:"Texture2D",2:"outside_pinned_owners",3:"unresolved"}[p[1]]
        q,t=slot_contract(m,resolve)
        self.assertEqual(q,dict(total=4,null=1,typed_texture2d=1,outside_pinned_owners=1,
                                other_or_unresolved=1,uv_complete=1,uv_unknown=3))
        self.assertEqual(sum(t.values()),1)
    def test_unclassified_pass_retained(self):
        q=pass_contract({"m_SubShaders":[{"m_Passes":[{"m_Type":0,"m_State":{}},{"m_Type":1}]}]})
        self.assertEqual(q["pass_count"],2)
        self.assertEqual(q["unresolved_normal_states"],1)
        self.assertEqual(q["non_normal_passes"],1)
        self.assertEqual(q["classified_states"],0)
