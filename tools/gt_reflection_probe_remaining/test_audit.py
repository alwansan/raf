import copy,runpy,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
from tools.gt_reflection_probe_remaining import audit as a
from tools.gt_reflection_probe_source.test_audit import fixture
class TestRemaining(unittest.TestCase):
    def test_pins(self):
        p=a.pins();self.assertEqual(len(p),44);self.assertEqual(sum(v["bytes"] for v in p.values()),592286323)
    def test_cli_preserves_source_audit_module(self):
        # Exercise the actual __main__ entry point with no original source.
        # Stop at the first manifest access after prior receipt and catalog pins.
        class StopAtManifest(Exception):pass
        argv=[str(a.__file__),"--source","unused-source","--output","unused-output"]
        with patch.dict(sys.modules,{"UnityPy":types.ModuleType("UnityPy")}), patch.object(sys,"argv",argv), patch.object(a.r,"authenticate_manifest",side_effect=StopAtManifest) as stop:
            with self.assertRaises(StopAtManifest):runpy.run_path(str(a.__file__),run_name="__main__")
            stop.assert_called_once_with(Path("unused-source"))
    def test_layer_mask_shape(self):
        for v,s in (({"m_Bits":4294967295},"layer_mask_bits_uint32"),({"m_Bits":-1},"layer_mask_bits_signed32"),(0,"scalar_uint32"),(-1,"scalar_signed32")):
            with self.subTest(v=v):self.assertEqual(a.mask_state({"m_CullingMask":v}),s)
    def test_mask_unknown_and_absent(self):
        self.assertEqual(a.mask_state({}),"absent")
        for v in (True,2**32,-2**31-1,{"m_Bits":2**32},{"m_Bits":1,"extra":0},{"m_Bits":False},"bad"):
            with self.subTest(v=v):self.assertEqual(a.mask_state({"m_CullingMask":v}),"unknown")
    def test_distinct_intensity_fields(self):
        e,d,_=fixture();del d["m_Intensity"];d["m_IntensityMultiplier"]=1.5;d["m_CullingMask"]={"m_Bits":4294967295}
        s=a.inspect(e,a.r.catalog())["schema_extension"]
        self.assertEqual(s["intensity_field_cooccurrence"],{"absent__schema_known":1})
        self.assertEqual(s["culling_mask_shapes"],{"layer_mask_bits_uint32":1})
        d["m_Intensity"]=1.0;self.assertEqual(a.schema(e)["intensity_field_cooccurrence"],{"schema_known__schema_known":1})
    def test_no_unrecognized_intensity_coercion(self):
        self.assertEqual(a.intensity_state({"m_IntensityMultiplier":"1"},"m_IntensityMultiplier"),"schema_unknown")
    def test_historical_count_not_forced(self):
        old=a.prior();e,d,_=fixture();x=a.inspect(e,a.r.catalog());x.update(status="OBSERVED",source_verified=True,source_unchanged=True)
        blank=copy.deepcopy(x);blank.update(probe_headers=0,decoded_probes=0)
        results={k:copy.deepcopy(blank) for k in a.r.catalog()}
        results.update({k:dict(x,prior_scene_observation_retained=True) for k in a.EARLY})
        self.assertEqual(a.summarize(results,old)["combined_probe_headers_observed"],3)
        self.assertFalse(a.summarize(results,old)["historical_four_probe_count_matched"])
        results["sharedassets0.assets"]=x
        self.assertTrue(a.summarize(results,old)["historical_four_probe_count_matched"])
        results["sharedassets1.assets"]={"status":"INCONCLUSIVE","source_verified":False}
        self.assertFalse(a.summarize(results,old)["all_82_owner_probe_population_proven"])
    def test_scene_population_drift(self):
        e,d,_=fixture();x=a.inspect(e,a.r.catalog())
        with self.assertRaisesRegex(a.a.Rejected,"scene_probe_population_drift"):a.verify_scene("level0",x,a.prior()["nonempty_or_failed_scenes"]["level0"])
if __name__=="__main__":unittest.main()
