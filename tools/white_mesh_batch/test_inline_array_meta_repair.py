"""Authored-only tests for the exact inline source path."""
import unittest
from tools.white_mesh_batch import inline_array_meta_repair as r

class Controls(unittest.TestCase):
    def test_inline_bytes_no_stream(self):
        self.assertEqual(r.inline_payload({"image data":b"abc","m_DataSize":3}),b"abc")
    def test_explicit_zero_stream(self):
        self.assertEqual(r.inline_payload({"m_ImageData":[0,127,255],"m_DataSize":3,
            "m_StreamData":{"path":"","offset":0,"size":0}}),bytes([0,127,255]))
    def test_mixed_stream_rejected(self):
        with self.assertRaisesRegex(ValueError,"inline_descriptor"):
            r.inline_payload({"image data":b"a","m_StreamData":{"path":"provider.resS","offset":0,"size":1}})
    def test_ambiguous_dual_payload_rejected(self):
        with self.assertRaisesRegex(ValueError,"inline_descriptor"):
            r.inline_payload({"image data":b"a","m_ImageData":b"b"})
    def test_empty_rejected(self):
        with self.assertRaisesRegex(ValueError,"inline_descriptor"):
            r.inline_payload({"image data":b""})
    def test_declared_extent_must_match(self):
        with self.assertRaisesRegex(ValueError,"inline_extent"):
            r.inline_payload({"image data":b"abc","m_DataSize":4})
    def test_invalid_byte_rejected(self):
        with self.assertRaises(ValueError):
            r.inline_payload({"image data":[256]})
    def test_zero_stream_with_nonzero_offset_rejected(self):
        with self.assertRaisesRegex(ValueError,"inline_descriptor"):
            r.inline_payload({"image data":b"a","m_StreamData":{"path":"","offset":1,"size":0}})
if __name__=="__main__":unittest.main()
