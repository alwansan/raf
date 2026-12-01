import re,unittest
from tools.gt_distinct_rank_extra_texture_refs import audit as a
G="a1b2c3d4e5f60718293a4b5c6d7e8f90"
P={"fileID":"2800000","guid":G,"type":"3"}
class Controls(unittest.TestCase):
    def test_prior_receipt(self):self.assertEqual(a.history()["all_top_mips_exact"],42)
    def test_srgb_nested(self):self.assertEqual(a.srgb("TextureImporter:\n  mipmaps:\n    sRGBTexture: 1\n"),("mipmaps",1))
    def test_srgb_root(self):self.assertEqual(a.srgb("TextureImporter:\n  sRGBTexture: 0\n"),("root",0))
    def test_srgb_absent_and_ambiguous(self):
        self.assertEqual(a.srgb("TextureImporter: {}\n"),("absent",None))
        self.assertEqual(a.srgb("TextureImporter:\n  sRGBTexture: 1\n  mipmaps:\n    sRGBTexture: 1\n"),("ambiguous",None))
    def test_only_typed_pointer(self):
        self.assertEqual(len(list(a.walk({"texture":P,"name":G,"other":{"fileID":"28","guid":G,"type":"3"}},{G}))),1)
    def test_slot_identity_not_other_fields(self):
        q=dict(P);d={"Material":{"m_SavedProperties":{"m_TexEnvs":{"private":{"m_Texture":P}}},"other":q}}
        slots=a.slot_nodes(d)
        self.assertEqual(slots,{id(P):"private"});self.assertNotIn(id(q),slots)
    def test_sequence_slot(self):
        self.assertEqual(a.slot_nodes({"Material":{"m_SavedProperties":{"m_TexEnvs":[{"m_First":"private","m_Second":{"m_Texture":P}}]}}}),{id(P):"private"})
    def test_document_class_field(self):
        raw=("%YAML 1.1\n--- !u!213 &7\nSprite:\n  m_RD:\n    texture: {fileID: 2800000, guid: "+G+", type: 3}\n").encode()
        row=list(a.docs_with_refs(raw,{G},re.compile(G.encode()),False))[0]
        self.assertEqual(row[:2],(213,7));self.assertEqual(a.field_category(row[4][0][0],None),"m_RD.texture")
if __name__=="__main__":unittest.main()
