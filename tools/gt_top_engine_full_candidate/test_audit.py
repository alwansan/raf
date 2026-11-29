import unittest
from unittest.mock import patch
import numpy as np
from tools.gt_top_engine_full_candidate import audit
class Full(unittest.TestCase):
    def fixture(self):
        clear=np.zeros((4,4,4),np.float32);color=np.ones((4,4,4),np.float32)
        rows=[dict(scenario=s,clear=clear.copy(),full=color.copy(),base=color.copy(),repeat=color.copy())
              for s in audit.SCENARIOS for _ in range(3)]
        passes=[dict(mode=m,requested=n,admitted=n,rejected=0,duplicate=0,contained=n)
                for m,n in zip(audit.PASS_MODES,audit.COUNTS)]
        return rows,passes
    def test_missing_history_stops_before_source_export_preparation(self):
        out={}
        with patch('tools.gt_top_material_pass_routes.audit.load_history',side_effect=FileNotFoundError), patch.object(audit.prior,'prepare') as prep:
            with self.assertRaises(FileNotFoundError):audit.stage(None,out)
            prep.assert_not_called()
        self.assertEqual(out['phase'],'authenticate_historical_route_receipt')
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertFalse(r["other_three_pass_runtime_pixels_verified"])
    def test_rejected_variant(self):
        rows,p=self.fixture();p[1].update(admitted=12,contained=12,rejected=1)
        r=audit.summarize(rows,p);self.assertNotEqual(r["status"],audit.STATUS)
        self.assertTrue(r["full_forward_base_isolated_parity_verified"])
    def test_wrong_count(self):
        rows,p=self.fixture();p[1]["admitted"]=12
        with self.assertRaises(ValueError):audit.summarize(rows,p)
    def test_color_change(self):
        rows,p=self.fixture();rows[0]["full"][0,0,0]=.1
        self.assertNotEqual(audit.summarize(rows,p)["status"],audit.STATUS)
    def test_invisible(self):
        rows,p=self.fixture();rows[0]["full"]=rows[0]["base"]=rows[0]["repeat"]=rows[0]["clear"]
        self.assertNotEqual(audit.summarize(rows,p)["status"],audit.STATUS)
    def test_nonfinite(self):
        rows,p=self.fixture();rows[0]["full"][0,0,0]=np.nan
        self.assertNotEqual(audit.summarize(rows,p)["status"],audit.STATUS)
    def test_repeat(self):
        rows,p=self.fixture();rows[0]["repeat"][0,0,0]=.1
        self.assertNotEqual(audit.summarize(rows,p)["status"],audit.STATUS)
    def test_exact_route_predicates(self):
        names=["A","B","C"]
        keys=[tuple(n for j,n in enumerate(names) if m&(1<<j)) for m in range(8)]
        row=dict(keyword_universe=[dict(name=n) for n in names],routes=[dict(enabled=list(k)) for k in keys])
        text=audit.route_body(row,{k:"body_"+str(i) for i,k in enumerate(keys)},0)
        self.assertIn("#pragma multi_compile_fwdbase",text)
        self.assertIn("!defined(A) && !defined(B) && !defined(C)",text)
        self.assertIn("clip(-1.0)",text)
        self.assertEqual(text.count("body_"),8)
        with self.assertRaises(ValueError):audit.route_body(row,{k:"body" for k in keys[:-1]},0)
    def test_mode_order(self):
        rows,p=self.fixture();p[0],p[1]=p[1],p[0]
        with self.assertRaises(ValueError):audit.summarize(rows,p)
    def test_no_missing_pass(self):
        rows,p=self.fixture()
        with self.assertRaises(ValueError):audit.summarize(rows,p[:-1])
if __name__=="__main__":unittest.main()
