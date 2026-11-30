import unittest
import numpy as np
from pathlib import Path
from tools.gt_top_engine_native_toggle.audit import alternatives,TOKEN,ORDINALS,AFFECTED
class ToggleTest(unittest.TestCase):
    def fixture(self):
        raw=b'Shader "Authored" {\nProperties {\n[HideInInspector] [Toggle] _A ("A", Float) = 1\n[Toggle] _B ("B", Float) = 0\n}\nSubShader {\nPass {}\n}\n}'
        decl=dict(names=["_B_ON"],toggle_convention_names=["_A_ON","_B_ON"])
        passes=[dict(universe=["_B_ON"]) for _ in range(4)]
        return raw,decl,passes
    def test_exact_deletion_only_and_rollback(self):
        raw,d,p=self.fixture();rows=alternatives(raw,d,p)
        self.assertEqual(len(rows),1);prop,key,pos,patch=rows[0]
        self.assertEqual((prop,key),("_A","_A_ON"))
        self.assertEqual(patch[:pos]+TOKEN+patch[pos:],raw)
        self.assertIn(b"[HideInInspector] _A",patch)
        self.assertIn(b"[Toggle] _B",patch)
    def test_declared_route_never_removed(self):
        raw,d,p=self.fixture();d["names"].append("_A_ON")
        with self.assertRaises(Exception):alternatives(raw,d,p)
    def test_no_edit_outside_properties(self):
        raw,d,p=self.fixture()
        raw=raw.replace(b"[HideInInspector] [Toggle] _A",b"[HideInInspector] _A")+b"\n[Toggle] _A ("
        with self.assertRaises(Exception):alternatives(raw,d,p)
    def test_ambiguous_name_rejected(self):
        raw,d,p=self.fixture()
        raw=raw.replace(b"}\nSubShader",b'[Toggle] _a ("other", Float) = 0\n}\nSubShader')
        with self.assertRaises(Exception):alternatives(raw,d,p)
    def test_balanced_affected_and_stable_selection(self):
        self.assertEqual(ORDINALS,(0,3,8,9));self.assertEqual(AFFECTED,(True,False,True,False))
    def test_no_keyword_setter_and_reversible_source_import(self):
        c=Path(__file__).with_name("ToggleConsumerValidation.cs").read_text()
        self.assertNotIn("shaderKeywords=",c.replace(" ",""))
        self.assertIn('ToggleDrawArm(spec,cfg,tr,"source"',c)
        self.assertIn('ToggleDrawArm(spec,cfg,tr,"counterfactual"',c)
        self.assertIn('ToggleDrawArm(spec,cfg,tr,"restored"',c)
        self.assertIn("tr.rollback_exact=Sha",c)
