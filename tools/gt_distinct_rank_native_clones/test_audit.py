import unittest
from tools.gt_distinct_rank_native_clones import audit as a
OLD=["a"*32,"b"*32,"c"*32];NEW=["d"*32,"e"*32,"f"*32]
def fixture():
    s="%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"
    for i,g in enumerate(OLD+["0"*32]):
        s+=f"      slot{i}:\n        m_Texture: {{fileID: {2800000 if i<3 else 0}, guid: {g}, type: {3 if i<3 else 0}}}\n        m_Scale: {{x: 1, y: 1}}\n        m_Offset: {{x: 0, y: 0}}\n"
    return s.encode()
class Controls(unittest.TestCase):
    def test_prior(self):self.assertEqual(a.history()["typed_importer_pptrs"],57)
    def test_guid_uniqueness(self):
        it=iter(NEW);self.assertEqual(a.fresh_guids(OLD,3,lambda:next(it)),NEW)
    def test_guid_collision(self):
        with self.assertRaisesRegex(a.base.Failure,"clone_guid_collision"):a.fresh_guids(OLD,1,lambda:OLD[0])
    def test_exact_three_patch(self):
        raw=fixture();fixed=a.patch_clones(raw,dict(zip(OLD,NEW)))
        self.assertEqual(len(raw),len(fixed));self.assertEqual(fixed.count(b"type: 2"),3)
        for g in NEW:self.assertIn(g.encode(),fixed)
        for g in OLD:self.assertNotIn(g.encode(),fixed)
    def test_other_occurrence_blocks(self):
        raw=fixture()+b"  m_Name: "+OLD[0].encode()+b"\n"
        with self.assertRaisesRegex(a.base.Failure,"clone_patch_ambiguous"):a.patch_clones(raw,dict(zip(OLD,NEW)))
    def test_embedded_document_blocks(self):
        with self.assertRaisesRegex(a.base.Failure,"selected_material_storage"):a.material_body(fixture()+b"--- !u!21 &2\nMaterial: {}\n")
    def test_wrong_type_blocks(self):
        with self.assertRaises(a.base.Failure):a.patch_clones(fixture().replace(b"type: 3",b"type: 2",1),dict(zip(OLD,NEW)))
    def test_malformed_guid_mapping(self):
        with self.assertRaisesRegex(a.base.Failure,"clone_patch_population"):a.patch_clones(fixture(),dict(zip(OLD,[NEW[0]]*3)))
if __name__=="__main__":unittest.main()
