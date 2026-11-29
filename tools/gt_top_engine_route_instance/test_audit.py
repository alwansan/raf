import unittest
import numpy as np
from tools.gt_top_engine_route_instance import audit
class Instancing(unittest.TestCase):
    def fill(self,x):return np.tile(np.array(x,dtype=np.float32),(4,4,1))
    def fixture(self):
        rc=dict(names=["A","B","INSTANCING_ON","D","E"],paired=list(range(8)))
        wc=dict(items=[dict(mask=m,vertex=m+1,fragment=8-m) for m in range(8)])
        ir=dict(source_instancing=True,clones_initial_match=True,settings_restored=True,source_keyword_changes=0,captures=99)
        rows={}
        def case(m):
            return dict(clear=self.fill([0,0,0,0]),marker=self.fill([m,m,0,1]),envelope=self.fill([m,m,0,1]),
                        mask=self.fill([m,m,m,1]),tag=self.fill([m+1,8-m,m,1]),normal=self.fill([.2,.4,.6,.8]))
        for s in audit.SCENARIOS:
            a=int(s=="lightmap");b=a|4
            rows[s]=[]
            for _ in range(3):
                off=case(a);on=case(b)
                rows[s].append(dict(off=off,on=on,prior_marker=off["marker"].copy(),prior_mask=on["mask"].copy(),
                                   prior_tag=on["tag"].copy(),prior_normal=on["normal"].copy(),
                                   restored=on["mask"].copy(),source_normal=on["normal"].copy()))
        return rows,rc,wc,ir
    def test_causal(self):
        r=audit.summarize(*self.fixture())
        self.assertEqual(r["status"],audit.STATUS);self.assertTrue(r["instancing_cause_verified"])
        self.assertEqual(r["prior_mismatch_public_keyword_counts"]["INSTANCING_ON"],9)
    def test_unchanged_source_instancing(self):
        rows,rc,wc,ir=self.fixture();ir["source_instancing"]=False
        self.assertFalse(audit.summarize(rows,rc,wc,ir)["instancing_cause_verified"])
    def test_wrong_tag(self):
        rows,rc,wc,ir=self.fixture();rows["baseline"][0]["on"]["tag"]=self.fill([1,8,0,1])
        self.assertNotEqual(audit.summarize(rows,rc,wc,ir)["status"],audit.STATUS)
    def test_wrong_restoration(self):
        rows,rc,wc,ir=self.fixture();rows["baseline"][0]["restored"]=self.fill([0,0,0,0])
        self.assertNotEqual(audit.summarize(rows,rc,wc,ir)["status"],audit.STATUS)
    def test_wrong_normal(self):
        rows,rc,wc,ir=self.fixture();rows["baseline"][0]["source_normal"]=self.fill([1,1,1,1])
        self.assertNotEqual(audit.summarize(rows,rc,wc,ir)["status"],audit.STATUS)
    def test_marker_does_not_explain(self):
        rows,rc,wc,ir=self.fixture()
        for rs in rows.values():
            for row in rs:row["on"]["marker"]=row["off"]["marker"].copy()
        r=audit.summarize(rows,rc,wc,ir);self.assertFalse(r["instancing_cause_verified"])
        self.assertTrue(r["source_envelope_context_equivalence_verified"])
    def test_envelope_not_equivalent(self):
        rows,rc,wc,ir=self.fixture();rows["baseline"][0]["on"]["envelope"]=self.fill([0,0,0,1])
        self.assertFalse(audit.summarize(rows,rc,wc,ir)["source_envelope_context_equivalence_verified"])
    def test_nonfinite(self):
        x=self.fill([0,0,0,1]);x[0,0,0]=np.nan
        self.assertEqual(audit.marker_mask(x,self.fill([0,0,0,0]))[0],"nonfinite")
    def test_changed_keywords(self):
        rows,rc,wc,ir=self.fixture();ir["source_keyword_changes"]=1
        with self.assertRaises(ValueError):audit.summarize(rows,rc,wc,ir)
    def test_invalid_marker(self):
        self.assertEqual(audit.marker_mask(self.fill([1,2,0,1]),self.fill([0,0,0,0]))[0],"stage_or_control_invalid")
if __name__=="__main__":unittest.main()
