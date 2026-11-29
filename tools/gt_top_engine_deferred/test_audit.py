import unittest
import numpy as np
from tools.gt_top_engine_deferred import audit
class Deferred(unittest.TestCase):
    def fixture(self):
        def make(color):
            c=np.zeros((8,8,4),np.float32)
            c[2:7,2:7,:]=color
            return {k:c.copy() for k in audit.PLANES}
        clear=make(0);full=make(.2);marker=make(.4)
        def copy(x):return {k:v.copy() for k,v in x.items()}
        rows=[]
        for s in audit.SCENARIOS:
            for v in range(3):
                active=3 if s=="lightmap" else 1
                r=dict(scenario=s,view=v,clear=copy(clear),full=copy(full),
                       meter=copy(full),marker=copy(marker),**{"clear-repeat":copy(clear)})
                for label in ("meter","marker"):
                    r[label+"-repeat"]=copy(r[label])
                    for k in audit.ROUTES:r[label+"-"+str(k)]=copy(clear if k==active else r[label])
                rows.append(r)
        return rows,dict(items=[dict(index=i) for i in audit.ROUTES])
    def test_projection_control(self):
        r=dict(orthographic_control_path="Forward",perspective_control_path="DeferredShading",calibration_renders=2,
               non_deferred_renders=0,actual_deferred_path_all_renders=True,last_actual_path="DeferredShading")
        self.assertTrue(audit.calibrated_paths(r))
        self.assertFalse(audit.calibrated_paths(dict(r,perspective_control_path="Forward")))
        self.assertFalse(audit.calibrated_paths(dict(r,non_deferred_renders=1)))
        self.assertFalse(audit.calibrated_paths(dict(r,orthographic_control_path="DeferredShading")))
    def test_progress_only_safe_fields(self):
        r=dict(phase="projection_calibration",failure_category="InvalidOperationException",captures=0,
               orthographic_control_path="Forward",perspective_control_path="Forward",unknown="private",last_actual_path="private")
        self.assertEqual(audit.safe_editor_progress(r),dict(phase="projection_calibration",failure_category="InvalidOperationException",
               captures=0,orthographic_control_path="Forward",perspective_control_path="Forward"))
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
    def test_missing_GBuffer(self):
        r,c=self.fixture();r[0]["full"]["g1"]=None
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_unstable_clear(self):
        r,c=self.fixture();r[0]["clear-repeat"]["g2"][0,0,0]=.2
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_multiple_gates(self):
        r,c=self.fixture();r[0]["marker-2"]={k:v.copy() for k,v in r[0]["clear"].items()}
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_wrong_route(self):
        r,c=self.fixture();row=r[0];row["meter-1"],row["meter-2"]=row["meter-2"],row["meter-1"]
        self.assertFalse(audit.summarize(r,c)["actual_deferred_route_selection_verified"])
    def test_final_invisible(self):
        r,c=self.fixture();r[0]["full"]["final"]=r[0]["clear"]["final"].copy()
        self.assertFalse(audit.summarize(r,c)["actual_deferred_final_color_visible"])
    def test_normal_drift(self):
        r,c=self.fixture();r[0]["full"]["g3"][0,0,0]=.2
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_only_two_targets_written(self):
        r,c=self.fixture()
        for k in ("g2","g3"):r[0]["full"][k]=r[0]["clear"][k].copy()
        self.assertFalse(audit.summarize(r,c)["actual_deferred_GBuffer_verified"])
    def test_restore_drift(self):
        r,c=self.fixture();r[-1]["marker-repeat"]["g2"][0,0,0]=.3
        self.assertNotEqual(audit.summarize(r,c)["status"],audit.STATUS)
    def test_gate_entry(self):
        s="Output gt_fs_main(Input i) {Output o;return o;}"
        self.assertIn("if (_GTSelectedTapMode == 8.0) clip(-1.0);",audit.gate(s,8))
        with self.assertRaises(ValueError):audit.gate(s,9)
if __name__=="__main__":unittest.main()
