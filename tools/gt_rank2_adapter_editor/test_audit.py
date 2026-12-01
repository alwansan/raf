import copy,unittest
from tools.gt_rank2_adapter_editor import audit as a
class Controls(unittest.TestCase):
    def setUp(self):
        self.e=dict(runId="123-1",unityVersion="2021.3.45f2",checkpoint="verified",failureType="",
          registeredRoutes=33,shaderErrors=0,bundleBytes=32,bundleSha256="0"*64,**{k:True for k in a.FLAGS})
    def test_history(self):a.history()
    def test_lifecycle_positive(self):a.editor_gate(self.e,"123-1",0)
    def test_nonzero_child_rejected(self):
        with self.assertRaisesRegex(ValueError,"editor_run"):a.editor_gate(self.e,"123-1",1)
    def test_stale_run_rejected(self):
        with self.assertRaisesRegex(ValueError,"editor_run"):a.editor_gate(self.e,"123-2",0)
    def test_all_missing_lifecycle_flags_rejected(self):
        for key in a.FLAGS:
            with self.subTest(key=key):
                e=copy.deepcopy(self.e);e[key]=False
                with self.assertRaisesRegex(ValueError,"editor_lifecycle"):a.editor_gate(e,"123-1",0)
    def test_route_drift_rejected(self):
        self.e["registeredRoutes"]=32
        with self.assertRaisesRegex(ValueError,"compiler_population"):a.editor_gate(self.e,"123-1",0)
    def test_shader_error_rejected(self):
        self.e["shaderErrors"]=1
        with self.assertRaisesRegex(ValueError,"compiler_population"):a.editor_gate(self.e,"123-1",0)
    def test_empty_bundle_rejected(self):
        self.e["bundleBytes"]=0
        with self.assertRaisesRegex(ValueError,"bundle_commitment"):a.editor_gate(self.e,"123-1",0)
    def test_scope_not_player(self):
        code=(a.HERE/"Rank2AdapterEditorValidation.cs").read_text()
        self.assertNotIn("BuildPipeline.BuildPlayer",code)
        for key in ("Rank2ProductionScope.Begin()", "scope.RequireComplete()", "BuildPipeline.BuildAssetBundles","original.shader.meta","scopePreloadRestored"):
            self.assertIn(key,code)
if __name__=="__main__":unittest.main()
