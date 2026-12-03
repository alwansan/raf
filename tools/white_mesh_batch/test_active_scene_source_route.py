"""Controls for the real BaseLoader flag schema (not Python truthiness)."""
import unittest,yaml
from tools.white_mesh_batch import active_scene_source_route as r
from tools.gt_shader_fanout.audit import UniqueLoader
class Controls(unittest.TestCase):
    def test_base_loader_one(self):
        x=yaml.load("m_Enabled: 1",Loader=UniqueLoader)["m_Enabled"]
        self.assertEqual(x,"1");self.assertFalse(x in (True,1));self.assertTrue(r.exported_flag(x))
    def test_base_loader_zero(self):
        self.assertFalse(r.exported_flag(yaml.load("m_Enabled: 0",Loader=UniqueLoader)["m_Enabled"]))
    def test_reject_noncanonical(self):
        for x in (None,True,False,1,0,"true","false","2","01",""):
            with self.subTest(x=x),self.assertRaisesRegex(ValueError,"export_flag_schema"):r.exported_flag(x)
    def test_history(self):r.history()
if __name__=="__main__":unittest.main()
