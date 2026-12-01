import unittest,tempfile,struct
from pathlib import Path
from tools.gt_distinct_rank_natural_lod import audit as a
from tools.gt_top_engine_mip_import import audit as base
def levels():
    return [dict(screenRelativeHeight=.6,fadeTransitionWidth=0.,renderers=[dict(renderer=1)]),
            dict(screenRelativeHeight=.2,fadeTransitionWidth=.1,renderers=[dict(renderer=2)])]
class LodTests(unittest.TestCase):
    def test_history(self):a.history()
    def test_source_levels(self):
        rows,idx=a.levels(levels(),str,"2")
        self.assertEqual(idx,1);self.assertEqual(rows[1]["height_bits"],a.bits(.2))
    def test_reject_wrong_target(self):
        with self.assertRaises(base.Failure):a.levels(levels(),str,"1")
    def test_reject_threshold_order(self):
        x=levels();x[1]["screenRelativeHeight"]=.7
        with self.assertRaises(base.Failure):a.levels(x,str,"2")
    def test_source_instrumentation(self):
        s,c=a.sources((a.draw.HERE/"Rank2SceneDraw.cs").read_text(),(a.exp.HERE/"Rank2ExpandedCohort.cs").read_text())
        self.assertIn("cam.orthographicSize=sizes[k]",s)
        self.assertIn("RankCheckLod(lod,rend,sb.guid,lc)",s)
        self.assertIn("new int[]{0}",c)
        self.assertNotIn("sun.transform.rotation=cam.transform.rotation",s)
        for x in (".ForceLOD(",".SetLODs(",".RecalculateBounds(",".SetActive("):
            self.assertNotIn(x,s)
        self.assertNotRegex(s,r"QualitySettings\.(?:lodBias|maximumLODLevel)\s*=(?!=)")
    def test_camera_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for v in (1,3):
                for k in a.draw.FRAMES:
                    (p/f"scene-0-B-{v}-{k}.f32").write_bytes(struct.pack("<4f",.1,.2,.3,1)*(128*128))
            self.assertTrue(a.camera_rollback(p,0,"B"))
            (p/"scene-0-B-3-repeat.f32").write_bytes(bytes(128*128*16))
            self.assertFalse(a.camera_rollback(p,0,"B"))
    def test_causal_observation(self):
        views=[];row={"lod_views":[]}
        for v in range(8):
            m=dict(contribution=10 if v%4==2 else 0,chromatic=5 if v%4==2 else 0)
            views.append(dict(view=v,**{s:m for s in a.draw.STATES}))
            row["lod_views"].append(dict(view=v,estimated_level=1 if v%4==2 else 0,target_level_allowed_by_quality=True,natural_group_enabled=True,frustum_contains_candidates=True))
        q=a.classify(views,{s:row for s in a.draw.STATES},1)
        self.assertTrue(all(x["states"]["B"]["natural_size_switch_observed"] for x in q))
        views[2]["B"]=dict(contribution=0,chromatic=0)
        self.assertFalse(a.classify(views,{s:row for s in a.draw.STATES},1)[0]["states"]["B"]["natural_size_switch_observed"])
if __name__=="__main__":unittest.main()
