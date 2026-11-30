import unittest
from tools.gt_fire34_reemit_numeric.audit import numeric_gate,interface_gate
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
if __name__=="__main__":unittest.main()
