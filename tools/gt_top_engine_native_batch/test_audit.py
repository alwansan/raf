import unittest
from pathlib import Path
import numpy as np
from tools.gt_top_engine_native_batch.audit import groups,pixels,case_progress,EXPECTED_STEPS,inspect_trace,classify_keyword
class BatchTest(unittest.TestCase):
    def mat(self,key,n,arr=False):
        slots=[28,28,28,187 if arr else 0,0,0]
        return dict(guid=key,file_id=21,graph_count=n,slots=[dict(cls=x) for x in slots])
    def test_group_rank_and_exclusion(self):
        a=self.mat("a",80,True);b=self.mat("b",20,True);c=self.mat("c",22);d=self.mat("d",10)
        def graph(m,x):return ((m,1),(("r",23),("f",33),(m,21),(x,43)))
        g={("s",1):graph("a","x"),("s",2):graph("b","y"),("s",3):graph("c","z"),("s",4):graph("d","w")}
        result=groups(dict(materials=[a,b,c,d]),g,{("a",21)},{("w",43)})
        self.assertEqual([x[0]["guid"] for x in result[1]],["b"])
        self.assertEqual([x[0]["guid"] for x in result[0]],["c"])
    def test_two_groups_sorted(self):
        a=self.mat("a",5,True);b=self.mat("b",9,True)
        g={("s",1):(("a",1),(("r",23),("f",33),("a",21),("x",43))),
           ("s",2):(("b",1),(("r",23),("f",33),("b",21),("y",43)))}
        self.assertEqual([x[0]["guid"] for x in groups(dict(materials=[a,b]),g,set(),set())[1]],["b","a"])
    def fixture(self):
        clear=np.zeros((3,3,4),dtype=np.float32);clear[:]=[.17,.21,.39,.67]
        ctrl=clear.copy();ctrl[0,0]=[1,0,1,1];ctrl[0,1]=[1,0,1,1]
        src=clear.copy();src[0,0]=[1,1,1,1];src[0,1]=[.3,.4,.6,1];src[2,2]=[0,0,0,1]
        return clear,ctrl,src
    def test_contribution_not_background(self):
        clear,ctrl,src=self.fixture();r=pixels(clear,ctrl,src,src.copy())
        self.assertEqual((r["source_contribution"],r["control_contribution"],r["overlap"],r["outside_control"]),(3,2,2,1))
        self.assertEqual((r["near_white"],r["near_black"],r["magenta_like"],r["chromatic"]),(1,1,0,1))
    def test_invisible_source_observed_not_guessed(self):
        clear,ctrl,src=self.fixture();r=pixels(clear,ctrl,clear,clear)
        self.assertEqual(r["source_contribution"],0)
    def test_bad_repeat_and_control_rejected(self):
        clear,ctrl,src=self.fixture()
        with self.assertRaises(Exception):pixels(clear,ctrl,src,clear)
        with self.assertRaises(Exception):pixels(clear,clear,src,src)
    def test_scene_lifecycle_and_cleanup(self):
        c=Path(__file__).with_name("BatchConsumerValidation.cs").read_text()
        run=c.split("public static void RunConsumer()",1)[1]
        self.assertEqual(c.count("EditorSceneManager.NewScene("),1)
        self.assertLess(run.index("EditorSceneManager.NewScene("),run.index("InstallCohortTexture("))
        self.assertIn("DestroyImmediate(go)",c)
        self.assertIn("DestroyImmediate(co)",c)
        self.assertIn("DestroyImmediate(lo)",c)

    def test_keyword_checkpoint_trace(self):
        steps=[dict(step=s,view=v,added=1 if i==6 else 0,removed=0,initial_added=1 if i>=6 else 0,
                    initial_removed=0,count=2 if i>=6 else 1,disk_exact=True,material_identity=True,shader_identity=True,read_repeat_exact=True)
               for i,(s,v) in enumerate(EXPECTED_STEPS)]
        q=case_progress(dict(checkpoint="keyword_final",failure_category="InvalidOperationException",captures=4,forward_views=1,
                             keywords_unchanged=False,keyword_final_observed=True,key_steps=steps))
        self.assertTrue(q["keyword_checkpoint_complete"])
        self.assertFalse(q["keywords_unchanged"])
        self.assertEqual(q["keyword_transitions"],[dict(step="after_render",view=0,added=1,removed=0,initial_added=1,initial_removed=0)])
        self.assertTrue(q["all_checkpoint_disk_identity"])
    def test_keyword_trace_rejects_unrecognized_and_private_values(self):
        q=case_progress(dict(checkpoint="private/name",failure_category="private details",key_steps=[dict(step="private/name",view=-1)]))
        self.assertEqual(q,dict(keyword_trace_schema_valid=False))
    def test_incomplete_trace_not_full_identity(self):
        step=dict(step="initial",view=-1,added=0,removed=0,initial_added=0,initial_removed=0,count=3,
                  disk_exact=True,material_identity=True,shader_identity=True,read_repeat_exact=True)
        q=case_progress(dict(checkpoint="capture_source",key_steps=[step]))
        self.assertTrue(q["keyword_trace_schema_valid"]);self.assertFalse(q["keyword_checkpoint_complete"])
    def test_no_keyword_setter_and_strict_final_gate(self):
        c=Path(__file__).with_name("BatchConsumerValidation.cs").read_text()
        self.assertNotIn("shaderKeywords=",c.replace(" ",""))
        self.assertIn('r.checkpoint="keyword_final";Need(r.keywords_unchanged)',c)
        self.assertIn("keys.SequenceEqual(prior)",c)

    def test_keyword_membership_is_not_route_selection(self):
        p=[dict(universe=["A"],paired=[["A"]],orphan=[])]+[dict(universe=[],paired=[[]],orphan=[]) for _ in range(3)]
        q=classify_keyword("A",set(),dict(names=["A"],toggle_convention_names=["A"]),p,{"A":True})
        self.assertEqual(q["source_paired_route_memberships"],1)
        self.assertTrue(q["forwardbase_universe_member"])
        self.assertFalse(q["in_original_material_saved"])
        self.assertNotIn("A",str(q))
    def test_trace_recomputes_private_delta_and_never_exports_names(self):
        sp=dict(source_saved_keywords=["B"])
        spec=dict(source_declarations=dict(names=["B","A"],toggle_convention_names=[]),
                  source_passes=[dict(universe=["A"],paired=[["A"]],orphan=[]) for _ in range(4)])
        steps=[]
        for i,(s,v) in enumerate(EXPECTED_STEPS):
            names=["B"] if i<6 else ["A","B"]
            steps.append(dict(step=s,view=v,private_names=names,count=len(names),added=int(i==6),removed=0,
                initial_added=int(i>=6),initial_removed=0,disk_exact=True,material_identity=True,shader_identity=True,read_repeat_exact=True))
        q,names=inspect_trace(dict(key_steps=steps),sp,spec,{"A":True})
        self.assertEqual(names,{"A"})
        self.assertEqual(q["net_added"],1);self.assertNotIn("private_names",str(q))
        steps[6]["added"]=0
        with self.assertRaises(Exception):inspect_trace(dict(key_steps=steps),sp,spec,{"A":True})
