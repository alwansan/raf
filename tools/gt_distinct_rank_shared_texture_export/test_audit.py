import re,struct,unittest
from tools.gt_distinct_rank_shared_texture_export import audit as a
G="a1b2c3d4e5f60718293a4b5c6d7e8f90"
class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(a.history()["cumulative_new_source_payload_observations"],39)
    def test_actual_typed_pointer(self):
        self.assertEqual(a.walk_pptrs({"m_Texture":{"fileID":"2800000","guid":G,"type":"3"}},{G})[G],1)
    def test_wrong_kind_and_fileid(self):
        self.assertFalse(a.walk_pptrs([{"fileID":"28","guid":G,"type":"3"},{"fileID":"2800000","guid":G,"type":"2"}],{G}))
    def test_string_is_not_pptr(self):
        self.assertFalse(a.walk_pptrs({"name":G},{G}))
    def test_yaml_reference(self):
        raw=("%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  t: {fileID: 2800000, guid: "+G+", type: 3}\n").encode()
        self.assertEqual(a.typed_yaml(raw,{G},re.compile(G.encode(),re.I),False)[G],1)
    def test_binary_encodings(self):
        self.assertIn(bytes.fromhex(G),a.guid_tokens(G))
        self.assertEqual(len(a.guid_tokens(G)),3)
    def test_serialized_header(self):
        raw=struct.pack(">4I",20,64,17,32)+bytes(48)
        self.assertTrue(a.serialized_header(raw));self.assertFalse(a.serialized_header(raw[:-1]))
    def test_random_header_not_serialized(self):
        self.assertFalse(a.serialized_header(b"UnityFS"+bytes(80)))
if __name__=="__main__":unittest.main()
