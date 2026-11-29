import unittest
import numpy as np
from tools.gt_top_engine_shadowcaster import audit
class Shadow(unittest.TestCase):
    def fixture(self):
        clear=np.ones((8,8,4),np.float32);shadow=clear.copy();shadow[2:7,2:7,:3]=.2
        marker=clear.copy();marker[1:6,1:6,:3]=.3
        rows=[]
        for s in audit.SCENARIOS:
            for v in range(3):
                active=1 if s=="directional" else 3
                r=dict(scenario=s,view=v,clear=clear.copy(),full=shadow.copy(),
                       meter=shadow.copy(),marker=marker.copy())
                for label in ("meter","marker"):
                    r[label+"-repeat"]=r[label].copy()
                    for k in audit.ROUTES:r[label+"-"+str(k)]=(clear if k==active else r[label]).copy()
                rows.append(r)
        return rows,dict(items=[dict(index=i) for i in audit.ROUTES])
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
    def test_no_source_shadow(self):
        r,c=self.fixture();r[0]["full"]=r[0]["clear"].copy()
        self.assertFalse(audit.summarize(r,c)["actual_shadow_receiver_contribution_verified"])
    def test_wrong_route(self):
        r,c=self.fixture();r[0]["meter-1"]=r[0]["meter"].copy();r[0]["meter-2"]=r[0]["clear"].copy()
        self.assertFalse(audit.summarize(r,c)["actual_shadow_route_selection_verified"])
    def test_multiple_gates(self):
        r,c=self.fixture();r[0]["marker-2"]=r[0]["clear"].copy()
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_restore(self):
        r,c=self.fixture();r[0]["meter-repeat"]=r[0]["clear"].copy()
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_no_change_light_type(self):
        r,c=self.fixture()
        for row in r[3:]:
            for label in ("meter","marker"):
                row[label+"-1"]=row["clear"].copy();row[label+"-3"]=row[label].copy()
        self.assertFalse(audit.summarize(r,c)["source_directional_vs_point_route_changed"])
    def test_instrumentation_normal_changed(self):
        r,c=self.fixture();r[0]["full"][0,0,0]=.9
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_nonfinite(self):
        r,c=self.fixture();r[0]["full"][0,0,0]=np.nan
        self.assertEqual(audit.shadow_pixels(r[0]["full"],r[0]["clear"])["status"],"nonfinite")
    def test_gate_reversible(self):
        source="float4 gt_fs_main(Input i):SV_Target {return float4(1,1,1,1);}"
        g=audit.gate(source,2)
        self.assertIn("if (_GTSelectedTapMode == 2.0) clip(-1.0);",g)
        self.assertIn("return float4(1,1,1,1);",g)
        with self.assertRaises(ValueError):audit.gate(g,2)
    def test_gate_wrong_anchor(self):
        with self.assertRaises(ValueError):audit.gate("void other(){}",1)
if __name__=="__main__":raise SystemExit(unittest.main())
