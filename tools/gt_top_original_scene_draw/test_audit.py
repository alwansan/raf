import unittest
from pathlib import Path
import numpy as np
from tools.gt_top_original_scene_draw.audit import world,frame_metrics,LABELS,STABLE_ORDINALS
class OriginalSceneTest(unittest.TestCase):
    def node(self,x=0,scale=(1,1,1),active=True):
        return active,"bool",{"m_LocalPosition":dict(x=x,y=0,z=0),"m_LocalRotation":dict(x=0,y=0,z=0,w=1),
                              "m_LocalScale":dict(zip(("x","y","z"),scale))}
    def test_original_world_parent_scale_and_child(self):
        m=np.array(world([self.node(2),self.node(3,(2,1,1))])).reshape(4,4)
        self.assertEqual(m[0,3],7);self.assertEqual(m[0,0],2)
    def test_inactive_or_degenerate_source_rejected(self):
        with self.assertRaises(Exception):world([self.node(active=False)])
        with self.assertRaises(Exception):world([self.node(scale=(0,1,1))])
    def fixture(self):
        f={k:np.zeros((128,128,4),dtype=np.float32) for k in LABELS}
        for k in LABELS[1:]:f[k][20:40,20:40]=[.8,.3,.1,1]
        return f
    def test_color_target_and_restored_pixels(self):
        q=frame_metrics(self.fixture());self.assertEqual(q["chromatic"],400);self.assertEqual(q["overlap"],400)
    def test_restored_drift_rejected(self):
        f=self.fixture();f["restored"][30,30,0]=.1
        with self.assertRaises(Exception):frame_metrics(f)
    def test_clear_source_rejected(self):
        f=self.fixture()
        for k in ("source","repeat","restored"):f[k]=f["clear"].copy()
        with self.assertRaises(Exception):frame_metrics(f)
    def test_only_stable_nonarray_candidates(self):
        self.assertEqual(STABLE_ORDINALS,(6,7,9,11))
    def test_original_renderer_not_recreated_and_no_save(self):
        c=Path(__file__).with_name("OriginalSceneDraw.cs").read_text()
        self.assertIn("SceneId(x,spec.original_scene.guid)==spec.renderer_id",c)
        self.assertIn("var mat=mats.Length==1?mats[0]:null",c)
        self.assertIn('SceneCapture(cam,rt,priv,v,"source",r);',c)
        self.assertNotIn("AddComponent<MeshRenderer>",c)
        self.assertNotIn("SaveScene(",c)
