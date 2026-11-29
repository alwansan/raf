import unittest
import numpy as np
from tools.gt_particle108_native_route import auto_depth_context as a
class AutoDepth(unittest.TestCase):
    def fixture(self):
        bg=np.array([.125,.25,.5,1.]);m=np.s_[20:40,20:40]
        p={k:np.tile(bg,(64,64,1)) for k in a.DRAWS}
        p["witness"][:]=[.4,.375,.625,1]
        p["ref_off"][m]=[.7,.2,.3,1]
        p["ref_on"][m]=[.3,.4,.5,1]
        p["native"][:]=p["ref_off"];p["alternate"][:]=p["ref_on"]
        p["tag_native"][m]=[.125,.375,.625,1];p["tag_alternate"][m]=[.375,.375,.625,1]
        return p
    def test_tag_and_reference(self):
        r=a.classify(self.fixture(),0,2,.4)
        self.assertEqual(r["native"]["tag_route"],0);self.assertEqual(r["alternate"]["tag_route"],2)
        self.assertTrue(r["native"]["route_pixel_distinguished"]);self.assertTrue(r["alternate"]["route_reference_parity"])
        self.assertEqual(r["witness_matching_pixels"],4096)
    def test_tag_disagreement(self):
        p=self.fixture();p["alternate"][:]=p["native"]
        self.assertFalse(a.classify(p,0,2,.4)["alternate"]["route_reference_parity"])
    def test_tag_collision(self):
        p=self.fixture();p["tag_native"][20:30,20:40]=[.375,.375,.625,1]
        self.assertIsNone(a.classify(p,0,2,.4)["native"]["tag_route"])
    def test_reference_indistinguishable(self):
        p=self.fixture();p["ref_on"][:]=p["ref_off"];p["alternate"][:]=p["ref_off"]
        self.assertFalse(a.classify(p,0,2,.4)["alternate"]["route_pixel_distinguished"])
    def test_pragma_one_line(self):
        self.assertEqual(a.pragma_alternative("x\n#pragma multi_compile __ SOFTPARTICLES_ON\ny"),"x\n#pragma multi_compile_particles\ny")
        with self.assertRaises(a.Reject):a.pragma_alternative("x")
    def test_auto_requires_depth_requested_parity_and_manual_positive(self):
        rows=[]
        for i in range(3):
            cases={}
            for ctx in a.CONTEXTS:
                p=self.fixture()
                if ctx[1]=="1":
                    p["native"][:]=p["ref_on"];p["tag_native"][:]=p["tag_alternate"]
                else:
                    p["alternate"][:]=p["ref_off"];p["tag_alternate"][:]=p["tag_native"]
                for dist in a.DISTANCES:cases[ctx+"_"+dist]=a.classify(p,0,2,.4)
            rows.append(dict(index=i,cases=cases,manual_tag_off={"native":0,"alternate":0},manual_tag_on={"native":2,"alternate":2}))
        self.assertTrue(all(x["automatic_quality_route_verified"] for x in a.summarize(rows,0,2)))
        rows[0]["cases"]["q1d1_near"]["native"]["route_reference_parity"]=False
        self.assertFalse(a.summarize(rows,0,2)[0]["automatic_quality_route_verified"])
        rows[1]["manual_tag_on"]["alternate"]=0
        self.assertFalse(a.summarize(rows,0,2)[1]["automatic_quality_route_verified"])
    def test_manual_marker(self):
        p=self.fixture();self.assertEqual(a.marker_route(p["tag_alternate"],p["clear"]),2)
if __name__=="__main__":unittest.main()
