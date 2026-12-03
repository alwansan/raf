import unittest
from scripts.gt_nonfft_selected_directive_editor import selected,admit_receipt
def rows():
    return [dict(repeated=i>=10,formatFlag=i<2 or i>=10,route=0) for i in range(22)]
class Controls(unittest.TestCase):
    def test_exact_intersection(self):self.assertEqual(selected(rows()),[0,1])
    def test_wrong_population(self):
        with self.assertRaises(ValueError):selected(rows()[:-1])
    def test_wrong_route(self):
        q=rows();q[0]["route"]=1
        with self.assertRaises(ValueError):selected(q)
    def test_wrong_intersection(self):
        q=rows();q[2]["formatFlag"]=True;q[-1]["formatFlag"]=False
        with self.assertRaises(ValueError):selected(q)
    def test_wrong_prior(self):
        with self.assertRaises(ValueError):admit_receipt({"actual_run":0})
