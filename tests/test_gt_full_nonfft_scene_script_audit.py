import unittest
from scripts.gt_full_nonfft_scene_script_audit import owner_path,script_metadata,admit_editor
class Controls(unittest.TestCase):
    def test_owner_unique(self):
        self.assertEqual(owner_path("private\\globalgamemanagers.assets",["Raft_Data/globalgamemanagers.assets"]),"Raft_Data/globalgamemanagers.assets")
    def test_owner_ambiguous(self):
        self.assertIsNone(owner_path("same.assets",["Raft_Data/same.assets","Raft_Data/x/same.assets"]))
    def test_owner_case_not_guessed(self):
        self.assertIsNone(owner_path("X.assets",["Raft_Data/x.assets"]))
    def test_metadata_exact(self):
        self.assertEqual(script_metadata(dict(m_AssemblyName="Assembly-CSharp.dll",m_Namespace="",m_ClassName="Fixture")),("Assembly-CSharp.dll","","Fixture"))
    def test_metadata_invalid(self):
        self.assertIsNone(script_metadata(dict(m_AssemblyName="Assembly-CSharp.dll",m_Namespace="",m_ClassName="")))
    def test_wrong_receipt(self):
        with self.assertRaisesRegex(ValueError,"prior_editor"):admit_editor({"actual_run":0})
