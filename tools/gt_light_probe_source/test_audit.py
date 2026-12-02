import copy
import unittest
from types import SimpleNamespace as S
from tools.gt_light_probe_source import audit as a

def ptr(f=0, p=0):
    return {"m_FileID": f, "m_PathID": p}

def obj(name, cid, ident, d):
    return S(type=S(name=name, value=cid), path_id=ident, read_typetree=lambda **kw: d)

def fixture():
    d = {"m_LightProbes": ptr(0, -3), "m_LightingDataAsset": ptr(1, 99)}
    env = S(file=S(objects={1: obj("LightmapSettings", 157, 1, d), -3: obj("LightProbes", 258, -3, {}),
                7: obj("LightProbeGroup", 220, 7, {})}, externals=[S(path="sharedassets0.assets")]))
    return env, d

class Controls(unittest.TestCase):
    def setUp(self):
        self.catalog = {"sharedassets0.assets": {}}
    def inspect(self, env):
        return a.inspect(env, self.catalog)
    def test_typed_and_external(self):
        e, _ = fixture()
        r = self.inspect(e)
        self.assertEqual(r["field_states"]["m_LightProbes"], {"local_typed_header": 1})
        self.assertEqual(r["field_states"]["m_LightingDataAsset"], {"external_provider_identified_not_typed": 1})
        self.assertEqual(r["catalog_provider_counts"]["m_LightingDataAsset"], {"sharedassets0.assets": 1})
        self.assertEqual(r["typed_probe_class_headers"], {"LightProbes": 1, "LightProbeGroup": 1})
    def test_absence_distinct_from_null(self):
        e, d = fixture()
        del d["m_LightProbes"]
        d["m_LightingDataAsset"] = ptr()
        self.assertEqual(self.inspect(e)["field_states"], {"m_LightProbes": {"absent":1}, "m_LightingDataAsset":{"exact_null":1}})
    def test_wrong_class_and_noncanonical_pointer(self):
        e, d = fixture()
        e.file.objects[-3] = obj("Material", 21, -3, {})
        d["m_LightingDataAsset"]["extra"] = 0
        self.assertEqual(self.inspect(e)["field_states"], {"m_LightProbes":{"local_target_class_or_identity_unproven":1}, "m_LightingDataAsset":{"unknown_pointer_schema":1}})
    def test_missing_and_bad_external(self):
        e, _ = fixture()
        del e.file.objects[-3]
        e.file.externals[0].path = "private\nsharedassets0.assets"
        self.assertEqual(self.inspect(e)["field_states"], {"m_LightProbes":{"local_target_missing":1}, "m_LightingDataAsset":{"external_path_schema_unknown":1}})
    def test_external_slot_and_outside_catalog(self):
        e, d = fixture()
        d["m_LightingDataAsset"] = ptr(2, 99)
        self.assertEqual(self.inspect(e)["field_states"]["m_LightingDataAsset"], {"external_slot_unknown":1})
        d["m_LightingDataAsset"] = ptr(1, 99)
        e.file.externals[0].path = "resources.assets"
        self.assertEqual(self.inspect(e)["field_states"]["m_LightingDataAsset"], {"external_provider_outside_catalog":1})
    def test_mismatched_native_identity(self):
        e, _ = fixture()
        e.file.objects[-3] = obj("LightProbes", 259, -3, {})
        self.assertEqual(self.inspect(e)["counts"]["probe_class_identity_unproven"], 1)
    def test_partition_partial(self):
        e, _ = fixture()
        v = self.inspect(e)
        v.update(status="OBSERVED", source_verified=True, source_unchanged=True)
        rows = {k:copy.deepcopy(v) for k in a.OWNERS}
        x = a.summarize(rows)
        self.assertEqual(x["status"], a.PASS)
        self.assertFalse(x["external_target_class_verified"])
        rows["level0"] = {"status":"INCONCLUSIVE", "source_verified":False}
        self.assertNotEqual(a.summarize(rows)["status"], a.PASS)
    def test_no_fabricated_settings(self):
        e, _ = fixture()
        e.file.objects[1] = obj("LightmapSettings", 157, 1, None)
        x = self.inspect(e)
        self.assertEqual(x["counts"]["settings_unresolved"],1)
        self.assertEqual(x["field_states"], {"m_LightProbes":{}, "m_LightingDataAsset":{}})
