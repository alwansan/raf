import unittest
from tools.gt_distinct_rank_material_admission import audit as a
from tools.gt_top_engine_mip_import import audit as base

class RankAdmissionTests(unittest.TestCase):
    def test_receipt(self):a.history()
    def test_three_exact_type_bytes(self):
        g=["1"*32,"2"*32,"3"*32]
        raw="".join("  m_Texture: {fileID: 2800000, guid: %s, type: 3}\n"%x for x in g).encode()
        fixed=a.patch_three(raw,g)
        self.assertEqual(sum(x!=y for x,y in zip(raw,fixed)),3)
        self.assertEqual(fixed.count(b"type: 2"),3)
    def test_duplicate_target_rejected(self):
        with self.assertRaises(base.Failure):a.patch_three(b"",["1"*32]*3)
    def test_missing_target_rejected(self):
        with self.assertRaises(base.Failure):a.patch_three(b"",["1"*32,"2"*32,"3"*32])
    def test_row_gate(self):
        row=dict(material_identity=True,shader_identity=True,material_file_exact=True,meta_exact=True,keywords_exact=True,slots=4,saved_uv_exact=4,saved_pointer_exact=4,runtime_pointer_exact=3)
        self.assertTrue(a.accepted_row(row));row["keywords_exact"]=False;self.assertFalse(a.accepted_row(row))
    def test_empty_route_packet_rejects(self):
        with self.assertRaises(base.Failure):a.engine_declarations("",[],[])
    def test_missing_uv_rejects(self):
        with self.assertRaises(base.Failure):a.uv_bits([0,0])
if __name__=="__main__":unittest.main()
