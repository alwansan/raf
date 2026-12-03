import unittest
import yaml
from tools.gt_terrain_alpha_native_import import audit as a
HEADER="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
DOC="--- !u!28 &7\nTexture2D:\n  m_CorrespondingSourceObject: {fileID: 0}\n  image data: 2\n  _typelessdata: 0001\n"
OTHER="--- !u!156 &9\nTerrainData:\n  m_Name: other\n"
class Tests(unittest.TestCase):
    def test_exact_isolation(self):
        raw=(HEADER+OTHER+DOC).encode();out,f=a.isolate(raw,7)
        self.assertEqual(out,(HEADER+DOC).encode())
        self.assertEqual(a.counted.counted_bytes(f),("counted_hex_length_verified",b"\x00\x01"))
    def test_trailing_doc_removed(self):
        self.assertEqual(a.isolate((HEADER+DOC+OTHER).encode(),7)[0],(HEADER+DOC).encode())
    def test_external_pointer(self):
        raw=(HEADER+DOC.replace("{fileID: 0}","{fileID: 1, guid: "+"a"*32+", type: 2}")).encode()
        with self.assertRaises(ValueError):a.isolate(raw,7)
    def test_nonnull_local(self):
        with self.assertRaises(ValueError):a.isolate((HEADER+DOC.replace("fileID: 0","fileID: 8")).encode(),7)
    def test_duplicate_anchor(self):
        with self.assertRaises(ValueError):a.isolate((HEADER+DOC+DOC).encode(),7)
    def test_wrong_class(self):
        with self.assertRaises(ValueError):a.isolate((HEADER+OTHER+DOC).encode(),9)
    def test_stream_nonempty(self):
        with self.assertRaises(ValueError):a.isolate((HEADER+DOC+"  m_StreamData: {offset: 0, size: 4, path: resource}\n").encode(),7)
    def test_extra_exact(self):
        self.assertEqual(a.typed_extra(dict(m_IsReadable=True,m_ColorSpace=0,m_TextureDimension=2)),dict(m_IsReadable=1,m_ColorSpace=0,m_TextureDimension=2))
        with self.assertRaises(ValueError):a.typed_extra(dict(m_IsReadable=2,m_ColorSpace=0,m_TextureDimension=2))
    def test_equal_partition(self):
        x=dict(raw_bytes=2,raw_sha256="x",integers={},sampler={},extra={})
        self.assertTrue(all(a.equal_snapshot(x,x).values()))
        self.assertFalse(a.equal_snapshot(x,dict(x,raw_sha256="y"))["raw_sha256"])
    def test_meta_diagnostic(self):
        m=a.meta("a"*32,7)
        self.assertIn(b"mainObjectFileID: 7",m);self.assertIn(b"NativeFormatImporter:",m)
if __name__=="__main__":unittest.main()
