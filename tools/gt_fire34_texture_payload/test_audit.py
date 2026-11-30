import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch
from tools.gt_fire34_texture_payload.audit import (layout,alpha_metrics,decode_level,stream_request,
    verified_split_range,CAP,MAX_SEQUENTIAL_HASH_BYTES)
from scripts import gt_zip2_payloads as zip2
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

    def test_provider_extent_distinct_from_full_stage_budget(self):
        raw=NS(path="archive:/CAB-a/a.resS",offset=CAP+8,size=8)
        tex=NS(m_StreamData=raw,image_data=b"");tree={"m_StreamData":vars(raw)}
        records={"Raft_Data/a.resS":("split",MAX_SEQUENTIAL_HASH_BYTES,"a"*64)}
        self.assertEqual(stream_request(tree,tex,records)[2:],(CAP+8,8))
        with self.assertRaisesRegex(ValueError,"^provider_extent$"):
            stream_request(tree,tex,{"Raft_Data/a.resS":("split",CAP,"a"*64)})
        with self.assertRaisesRegex(ValueError,"^provider_hash_budget$"):
            stream_request(tree,tex,{"Raft_Data/a.resS":("plain",MAX_SEQUENTIAL_HASH_BYTES,"a"*64)})
        with self.assertRaisesRegex(ValueError,"^provider_hash_budget$"):
            stream_request(tree,tex,{"Raft_Data/a.resS":("split",MAX_SEQUENTIAL_HASH_BYTES+1,"a"*64)})
        with self.assertRaisesRegex(ValueError,"^provider_manifest_record$"):
            stream_request(tree,tex,{"Raft_Data/a.resS":("split",MAX_SEQUENTIAL_HASH_BYTES,"bad")})

    def test_ordered_split_range_crosses_parts_and_checks_outside_range(self):
        with TemporaryDirectory() as d,patch.object(zip2,"PART_SIZE",4),patch.object(zip2,"READ_SIZE",2):
            root=Path(d)
            for i,part in enumerate((b"abcd",b"efgh",b"ij")):
                (root/f"part-{i:05d}").write_bytes(part)
            digest=sha256(b"abcdefghij").hexdigest()
            self.assertEqual(verified_split_range(root,10,digest,3,5),b"defgh")
            (root/"part-00002").write_bytes(b"xx")
            with self.assertRaisesRegex(ValueError,"^split_provider_SHA_mismatch$"):
                verified_split_range(root,10,digest,3,5)
            (root/"part-00002").write_bytes(b"ij")
            (root/"part-00003").write_bytes(b"x")
            with self.assertRaisesRegex(ValueError,"^zip2_split_parts_missing_duplicate_or_extra$"):
                verified_split_range(root,10,digest,3,5)

    def test_split_range_refuses_wrong_extent_missing_part_and_link(self):
        with TemporaryDirectory() as d,patch.object(zip2,"PART_SIZE",4):
            root=Path(d);digest=sha256(b"abcd").hexdigest()
            with self.assertRaisesRegex(ValueError,"^provider_extent$"):
                verified_split_range(root,4,digest,3,2)
            with self.assertRaisesRegex(ValueError,"^zip2_split_parts_missing_duplicate_or_extra$"):
                verified_split_range(root,4,digest,0,1)
            (root/"README.txt").write_bytes(b"abcd")
            (root/"part-00000").symlink_to(root/"README.txt")
            with self.assertRaisesRegex(ValueError,"^symlinked_original_or_stage$"):
                verified_split_range(root,4,digest,0,1)
