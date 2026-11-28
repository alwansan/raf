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
    def test_table_source_diagnostics_hash_identity(self):
        p=a.table_source_diagnostics("void F(){ s.SetTexture(0, \"_ButterflyTex\", table); }",
                                     "protected Texture2D table; void Init(){table = new Texture2D(64, 5, TextureFormat.RGBAHalf, false);}",
                                     a.digest(b"table"))
        self.assertEqual(p["table_field_declaration_kinds"],["Texture2D"])
        self.assertEqual(p["table_assignment_count"],1)
        self.assertEqual(p["table_constructor_formats"],["RGBAHalf"])
    def test_table_source_diagnostics_missing_field_rejected(self):
        with self.assertRaises(ValueError):a.table_source_diagnostics("","","0"*64)
    def test_local_table_factory_exact_lexical_lineage(self):
        p=a.dispatch_contract(FIXTURE.replace("    s.SetTexture(k,", "    Texture2D table = GetTable();\n    s.SetTexture(k,",1))
        self.assertEqual(p["table_source_kind"],"local_zero_arg_factory")
        self.assertEqual(p["table_factory_hash"],a.digest(b"GetTable"))
    def test_local_table_nonliteral_factory_refused(self):
        p=a.dispatch_contract(FIXTURE.replace("    s.SetTexture(k,", "    Texture2D table = GetTable(index);\n    s.SetTexture(k,",1))
        self.assertEqual(p["table_source_kind"],"local_unresolved")
        self.assertEqual(p["table_factory_hash"],"")
    def test_local_table_reassignment_refused(self):
        p=a.dispatch_contract(FIXTURE.replace("    s.SetTexture(k,", "    Texture2D table = GetTable(); table = Other();\n    s.SetTexture(k,",1))
        self.assertEqual(p["table_source_kind"],"local_unresolved")
    def test_property_declaration_and_getter_hash(self):
        p=a.table_source_diagnostics("void F(){s.SetTexture(0, \"_ButterflyTex\", table);}",
                                     "protected Texture2D table {get {return held;}}",a.digest(b"table"))
        self.assertEqual(p["table_property_declaration_count"],1)
        self.assertEqual(p["table_property_getter_hash"],a.digest(b"get_table"))
    def test_field_is_not_property(self):
        p=a.table_source_diagnostics("","protected Texture2D table;",a.digest(b"table"))
        self.assertEqual(p["table_property_declaration_count"],0)
        self.assertEqual(p["table_property_getter_hash"],"")
    def test_padded_table_requires_gpu_control(self):
        row=dict(resolution=32,seed=5,original_table_width=64,original_table_height=8,original_table_mips=1,
                 original_table_graphics_format="R32G32B32A32_SFloat",original_table_native_words=2048,
                 reference_table_native_words=2048,table_active_words=1280,table_padding_words=768,
                 table_active_word_differences=0,table_native_differences=192,table_padding_word_differences=192,
                 padding_control_executed=True,padding_control_pixel_differences=0,sentinel_copy_checks=7,sentinel_mismatch_words=0)
        self.assertEqual(a.table_extent_contract(row),3)
        for key,bad in (("table_active_word_differences",1),("padding_control_executed",False),("padding_control_pixel_differences",1),("table_padding_word_differences",0)):
            with self.assertRaises(ValueError):a.table_extent_contract(dict(row,**{key:bad}))
    def test_unpadded_table_requires_no_padding_claim(self):
        row=dict(resolution=256,seed=8,original_table_width=512,original_table_height=8,original_table_mips=1,
                 original_table_graphics_format="R16G16B16A16_SFloat",original_table_native_words=8192,
                 reference_table_native_words=8192,table_active_words=8192,table_padding_words=0,
                 table_active_word_differences=0,table_native_differences=0,table_padding_word_differences=0,
                 padding_control_executed=False,padding_control_pixel_differences=0,sentinel_copy_checks=5,sentinel_mismatch_words=0)
        self.assertEqual(a.table_extent_contract(row),0)
    def test_wrong_same_export_base_refused(self):
        with self.assertRaises(ValueError):a.typed_candidate(b"unrelated","RGFloat")
        with self.assertRaises(ValueError):a.typed_candidate(b"unrelated","ARGBFloat")
if __name__=="__main__":unittest.main()
