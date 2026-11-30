import unittest
import tempfile
from pathlib import Path
from tools.gt_light_level30_editor.audit import category,editor_check_count,scope,SCENE,PINS,source_model,yaml_docs,selected_docs
from tools.gt_light_same_export import audit as same
class InactiveTest(unittest.TestCase):
    def test_disabled_active_hierarchy(self):
        self.assertEqual(category(False,True,True),"disabled_active_hierarchy")
    def test_enabled_inactive_self(self):
        self.assertEqual(category(True,False,False),"enabled_inactive_self")
    def test_enabled_inactive_ancestor_is_distinct(self):
        self.assertEqual(category(True,True,False),"enabled_inactive_ancestor")
        self.assertEqual(category(False,False,False),"disabled_inactive_hierarchy")
    def test_impossible_activation_rejected(self):
        with self.assertRaises(Exception):category(True,False,True)
        with self.assertRaises(Exception):category(1,True,True)
    def test_scoped_module_reuse_restored(self):
        original=(same.SCENE,same.PINS,same.source_model,same.yaml_docs)
        with scope():self.assertEqual((same.SCENE,same.PINS,same.source_model,same.yaml_docs),(SCENE,PINS,source_model,yaml_docs))
        self.assertEqual((same.SCENE,same.PINS,same.source_model,same.yaml_docs),original)
    def test_editor_count_distinguishes_self_and_effective(self):
        d=dict(hasOwner=False,hasParent=False,hasChildren=False,hasActive=False,hasTRS=False,hasLight=False)
        self.assertEqual(editor_check_count([dict(d,hasActive=True,components=["one","two"]),dict(d,hasLight=True,hasOwner=True)]),15)
    def test_guarded_source_and_effective_comparisons(self):
        c=Path(__file__).with_name("Level30LightImport.cs").read_text()
        self.assertIn("light.isActiveAndEnabled==n.effective_active",c)
        self.assertIn("light.gameObject.activeInHierarchy==n.hierarchy_active",c)
        self.assertIn("FreshCopy(\"PrivateScene.unity\"",c)
        self.assertNotIn("SaveScene(",c)

    def test_stream_only_selected_document_and_complete_anchors(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.unity"
            p.write_text("%YAML 1.1\n--- !u!1 &1\nGameObject:\n  m_IsActive: 1\n--- !u!999 &2\nUnknown: [bad yaml\n--- !u!108 &3\nLight:\n  m_Enabled: 0\n")
            rows=selected_docs(p,{1,3})
            self.assertEqual(rows,{1:(1,{"m_IsActive":1}),3:(108,{"m_Enabled":0})})
    def test_stream_rejects_duplicate_even_when_unselected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.unity"
            p.write_text("%YAML 1.1\n--- !u!1 &1\nGameObject: {}\n--- !u!999 &2\nx: 1\n--- !u!999 &2\nx: 2\n")
            with self.assertRaises(Exception):selected_docs(p,{1})
    def test_stream_rejects_stripped_and_duplicate_selected_fields(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.unity"
            p.write_text("%YAML 1.1\n--- !u!1 &1 stripped\nGameObject: {}\n")
            with self.assertRaises(Exception):selected_docs(p,{1})
            p.write_text("%YAML 1.1\n--- !u!1 &1\nGameObject:\n  x: 1\n  x: 2\n")
            with self.assertRaises(Exception):selected_docs(p,{1})
