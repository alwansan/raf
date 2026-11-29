import unittest
import numpy as np
from tools.gt_top_engine_forwardadd import audit
class Add(unittest.TestCase):
    def fixture(self):
        cfg=dict(names=["A","B","C","D","E","F","G","H","I"],items=[dict(mask=i,vertex=i+1,fragment=13-i) for i in range(13)])
        clear=np.zeros((8,8,4),np.float32)
        base=np.ones_like(clear)
        rows=[]
        for s in audit.SCENARIOS:
            for v in range(3):
                m=1 if s=="point" else 2
                active=s in ("point","spot")
                a=base.copy();a[...,0]+=.2 if active else 0
                marker=np.full_like(clear,[m,m,m,1]) if active else clear.copy()
                tag=np.full_like(clear,[m+1,13-m,m,1]) if active else clear.copy()
                rows.append(dict(scenario=s,view=v,clear=clear.copy(),full=a,noadd=base.copy(),marker=marker,tag=tag))
        return rows,cfg
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
    def test_wrong_source_tag(self):
        rows,cfg=self.fixture();rows[3]["tag"][...,1]=2
        self.assertFalse(audit.summarize(rows,cfg)["actual_forwardadd_pair_selection_verified"])
    def test_wrong_light(self):
        rows,cfg=self.fixture();rows[3]["marker"][...,2]=2
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_no_contribution(self):
        rows,cfg=self.fixture();rows[3]["full"]=rows[3]["noadd"].copy()
        self.assertFalse(audit.summarize(rows,cfg)["actual_forwardadd_color_contribution_verified"])
    def test_bad_baseline(self):
        rows,cfg=self.fixture();rows[0]["tag"][...]=[1,13,0,1]
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_bad_restore(self):
        rows,cfg=self.fixture();rows[-1]["full"][0,0,0]+=.2
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_nonfinite(self):
        rows,cfg=self.fixture();rows[3]["tag"][0,0,0]=np.nan
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_missing_view(self):
        rows,cfg=self.fixture()
        with self.assertRaises(ValueError):audit.summarize(rows[:-1],cfg)
    def test_neutral_preserves_geometry_state(self):
        s="Cull Back\nBlend One One\nBlendOp Add, Add\nColorMask RGBA\nAlphaToMask Off\nZWrite Off\nZTest LEqual\nOffset 0, 0"
        n=audit.neutral(s)
        self.assertIn("Cull Back",n);self.assertIn("Offset 0, 0",n);self.assertIn("Blend Off",n);self.assertIn("ZTest Always",n)
    def test_discard_no_route_substitution(self):
        s="HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\nSOURCE\nENDHLSL"
        d=audit.discard(s,1);self.assertNotIn("SOURCE",d);self.assertIn("clip(-1.0)",d);self.assertIn("#pragma multi_compile_fwdadd_fullshadows",d)
if __name__=="__main__":unittest.main()
