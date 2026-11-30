import unittest
import numpy as np
from pathlib import Path
from tools.gt_top_engine_native_consumer.audit import measure,select,editor_progress,eligible_materials,ranked_graphs
class ConsumerTest(unittest.TestCase):
    def setUp(self):
        self.clear=np.zeros((3,3,4),dtype=np.float32)
        self.source=self.clear.copy();self.source[1,1]=[.5,.5,.5,1]
        self.low=self.source.copy();self.low[1,1]=[.1,.5,.5,1]
        self.high=self.source.copy();self.high[1,1]=[.9,.5,.5,1]
    def test_shared_color(self):
        q=measure(self.clear,self.source,self.source,self.source.copy(),self.low,self.high)
        self.assertEqual(q["source_color_influence"],1);self.assertEqual(q["coverage_difference"],0)
    def test_coverage_only(self):
        q=measure(self.clear,self.source,self.source,self.source.copy(),self.clear,self.source)
        self.assertEqual(q["source_color_influence"],0);self.assertEqual(q["coverage_difference"],1)
    def test_identical_alternatives(self):
        q=measure(self.clear,self.source,self.source,self.source.copy(),self.low,self.low)
        self.assertEqual(q["source_color_influence"],0)
    def test_repeat_mismatch(self):
        with self.assertRaises(Exception):measure(self.clear,self.source,self.source,self.low,self.low,self.high)
    def test_nonfinite(self):
        x=self.source.copy();x[1,1,0]=np.nan
        with self.assertRaises(Exception):measure(self.clear,self.source,self.source,self.source,x,self.high)
    def test_exact_selection(self):
        items=[dict(guid=str(i),file_id=28,asset_path=str(i),source_readable=False) for i in range(4)]
        slots=[dict(cls=28,guid=str(i),file_id=28,target_path=str(i)) for i in range(3)]
        slots+=[dict(cls=187,guid="a",file_id=187,target_path="a"),dict(cls=0),dict(cls=0)]
        m=dict(guid="m",file_id=21,graph_count=118,slots=slots)
        cfg=dict(materials=[m],items=items,array=dict(guid="a",file_id=187,asset_path="a",source_readable=True))
        self.assertEqual(select(cfg,("m",21)),(m,items[:3]))
        items[0]["source_readable"]=True
        with self.assertRaises(Exception):select(cfg,("m",21))

    def test_safe_editor_progress_keeps_exact_failure(self):
        result=editor_progress(dict(phase="render",checkpoint="capture_source",failure_category="MissingReferenceException",mutations=8,captures=2,forward_views=0,scene_before_source_load=True))
        self.assertEqual(result,dict(editor_phase="render",editor_checkpoint="capture_source",editor_failure_category="MissingReferenceException",editor_mutations=8,editor_captures=2,editor_forward_views=0,editor_scene_before_source_load=True))
    def test_safe_editor_progress_drops_private_or_invalid_fields(self):
        result=editor_progress(dict(phase="private/path",checkpoint="private asset",failure_category="private text",mutations=13,captures=-1,forward_views=True,old_order_alive=5,mesh_identity="true"))
        self.assertEqual(result,dict(editor_phase="unobserved",editor_checkpoint="unobserved"))
    def test_scene_precedes_source_load_and_explicit_draw_guard(self):
        cs=Path(__file__).with_name("NativeConsumerValidation.cs").read_text()
        run=cs.split("public static void RunConsumer(){",1)[1]
        draw=cs.split("static void ConsumerDraw(",1)[1].split("public static void RunConsumer(){",1)[0]
        self.assertLess(run.index("ConsumerLifecycle(c)"),run.index("InstallCohortTexture("))
        self.assertLess(run.index("ConsumerLifecycle(c)"),run.index("StageBlob("))
        self.assertEqual(cs.count("EditorSceneManager.NewScene("),1)
        self.assertNotIn("NewScene(",draw)
        self.assertIn("mat!=null&&mat.shader!=null",cs)
        self.assertIn("r.captures++",cs)

    def test_distinct_material_rank(self):
        def mat(key,weight,kinds):return dict(guid=key,file_id=21,graph_count=weight,slots=[dict(cls=k) for k in kinds])
        prior=mat("old",118,[28,28,28,187,0,0])
        mixed=mat("mixed",110,[28,28,28,187,0,0])
        a=mat("a",20,[28,28,0,0,0,0]);b=mat("b",50,[28,28,28,0,0,0])
        cfg=dict(materials=[prior,mixed,a,b])
        self.assertEqual(eligible_materials(cfg,("old",21)),[b,a])
        self.assertEqual(eligible_materials(cfg,("b",21)),[a])
    def test_distinct_graph_excludes_previous_mesh_and_material(self):
        a=dict(guid="a",file_id=21,graph_count=2,slots=[dict(cls=k) for k in [28,28,0,0,0,0]])
        cfg=dict(materials=[a])
        def g(m,x):return ("source",1),(("r",23),("f",33),(m,21),(x,43))
        graphs={("scene",1):g("a","oldmesh"),("scene",2):g("old","newmesh"),("scene",3):g("a","newmesh")}
        self.assertEqual([x[1] for x in ranked_graphs(cfg,graphs,("old",21),("oldmesh",43))],[("scene",3)])
