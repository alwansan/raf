import copy
import unittest
from types import SimpleNamespace as S
from tools.gt_light_probe_remaining import audit as a


def row():
    return {"status":"OBSERVED","source_verified":True,"source_unchanged":True,
            "counts":{}, "field_states":{k:{} for k in a.scene_probe.FIELDS},
            "catalog_provider_counts":{k:{} for k in a.scene_probe.FIELDS},"typed_probe_class_headers":{}}


class Controls(unittest.TestCase):
    def setUp(self):
        self.prior = a.c.pinned_json(a.PRIOR,a.PRIOR_BLOB)
        self.old = a.validate_prior(self.prior)
        self.catalog = a.r.catalog()
        self.rows = {k:row() for k in self.catalog}
    def summary(self):
        return a.summarize(self.rows,self.old,self.catalog)
    def test_exact_disjoint_prior(self):
        self.assertEqual(self.old["observed_scenes"],40)
        self.assertFalse(set(self.catalog) & set(a.scene_probe.OWNERS))
        self.assertEqual(self.summary()["combined_distinct_owner_observations"],82)
        self.assertTrue(self.summary()["no_headers_for_four_classes_observed"])
    def test_prior_missing_owner_rejected(self):
        q=copy.deepcopy(self.prior)
        del q["scenes"]["level0"]
        with self.assertRaises(ValueError): a.validate_prior(q)
    def test_null_not_absence(self):
        q=copy.deepcopy(self.prior)
        q["scenes"]["level0"]["field_states"]["m_LightProbes"]={"absent":1}
        with self.assertRaises(ValueError): a.validate_prior(q)
    def test_present_header_not_erased(self):
        self.rows["sharedassets0.assets"]["typed_probe_class_headers"]={"LightProbes":1}
        r=self.summary()
        self.assertEqual(r["combined_typed_probe_class_headers"],{"LightProbes":1})
        self.assertFalse(r["no_headers_for_four_classes_observed"])
        self.assertFalse(r["baked_coefficients_verified"])
    def test_missing_observation_not_complete(self):
        self.rows["resources.assets"]={"status":"INCONCLUSIVE","source_verified":False}
        r=self.summary()
        self.assertEqual(r["combined_distinct_owner_observations"],81)
        self.assertFalse(r["all_82_scoped_owner_population_proven"])
    def test_unknown_class_and_undecoded_settings(self):
        self.rows["resources.assets"]["counts"]={"probe_class_identity_unproven":1,"settings_headers":1,"settings_unresolved":1}
        self.assertNotEqual(self.summary()["status"],a.PASS)
    def test_field_partition_rejected(self):
        self.rows["resources.assets"]["field_states"]["m_LightProbes"]={"exact_null":1}
        with self.assertRaises(ValueError): self.summary()
    def test_provider_identity_not_typed(self):
        r=self.rows["resources.assets"]
        r["counts"]={"settings_headers":1,"settings_decoded":1}
        r["field_states"]={"m_LightProbes":{"external_provider_identified_not_typed":1},"m_LightingDataAsset":{"absent":1}}
        r["catalog_provider_counts"]["m_LightProbes"]={"sharedassets0.assets":1}
        x=self.summary()
        self.assertEqual(x["combined_field_states"]["m_LightProbes"],{"exact_null":40,"external_provider_identified_not_typed":1})
        self.assertFalse(x["external_target_class_verified"])
