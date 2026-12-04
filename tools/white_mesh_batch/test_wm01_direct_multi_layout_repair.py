import unittest,copy
from tools.white_mesh_batch.wm01_direct_multi_layout_repair import history,serialize_row,lod_relation,pass_remainder
from unittest.mock import patch

def prop(flag,typ):
    a={"m_Name":"_Authored","m_Description":"Authored","m_Attributes":[],"m_Type":typ,"m_Flags":flag,
       "m_DefTexture":{"m_DefaultName":"bump" if typ==4 else "","m_TexDim":2 if typ==4 else 0}}
    a.update({"m_DefValue[%d]"%i:v for i,v in enumerate([0.5,0,1,0] if typ==3 else [0,0,0,0])})
    return a
class MultiLayoutRepair(unittest.TestCase):
    def test_history(self):history()
    def test_normal_and_gamma_exact(self):
        p=prop(8,4);q=copy.deepcopy(p)
        self.assertTrue(serialize_row({"m_KeywordNames":[],"m_PropInfo":{"m_Props":[p]}},p).startswith("[Normal] _Authored"))
        self.assertEqual(p,q)
        self.assertTrue(serialize_row({"m_KeywordNames":[],"m_PropInfo":{"m_Props":[prop(32,3)]}},prop(32,3)).startswith("[Gamma] _Authored"))
    def test_unknown_flag_or_type_rejected(self):
        for p in (prop(40,4),prop(8,3),prop(32,4)):
            with self.assertRaises(ValueError):serialize_row({"m_KeywordNames":[],"m_PropInfo":{"m_Props":[p]}},p)
    def test_lod_relations_and_nonmutating_remainder(self):
        self.assertEqual([lod_relation(300,x) for x in (0,300,200)],["zero","equal_parent","different_parent"])
        source={"m_LOD":300,"other":42};prior=copy.deepcopy(source)
        with patch("scripts.w1_depth_shaderlab.render_state",return_value="Authored state") as f:
            self.assertEqual(pass_remainder(300,source),{"lod_relation":"equal_parent","remaining_state_serializable":True})
            f.assert_called_once_with({"m_LOD":0,"other":42},allow_selective_color_mask=True)
        self.assertEqual(source,prior)
