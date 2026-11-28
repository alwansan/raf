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
    def test_source_calls_include_properties_indexers_and_literal_args(self):
        p=a.source_calls("_RenderTexturesSet.Get(); _RenderTexturesSet.Image; _RenderTexturesSet[2]; _RenderTexturesSet.Get2(3, true);","")
        actual={(x["name_hash"],tuple(x["args"]),tuple(x["kinds"])) for x in p}
        self.assertEqual(actual,{(a.digest(b"Get"),(),()),(a.digest(b"get_Image"),(),()),(a.digest(b"get_Item"),(2,),("int",)),(a.digest(b"Get2"),(3,1),("int","bool"))})
    def test_source_calls_refuse_nonliteral_and_comments(self):
        p=a.source_calls("// _RenderTexturesSet.Hidden();\n_RenderTexturesSet.Request(index); _RenderTexturesSet.Get(-1);","")
        self.assertEqual(p,[dict(name_hash=a.digest(b"Get"),args=[-1],kinds=["int"])])
    def test_return_probe_never_uses_unrelated_member(self):
        p=a.source_calls("_RenderTexturesSet.Get(); other.Get();","")
        self.assertEqual(p,[dict(name_hash=a.digest(b"Get"),args=[],kinds=[])])
if __name__=="__main__":unittest.main()
