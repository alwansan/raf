import tempfile,unittest
from pathlib import Path
from tools.gt_distinct_rank_integration_scope import audit as a
from tools.gt_top_engine_mip_import import audit as base
G="a"*32
P=("{fileID: 2800000, guid: "+G+", type: 3}").encode()
class IntegrationScopeTests(unittest.TestCase):
    def test_history(self):a.history()
    def test_guid_occurrence_grammar(self):
        self.assertEqual(a.guid_hits(P,G),(1,1))
        self.assertEqual(a.guid_hits(P.replace(b"type: 3",b"type: 2"),G),(1,0))
        self.assertEqual(a.guid_hits(P+G.upper().encode(),G),(2,1))
    def test_source_trace_alias(self):
        m={(21,"a",1):(2100000,G,"2"),(21,"b",2):(2100000,G,"2")}
        self.assertEqual(len(a.reverse_trace(m)[(G,2100000)]),2)
    def test_only_proved_reference_admitted(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);tex=p/"t.png";meta=p/"t.png.meta";m=p/"m.mat"
            tex.write_bytes(b"image");meta.write_text("guid: "+G+"\n");m.write_bytes(P)
            q,n=a.file_scan({tex,meta,m},{G:tex},{(m,G):1})
            self.assertTrue(q[G]["all_ascii_occurrences_classified"])
            m.write_bytes(P+P)
            q,n=a.file_scan({tex,meta,m},{G:tex},{(m,G):1})
            self.assertFalse(q[G]["all_ascii_occurrences_classified"])
    def test_external_reference_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);tex=p/"t.png";meta=p/"t.png.meta";scene=p/"scene.unity"
            tex.write_bytes(b"image");meta.write_text("guid: "+G+"\n");scene.write_bytes(P)
            q,n=a.file_scan({tex,meta,scene},{G:tex},{})
            self.assertEqual(q[G]["unadmitted_files"],1)
            self.assertFalse(q[G]["all_ascii_occurrences_classified"])
    def test_missing_expected_reference(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);tex=p/"t.png";meta=p/"t.png.meta";mat=p/"m.mat"
            tex.write_bytes(b"image");meta.write_text("guid: "+G+"\n");mat.write_bytes(b"none")
            q,n=a.file_scan({tex,meta,mat},{G:tex},{(mat,G):1})
            self.assertFalse(q[G]["all_proved_occurrences_observed"])
    def test_missing_meta_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tex=Path(d)/"t.png";tex.write_bytes(b"image")
            with self.assertRaises(base.Failure):a.file_scan({tex},{G:tex},{})
if __name__=="__main__":unittest.main()
