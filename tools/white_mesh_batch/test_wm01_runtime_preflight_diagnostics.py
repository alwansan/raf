import unittest
from tools.white_mesh_batch.wm01_runtime_preflight_diagnostics import classify
class Tests(unittest.TestCase):
    def test_only_allowlisted_codes_and_coordinates(self):
        r=classify(["Assets/Wm01RuntimePlayerBuild.cs(14,5): error CS0117: private-name\nOther.cs(4,8): error CS0246: private-text\nAborting batchmode"])
        self.assertEqual(r["compiler_errors"],[dict(file="Wm01RuntimePlayerBuild.cs",line=14,column=5,code="CS0117")])
        self.assertEqual(r["compiler_error_codes"],["CS0117","CS0246"])
        self.assertEqual(r["categories"],["batch_abort","scripts_have_compiler_errors"])
        self.assertNotIn("private",str(r))
    def test_no_assumed_architecture_failure(self):
        self.assertEqual(classify(["Build failed with exit code 1"])["categories"],[])
