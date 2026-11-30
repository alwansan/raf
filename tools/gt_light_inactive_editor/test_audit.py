import unittest
from pathlib import Path
from tools.gt_light_inactive_editor.audit import category,editor_check_count,scope,SCENE,PINS,source_model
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
        original=(same.SCENE,same.PINS,same.source_model)
        with scope():self.assertEqual((same.SCENE,same.PINS,same.source_model),(SCENE,PINS,source_model))
        self.assertEqual((same.SCENE,same.PINS,same.source_model),original)
    def test_editor_count_distinguishes_self_and_effective(self):
        d=dict(hasOwner=False,hasParent=False,hasChildren=False,hasActive=False,hasTRS=False,hasLight=False)
        self.assertEqual(editor_check_count([dict(d,hasActive=True,components=["one","two"]),dict(d,hasLight=True,hasOwner=True)]),15)
    def test_guarded_source_and_effective_comparisons(self):
        c=Path(__file__).with_name("InactiveLightImport.cs").read_text()
        self.assertIn("light.isActiveAndEnabled==n.effective_active",c)
        self.assertIn("light.gameObject.activeInHierarchy==n.hierarchy_active",c)
        self.assertIn("FreshCopy(\"PrivateScene.unity\"",c)
        self.assertNotIn("SaveScene(",c)
