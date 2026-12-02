import unittest
from pathlib import Path
from tools.gt_terrain_layer_links import audit as a

G="1"*32
H="2"*32
L=("ownerA",12)
M=("ownerB",34)
ITEMS=(("local_candidate",L),("external_candidate",M))
T=(G,1,2)
POINTERS={L:(G,2,2),M:(H,3,2)}
RAW=[{"fileID":2},{"fileID":3,"guid":H,"type":2}]

def passing():
    return {"source_link_states":dict(a.SOURCE_COUNTS),"terrain_documents_compared":33,
            "native_layer_documents_verified":25,"distinct_layer_targets_mapped":25,"distinct_referenced_layers":25,
            "ordered_layer_links_observed":206,"ordered_layer_links_equal":206,
            "link_states_by_source_category":{"local_typed_header":{"external_native_equal":25},
                                              "external_typed_header":{"external_native_equal":181}}}

class Controls(unittest.TestCase):
    def test_plan(self):
        counts,rows,_=a.plan()
        self.assertEqual(len(rows),32)
        self.assertEqual(sum(counts.values()),33)
    def test_mixed_trace_helper(self):
        raw=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        s=a.render(raw).decode("utf8")
        self.assertEqual(s.count("if (asset.ClassID is not (156 or 1953259897))"),1)
        self.assertEqual(s.count('json.WriteString("export_instance", exportInstance);'),3)
        self.assertEqual(s.count('"nonexportable_terrain_and_layer_objects_skipped"'),1)
        self.assertEqual(s.count("FileMode.CreateNew"),3)
    def test_ordered_local_and_external(self):
        got=a.compare_list(ITEMS,RAW,T,POINTERS,{L,M})
        self.assertEqual(got,{"local_typed_header":{"same_file_local_equal":1},
                              "external_typed_header":{"external_native_equal":1}})
        got=a.compare_list(ITEMS,list(reversed(RAW)),T,POINTERS,{L,M})
        self.assertEqual(got,{"local_typed_header":{"pointer_drift":1},"external_typed_header":{"pointer_drift":1}})
    def test_missing_native_document(self):
        got=a.compare_list(ITEMS,RAW,T,POINTERS,{L})
        self.assertEqual(got["external_typed_header"],{"native_layer_document_unproven":1})
    def test_wrong_cardinality(self):
        for raw in (None,RAW[:1],RAW+RAW):
            got=a.compare_list(ITEMS,raw,T,POINTERS,{L,M})
            self.assertEqual(got,{"local_typed_header":{"ordered_layer_list_unproven":1},
                                  "external_typed_header":{"ordered_layer_list_unproven":1}})
    def test_wrong_pointer_identity(self):
        for raw in ([{"fileID":2,"guid":G,"type":2},RAW[1]],
                    [RAW[0],{"fileID":3,"guid":H,"type":3}],
                    [RAW[0],{"fileID":3,"guid":G,"type":2}]):
            self.assertEqual(sum(v["pointer_drift"] for v in a.compare_list(ITEMS,raw,T,POINTERS,{L,M}).values()),1)
    def test_qualification(self):
        self.assertTrue(a.qualified(passing()))
        for k in ("terrain_documents_compared","native_layer_documents_verified","distinct_layer_targets_mapped",
                  "ordered_layer_links_observed","ordered_layer_links_equal"):
            q=passing();q[k]-=1
            self.assertFalse(a.qualified(q))
        q=passing();q["link_states_by_source_category"]["local_typed_header"]={"external_native_equal":24,"pointer_drift":1}
        self.assertFalse(a.qualified(q))
        q=passing();q["distinct_referenced_layers"]=0
        self.assertFalse(a.qualified(q))
