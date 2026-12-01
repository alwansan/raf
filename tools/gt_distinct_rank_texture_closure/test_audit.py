import unittest
from types import SimpleNamespace
from tools.gt_distinct_rank_texture_closure.audit import source_adapter,source_mip_observation,classify
from scripts import gt_particle108_source_pixel_parity as pixels
class TextureClosureTests(unittest.TestCase):
    def fixture(self):
        return {"image data":[0]*8,"m_StreamData":{"path":"","offset":0,"size":0},"m_Width":4,"m_Height":4,
                "m_TextureDimension":2,"m_ImageCount":1,"m_MipCount":1,"m_TextureFormat":10,"m_CompleteImageSize":8}
    def test_inline_adapter_uses_explicit_bytes(self):
        obj,name=source_adapter(self.fixture(),SimpleNamespace())
        self.assertIsNone(name);self.assertEqual(pixels.exact_payload(obj,None,None),(b"\0"*8,"inline"))
    def test_mixed_payload_not_accepted(self):
        t=self.fixture();t["m_StreamData"]={"path":"example.resS","offset":0,"size":8}
        obj,name=source_adapter(t,SimpleNamespace());self.assertEqual(name,"example.resS")
        with self.assertRaisesRegex(ValueError,"ambiguous_inline_stream_texture"):pixels.exact_payload(obj,None,None)
    def test_reject_traversal_and_invalid_bytes(self):
        t=self.fixture();t["m_StreamData"]={"path":"../example.resS","offset":0,"size":8}
        with self.assertRaises(ValueError):source_adapter(t,None)
        t=self.fixture();t["image data"]=[256]
        with self.assertRaises(ValueError):source_adapter(t,None)
    def test_bc_chain_extent_and_unsupported_codec(self):
        t=self.fixture();self.assertEqual(source_mip_observation(t,b"\0"*8)["status"],"OBSERVED_BC_CHAIN")
        with self.assertRaises(ValueError):source_mip_observation(t,b"\0"*7)
        t["m_TextureFormat"]=4;self.assertEqual(source_mip_observation(t,b"\0"*64)["status"],"codec_layout_not_admitted")
    def test_error_privacy(self):
        self.assertEqual(classify(ValueError("source_complete_image_size_mismatch")),"source_complete_image_size_mismatch")
        self.assertEqual(classify(ValueError("private/original_name")),"private_ValueError")
if __name__=="__main__":unittest.main()
