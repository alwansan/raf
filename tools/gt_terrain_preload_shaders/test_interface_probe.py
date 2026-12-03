import unittest
from tools.gt_terrain_preload_shaders import interface_probe as p

def ref(side,loc=1,typ="vec4",arr=None):
    row={"location":loc,"type":typ}
    if arr is not None:row["array"]=arr
    return {side:[row]}
def five(loc=1):
    vs={**ref("inputs",0),**ref("outputs",loc)}
    fs={**ref("inputs",loc),**ref("outputs",0)}
    return vs,fs,vs,fs,vs
class Controls(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(p.classify_maps(*five()),("equal",)*5)
    def test_varying_relocation(self):
        v,f,bv,bf,m=five()
        v={**v,**ref("outputs",2)}
        q=p.classify_maps(v,f,bv,bf,m)
        self.assertEqual(q,("equal","relocation_only","equal","equal","missing_locations"))
        self.assertTrue(p.eligible(q))
    def test_array_drift_not_eligible(self):
        v,f,bv,bf,m=five()
        f={**f,**ref("inputs",1,arr=[2])}
        q=p.classify_maps(v,f,bv,bf,m)
        self.assertEqual(q[2],"type_or_array_drift");self.assertFalse(p.eligible(q))
    def test_mesh_relocation_not_eligible(self):
        v,f,bv,bf,m=five()
        v={**v,**ref("inputs",2),**ref("outputs",2)}
        self.assertFalse(p.eligible(p.classify_maps(v,f,bv,bf,m)))
    def test_unconsumed_vertex_output_allowed_in_pair_only(self):
        v,f,bv,bf,m=five()
        v={**v,"outputs":v["outputs"]+ref("outputs",3)["outputs"]}
        q=p.classify_maps(v,f,bv,bf,m)
        self.assertEqual(q[1],"extra_locations");self.assertEqual(q[4],"equal")
        self.assertFalse(p.eligible(q))
    def test_duplicate_rejected(self):
        v,f,bv,bf,m=five()
        v={**v,"outputs":v["outputs"]*2}
        with self.assertRaises(ValueError):p.classify_maps(v,f,bv,bf,m)
    def test_aggregate_safe(self):
        states=("equal","relocation_only","equal","equal","missing_locations")
        q=p.summarize_probes([("location_counterfactual_pass",states),("reflection_read_unproven",None)],
                              {"pair_interface":2})
        self.assertEqual(q["cpu_location_counterfactual_passes"],1)
        self.assertEqual(q["pair_interface_maps_observed"],1)
        self.assertEqual(q["cpu_attribute_candidates_admitted_to_shaderlab"],0)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_reject_false_counterfactual(self):
        with self.assertRaises(ValueError):p.summarize_probes([("location_counterfactual_pass",("equal",)*5)],{"pair_interface":1})
    def test_reject_untrusted_state(self):
        with self.assertRaises(ValueError):p.summarize_probes([("other_interface_drift",("private",)*5)],{"pair_interface":1})
    def test_reject_missing_pass(self):
        with self.assertRaises(ValueError):p.summarize_probes([],{"pair_interface":1})
if __name__=="__main__":unittest.main()
