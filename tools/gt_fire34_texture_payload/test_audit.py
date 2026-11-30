import unittest
from types import SimpleNamespace as NS
from tools.gt_fire34_texture_payload.audit import layout,alpha_metrics,decode_level,stream_request
class PayloadTest(unittest.TestCase):
    def test_rgba_chain(self):
        self.assertEqual(layout(4,2,3,4),[(4,2,0,32),(2,1,32,8),(1,1,40,4)])
    def test_bc_block_minimum(self):
        self.assertEqual(layout(5,3,3,12),[(5,3,0,32),(2,1,32,16),(1,1,48,16)])
        with self.assertRaises(ValueError):layout(5,3,4,12)
    def test_alpha_metrics(self):
        raw=bytes([0,0,0,0,9,0,0,0,0,1,0,128,4,3,2,255])
        self.assertEqual(alpha_metrics(decode_level(raw,4,1,4)),dict(texels=4,alpha_zero=2,alpha_partial=1,alpha_opaque=1,transparent_nonblack_rgb=1))
    def test_bad_format_or_length(self):
        with self.assertRaises(ValueError):layout(4,4,1,99)
        with self.assertRaises(ValueError):decode_level(b"x",4,4,4)
    def test_stream_scope_and_reader_identity(self):
        raw=NS(path="archive:/CAB-a/a.resS",offset=3,size=8);tex=NS(m_StreamData=raw,image_data=b"")
        tree={"m_StreamData":vars(raw)};records={"Raft_Data/a.resS":("plain",20,"a"*64)}
        self.assertEqual(stream_request(tree,tex,records)[2:],(3,8))
        with self.assertRaises(ValueError):stream_request(tree,NS(m_StreamData=raw,image_data=b"x"),records)
        with self.assertRaises(ValueError):stream_request(tree,tex,{"Raft_Data/a.resS":("plain",10,"a"*64)})
        with self.assertRaises(ValueError):stream_request(tree,tex,{})
