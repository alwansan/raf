import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_repair_probe import history,optimization_probe,PRAGMA,public_opcodes,texture_rows,compare_texture_table
class MultiUnityRepairProbe(unittest.TestCase):
    def test_history(self):history()
    def test_optimization_only_bad_passes(self):
        p="#pragma use_dxc vulkan\nfloat x;"
        for i in range(7):
            q=optimization_probe(p,i)
            self.assertEqual(PRAGMA in q,i in (2,6))
            self.assertEqual(q.replace(PRAGMA,""),p)
    def test_opcodes_public_only(self):
        self.assertEqual(public_opcodes("Expected input to be float scalar or vector: OpConvertFToU OpPrivate"),["OpConvertFToU"])
    def test_override_and_no_guess(self):
        r=texture_rows({"m_TextureParams":[{"m_NameIndex":0,"m_Index":4,"m_SamplerIndex":5}]},{0:"_Private"},[{"kind":0,"index":4,"name":"_Override","extra_value":6}])
        self.assertEqual(r,{4:("_Override",6)})
    def test_metadata_name_and_binding_hypothesis_separate(self):
        expected={"resources":[["separate_images","_Original","texture2D",[],1]]}
        actual={"descriptors":[{"kind":"separate_images","name":"_generated","binding":4,"set":0}]}
        q=compare_texture_table({4:("_Original",5)},expected,actual)
        self.assertTrue(q["all_expected_image_names_present"])
        self.assertTrue(q["direct_binding_index_image_names_exact"])
        self.assertFalse(q["runtime_binding_verified"])
        self.assertFalse(q["binding_index_encoding_verified"])
        self.assertNotIn("_Original",str(q))
