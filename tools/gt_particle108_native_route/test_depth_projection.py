import unittest
import numpy as np
from tools.gt_particle108_native_route import depth_projection as p
class Projection(unittest.TestCase):
    def test_source_camera(self):
        r=p.source_projection({"orthographic":False,"near clip plane":.3,"far clip plane":500,"field of view":60})
        self.assertEqual(r["projection"],"perspective")
        self.assertTrue(r["valid_saved_clip_planes"])
        self.assertEqual(p.source_projection({"orthographic":False,"m_Orthographic":True})["projection"],"unknown")
    def test_zparams(self):
        n,f=.5,8
        for rev in (False,True):
            z=p.zparams(n,f,rev)
            self.assertAlmostEqual(1/(z[2]*(1 if rev else 0)+z[3]),n)
            self.assertAlmostEqual(1/(z[2]*(0 if rev else 1)+z[3]),f)
    def fixture(self):
        bg=np.array([.125,.25,.5,1.]);m=np.s_[20:40,20:40]
        base={"marker":np.tile(bg,(64,64,1))};base["marker"][m]=[.375,.375,.625,1]
        px={k:np.tile(bg,(64,64,1)) for k in p.CASES}
        for k,v in zip(("near","mid","far"),(.8,.5,.2)):
            px["projection_witness_"+k][m]=[v,.375,.625,1]
            px["projection_value_"+k][m]=[v,.375,.625,1]
            px["projection_raw_"+k][m]=[.2,.3,.4,v]
            px["projection_force_"+k][m]=[.2,.3,.4,v]
        px["projection_zparams"][m]=p.zparams(.5,8,True)
        tap={k:px["projection_"+k[4:]].copy() for k in ("tap_raw_near","tap_raw_far")}
        row=dict(perspective=True,reversed_z=True,near_raw=.8,mid_raw=.5,far_raw=.2,clip_near=.5,clip_far=8)
        return base,tap,px,row
    def test_calibrated(self):
        b,t,x,r=self.fixture();o=p.classify(b,t,x,2,r,True)
        self.assertTrue(o["fully_calibrated"]);self.assertEqual(o["zbuffer_expected_match_pixels"],400)
        self.assertEqual(o["actual_forced_parity_pixels"],[400]*3)
    def test_bad_intermediate_witness(self):
        b,t,x,r=self.fixture();x["projection_value_mid"][20:40,20:40,0]=0
        self.assertFalse(p.classify(b,t,x,2,r,True)["fully_calibrated"])
    def test_uniform_mismatch_retained(self):
        b,t,x,r=self.fixture();x["projection_zparams"][:]=0
        self.assertEqual(p.classify(b,t,x,2,r,True)["zbuffer_expected_match_pixels"],0)
if __name__=="__main__":unittest.main()
