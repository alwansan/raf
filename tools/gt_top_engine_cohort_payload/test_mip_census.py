import io
import unittest
from hashlib import sha256
from tools.gt_top_engine_cohort_payload import mip_census as m

class MipCensus(unittest.TestCase):
    def test_bc1_npot(self):
        self.assertEqual(m.layout(7,5,3,10),[(7,5,0,32),(3,2,32,8),(1,1,40,8)])
    def test_bc3_floor(self):
        self.assertEqual(m.layout(4,4,3,12),[(4,4,0,16),(2,2,16,16),(1,1,32,16)])
    def test_bad_descriptor(self):
        for args in ((0,4,1,10),(4,4,4,12),(4,4,1,100),(True,4,1,10)):
            with self.assertRaises(m.CensusError):m.layout(*args)
    def test_capture_one_authenticated_read(self):
        raw=b"abcdefghijklmno";opened=[]
        def opener(path):
            opened.append(path);return io.BytesIO(raw),len(raw)
        q=m.capture("authored",(len(raw),sha256(raw).hexdigest()),[(0,2,6),(1,6,5),(2,2,6)],opener=opener,chunk=4)
        self.assertEqual(q,{0:b"cdefgh",1:b"ghijk",2:b"cdefgh"});self.assertEqual(len(opened),1)
    def test_capture_digest_rejects_same_size(self):
        raw=b"abcdef"
        with self.assertRaisesRegex(m.CensusError,"provider_digest_mismatch"):
            m.capture("authored",(6,sha256(b"abcdeg").hexdigest()),[(0,1,3)],opener=lambda _: (io.BytesIO(raw),6),chunk=2)
    def test_capture_out_of_range(self):
        raw=b"abcdef"
        with self.assertRaisesRegex(m.CensusError,"range_outside_provider"):
            m.capture("authored",(6,sha256(raw).hexdigest()),[(0,5,2)],opener=lambda _: (io.BytesIO(raw),6))
    def test_bc1_decode_lower(self):
        r=m.observe(bytes(24),m.layout(4,4,3,10),10)
        self.assertEqual(r,dict(mips=3,lower_mips=2,lower_bytes=16,decoded_lower_mips=2,nonconstant_lower_mips=0))
    def test_bc3_decode_lower(self):
        r=m.observe(bytes(48),m.layout(4,4,3,12),12)
        self.assertEqual(r["decoded_lower_mips"],2);self.assertEqual(r["lower_bytes"],32)
    def test_truncated_or_extra_chain(self):
        for n in (23,25):
            with self.assertRaisesRegex(m.CensusError,"source_full_chain_extent_mismatch"):
                m.observe(bytes(n),m.layout(4,4,3,10),10)
    def test_single_mip_not_lower(self):
        self.assertEqual(m.observe(bytes(8),m.layout(4,4,1,10),10)["decoded_lower_mips"],0)

if __name__=="__main__":unittest.main()
