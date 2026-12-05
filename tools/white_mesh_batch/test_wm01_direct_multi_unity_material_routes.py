import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_material_routes import history,select_indices,LANES,COUNTS

def key(ids,tier=0):
    import json
    return (0,(("m_KeywordIndices",json.dumps(ids)),("m_ShaderHardwareTier",json.dumps(tier))))
class MultiUnityMaterialRoutes(unittest.TestCase):
    def test_history(self):history()
    def test_lane_scope(self):
        self.assertEqual(len(LANES),10)
        self.assertEqual({p for _,p,_ in LANES},{0,1,3,4,5})
        self.assertEqual(sum(sum(x) for x in COUNTS),215)
    def test_projection_preserves_original_key_order(self):
        keys=[[key([0,1]),key([0,1,3]),key([2]),key([0,1],1),key([2,3])]]
        selected,observed=select_indices(["a","b","c","g"],[["a","b"],["c"]],keys,counts=[[3,2]])
        self.assertEqual(observed,[[3,2]])
        self.assertEqual(selected,[(0,0,3),(0,1,2)])
    def test_no_fallback_for_empty_projection(self):
        keys=[[key([3]),key([0,2])]]
        self.assertEqual(select_indices(["a","b","c","g"],[["a","b"],["c"]],keys,counts=[[0,0]])[0],[])
    def test_baseline_only_or_wrong_population_rejected(self):
        with self.assertRaises(ValueError):select_indices(["a","b","c"],[["a","b"],["c"]],[[key([0,1]),key([2])]],counts=[[1,1]])
        with self.assertRaises(ValueError):select_indices(["a","b","c"],[["a","b"],["c"]],[[key([]),key([0,1]),key([2])]],counts=[[2,1]])
