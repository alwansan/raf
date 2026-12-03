"""Authored tests for large-provider bounded partition, not original evidence."""
import unittest
from tools.white_mesh_batch import large_provider_reexport as p

def row(i, size=512*1024**2,n=1024**2,pixels=1024**2,valid=True):
    return dict(key=(28,"authored",i),offset=i*1024,provider_bytes=size,n=n,pixels=pixels,slots=1,valid=valid)

class Controls(unittest.TestCase):
    def test_whole_283_cohort(self):
        rows=[row(i) for i in range(283)]
        self.assertEqual(p.choose({"authored":rows}),"authored")
        groups=p.batches(list(reversed(rows)))
        self.assertEqual([r for g in groups for r in g],rows)
        self.assertEqual([len(g) for g in groups],[64,64,64,64,27])
        for g in groups:
            self.assertLessEqual(sum(r["n"] for r in g),p.MAX_BATCH_BYTES)
            self.assertLessEqual(sum(r["pixels"] for r in g),p.MAX_TOP_PIXELS)
    def test_exact_old_cap_rejected(self):
        with self.assertRaisesRegex(ValueError,"large_provider_scope"):
            p.choose({"a":[row(i,size=p.old.MAX_PROVIDER) for i in range(283)]})
    def test_new_cap_and_population(self):
        with self.assertRaisesRegex(ValueError,"large_provider_scope"):
            p.choose({"a":[row(i,size=p.MAX_LARGE_PROVIDER+1) for i in range(283)]})
        with self.assertRaisesRegex(ValueError,"large_provider_scope"):
            p.choose({"a":[row(i) for i in range(282)]})
    def test_multiple_providers(self):
        with self.assertRaisesRegex(ValueError,"large_provider_scope"):
            p.choose({"a":[row(0)],"b":[row(1)]})
    def test_duplicate_and_invalid(self):
        with self.assertRaisesRegex(ValueError,"batch_partition"):
            p.batches([row(0),row(0)])
        with self.assertRaisesRegex(ValueError,"large_cohort_extent"):
            p.batches([row(0,valid=False)])
    def test_range_outside_provider(self):
        r=row(0);r["offset"]=r["provider_bytes"]
        with self.assertRaisesRegex(ValueError,"large_cohort_extent"):
            p.batches([r])
    def test_byte_partition(self):
        rows=[row(i,n=p.old.MAX_PAYLOAD,pixels=1) for i in range(5)]
        self.assertEqual([len(g) for g in p.batches(rows)],[4,1])
    def test_pixel_partition(self):
        rows=[row(i,n=1,pixels=p.pixels.MAX_PIXELS) for i in range(5)]
        self.assertEqual([len(g) for g in p.batches(rows)],[4,1])

if __name__=="__main__":unittest.main()
