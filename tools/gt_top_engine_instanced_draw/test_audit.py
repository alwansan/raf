import unittest
import numpy as np
from tools.gt_top_engine_instanced_draw import audit
class Batch(unittest.TestCase):
    def fixture(self):
        rc=dict(names=["A","B","INSTANCING_ON","D","E"],paired=list(range(8)))
        wc=dict(items=[dict(mask=m,vertex=m+1,fragment=8-m) for m in range(8)])
        c=np.zeros((32,32,4),np.float32);left=np.zeros((32,32),bool);right=left.copy()
        left[6:12,3:9]=True;right[9:15,22:28]=True
        def image(mask,value):
            x=c.copy();x[mask]=value;return x
        def case(mask):
            return dict(marker=image(mask,[4,4,0,1]),mask=image(mask,[4,4,4,1]),
                        tag=image(mask,[5,4,4,1]),meter_normal=image(mask,[.3,.4,.6,1]),normal=image(mask,[.3,.4,.6,1]))
        views=[dict(clear=c.copy(),cases={k:case(m) for k,m in zip(audit.CASES,(left,right,left|right,left|right))}) for _ in range(3)]
        return views,rc,wc
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertFalse(r["automatic_game_batching_verified"])
    def test_second_instance_missing(self):
        v,rc,wc=self.fixture();v[0]["cases"]["pair"]["tag"]=v[0]["cases"]["left"]["tag"].copy()
        r=audit.summarize(v,rc,wc);self.assertNotEqual(r["status"],audit.STATUS)
        self.assertEqual(r["observations"][0]["geometry"]["tag"]["pair_missing_pixels"],36)
    def test_swap_order_wrong(self):
        v,rc,wc=self.fixture();v[0]["cases"]["swap"]["normal"]=v[0]["cases"]["left"]["normal"].copy()
        self.assertNotEqual(audit.summarize(v,rc,wc)["status"],audit.STATUS)
    def test_wrong_source_stage(self):
        v,rc,wc=self.fixture();x=v[0]["cases"]["pair"]["tag"];x[x[...,3]>0,1]=7
        self.assertNotEqual(audit.summarize(v,rc,wc)["status"],audit.STATUS)
    def test_positive_control_missing_second(self):
        v,rc,wc=self.fixture();v[0]["cases"]["pair"]["marker"]=v[0]["cases"]["left"]["marker"].copy()
        self.assertFalse(audit.summarize(v,rc,wc)["positive_control_calibrated"])
    def test_marker_not_instanced(self):
        v,rc,wc=self.fixture();x=v[0]["cases"]["pair"]["marker"];x[x[...,3]>0,:2]=0
        self.assertFalse(audit.summarize(v,rc,wc)["positive_control_calibrated"])
    def test_normal_color_mismatch(self):
        v,rc,wc=self.fixture();x=v[0]["cases"]["pair"]["meter_normal"];x[x[...,3]>0,0]=1
        self.assertNotEqual(audit.summarize(v,rc,wc)["status"],audit.STATUS)
    def test_geometry_overlap(self):
        a=np.zeros((32,32),bool);a[6:12,3:9]=True
        self.assertNotEqual(audit.spatial(a,a,a,a)["status"],"exact_union")
    def test_nonfinite(self):
        v,rc,wc=self.fixture();v[0]["cases"]["pair"]["tag"][0,0,0]=np.nan
        self.assertNotEqual(audit.summarize(v,rc,wc)["status"],audit.STATUS)
    def test_extent(self):
        v,rc,wc=self.fixture();v[0]["cases"]["pair"]["mask"]=None
        self.assertNotEqual(audit.summarize(v,rc,wc)["status"],audit.STATUS)
if __name__=="__main__":unittest.main()
