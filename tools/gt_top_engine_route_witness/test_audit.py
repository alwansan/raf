import unittest
import numpy as np
from tools.gt_top_engine_route_witness import audit

BODY="""struct VOut { float4 pos : SV_POSITION; float2 uv : TEXCOORD15; };
struct FIn { float4 pos : SV_POSITION; float2 uv : TEXCOORD15; };
VOut gt_vs_main(float4 v) { VOut o; o.pos=v; return o; }
float4 gt_fs_main(FIn x) : SV_Target { float4 c=0; return c; }
"""
class Contract(unittest.TestCase):
    def fixture(self):
        table=[dict(mask=m,vertex=m+1,fragment=8-m) for m in range(8)]
        captures={}
        def fill(v):return np.tile(np.array(v,dtype=np.float32),(4,4,1))
        for s in audit.SCENARIOS:
            m=int(s=="lightmap");ctrl=m
            rows=[]
            for _ in range(3):
                color=fill([.2,.4,.6,.8]);clear=fill([0,0,0,0])
                row=dict(clear=clear,marker=fill([m,m,ctrl,1]),routed=color,normal=color.copy(),
                         tag=fill([m+1,8-m,m,1]))
                if s=="baseline":row["oracles"]={k:(color.copy(),color.copy(),fill([k+1,8-k,k,1])) for k in range(8)}
                rows.append(row)
            captures[s]=rows
        return captures,table
    def test_witness_resolves_color_ties(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertFalse(r["prior_uninstrumented_color_uniqueness_verified"])
    def test_wrong_vertex(self):
        c,t=self.fixture();c["baseline"][0]["tag"][...,0]=2
        with self.assertRaises(ValueError):audit.summarize(c,t)
    def test_wrong_fragment(self):
        c,t=self.fixture();c["baseline"][0]["tag"][...,1]=7
        with self.assertRaises(ValueError):audit.summarize(c,t)
    def test_wrong_route(self):
        c,t=self.fixture();c["baseline"][0]["tag"][...,2]=2
        with self.assertRaises(ValueError):audit.summarize(c,t)
    def test_color_drift(self):
        c,t=self.fixture();c["baseline"][0]["normal"][...,:]=0
        self.assertNotEqual(audit.summarize(c,t)["status"],audit.STATUS)
    def test_invisible_witness(self):
        c,t=self.fixture();c["baseline"][0]["tag"][:]=0
        self.assertNotEqual(audit.summarize(c,t)["status"],audit.STATUS)
    def test_oracle_wrong_identity(self):
        c,t=self.fixture();c["baseline"][0]["oracles"][1][2][...,0]=1
        with self.assertRaises(ValueError):audit.summarize(c,t)
    def test_duplicate_source_identity(self):
        c,t=self.fixture();t[1]["vertex"]=1
        with self.assertRaises(ValueError):audit.summarize(c,t)
    def test_instrument_preserves_normal_path(self):
        s=audit.instrument(BODY,2,3,4)
        self.assertIn("nointerpolation float gt_route_witness_vertex : TEXCOORD14",s)
        self.assertIn("o.gt_route_witness_vertex=2.0",s)
        self.assertIn("if (_GTSelectedTapMode==1.0) c=float4(x.gt_route_witness_vertex,3.0,4.0,1.0)",s)
        self.assertIn("float4 c=0;",s)
    def test_invalid_input(self):
        with self.assertRaises(ValueError):audit.instrument(BODY.replace("FIn x","float4 x : SV_POSITION"),2,3,4)
    def test_invalid_duplicate_injection(self):
        with self.assertRaises(ValueError):audit.instrument(audit.instrument(BODY,2,3,4),2,3,4)
if __name__=="__main__":unittest.main()
