import unittest
from tools.gt_fft_original_cache import audit as a
class Controls(unittest.TestCase):
    def test_exact_original_cache_allocator_selection(self):
        source="public RenderTexture Get() { return null; } public RenderTexture Other() { return null; }"
        p=a.allocation_route("_RenderTexturesSet.Get();","",source)
        self.assertTrue(p["allocator_source_call_matched"])
        self.assertEqual(p["allocator_name_hash"],a.digest(b"Get"))
    def test_unrelated_and_commented_calls_not_selected(self):
        p=a.allocation_route("// _RenderTexturesSet.Get();\n_RenderTexturesSet.Other(1);","",
                            "public RenderTexture Get() {return null;} public RenderTexture Other(int x){return null;}")
        self.assertFalse(p["allocator_source_call_matched"])
    def test_ambiguous_allocators_refused(self):
        with self.assertRaises(ValueError):
            a.allocation_route("_RenderTexturesSet.Get(); _RenderTexturesSet.Other();","",
                "public RenderTexture Get(){return null;} public RenderTexture Other(){return null;}")
if __name__=="__main__":unittest.main()
