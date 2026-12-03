import unittest,copy,json
from tools.gt_terrain_alpha_native_import import audit_v2 as a
from tools.gt_terrain_alpha_native_import import audit as old
from tools.gt_terrain_alpha_native_import.test_audit import HEADER,DOC,OTHER
V2="  m_StreamData: {serializedVersion: 2, offset: 0, size: 0, path: ''}\n"
def raw(stream=V2,doc=DOC):
    return (HEADER+OTHER+doc+stream).encode()
class Controls(unittest.TestCase):
    def test_observed_exact_version2(self):
        isolated,f=a.isolate(raw(),7)
        self.assertEqual(isolated,(HEADER+DOC+V2).encode())
        self.assertEqual(a.counted.counted_bytes(f),("counted_hex_length_verified",b"\x00\x01"))
        with self.assertRaises(ValueError):old.isolate(raw(),7)
    def test_other_versions_and_absence(self):
        for x in ("",V2.replace("serializedVersion: 2","serializedVersion: 1"),V2.replace("serializedVersion: 2","serializedVersion: 3"),V2.replace("serializedVersion: 2, ","")):
            with self.assertRaises(ValueError):a.isolate(raw(x),7)
    def test_nonzero_or_external(self):
        for x in (V2.replace("offset: 0","offset: 1"),V2.replace("size: 0","size: 1"),V2.replace("path: ''","path: resource")):
            with self.assertRaises(ValueError):a.isolate(raw(x),7)
    def test_shape_and_duplicate(self):
        for x in (V2.replace("offset: 0","offset: 0, offset: 0"),V2.replace("size: 0, ",""),V2.replace("size: 0","size: 0, unknown: 0"),V2.replace("size: 0","size: 00")):
            with self.assertRaises(ValueError):a.isolate(raw(x),7)
    def test_pointer_guard(self):
        for d in (DOC.replace("fileID: 0","fileID: 8"),DOC.replace("{fileID: 0}","{fileID: 0, guid: "+"a"*32+", type: 2}")):
            with self.assertRaises(ValueError):a.isolate(raw(doc=d),7)
    def test_anchor_guard(self):
        for x in (raw(doc=DOC+DOC),raw(doc=DOC.replace("!u!28","!u!156"))):
            with self.assertRaises(ValueError):a.isolate(x,7)
    def test_retained_receipt(self):
        r=a.s.c.pinned_json(a.PRIOR,a.BLOB);self.assertTrue(a.receipt_ok(r))
        for k,v in (("stream_shape_counts",{"version1_empty":66}),("first_target_state_counts",{"admitted":66}),
                    ("source_unchanged",False),("private_texture_staging_written",True),("editor_started",True)):
            q=copy.deepcopy(r);q["observed"][k]=v
            with self.assertRaises(ValueError):a.receipt_ok(q)
if __name__=="__main__":unittest.main()
