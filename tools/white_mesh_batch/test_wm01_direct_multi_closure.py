"""Synthetic graph partition controls only."""
import unittest
from tools.white_mesh_batch.wm01_direct_multi_closure import select_multi,partition,typed_key
class Multi(unittest.TestCase):
    def fixture(self):
        m=("owner",1);other=("owner",2);rows=[dict(material=m,material_refs=[m],material_slot=0) for _ in range(1771)]
        rows.append(dict(material=m,material_refs=[other,m,None,other],material_slot=1))
        return rows,{m}
    def test_unique_original_multi_slot_and_order(self):
        rows,m=self.fixture();r=select_multi(rows,m)
        self.assertEqual(r["material_slot"],1)
        self.assertEqual(partition(r["material_refs"],m),dict(cohort_slots=1,additional_slots=2,null_slots=1,distinct_additional_material_keys=1))
    def test_reject_wrong_slot_or_second_cohort_slot(self):
        rows,m=self.fixture();rows[-1]["material_slot"]=0
        with self.assertRaises(ValueError):select_multi(rows,m)
        rows,m=self.fixture();rows[-1]["material_refs"][0]=rows[-1]["material"]
        with self.assertRaises(ValueError):select_multi(rows,m)
    def test_reject_missing_or_second_multi_renderer(self):
        rows,m=self.fixture()
        with self.assertRaises(ValueError):select_multi(rows[:-1],m)
        rows[0]=rows[-1]
        with self.assertRaises(ValueError):select_multi(rows,m)
    def test_unavailable_owner_never_becomes_typed(self):
        self.assertEqual(typed_key(lambda _:self.fail("unexpected load"),{},("missing",1),"Material"),(None,"owner_unavailable"))
        self.assertEqual(typed_key(lambda _:self.fail("unexpected load"),{},None,"Material"),(None,"null"))
