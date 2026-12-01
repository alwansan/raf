import unittest,tempfile,struct
from pathlib import Path
from tools.gt_distinct_rank_visibility_probe import audit as a
from tools.gt_top_engine_mip_import import audit as base
class VisibilityTests(unittest.TestCase):
    def test_history(self):a.history()
    def test_sources(self):
        s,c=a.sources((a.draw.HERE/"Rank2SceneDraw.cs").read_text(),(a.exp.HERE/"Rank2ExpandedCohort.cs").read_text())
        self.assertIn("r.visibility.Add(RankProject",s)
        self.assertIn("new Vector3(-1,-1,2)",s)
        self.assertIn("TargetVisibilityState(c,sp,r,sh,root,priv,\"A\",false)",c)
        self.assertNotIn("ExpandedCensus(c,sp,r,sh,root,true);",c)
        self.assertNotIn("ExpandedCensus(c,sp,r,sh,root,false);",c)
        self.assertNotIn(".SetActive(",s)
        self.assertNotIn("SaveScene(",s)
    def test_target_capture_population(self):
        self.assertEqual(sum(a.expected_captures(g,s) for g in a.TARGETS for s in a.draw.STATES),84)
    def test_projection_accounting(self):
        p=dict(view=0,triangles=6,projected_candidates=3,positive_winding=1,negative_winding=1,degenerate_projection=1,
            lod_memberships=1,lod_enabled_memberships=1,lod_level0_memberships=0,bounds_intersects=True,shadow_only=False,force_off=False,property_block=False,camera_occlusion=True)
        self.assertEqual(a.safe_projection(p),p)
        p["negative_winding"]=2
        with self.assertRaises(base.Failure):a.safe_projection(p)
    def test_light_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for k in ("clear","clear_alt","source","source_alt","repeat_alt","restored_light"):
                col=(0,0,0,1) if k.startswith("clear") else ((.3,.7,.1,1) if k in ("source_alt","repeat_alt") else (.4,.4,.4,1))
                (p/f"scene-0-B-0-{k}.f32").write_bytes(struct.pack("<4f",*col)*(128*128))
            q=a.light_metrics(p,0,0)
            self.assertEqual(q["alternate"]["chromatic"],128*128);self.assertTrue(q["light_rollback_exact"])
            (p/"scene-0-B-0-restored_light.f32").write_bytes(bytes(128*128*16))
            with self.assertRaises(base.Failure):a.light_metrics(p,0,0)
    def test_checkpoint_order(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for s in a.PHASES[:6]+("rollback_A",):(p/("checkpoint-cohort-"+s)).write_text("r\ncohort-"+s+"\n")
            self.assertEqual(a.checkpoints(p,"r")[-1],"rollback_A")
            with self.assertRaises(base.Failure):a.checkpoints(p,"x")
if __name__=="__main__":unittest.main()
