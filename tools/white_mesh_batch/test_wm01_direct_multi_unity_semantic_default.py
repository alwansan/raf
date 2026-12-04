import struct,unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_semantic_default import history,remap_locations,interfaces
from scripts.gt_original_921_shaderlab import unity_varying_semantics
def sample(loc):
    # Authored minimal word stream, not an executable module; tests only
    # the bounded exact-name/location parser.
    w=[0x07230203,0x00010300,0,3,0,(3<<16)|5,1,120,(4<<16)|59,2,1,1,(4<<16)|71,1,30,loc]
    return struct.pack("<"+"I"*len(w),*w)
def refl(loc,name="x",typ="vec2"):
    return {"inputs":[{"name":name,"location":loc,"type":typ}],"outputs":[]}
class MultiUnitySemanticDefault(unittest.TestCase):
    def test_history(self):history()
    def test_exact_semantic_only(self):
        s="    [[vk::location(7)]] float2 uv : TEXCOORD7;"
        self.assertEqual(unity_varying_semantics(s),"    float2 uv : TEXCOORD7;")
        with self.assertRaises(ValueError):unity_varying_semantics(s.replace("TEXCOORD7","TEXCOORD8"))
    def test_only_location_word_changes(self):
        data,n=remap_locations(sample(2),refl(7),refl(2))
        self.assertEqual(n,1);self.assertEqual(data,sample(7))
    def test_type_or_name_drift_rejected(self):
        for after in (refl(2,"other"),refl(2,typ="vec3")):
            with self.assertRaises(ValueError):remap_locations(sample(2),refl(7),after)
    def test_old_location_mismatch_rejected(self):
        with self.assertRaises(ValueError):remap_locations(sample(2),refl(7),refl(3))
    def test_duplicate_location_rejected(self):
        with self.assertRaises(ValueError):interfaces({"inputs":[{"name":"a","location":0,"type":"vec2"},{"name":"b","location":0,"type":"vec2"}]})
