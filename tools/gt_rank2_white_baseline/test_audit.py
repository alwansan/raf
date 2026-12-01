import unittest
from tools.gt_rank2_white_baseline import audit as a
class Controls(unittest.TestCase):
    def test_history(self):a.history()
    def frame(self,pixels):
        raw=repr(pixels).encode()
        return {"clear":(b"clear",[(.17,.21,.39,1)]*len(pixels)),
                "source":(raw,pixels),"repeat":(raw,pixels)}
    def test_white_to_color(self):
        x=self.frame([(1.,1.,1.,1.)]*10);y=self.frame([(.2,.4,.6,1.)]*10)
        q=a.pixel_metrics(x,y,x);self.assertTrue(q["shader_only_white_to_color_observed"])
    def test_nonwhite_baseline_rejected(self):
        x=self.frame([(.4,.4,.4,1.)]*10);y=self.frame([(.2,.4,.6,1.)]*10)
        self.assertFalse(a.pixel_metrics(x,y,x)["white_baseline_observed"])
    def test_no_common_coverage_no_repair(self):
        x=self.frame([(1.,1.,1.,1.)]*10+[(.17,.21,.39,1.)]*10)
        y=self.frame([(.17,.21,.39,1.)]*10+[(.2,.4,.6,1.)]*10)
        self.assertFalse(a.pixel_metrics(x,y,x)["shader_only_white_to_color_observed"])
    def test_rollback_required(self):
        x=self.frame([(1.,1.,1.,1.)]*10);y=self.frame([(.2,.4,.6,1.)]*10)
        with self.assertRaisesRegex(Exception,"pixel_rollback"):a.pixel_metrics(x,y,y)
    def test_marker_single_route(self):
        x=self.frame([(.2,.4,.6,1.)]*10)
        y=self.frame([(*a.marker_color(2),1.)]*10)
        self.assertEqual(a.marker_metrics(x,y,x)["marker_route_ordinal"],2)
    def test_marker_mixed_routes_not_admitted(self):
        x=self.frame([(.2,.4,.6,1.)]*10)
        y=self.frame([(*a.marker_color(2),1.)]*8+[(*a.marker_color(3),1.)]*2)
        self.assertFalse(a.marker_metrics(x,y,x)["marker_route_observed"])
    def fixture(self):
        branches=[]
        for i in range(8):
            branches.append(("#if " if i==0 else "#elif ")+f"defined(KEY{i})\n"+
             "struct gt_fs_SPIRV_Cross_Output { float4 color : SV_Target0; };\n"+
             "gt_fs_SPIRV_Cross_Output gt_fs_main() {\n    gt_fs_SPIRV_Cross_Output o;\n    return o;\n}\n")
        return ("HLSLPROGRAM\n"+"".join(branches)+"#else\n#error Unmapped_original_keyword_set\n#endif\nENDHLSL\n"
               +"HLSLPROGRAM\n// other pass\nENDHLSL\n"*3).encode()
    def test_marker_preserves_routes_and_other_passes(self):
        raw=self.fixture();m=a.instrument(raw)
        self.assertEqual(m.count(b".rgb = float3("),8)
        import re
        self.assertEqual(re.sub(rb"o\.color\.rgb = float3\([^)]*\);\n    ",b"",m),raw)
    def test_marker_unexpected_target_rejected(self):
        with self.assertRaisesRegex(Exception,"marker_output"):a.instrument(self.fixture().replace(b"SV_Target0",b"SV_Target1",1))
    def test_observer_source_anchors(self):
        scene=(a.draw.HERE/"Rank2SceneDraw.cs").read_text()
        cohort=(a.exp.HERE/"Rank2ExpandedCohort.cs").read_text()
        scene,cohort=a.lod.sources(scene,cohort)
        x,y=a.sources(scene,cohort)
        self.assertIn("r.context_sha.Count==2",x)
        self.assertIn("WhiteDummy||r.keywords_exact",x)
        self.assertNotIn("public static void Run(){",y)
        self.assertIn("targetSize",(a.HERE/"FixedViews.inc.cs").read_text())
if __name__=="__main__":unittest.main()
