"""Authored-only trace pointer and evidence controls."""
import unittest
from tools.white_mesh_batch import renderer_census as r
class Controls(unittest.TestCase):
    def test_native(self):
        self.assertEqual(r.export_key((43,"1"*32,"2")),("1"*32,43))
    def test_importer(self):
        self.assertEqual(r.export_key((43,"1"*32,"3")),("1"*32,43))
    def test_null(self):
        with self.assertRaisesRegex(ValueError,"renderer_trace_scope"):r.export_key((0,"1"*32,"2"))
    def test_local(self):
        with self.assertRaisesRegex(ValueError,"renderer_trace_scope"):r.export_key((43,"0"*32,"0"))
    def test_history(self):
        r.history()
if __name__=="__main__":unittest.main()
