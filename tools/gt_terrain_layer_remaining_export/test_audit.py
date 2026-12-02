import copy
import unittest
from pathlib import Path
from tools.gt_terrain_layer_remaining_export import audit as a

def passing():
    return {"layer_documents_compared":11,"pointer_observations_equal":33,
            "float32_observations_equal":33,"distinct_texture_targets_mapped":21,"texture_export_files_verified":21,
            "field_states":{"m_DiffuseTexture":{"same_instance_pointer_equal":11},
                "m_NormalMapTexture":{"same_instance_pointer_equal":10,"null_equal":1},
                "m_MaskMapTexture":{"null_equal":11},**{k:{"float32_equal":11} for k in a.ex.SCALARS}}}

class Controls(unittest.TestCase):
    def test_exact_plan(self):
        owners,streams,_,_=a.plan()
        self.assertEqual(set(owners),set(a.rem.EXPECTED))
        self.assertEqual(set(streams),set(a.EXPECTED))
        self.assertEqual(sum(v["bytes"] for v in (*owners.values(),*streams.values())),1063216516)
        self.assertEqual(sum(len(v["parts"]) for v in streams.values()),23)
    def test_reject_pin_drift(self):
        q=a.c.pinned_json(a.PINS,a.PINS_BLOB)
        for name in a.EXPECTED:
            for action in ("missing","order","size","blob"):
                x=copy.deepcopy(q)
                if action=="missing":del x["providers"][name]
                else:
                    ps=x["providers"][name]["parts"]
                    if action=="order":ps[0],ps[1]=ps[1],ps[0]
                    if action=="size":ps[0]["bytes"]-=1
                    if action=="blob":ps[0]["blob"]="invalid"
                with self.assertRaises(Exception):a.validate_pins(x)
    def test_strict_qualification(self):
        self.assertTrue(a.qualified(passing()))
        for key in ("layer_documents_compared","pointer_observations_equal","float32_observations_equal",
                    "distinct_texture_targets_mapped","texture_export_files_verified"):
            x=passing();x[key]-=1
            self.assertFalse(a.qualified(x))
    def test_equal_totals_not_enough(self):
        x=passing()
        x["field_states"]["m_NormalMapTexture"]={"same_instance_pointer_equal":9,"null_equal":2}
        self.assertFalse(a.qualified(x))
    def test_exact_trace_filter(self):
        raw=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        x=a.render(raw).decode("utf8")
        self.assertIn('(asset.Collection.Name != "sharedassets29.assets" && asset.Collection.Name != "sharedassets35.assets")',x)
        self.assertNotIn('asset.Collection.Name != "sharedassets1.assets"',x)
        self.assertEqual(x.count('json.WriteString("export_instance", exportInstance);'),3)
