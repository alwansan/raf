import unittest
from tools.gt_terrain_preload_shaders import validator_stage_local as p
V="void gt_vs_main() {}"
F="void gt_fs_main() {}"
class Controls(unittest.TestCase):
    def test_overlap(self):
        self.assertEqual(p.validator_category(b"error: line 3: structure member overlaps previous member"),"member_overlap")
    def test_alignment(self):
        self.assertEqual(p.validator_category(b"error: line 1: must follow uniform buffer layout rules: member not aligned"),"member_alignment")
    def test_straddle(self):
        self.assertEqual(p.validator_category(b"error: line 1: vector improperly straddling"),"vector_straddle")
    def test_unknown(self):
        self.assertEqual(p.validator_category(b"error: line 2: /private/identifier"),"other_validator")
    def test_instruction_not_header(self):
        self.assertEqual(p.validator_category(b"error: line 2: unknown\n  OpName %x \"array stride\""),"other_validator")
    def test_invalid(self):
        self.assertEqual(p.validator_category(b"\xff"),"log_unproven")
    def test_counts(self):
        stats={k:1 for k in p.PROFILE_KEYS}
        self.assertEqual(p.numeric_profile(stats),stats)
        stats["private"]="never published"
        self.assertNotIn("private",p.numeric_profile(stats))
    def test_stage_local_exact(self):
        joined=p.stage_local_source(V,F)
        self.assertIn("\n"+V+"\n#elif",joined);self.assertIn("\n"+F+"\n#else",joined)
    def test_macro_collision(self):
        with self.assertRaises(ValueError):p.stage_local_source(V+"\n#define SHADER_STAGE_FRAGMENT",F)
    def test_wrong_entry(self):
        with self.assertRaises(ValueError):p.stage_local_source(F,V)
    def test_aggregate(self):
        stats={k:1 for k in p.PROFILE_KEYS}
        q=p.summarize_probes([("named",("member_overlap",stats)),("combined","stage_local_strict_pair_pass")],
                             {"parameter_binding":1,"vertex_offsets":1})
        self.assertEqual(q["stage_local_strict_pair_passes"],1)
        self.assertEqual(q["counterfactuals_admitted"],0)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_population_mismatch(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"parameter_binding":1})
if __name__=="__main__":unittest.main()
