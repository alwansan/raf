"""Source-free selection controls, never original-resource evidence."""
import unittest
from tools.white_mesh_batch import provider_reexport as p

def row(size=64,n=16,pixels=16,slots=1,valid=True):
    return dict(provider_bytes=size,n=n,pixels=pixels,slots=slots,valid=valid)

class Controls(unittest.TestCase):
    def test_smallest_whole_group(self):
        self.assertEqual(p.choose({"b":[row(65)],"a":[row(64),row(64)]}),"a")
    def test_equal_size_more_consumer_slots(self):
        self.assertEqual(p.choose({"a":[row(slots=1)],"b":[row(slots=4)]}),"b")
    def test_no_partial_group(self):
        self.assertIsNone(p.choose({"a":[row(),row(valid=False)]}))
    def test_provider_cap(self):
        self.assertIsNone(p.choose({"a":[row(p.old.MAX_PROVIDER+1)]}))
        self.assertEqual(p.choose({"a":[row(p.old.MAX_PROVIDER)]}),"a")
    def test_target_cap(self):
        self.assertIsNone(p.choose({"a":[row() for _ in range(p.MAX_TARGETS+1)]}))
    def test_byte_and_pixel_caps(self):
        self.assertIsNone(p.choose({"a":[row(n=p.MAX_BATCH_BYTES),row(n=1)]}))
        self.assertIsNone(p.choose({"a":[row(pixels=p.MAX_TOP_PIXELS+1)]}))
    def test_inconsistent_provider_records(self):
        self.assertIsNone(p.choose({"a":[row(64),row(65)]}))

if __name__=="__main__":unittest.main()
