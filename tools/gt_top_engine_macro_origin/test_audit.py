import unittest
from tools.gt_top_engine_macro_origin import audit

class MacroOrigin(unittest.TestCase):
    def fixture(self):
        cfg=dict(names=["A","B","C","D","LIGHTPROBE_SH"],paired=list(range(8)),orphan=list(range(8,16)),
                 source_keyword_count=5,sample_renderer_weight=118,saved_projection_count=0,cohort_materials=41,cohort_renderers=855)
        rows=[]
        for s in audit.SCENARIOS:
            mask=1 if s in ("lightmap","directional") else 3
            ctrl={"baseline":0,"lightmap":1,"directional":3,"restored":0,"fog":4,"final":0}[s]
            for case in audit.CASES:
                if case=="reference":v=[mask,mask,ctrl,1]
                elif case.startswith("hlsl") and case.endswith("noinclude"):v=[mask^16]*4
                elif case.startswith("hlsl"):v=[mask^16,mask^16,mask,mask]
                else:v=[mask]*4
                rows.append(dict(scenario=s,name=case,values=v,calibrated_pixels=16,
                                 unchanged_material_keywords=True,finite_integer=True))
        return cfg,rows
    def test_factor_reproduction(self):
        r=audit.summarize(*self.fixture())
        self.assertEqual(r["status"],audit.STATUS);self.assertTrue(r["minimal_one_bit_pattern_reproduced"])
        self.assertEqual(r["minimal_pattern_delta"]["public_builtin_keywords"],["LIGHTPROBE_SH"])
        self.assertIn("hlsl_50_include",r["cases_matching_reference_in_three_contexts"])
        self.assertFalse(r["original_derived_macro_cause_verified"])
    def test_stage_disagreement(self):
        cfg,rows=self.fixture();rows[1]["values"][0]^=1
        self.assertNotEqual(audit.summarize(cfg,rows)["status"],audit.STATUS)
    def test_missing_case(self):
        cfg,rows=self.fixture()
        with self.assertRaises(ValueError):audit.summarize(cfg,rows[:-1])
    def test_non_reproduced_pattern(self):
        cfg,rows=self.fixture()
        for r in rows:
            if r["name"]=="hlsl_50_noinclude":r["values"]=[r["values"][0]^16]*4
        self.assertFalse(audit.summarize(cfg,rows)["minimal_one_bit_pattern_reproduced"])
    def test_restoration(self):
        cfg,rows=self.fixture()
        for r in rows:
            if r["scenario"]=="restored" and r["name"]=="cg_50_include":r["values"]=[0]*4
        self.assertFalse(audit.summarize(cfg,rows)["baseline_restored_all_factors"])
    def test_private_names_not_emitted(self):
        cfg,rows=self.fixture();d=audit.deltas(0,1,cfg["names"])
        self.assertEqual(d["public_builtin_keywords"],[]);self.assertEqual(d["other_source_bit_count"],1)
    def test_include_order(self):
        s=audit.shader("hlsl_50_include",["A","B","C","D","E"])
        self.assertLess(s.index("GTMaskBefore"),s.index('#include "UnityCG.cginc"'))
        self.assertLess(s.index('#include "UnityCG.cginc"'),s.index("GTMaskAfter"))
        self.assertIn("HLSLPROGRAM\n#pragma target 5.0",s)
    def test_without_include(self):
        s=audit.shader("cg_45_noinclude",["A","B","C","D","E"])
        self.assertNotIn("#include",s);self.assertIn("CGPROGRAM\n#pragma target 4.5",s)
    def test_invalid_macro(self):
        with self.assertRaises(ValueError):audit.shader("hlsl_50_include",["A","B","C","D","X\n"])
    def test_reference_control(self):
        cfg,rows=self.fixture()
        rows[9]["values"][1]^=1
        with self.assertRaises(ValueError):audit.summarize(cfg,rows)
if __name__=="__main__":unittest.main()
