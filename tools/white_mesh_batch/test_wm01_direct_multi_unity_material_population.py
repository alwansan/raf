import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_material_population import history,select_all,LANES,TOTAL,summarize
from tools.white_mesh_batch.test_wm01_direct_multi_unity_material_routes import key
class MaterialPopulation(unittest.TestCase):
    def test_history(self):history()
    def test_full_lane_count(self):
        self.assertEqual(len(LANES),TOTAL);self.assertEqual([x[0] for x in LANES],list(range(15,230)))
        self.assertEqual({p for _,p,_ in LANES},{0,1,3,4,5})
    def test_all_exact_pairs_including_baseline(self):
        keys=[[key([0,1]),key([0,1,3]),key([2]),key([0,1],1),key([2,3])]]
        chosen,counts=select_all(["a","b","c","g"],[["a","b"],["c"]],keys,counts=[[3,2]])
        self.assertEqual(chosen,[(0,0,0),(0,0,1),(0,0,3),(0,1,2),(0,1,4)])
    def test_no_projection_fallback(self):
        self.assertEqual(select_all(["a","b","c"],[["a","b"],["c"]],[[key([])]],counts=[[0,0]])[0],[])
        with self.assertRaises(ValueError):select_all(["a","b","c"],[["a","b"],["c"]],[[key([])]],counts=[[1,0]])
    def test_summary_rejects_partial_metadata_or_io(self):
        r=dict(ordinal=15,pass_ordinal=0,material_slot=1,bundle_built=True,measurement_complete=True,
            vertex_inputs_exact=True,vertex_outputs_exact=True,fragment_inputs_exact=True,fragment_outputs_exact=True,
            interstage_compatible=True,properties_exact=True,lod_and_pass_type_exact=True,shared_sampler_census=dict(measurement_complete=True,comparisons=[dict(extended_metadata_map_exact=True,original_named_edges_exact=True)]))
        self.assertEqual(summarize([r])["failed_ordinals"],[])
        r["fragment_inputs_exact"]=False
        self.assertEqual(summarize([r])["failed_ordinals"],[15])
        r["shared_sampler_census"]["measurement_complete"]=False
        self.assertEqual(summarize([r])["totals"]["metadata_named_graph_exact"],0)
