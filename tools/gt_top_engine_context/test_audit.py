import unittest
from tools.gt_top_engine_context import audit

def fixture():
    cfg=dict(source_keyword_count=5,sample_renderer_weight=118,saved_projection_count=0,
             cohort_materials=41,cohort_renderers=855,paired=list(range(8)),orphan=list(range(8,16)))
    rows=[dict(name=n,vertex=v,fragment=v,control=c,calibrated_pixels=16,
               unchanged_material_keywords=True) for n,v,c in zip(audit.SCENARIOS,[0,1,3,0,4,0],[0,1,3,0,4,0])]
    return cfg,rows

class Contract(unittest.TestCase):
    def test_paired_reversible(self):
        self.assertEqual(audit.summarize(*fixture())["status"],audit.STATUS)
    def test_orphan_not_paired(self):
        cfg,rows=fixture()
        for i in (1,2,4):rows[i]["vertex"]=rows[i]["fragment"]=8
        self.assertNotEqual(audit.summarize(cfg,rows)["status"],audit.STATUS)
    def test_no_manual_keyword_change(self):
        cfg,rows=fixture();rows[1]["unchanged_material_keywords"]=False
        with self.assertRaises(ValueError):audit.summarize(cfg,rows)
    def test_no_restore(self):
        cfg,rows=fixture();rows[5]["vertex"]=rows[5]["fragment"]=1
        self.assertNotEqual(audit.summarize(cfg,rows)["status"],audit.STATUS)
    def test_no_context_control(self):
        cfg,rows=fixture()
        for row in rows:row["control"]=0
        self.assertNotEqual(audit.summarize(cfg,rows)["status"],audit.STATUS)
    def test_stage_disagreement(self):
        cfg,rows=fixture();rows[1]["fragment"]=2
        with self.assertRaises(ValueError):audit.summarize(cfg,rows)
    def test_unmapped_baseline(self):
        cfg,rows=fixture()
        for i in (0,3,5):rows[i]["vertex"]=rows[i]["fragment"]=31
        self.assertNotEqual(audit.summarize(cfg,rows)["status"],audit.STATUS)
    def test_missing_capture(self):
        cfg,rows=fixture();rows.pop()
        with self.assertRaises(ValueError):audit.summarize(cfg,rows)
    def test_marker_never_emits_private_selector(self):
        src=audit.marker(["A","B","C","D","E"])
        self.assertIn("#pragma multi_compile_fwdbase",src)
        self.assertNotIn("GT_ORIGINAL_921_",src)
        self.assertIn("nointerpolation",src)
        with self.assertRaises(ValueError):audit.marker(["A","A","C","D","E"])
    def test_colliding_routes(self):
        cfg,rows=fixture();cfg["orphan"][0]=0
        with self.assertRaises(ValueError):audit.summarize(cfg,rows)

if __name__=="__main__":unittest.main()
