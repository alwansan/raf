import unittest
from pathlib import Path
import numpy as np
from tools.gt_top_original_scene_draw.audit import world,frame_metrics,LABELS,STABLE_ORDINALS,active_population,ACTIVE_CHECK_BUDGET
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
    def population(self,n=72):
        mk=("material",1);old=("old-mesh",1);new=("new-mesh",2)
        g={("scene",i):(None,(("export",i),("export",100+i),mk,old if i<20 else new))
           for i in range(n)}
        return g,{mk:(6,n,old)}
    def test_active_selection_after_full_hierarchy_census(self):
        g,scope=self.population();called=[]
        def ctx(key):
            called.append(key)
            if key[1]<71:raise ValueError("source_hierarchy_inactive")
            return {"source_active":True}
        rows,q=active_population(g,scope,ctx)
        self.assertEqual(len(called),72)
        self.assertEqual(q["selection_stable_material_graphs"],72)
        self.assertEqual(q["selection_prior_mesh_pair_graphs"],20)
        self.assertEqual(q["selection_source_rejections"],{"source_hierarchy_inactive":71})
        self.assertEqual(q["selection_source_active"],1)
        self.assertTrue(q["selection_coverage_complete"])
        self.assertGreater(rows[0][1][1],ACTIVE_CHECK_BUDGET)
        self.assertNotEqual(rows[0][2][3],next(iter(scope.values()))[2])
    def test_population_missing_graph_rejected(self):
        g,scope=self.population();del g[("scene",71)]
        with self.assertRaisesRegex(ValueError,"active_population_coverage"):
            active_population(g,scope,lambda _:{"source_active":True})
    def test_population_rejects_unknown_without_reporting_private_reason(self):
        g,scope=self.population(2)
        def ctx(key):
            if key[1]==0:raise ValueError("PRIVATE_ID_OR_PATH")
            return {"source_active":False}
        rows,q=active_population(g,scope,ctx)
        self.assertEqual(rows,[])
        self.assertEqual(q["selection_source_rejections"],
                         {"source_or_scene_unavailable":1,"source_hierarchy_inactive":1})
        self.assertEqual(q["selection_hierarchy_scanned"],2)
    def test_population_does_not_admit_other_materials(self):
        g,scope=self.population(1)
        g[("other",1)]=(None,(("export",500),("export",501),("unstable",1),("mesh",2)))
        rows,q=active_population(g,scope,lambda _:{"source_active":True})
        self.assertEqual(len(rows),1)
        self.assertEqual(q["selection_exact_graph_population"],2)
        self.assertEqual(q["selection_hierarchy_scanned"],1)
    def test_original_renderer_not_recreated_and_no_save(self):
        c=Path(__file__).with_name("OriginalSceneDraw.cs").read_text()
        self.assertIn("SceneId(x,spec.original_scene.guid)==spec.renderer_id",c)
        self.assertIn("var mat=mats.Length==1?mats[0]:null",c)
        self.assertIn('SceneCapture(cam,rt,priv,v,"source",r);',c)
        self.assertNotIn("AddComponent<MeshRenderer>",c)
        self.assertNotIn("SaveScene(",c)
