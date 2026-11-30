import unittest
import json
from tools.gt_particle_active_census.audit import saved_state,summarize,EXPECTED_RANKS

class CensusTest(unittest.TestCase):
    def fixture(self):
        ranks={i:n for i,n in enumerate(EXPECTED_RANKS)}
        rows=[(0,("PRIVATE",i),2,"hierarchy_inactive","reciprocal",{"smoke_like"},True) for i in range(54)]
        rows.extend((i,("PRIVATE",100+i),n,"active_enabled","reciprocal",{"fire_like"},True)
                    for i,n in ranks.items() if i)
        return ranks,rows
    def test_saved_flags(self):
        self.assertEqual(saved_state([True,True],True),"active_enabled")
        self.assertEqual(saved_state([True,False],True),"hierarchy_inactive")
        self.assertEqual(saved_state([True],False),"active_disabled")
        self.assertEqual(saved_state([True,None],True),"unknown")
        self.assertEqual(saved_state([True],None),"unknown")
        self.assertEqual(saved_state([1],True),"unknown")
    def test_coverage_and_anonymous_tie(self):
        ranks,rows=self.fixture();q=summarize(ranks,rows)
        self.assertEqual(q["typed_slot_coverage"],215)
        self.assertEqual(q["groups"][0]["saved_state_renderers"]["hierarchy_inactive"],54)
        self.assertEqual(q["groups"][1]["saved_active_enabled_reciprocal_fire_like"],1)
        self.assertNotIn("PRIVATE",json.dumps(q))
        self.assertEqual(q,summarize(ranks,list(reversed(rows))))
        self.assertFalse(q["black_fire_restored"])
    def test_missing_and_duplicate_rejected(self):
        ranks,rows=self.fixture()
        with self.assertRaises(ValueError):summarize(ranks,rows[:-1])
        with self.assertRaises(ValueError):summarize(ranks,rows+[rows[0]])
    def test_missing_emitter_never_admitted(self):
        ranks,rows=self.fixture()
        shader,rid,n,state,_,tags,known=rows[-1]
        rows[-1]=(shader,rid,n,state,"missing_or_ambiguous",tags,known)
        self.assertEqual(summarize(ranks,rows)["groups"][-1]["saved_active_enabled_reciprocal"],0)
    def test_unknown_name_not_hint(self):
        ranks,rows=self.fixture()
        shader,rid,n,state,emitter,_,_=rows[-1]
        rows[-1]=(shader,rid,n,state,emitter,set(),False)
        q=summarize(ranks,rows)["groups"][-1]
        self.assertEqual(q["saved_active_enabled_reciprocal"],1)
        self.assertEqual(q["saved_active_enabled_reciprocal_fire_like"],0)
        rows[-1]=(shader,rid,n,state,emitter,{"fire_like"},False)
        with self.assertRaises(ValueError):summarize(ranks,rows)
