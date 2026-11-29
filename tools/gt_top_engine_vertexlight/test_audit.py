import unittest
import numpy as np
from tools.gt_top_engine_vertexlight import audit

class VertexLight(unittest.TestCase):
    def setup_rows(self):
        paired=[m for m in range(16) if not m&4]
        projection={m|4:m for m in paired}
        ids={m:(i+1,i+1,m) for i,m in enumerate(paired)}
        ids.update({m:(i+9,ids[b][1],m) for i,(m,b) in enumerate(projection.items())})
        def image(v):
            a=np.zeros((8,8,4),np.float32);a[:]=(.17,.21,.38,.67);a[1:7,1:7]=v;return a
        clear=np.zeros((8,8,4),np.float32);clear[:]=(.17,.21,.38,.67)
        rows={}
        for s in audit.SCENARIOS:
            on=s in ("vertex_a","vertex_b");m=4 if on else 0
            normal=image((.9 if s=="vertex_a" else .5 if s=="vertex_b" else .3,.2,.4,1))
            mark=image((m,m,0,1));tag=image((*ids[m],1));swap=image((.3,.2,.4,1))
            rows[s]=[dict(clear=clear.copy(),marker=mark.copy(),envelope=mark.copy(),candidate=normal.copy(),
                          **{"meter-normal":normal.copy(),"meter-tag":tag.copy()},swapped=swap.copy(),repeat=normal.copy())
                     for _ in range(3)]
        return rows,ids,projection,4
    def status(self,fixture):
        return audit.summarize(*fixture)["status"]
    def test_good(self):self.assertEqual(self.status(self.setup_rows()),audit.STATUS)
    def test_wrong_tag(self):
        f=self.setup_rows();f[0]["vertex_a"][0]["meter-tag"]=f[0]["off"][0]["meter-tag"]
        self.assertNotEqual(self.status(f),audit.STATUS)
    def test_marker_disagreement(self):
        f=self.setup_rows();f[0]["vertex_a"][0]["envelope"]=f[0]["off"][0]["marker"]
        self.assertNotEqual(self.status(f),audit.STATUS)
    def test_wrong_keyword(self):
        f=self.setup_rows();row=f[0]["vertex_a"][0];row["marker"]=row["envelope"]=f[0]["off"][0]["marker"]
        self.assertNotEqual(self.status(f),audit.STATUS)
    def test_repeat_drift(self):
        f=self.setup_rows();f[0]["vertex_a"][0]["repeat"]=f[0]["off"][0]["candidate"]
        self.assertNotEqual(self.status(f),audit.STATUS)
    def test_meter_drift(self):
        f=self.setup_rows();f[0]["vertex_a"][0]["meter-normal"]=f[0]["off"][0]["candidate"]
        self.assertNotEqual(self.status(f),audit.STATUS)
    def test_no_intensity_response(self):
        f=self.setup_rows();f[0]["vertex_b"]=f[0]["vertex_a"]
        self.assertNotEqual(self.status(f),audit.STATUS)
    def test_swap_responds(self):
        f=self.setup_rows();f[0]["vertex_b"][0]["swapped"]=f[0]["vertex_a"][0]["candidate"]
        self.assertNotEqual(self.status(f),audit.STATUS)
    def test_wrapper_complete(self):
        names=["A","B","C","D","VERTEXLIGHT_ON"]
        raw=audit.wrapper(names,{m:"body"+str(m) for m in range(16)})
        self.assertEqual(raw.count("#elif "),15);self.assertIn("defined(VERTEXLIGHT_ON)",raw)
    def test_wrapper_reject_missing(self):
        with self.assertRaises(ValueError):audit.wrapper(["A","B","C","D","VERTEXLIGHT_ON"],{m:"body" for m in range(15)})

if __name__=="__main__":unittest.main()
