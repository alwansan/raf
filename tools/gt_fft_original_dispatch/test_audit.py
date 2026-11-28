import unittest
from tools.gt_fft_original_dispatch import audit as a
FIXTURE="""public override void FFT(RenderTexture source, RenderTexture target) {
    s.SetTexture(k, "_SourceTex", source);
    s.SetTexture(k, "_ButterflyTex", table);
    s.SetTexture(k, "_TargetTex", tmp);
    s.Dispatch(k, 1, source.height, 1);
    s.SetTexture(k+1, "_SourceTex", tmp);
    s.SetTexture(k+1, "_ButterflyTex", table);
    s.SetTexture(k+1, "_TargetTex", target);
    s.Dispatch(k+1, 1, source.height, 1);
}"""
class Controls(unittest.TestCase):
    def test_exact_roles(self):
        r=a.dispatch_contract(FIXTURE)
        self.assertEqual([p["role"] for p in r["parameters"]],["input","output"])
        self.assertEqual(r["table_field_hash"],a.digest(b"table"))
    def test_in_place(self):
        r=a.dispatch_contract(FIXTURE.replace("RenderTexture source, RenderTexture target","RenderTexture source").replace('" _TargetTex"','"_TargetTex"').replace('"_TargetTex", target','"_TargetTex", source'))
        self.assertTrue(r["source_target_alias"])
        self.assertEqual(r["parameters"][0]["role"],"inout")
    def test_wrong_intermediate(self):
        with self.assertRaises(ValueError):a.dispatch_contract(FIXTURE.replace('"_SourceTex", tmp','"_SourceTex", wrong'))
if __name__=="__main__":unittest.main()
