import copy
import unittest
from tools.gt_terrain_layer_stream_export import audit as a

def passing():
    return {"status":a.PASS,"actual_export":True,"same_instance_trace_mapping_proven":True,
            "layer_documents_compared":14,"pointer_observations_equal":42,"float32_observations_equal":42,
            "distinct_texture_targets_mapped":19,"texture_export_files_verified":19,
            "same_export_mapping_proven":True,"source_unchanged":True,
            "texture_payload_or_importer_verified":False,"production_integration":False,"XAPK":False}

class Controls(unittest.TestCase):
    def test_exact_plan(self):
        owners,streams,_=a.plan()
        self.assertEqual(len(owners),2)
        self.assertEqual(set(streams),set(a.EXPECTED))
        self.assertEqual(sum(p["bytes"] for p in streams.values()),2167185424)
        self.assertEqual(sum(len(p["parts"]) for p in streams.values()),47)
        self.assertEqual(sum(p["bytes"] for p in (*owners.values(),*streams.values())),2318051924)
    def test_pin_population_and_part_order(self):
        q=a.c.pinned_json(a.PINS,a.PINS_BLOB)
        a.validate_pins(q)
        for change in ("missing","order","size","blob"):
            r=copy.deepcopy(q)
            if change=="missing": del r["providers"]["sharedassets1.assets.resS"]
            else:
                parts=r["providers"]["sharedassets0.assets.resS"]["parts"]
                if change=="order": parts[0],parts[1]=parts[1],parts[0]
                if change=="size": parts[0]["bytes"]-=1
                if change=="blob": parts[0]["blob"]="invalid"
            with self.assertRaises(Exception): a.validate_pins(r)
    def test_strict_qualification(self):
        self.assertTrue(a.qualified(passing()))
        for key,bad in (("texture_export_files_verified",0),("pointer_observations_equal",16),
                        ("float32_observations_equal",41),("layer_documents_compared",13),
                        ("distinct_texture_targets_mapped",18),("source_unchanged",False),
                        ("same_instance_trace_mapping_proven",False),("same_export_mapping_proven",False),
                        ("actual_export",False),("texture_payload_or_importer_verified",True),
                        ("production_integration",True),("XAPK",True)):
            r=passing();r[key]=bad
            self.assertFalse(a.qualified(r))
    def test_prior_partial_not_accepted(self):
        q=a.c.pinned_json(a.stream.RECEIPT,a.stream.RECEIPT_BLOB)
        self.assertFalse(a.qualified(q["observed"]))
