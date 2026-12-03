import unittest,tempfile,struct
from pathlib import Path
from tools.white_mesh_batch import active_scene_shader_draw as r
class Controls(unittest.TestCase):
    def test_history(self):r.history()
    def frames(self,p):
        clear=struct.pack("<4f",.1,.2,.3,1)*16384
        white=struct.pack("<4f",1,1,1,1)*16384
        color=struct.pack("<4f",.6,.2,.1,1)*16384
        for s,data in (("A",white),("B",color),("A2",white)):
            for n,b in (("clear",clear),("source",data),("repeat",data)):(p/("%s-0-%s.f32"%(s,n))).write_bytes(b)
    def test_color(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.frames(p);m=r.metrics(p,0)
            self.assertEqual(m["shader_changed_pixels"],16384);self.assertEqual(m["B"]["chromatic"],16384);self.assertEqual(m["A"]["chromatic"],0)
    def test_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.frames(p);(p/"B-0-repeat.f32").write_bytes((p/"A-0-source.f32").read_bytes())
            with self.assertRaisesRegex(ValueError,"draw_frame_repeat"):r.metrics(p,0)
    def test_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);self.frames(p)
            for n in ("source","repeat"):(p/("A2-0-"+n+".f32")).write_bytes((p/"B-0-source.f32").read_bytes())
            with self.assertRaisesRegex(ValueError,"draw_frame_rollback"):r.metrics(p,0)
if __name__=="__main__":unittest.main()
