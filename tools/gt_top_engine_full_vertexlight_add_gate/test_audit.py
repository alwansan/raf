import unittest
import numpy as np
from tools.gt_top_engine_full_vertexlight_add_gate import audit

class AddGate(unittest.TestCase):
    def fixture(self):
        cfg=dict(names=[chr(65+i) for i in range(9)],
            items=[dict(index=i+1,mask=i,vertex=i+1,fragment=13-i) for i in range(13)])
        clear=np.zeros((8,8,4),np.float32);base=np.ones_like(clear);rows=[]
        for s in audit.SCENARIOS:
            active=s in ("point","spot");m=1 if s=="point" else 2
            for v in range(3):
                color=base.copy();color[...,0]+=.2 if active else 0
                r=dict(scenario=s,view=v,clear=clear.copy(),full=color.copy(),noadd=base.copy(),
                    marker=np.full_like(clear,[m,m,m,1]) if active else clear.copy(),
                    tag=np.full_like(clear,[m+1,13-m,m,1]) if active else clear.copy(),
                    meter=color.copy(),**{"meter-repeat":color.copy()})
                for i in audit.ROUTES:r["meter-"+str(i)]=base.copy() if active and i==m+1 else color.copy()
                rows.append(r)
        return rows,cfg
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertTrue(r["forwardadd_stage_identity_verified"])
        self.assertFalse(r["isolated_full_projected_vertexlight_verified"])
    def test_wrong_gate(self):
        rows,cfg=self.fixture();r=rows[6];r["meter-2"],r["meter-3"]=r["meter-3"],r["meter-2"]
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_multiple_gates(self):
        rows,cfg=self.fixture();rows[6]["meter-3"]=rows[6]["noadd"].copy()
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_wrong_tag(self):
        rows,cfg=self.fixture();rows[6]["tag"][...,1]=3
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_meter_drift(self):
        rows,cfg=self.fixture();rows[6]["meter"][0,0,0]+=.1
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_repeat_drift(self):
        rows,cfg=self.fixture();rows[6]["meter-repeat"][0,0,0]+=.1
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_vertex_negative(self):
        rows,cfg=self.fixture();rows[3]["tag"][...]=[2,12,1,1]
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_unresolved_gate(self):
        rows,cfg=self.fixture();rows[6]["meter-2"][0,0,0]+=.1
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_no_contribution(self):
        rows,cfg=self.fixture();rows[6]["full"]=rows[6]["noadd"].copy()
        self.assertNotEqual(audit.summarize(rows,cfg)["status"],audit.STATUS)
    def test_gate_reversible(self):
        raw="float4 gt_fs_main(float4 x:TEXCOORD0):SV_Target {return x;}"
        text=audit.gate(raw,13)
        self.assertIn(' == 13.0) clip(-1.0);',text)
        self.assertIn("return x;",text)
        with self.assertRaises(ValueError):audit.gate(raw,14)
    def test_gate_missing_entry(self):
        with self.assertRaises(ValueError):audit.gate("float4 fake(){return 0;}",1)
    def test_roundtrip(self):
        names=[chr(65+i) for i in range(9)]
        keys=[tuple(n for j,n in enumerate(names) if m&(1<<j)) for m in range(13)]
        row=dict(keyword_universe=[dict(name=n) for n in names],routes=[dict(enabled=list(k)) for k in keys])
        bodies={k:"body_"+str(i) for i,k in enumerate(keys)}
        wrapper=audit.full.route_body(row,bodies,1)
        self.assertEqual(audit.split_source_wrapper(wrapper,row)[2],bodies)
        with self.assertRaises(ValueError):audit.split_source_wrapper(wrapper.replace("body_0","#else\n"+audit.full.FALLTHROUGH),row)

if __name__=="__main__":unittest.main()
