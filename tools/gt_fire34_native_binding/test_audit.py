import unittest
from tools.gt_fire34_native_binding.audit import saved,compare_alpha,original_alpha
class NativeBindingTests(unittest.TestCase):
    def test_saved_properties_exact_and_extra_separate(self):
        props=[dict(name="T",type=4),dict(name="X",type=2),dict(name="Y",type=0)]
        mat={"m_SavedProperties":{"m_Floats":[("X",0.25),("OLD",2)],
             "m_Colors":[("Y",dict(r=1,g=0,b=.5,a=.25))]},"m_ShaderKeywords":"SW OTHER"}
        r=saved(mat,props,"SW")
        self.assertEqual(r["sourceSavedNumeric"],2);self.assertEqual(r["otherSavedProperties"],1)
        self.assertTrue(r["savedKeywordEnabled"]);self.assertEqual(r["otherSavedKeywords"],1)
    def test_duplicate_and_invalid_switch_fail(self):
        props=[dict(name="T",type=4),dict(name="X",type=2),dict(name="Y",type=0)]
        mat={"m_SavedProperties":{"m_Floats":[("X",0.25),("X",2)],"m_Colors":[]},"m_ShaderKeywords":"SW"}
        with self.assertRaises(ValueError):saved(mat,props,"SW")
        mat["m_SavedProperties"]["m_Floats"]=[]
        del mat["m_ShaderKeywords"];mat.update(m_ValidKeywords=[],m_InvalidKeywords=["SW"])
        with self.assertRaises(ValueError):saved(mat,props,"SW")
    def test_all_mips_alpha_and_one_changed_texel(self):
        raw=bytes([80,0])+bytes(14)
        raw=raw*87
        expected=original_alpha(raw,32,32,6)
        levels=[dict(level=i,alpha=[x/255 for x in a]) for i,a in enumerate(expected)]
        r=compare_alpha(raw,levels)
        self.assertEqual(r["gpu_alpha_texels"],1365);self.assertEqual(r["gpu_alpha_mismatches"],0)
        levels[1]["alpha"][0]=1
        self.assertEqual(compare_alpha(raw,levels)["gpu_alpha_mismatches"],1)
    def test_wrong_mip_population_and_nan_fail(self):
        raw=(bytes([80,0])+bytes(14))*87
        levels=[dict(level=i,alpha=[x/255 for x in a]) for i,a in enumerate(original_alpha(raw,32,32,6))]
        levels[5]["alpha"][0]=float("nan")
        with self.assertRaises(ValueError):compare_alpha(raw,levels)
        with self.assertRaises(ValueError):compare_alpha(raw,levels[:-1])
