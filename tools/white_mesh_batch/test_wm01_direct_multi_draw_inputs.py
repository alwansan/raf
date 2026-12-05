import unittest
from tools.white_mesh_batch.wm01_direct_multi_draw_inputs import history,semantic_channel,vertex_requirements,texture_class,numeric_class
class MultiDrawInputs(unittest.TestCase):
    def test_history(self):history()
    def test_semantic_channels(self):
        self.assertEqual(semantic_channel("POSITION",0),0)
        self.assertEqual(semantic_channel("TEXCOORD",7),11)
        self.assertIsNone(semantic_channel("TEXCOORD",8));self.assertIsNone(semantic_channel("COLOR",1))
    def test_vertex_coverage_distinguishes_fill(self):
        a=[dict(dimension=3,format=0)]
        r=vertex_requirements([dict(system_value=0,used_mask=15,semantic="POSITION",index=0,type=3)],a)
        self.assertEqual(r["component_fill_required_records"],1);self.assertEqual(r["component_type_compatible_records"],1)
        r=vertex_requirements([dict(system_value=0,used_mask=3,semantic="TEXCOORD",index=0,type=3)],a)
        self.assertEqual(r["missing_channel_records"],1)
    def test_texture_coverage(self):
        s={"a":("owner",1),"b":None}
        self.assertEqual(texture_class("a",s,{"a"}),"saved_nonnull")
        self.assertEqual(texture_class("b",s,{"b"}),"saved_null")
        self.assertEqual(texture_class("c",s,{"c"}),"declared_no_saved_value")
        self.assertEqual(texture_class("d",s,set()),"nonproperty_or_global_unresolved")
    def test_numeric_transform_not_runtime_value(self):
        self.assertEqual(numeric_class("a_ST",set(),{"a":None},set(),{"a"}),"texture_transform_saved_null")
        self.assertEqual(numeric_class("a_TexelSize",set(),{"a":("owner",1)},set(),{"a"}),"texture_size_saved_nonnull")
        self.assertEqual(numeric_class("u",set(),{},set(),set()),"nonproperty_or_engine_unresolved")
