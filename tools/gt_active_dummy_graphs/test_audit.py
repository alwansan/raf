import unittest
from pathlib import Path
from tools.gt_top_original_renderer.stage import render as renderer_stage
from tools.gt_top_resource_closure.stage import render as extended_stage
from scripts.t3_same_export_material_texenv import combine_same_export
from tools.gt_active_dummy_graphs.audit import state,indexed_priority,choose_next

class ActiveDummyGraphs(unittest.TestCase):
    def test_bool_and_unknown_are_not_coerced(self):
        self.assertEqual(state(True,[True,True]),"active")
        self.assertEqual(state(True,[True,None]),"unknown")
        self.assertEqual(state(None,[True]),"unknown")
        with self.assertRaisesRegex(ValueError,"renderer_flag_type"):state(1,[True])
        with self.assertRaisesRegex(ValueError,"hierarchy_flag_type"):state(True,[1])
    def test_disabled_and_inactive_distinct(self):
        self.assertEqual(state(False,[True]),"renderer_disabled")
        self.assertEqual(state(True,[True,False]),"hierarchy_inactive")
        self.assertEqual(state(None,[False,None]),"hierarchy_inactive")
    def test_unknown_ancestry_does_not_pass(self):
        self.assertNotEqual(state(True,[None]),"active")
        with self.assertRaisesRegex(ValueError,"hierarchy_flag_type"):state(True,[])
    def sample(self):
        q=[dict(program_status="dummy",exported_Shader_GUID="b"*32,
                original_scene_renderer_material_slots=10,original_owner="x",original_shader_path_id=2),
           dict(program_status="dummy",exported_Shader_GUID="a"*32,
                original_scene_renderer_material_slots=10,original_owner="x",original_shader_path_id=1)]
        j=dict(source_dummy_targets=2,exact_guid_intersection=2,
               joint_anonymous_priority=[dict(source_rank=2,source_scene_slots=10,actual_export_rank=1),
                                         dict(source_rank=1,source_scene_slots=10,actual_export_rank=3)])
        return q,j
    def test_rank_tie_exact_guid_order(self):
        q,j=self.sample();r=indexed_priority(q,j)
        self.assertEqual(r[("x",1)][1]["source_rank"],1)
        self.assertEqual(r[("x",2)][1]["source_rank"],2)
    def test_rank_missing_or_drift_rejected(self):
        q,j=self.sample();j["joint_anonymous_priority"][0]["source_scene_slots"]=11
        with self.assertRaisesRegex(ValueError,"rank_slot_identity"):indexed_priority(q,j)
        q,j=self.sample();q[1]["exported_Shader_GUID"]=q[0]["exported_Shader_GUID"]
        with self.assertRaisesRegex(ValueError,"rank_identity_population"):indexed_priority(q,j)
    def test_choose_distinct_rank_by_actual_export_fanout(self):
        rows=[dict(source_rank=1,actual_export_rank=1,active_exact_single_slot_graphs=50,renderer_slots=100),
              dict(source_rank=2,actual_export_rank=4,active_exact_single_slot_graphs=0,renderer_slots=80),
              dict(source_rank=3,actual_export_rank=3,active_exact_single_slot_graphs=2,renderer_slots=60),
              dict(source_rank=4,actual_export_rank=2,active_exact_single_slot_graphs=1,renderer_slots=70)]
        self.assertEqual(choose_next(rows)["source_rank"],4)
        self.assertIsNone(choose_next(rows[:2]))
    def test_real_pinned_exporter_composition_preserves_b02(self):
        base=(Path(__file__).resolve().parents[2]/"android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        exact=renderer_stage(base)
        extended=extended_stage(base)
        self.assertEqual(exact.count(b"if (asset.ClassID != 28) // Exact Unity Texture2D class, no inference."),1)
        self.assertEqual(exact.count(b'json.WriteNumber("class_id", 28);'),1)
        self.assertEqual(exact.count(b"if (asset.ClassID is not (23 or 33 or 43))"),1)
        self.assertNotIn(b"if (asset.ClassID is not (28 or 84 or 89 or 117 or 187))",exact)
        self.assertIn(b"if (asset.ClassID is not (28 or 84 or 89 or 117 or 187))",extended)
    def test_b02_unchanged_strict_gate_rejects_extended_classes(self):
        w1={"schema_version":1,"export_instance":"a"*32,"objects":[{"class_id":21},{"class_id":48}]}
        b02={"schema_version":1,"export_instance":"a"*32,"objects":[{"class_id":28}]}
        self.assertEqual(len(combine_same_export(w1,b02)["objects"]),3)
        for c in (84,89,117,187):
            mixed=dict(b02,objects=[*b02["objects"],{"class_id":c}])
            with self.assertRaisesRegex(ValueError,"Texture trace lacks real Texture2D28 lineage"):
                combine_same_export(w1,mixed)
if __name__=="__main__":unittest.main()
