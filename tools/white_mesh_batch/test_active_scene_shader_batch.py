"""Source-free batch controls: previous actual draw and precise marker delta."""
import unittest
from tools.white_mesh_batch import active_scene_shader_batch as r
class Controls(unittest.TestCase):
    def fixture(self):
        g=dict(material_documents=2,renderer_slots=4,scene_slots=3,prefab_slots=1,other_slots=0,renderer_objects=4)
        a=dict(material_documents=10,renderer_documents=20,dummy_shader_guid_targets=1,counts=dict(renderer_slots=20,material_dummy=2,slot_dummy=4))
        b=dict(material_documents=10,renderer_documents=20,dummy_shader_guid_targets=0,counts=dict(renderer_slots=20,material_dummy=0,slot_dummy=0))
        return a,[("g",g)],b,[]
    def test_history(self):r.history()
    def test_exact_marker_delta(self):
        a,g,b,h=self.fixture();self.assertEqual(r.aba.validate_delta(a,g,b,h,"g")["renderer_slots"],4)
    def test_wrong_delta(self):
        a,g,b,h=self.fixture();b["counts"]["slot_dummy"]=1
        with self.assertRaisesRegex(ValueError,"shader_transaction_delta"):r.aba.validate_delta(a,g,b,h,"g")
    def test_missing_target(self):
        a,g,b,h=self.fixture()
        with self.assertRaisesRegex(ValueError,"shader_consumer_fanout"):r.aba.validate_delta(a,g,b,h,"wrong")
if __name__=="__main__":unittest.main()
