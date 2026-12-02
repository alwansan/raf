import unittest
from pathlib import Path
from tools.gt_terrain_alpha_export import audit as a

G="a"*32
H="b"*32
T=(G,156,2)
A=(G,28,2)
B=(H,28,2)

def passing():
    return {"terrain_documents_compared":33,"distinct_alpha_targets_mapped":66,
            "native_alpha_texture_documents_verified":66,"ordered_alpha_links_observed":66,
            "ordered_alpha_links_equal":66,"alpha_link_states":{"same_file_local_equal":66}}

class Controls(unittest.TestCase):
    def test_exact_plan(self):
        counts,rows,_,_=a.plan()
        self.assertEqual(len(rows),32)
        self.assertEqual(sum(counts.values()),33)
        self.assertEqual(sum(v["bytes"] for v in rows.values()),233248736)
    def test_local_file_identity(self):
        self.assertEqual(a.pointer_state({"fileID":28},T,A),"same_file_local_equal")
        self.assertEqual(a.pointer_state({"fileID":29},T,A),"pointer_drift")
        self.assertEqual(a.pointer_state({"fileID":28,"guid":G,"type":2},T,A),"pointer_drift")
    def test_external_identity(self):
        self.assertEqual(a.pointer_state({"fileID":28,"guid":H,"type":2},T,B),"external_native_equal")
        self.assertEqual(a.pointer_state({"fileID":28},T,B),"pointer_drift")
        self.assertEqual(a.pointer_state({"fileID":28,"guid":H,"type":3},T,B),"pointer_drift")
    def test_null_and_malformed(self):
        self.assertEqual(a.pointer_state({"fileID":0},T,A),"pointer_drift")
        self.assertEqual(a.pointer_state({"fileID":28,"unexpected":True},T,A),"pointer_shape_unproven")
    def test_strict_qualification(self):
        self.assertTrue(a.qualified(passing()))
        for k in ("terrain_documents_compared","distinct_alpha_targets_mapped","native_alpha_texture_documents_verified",
                  "ordered_alpha_links_observed","ordered_alpha_links_equal"):
            q=passing();q[k]-=1
            self.assertFalse(a.qualified(q))
        q=passing();q["alpha_link_states"]={"same_file_local_equal":65,"pointer_drift":1}
        self.assertFalse(a.qualified(q))
    def test_ordered_pointer_swap(self):
        second=(G,29,2)
        self.assertEqual(a.pointer_state({"fileID":29},T,A),"pointer_drift")
        self.assertEqual(a.pointer_state({"fileID":28},T,second),"pointer_drift")
    def test_trace_filter(self):
        raw=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        x=a.render(raw).decode("utf8")
        self.assertIn("if (asset.ClassID != 156)",x)
        self.assertIn("RAFT_PRIVATE_EXPORT_TERRAIN_DATA_LINEAGE",x)
        self.assertEqual(x.count('json.WriteString("export_instance", exportInstance);'),3)
