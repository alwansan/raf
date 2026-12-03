import unittest
from tools.gt_terrain_preload_shaders import wrappers as w
S="float4 gt_vs_main() : SV_Position { return 0; }\nfloat4 gt_fs_main() : SV_Target { return 0; }"
def rows():
    p=[{"subshader":0,"pass":0}]
    r=[dict(p[0],routes=[{"enabled":[]}],keyword_universe=[],unmatched_vertex_keywords=[])]
    return r,p
def ref(side,loc=1,ty="vec4",arr=None):
    row={"location":loc,"type":ty}
    if arr is not None:row["array"]=arr
    return {side:[row]}
def progress(n,state="source_bound_candidate_compiled"):
    full=state=="source_bound_candidate_compiled"
    return dict(source_passes=n,status=state,route_layout_passes=n if full else 0,properties=0,
        bound_stages=2*n if full else 0,compiled_passes=n if full else 0,entrypoints=2*n if full else 0,
        offsets=0,mesh_inputs=0,varyings=0)
class Controls(unittest.TestCase):
    def test_empty_route(self):
        w.one_empty_route(*rows())
    def test_keyword_route_not_guessed(self):
        r,p=rows();r[0]["routes"][0]["enabled"]=["SYNTHETIC"]
        with self.assertRaises(ValueError):w.one_empty_route(r,p)
    def test_ordinal_drift(self):
        r,p=rows();r[0]["pass"]=1
        with self.assertRaises(ValueError):w.one_empty_route(r,p)
    def test_interface_reject_duplicate(self):
        q=ref("inputs");q["inputs"]*=2
        with self.assertRaises(ValueError):w.interface(q,"inputs")
    def test_interface_arrays(self):
        self.assertNotEqual(w.interface(ref("inputs",arr=[2]),"inputs"),
                            w.interface(ref("inputs",arr=[3]),"inputs"))
    def test_interface_pair(self):
        vs={**ref("inputs",0),**ref("outputs",1)}
        fs={**ref("inputs",1),**ref("outputs",0)}
        self.assertEqual(w.compare_interfaces(vs,fs,vs,fs,vs)["varyings"],1)
    def test_interface_drift(self):
        vs={**ref("inputs",0),**ref("outputs",1)}
        fs={**ref("inputs",2),**ref("outputs",0)}
        with self.assertRaises(ValueError):w.compare_interfaces(vs,fs,vs,fs,vs)
    def test_attach_all_original_passes(self):
        layout='Shader "Synthetic" { SubShader { Pass { '+w.MARKER+'\n} Pass { '+w.MARKER+'\n} } }'
        block=w.program_block(S)
        self.assertEqual(w.pass_coverage(w.attach(layout,[block,block]))["pass_count"],2)
        with self.assertRaises(ValueError):w.attach(layout,[block])
    def test_aggregate_partial(self):
        q=w.aggregate([progress(8,"route_and_layout")]+[progress(1) for _ in range(9)])
        self.assertEqual(q["source_bound_candidates"],9)
        self.assertEqual(q["source_passes_in_complete_candidates"],9)
        self.assertFalse(q["all_original_passes_in_complete_candidates"])
    def test_aggregate_full(self):
        q=w.aggregate([progress(8)]+[progress(1) for _ in range(9)])
        self.assertTrue(q["all_original_passes_in_complete_candidates"])
        self.assertEqual(q["final_compiled_entrypoints"],34)
        self.assertFalse(q["shader_program_parity_proven"])
if __name__=="__main__":unittest.main()
