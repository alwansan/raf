import unittest
import numpy as np
from tools.gt_top_engine_route_selfmask import audit
from tools.gt_top_engine_route_witness import test_audit as fixture_module

class SelfMask(unittest.TestCase):
    def fill(self,v):return np.tile(np.array(v,dtype=np.float32),(4,4,1))
    def fixture(self):
        c,t=fixture_module.Contract().fixture()
        for s,rows in c.items():
            m=int(s=="lightmap")
            for row in rows:
                row.update(meter_normal=row["normal"].copy(),meter_tag=row["tag"].copy(),meter_mask=self.fill([m,m,m,1]))
        return c,t
    def ids(self):return {m:(m+1,8-m,m) for m in range(8)}
    def test_complete(self):
        self.assertEqual(audit.summarize(*self.fixture())["status"],audit.STATUS)
    def test_other_pair_identified(self):
        c,t=self.fixture()
        for row in c["baseline"]:
            row["tag"]=row["meter_tag"]=self.fill([3,6,2,1])
            row["meter_mask"]=self.fill([2,2,2,1])
        r=audit.summarize(c,t)
        self.assertEqual(r["old_tag_outcomes"]["other_pair"],3)
        self.assertEqual(r["selfmask_outcomes"]["other_branch"],3)
        self.assertNotEqual(r["status"],audit.STATUS)
    def test_sentinel(self):
        self.assertEqual(audit.decode_tag(self.fill(audit.FALLBACK),self.fill([0,0,0,0]),None,self.ids(),0)[0],"unmapped_sentinel")
        self.assertEqual(audit.decode_mask(self.fill([8,8,-1,1]),self.fill([0,0,0,0]),self.ids(),0)[0],"unmapped_branch")
    def test_paired_fell_through(self):
        self.assertEqual(audit.decode_mask(self.fill([2,2,-1,1]),self.fill([0,0,0,0]),self.ids(),0)[0],"paired_mask_fell_through")
    def test_mixed_stage(self):
        self.assertEqual(audit.decode_tag(self.fill([1,7,0,1]),self.fill([0,0,0,0]),None,self.ids(),0)[0],"mixed_stage_or_route")
        self.assertEqual(audit.decode_mask(self.fill([0,1,0,1]),self.fill([0,0,0,0]),self.ids(),0)[0],"stage_macro_disagreement")
    def test_branch_mismatch(self):
        self.assertEqual(audit.decode_mask(self.fill([2,2,0,1]),self.fill([0,0,0,0]),self.ids(),0)[0],"branch_macro_disagreement")
    def test_unchanged_mode(self):
        x=self.fill([.2,.4,.6,.8])
        self.assertEqual(audit.decode_tag(x,self.fill([0,0,0,0]),x,self.ids(),0)[0],"unchanged_normal_pixels")
    def test_nonfinite_and_missing(self):
        x=self.fill([1,8,0,1]);x[0,0,0]=np.nan
        self.assertEqual(audit.decode_tag(x,self.fill([0,0,0,0]),None,self.ids(),0)[0],"nonfinite")
        self.assertEqual(audit.decode_mask(None,self.fill([0,0,0,0]),self.ids(),0)[0],"invalid_extent")
    def test_normal_drift(self):
        c,t=self.fixture();c["baseline"][0]["meter_normal"][0,0,0]=1
        self.assertNotEqual(audit.summarize(c,t)["status"],audit.STATUS)
    def test_unexpected_partial_pixel(self):
        c,t=self.fixture();c["baseline"][0]["meter_tag"][0,0,0]=20
        self.assertNotEqual(audit.summarize(c,t)["status"],audit.STATUS)
    def test_mode2_in_original_stage(self):
        x=audit.extend(fixture_module.BODY,dict(vertex=2,fragment=3,mask=4))
        self.assertIn("nointerpolation float2 gt_route_witness_vertex : TEXCOORD14",x)
        self.assertIn("o.gt_route_witness_vertex=float2(2.0,gt_route_selfmask());",x)
        self.assertIn("if (_GTSelectedTapMode==2.0) c=float4(x.gt_route_witness_vertex.y,gt_route_selfmask(),4.0,1.0);",x)
        self.assertIn("float4 c=0;",x)
    def test_macro_function(self):
        x=audit.macro_function(["A","B","C","D","E"])
        self.assertIn("#if defined(E)\nm += 16.0;",x)
        with self.assertRaises(ValueError):audit.macro_function(["A","A","C","D","E"])
if __name__=="__main__":unittest.main()
