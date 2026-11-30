import unittest
from tools.gt_fire34_reemit_numeric.audit import numeric_gate,interface_gate,join_source_register_modules
from tools.gt_fire34_dynamic_numeric.test_audit import FIXTURE,EXPECTED
def receipt(pos):
    return dict(coverage=185,alpha_different_pixels=0,rgba_within_tolerance=True,
                dynamic_positive_alpha=pos,comparison_positive_alpha=pos)
def rows():
    return [dict(direct_vs_reemit_runtime=receipt(0 if i%4==0 else 185),
                 reemit_runtime_vs_literal=receipt(0 if i%4==0 else 185)) for i in range(8)]
class ReemitNumeric(unittest.TestCase):
    def test_numeric_gate(self):numeric_gate(rows(),185)
    def test_require_eight_scenarios(self):
        with self.assertRaisesRegex(ValueError,"reemit_numeric_population"):numeric_gate(rows()[:-1],185)
    def test_detect_dynamic_mismatch(self):
        r=rows();r[1]["direct_vs_reemit_runtime"]["alpha_different_pixels"]=1
        with self.assertRaisesRegex(ValueError,"reemit_numeric_mismatch"):numeric_gate(r,185)
    def test_require_non_degenerate(self):
        r=[dict(direct_vs_reemit_runtime=receipt(0),reemit_runtime_vs_literal=receipt(0))]*8
        with self.assertRaisesRegex(ValueError,"reemit_numeric_discrimination"):numeric_gate(r,185)
    def source_modules(self):
        named=FIXTURE.replace("%9 = OpTypePointer Uniform %2",
            "%9 = OpTypePointer Uniform %2\n%19 = OpTypePointer Uniform %1\n%20 = OpConstant %7 3")
        lanes=[]
        for lane,index in enumerate((14,15,16,20)):
            lanes.extend([f"%{41+2*lane} = OpAccessChain %19 %13 %14 %15 %{index}",
                          f"%{42+2*lane} = OpLoad %1 %{41+2*lane}"])
        named=named.replace("%34 = OpLoad %2 %33","\n".join(lanes))
        return dict(direct=FIXTURE,raw_hlsl=FIXTURE,named_hlsl=named)
    def test_source_register_join_all_three_modules(self):
        join_source_register_modules(self.source_modules(),EXPECTED,16)
    def test_source_register_join_rejects_named_vector_count(self):
        modules=self.source_modules();modules["named_hlsl"]=FIXTURE
        with self.assertRaisesRegex(ValueError,"uniform_register_shape"):
            join_source_register_modules(modules,EXPECTED,16)
    def test_source_register_join_rejects_offset_drift(self):
        modules=self.source_modules()
        modules["raw_hlsl"]=FIXTURE.replace("%13 %14 %15","%13 %14 %14")
        with self.assertRaisesRegex(ValueError,"uniform_register_shape"):
            join_source_register_modules(modules,EXPECTED,16)
if __name__=="__main__":unittest.main()
