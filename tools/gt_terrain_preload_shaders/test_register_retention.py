import unittest
from tools.gt_terrain_preload_shaders import register_retention as p
def row(name="Synthetic",binding=2):return dict(name=name,translated_binding=binding,source_slot=0)
class Controls(unittest.TestCase):
    def test_exact_pin(self):
        self.assertEqual(p.pin_stage("cbuffer Synthetic { float x; };",[row()],"vs"),
                         "cbuffer Synthetic : register(b2) { float x; };")
    def test_existing_pin(self):
        self.assertEqual(p.pin_stage("cbuffer Synthetic : register(b2) { float x; };",[row()],"vs"),
                         "cbuffer Synthetic : register(b2) { float x; };")
    def test_wrong_existing(self):
        with self.assertRaises(ValueError):p.pin_stage("cbuffer Synthetic : register(b3) { float x; };",[row()],"vs")
    def test_missing(self):
        with self.assertRaises(ValueError):p.pin_stage("cbuffer Other { float x; };",[row()],"vs")
    def test_collision(self):
        with self.assertRaises(ValueError):p.pin_stage("cbuffer Synthetic { float x; };\ncbuffer Helper : register(b2) { float y; };",[row()],"vs")
    def test_duplicate_expected(self):
        with self.assertRaises(ValueError):p.expected_bindings([row(),row("Other")],"vs")
    def test_globals(self):
        self.assertEqual(p.expected_bindings([row("$Globals")],"fs"),{"gt_fs_raft921_cb0_Globals":2})
    def test_pair(self):
        s=p.PREFIX+"cbuffer Synthetic { float x; };"+p.MIDDLE+"cbuffer Synthetic { float y; };"+p.SUFFIX
        q=p.pin_pair(s,[[row(binding=2)],[row(binding=3)]])
        self.assertIn("register(b2)",q);self.assertIn("register(b3)",q)
    def test_exact_map(self):
        self.assertTrue(p.exact_register_map({"ubos":[dict(name="Synthetic",set=0,binding=2)]},[row()],"vs"))
    def test_wrong_map(self):
        with self.assertRaises(ValueError):p.exact_register_map({"ubos":[dict(name="Synthetic",set=0,binding=3)]},[row()],"vs")
    def test_duplicate_map(self):
        with self.assertRaises(ValueError):p.exact_register_map({"ubos":[dict(name="Synthetic",set=0,binding=2),dict(name="Other",set=0,binding=2)]},[row()],"vs")
    def test_aggregate(self):
        states={p.MODES[0]:("strict_pair_pass","none"),p.MODES[1]:("not_needed","none")}
        q=p.summarize_probes([("stage_local_strict_pair_pass",states)],{"parameter_binding":1})
        self.assertEqual(q["register_retention_strict_pair_passes"],1)
        self.assertEqual(q["counterfactuals_admitted"],0)
if __name__=="__main__":unittest.main()
