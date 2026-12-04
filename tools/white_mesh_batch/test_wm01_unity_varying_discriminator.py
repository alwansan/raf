import unittest
from tools.white_mesh_batch.wm01_unity_varying_discriminator import history,source,classify
class VaryingDiscriminator(unittest.TestCase):
    def test_history(self):history()
    def test_single_variable(self):
        import re
        self.assertEqual(re.sub(r"\[\[vk::location\([0-9]+\)\]\] ","",source("pinned")),source("semantic"))
    def test_dense_compatible_not_exact(self):
        q=classify([{"0":"vec2","1":"vec4"}],[{"0":"vec2","1":"vec4"}])
        self.assertTrue(q["interstage_compatible"]);self.assertFalse(q["exact_explicit_locations"])
    def test_explicit_gap(self):
        q=classify([{"3":"vec2","5":"vec2","7":"vec4"}],[{"3":"vec2","7":"vec4"}])
        self.assertTrue(q["interstage_compatible"]);self.assertTrue(q["exact_explicit_locations"])
    def test_incompatible_not_admitted(self):
        self.assertFalse(classify([{"0":"vec2","1":"vec2","2":"vec4"}],[{"0":"vec2","1":"vec4"}])["interstage_compatible"])
