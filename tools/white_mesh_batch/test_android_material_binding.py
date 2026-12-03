"""Authored-only controls for exact saved-slot A/B/A admission."""
import unittest
from tools.white_mesh_batch import android_material_binding as r
class Controls(unittest.TestCase):
    def fixture(self):
        cfg=dict(schema=1,run_id="authored",slots=[dict(index=i) for i in range(583)],materials=[{}])
        phases=[]
        for name in ("A","B","A2"):
            phases.append(dict(name=name,rows=[dict(index=i,material_exact=True,unique_slot=True,uv_exact=True,
              null_reference=name!="B",exact_reference=name=="B",shader_exact=True,declared=True,
              api_exact=name=="B",api_uv_exact=name=="B") for i in range(583)]))
        return cfg,dict(schema=1,run_id="authored",phases=phases,original_files_unchanged=True,textures_removed=True)
    def test_exact(self):
        a,b=self.fixture();out={};r.summarize(a,b,out);self.assertEqual(out["exact_saved_texture_binding_slots"],583)
    def test_wrong_target(self):
        a,b=self.fixture();b["phases"][1]["rows"][0]["exact_reference"]=False
        with self.assertRaisesRegex(ValueError,"binding_delta"):r.summarize(a,b,{})
    def test_baseline_not_null(self):
        a,b=self.fixture();b["phases"][0]["rows"][0]["null_reference"]=False
        with self.assertRaisesRegex(ValueError,"binding_delta"):r.summarize(a,b,{})
    def test_uv_mismatch(self):
        a,b=self.fixture();b["phases"][1]["rows"][0]["uv_exact"]=False
        with self.assertRaisesRegex(ValueError,"binding_uv"):r.summarize(a,b,{})
    def test_restore_drift(self):
        a,b=self.fixture();b["textures_removed"]=False
        with self.assertRaisesRegex(ValueError,"binding_rollback"):r.summarize(a,b,{})
    def test_no_shader_declaration_not_runtime(self):
        a,b=self.fixture();b["phases"][1]["rows"][0]["api_exact"]=False;out={};r.summarize(a,b,out)
        self.assertEqual(out["source_shader_declared_api_exact_slots"],582)
    def test_scope_paths(self):
        self.assertTrue(r.safe_rel("Assets/Materials/a.mat"))
        self.assertFalse(r.safe_rel("Assets/../a.mat"));self.assertFalse(r.safe_rel("Assets/a.png"))
if __name__=="__main__":unittest.main()
