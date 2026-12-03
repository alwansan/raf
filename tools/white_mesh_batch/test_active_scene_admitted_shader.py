"""Authored controls for one-shader-only transaction admission."""
import unittest
from tools.white_mesh_batch import active_scene_admitted_shader as r
class Controls(unittest.TestCase):
    def test_exact(self):
        a=({"a.shader":(1,"old",420),"a.shader.meta":(1,"meta",420)},{"Assets"})
        b=({"a.shader":(2,"new",420),"a.shader.meta":(1,"meta",420)},{"Assets"})
        self.assertTrue(r.exact_other_assets(a,b,"a.shader"))
    def test_other_file(self):
        a=({"a":(1,"old",420),"b":(1,"old",420)},{"Assets"})
        b=({"a":(2,"new",420),"b":(1,"new",420)},{"Assets"})
        self.assertFalse(r.exact_other_assets(a,b,"a"))
    def test_target_mode(self):
        self.assertFalse(r.exact_other_assets(({"a":(1,"old",420)},set()),({"a":(2,"new",448)},set()),"a"))
    def test_extra_file(self):
        self.assertFalse(r.exact_other_assets(({"a":(1,"old",420)},set()),({"a":(2,"new",420),"b":(1,"new",420)},set()),"a"))
    def test_history(self):r.history()
if __name__=="__main__":unittest.main()
