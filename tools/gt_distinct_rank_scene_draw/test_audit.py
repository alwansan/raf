import unittest,tempfile,struct
from pathlib import Path
from tools.gt_distinct_rank_scene_draw import audit as a
from tools.gt_top_engine_mip_import import audit as base
def tr(p=(0,0,0),s=(1,1,1)):
    return {"m_LocalPosition":dict(zip("xyz",p)),"m_LocalScale":dict(zip("xyz",s)),"m_LocalRotation":dict(x=0,y=0,z=0,w=1)}
class SceneDrawTests(unittest.TestCase):
    def test_receipts(self):a.history()
    def test_parent_transform(self):
        m=a.world([(True,None,tr((2,3,4))),(True,None,tr((1,2,3),(2,3,4)))])
        self.assertEqual([m[3],m[7],m[11]],[5,11,19])
    def test_inactive_source_rejected(self):
        with self.assertRaises(base.Failure):a.world([(False,None,tr())])
    def test_degenerate_transform_rejected(self):
        with self.assertRaises(base.Failure):a.world([(True,None,tr(s=(1,0,1)))])
    def test_color_metrics(self):
        clear=[(.1,.1,.1,1)]*3;source=[(.1,.1,.1,1),(.3,.7,.1,1),(1,0,1,1)]
        self.assertEqual(a.color_metrics(clear,source),dict(contribution=2,chromatic=2,error_magenta_like=1))
    def test_pixel_aba_and_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for s in a.STATES:
                for f in a.FRAMES:
                    value=(.1,.1,.1,1) if f=="clear" else ((.1,.4,.7,1) if s=="B" else (.4,.2,.1,1))
                    (p/f"scene-0-{s}-0-{f}.f32").write_bytes(struct.pack("<4f",*value)*(a.SIZE*a.SIZE))
            q=a.frame_metrics(p,0,0);self.assertEqual(q["png_native_different_pixels"],a.SIZE*a.SIZE)
            self.assertTrue(q["exact_pixel_rollback"])
            (p/"scene-0-restored-0-repeat.f32").write_bytes(bytes(a.SIZE*a.SIZE*16))
            with self.assertRaises(base.Failure):a.frame_metrics(p,0,0)
    def test_nonfinite_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"f";p.write_bytes(struct.pack("<4f",float("nan"),0,0,0)*(a.SIZE*a.SIZE))
            with self.assertRaises(base.Failure):a.read_frame(p)
    def test_no_forced_target_links(self):
        s=(a.HERE/"Rank2SceneDraw.cs").read_text()
        for x in ("rend.sharedMaterial=","rend.sharedMaterials=","mf.sharedMesh=",".SetActive(",".EnableKeyword(",".DisableKeyword(","SaveScene("):
            # Equality operators are observations, not assignments.
            self.assertNotIn(x.replace("=","= ") if x.endswith("=") else x,s)
        self.assertIn("r.natural_active=rend.enabled&&rend.gameObject.activeInHierarchy",s)
    def test_checkpoint_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for s in a.PHASES[:7]+("rollback_A",):(p/("checkpoint-scene-"+s)).write_text("run\nscene-"+s+"\n")
            self.assertEqual(a.checkpoints(p,"run")[-1],"rollback_A")
            with self.assertRaises(base.Failure):a.checkpoints(p,"other")
if __name__=="__main__":unittest.main()
