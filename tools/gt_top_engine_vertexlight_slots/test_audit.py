import unittest
import numpy as np
from tools.gt_top_engine_vertexlight_slots import audit

class Slots(unittest.TestCase):
    def fixture(self,kind="zero"):
        paired=[m for m in range(16) if not m&4];projection={m|4:m for m in paired}
        ids={m:(i+1,i+1,m) for i,m in enumerate(paired)}
        ids.update({m:(i+9,ids[b][1],m) for i,(m,b) in enumerate(projection.items())})
        clear=np.zeros((8,8,4),np.float32);clear[:]=(.17,.21,.38,.67)
        def image(v):
            a=clear.copy();a[1:7,1:7]=v;return a
        rows={}
        for s in audit.SCENARIOS:
            vert=s.startswith("vertex");pixel=s.startswith("pixel");active=vert or (pixel and kind!="absent")
            lit=vert or (pixel and kind=="lit")
            energy=(2.5 if s.endswith("_b") else 1.) if lit else 0.
            m=4 if active else 0
            normal=image((.3+.2*energy+(.1 if active else 0),.2,.4,1))
            marker=image((m,m,0,1));tag=image((*ids[m],1))
            slots=image((2 if lit else 0,energy,int(active),1))
            lighting=image((energy*.1,energy*.1,energy*.1,1))
            rows[s]=[dict(clear=clear.copy(),marker=marker.copy(),envelope=marker.copy(),candidate=normal.copy(),
                **{"meter-normal":normal.copy(),"meter-tag":tag.copy()},swapped=image((.3,.2,.4,1)),repeat=normal.copy(),
                slots=slots.copy(),lighting=lighting.copy()) for _ in range(3)]
        return rows,ids,projection,4
    def observe(self,f):return audit.summarize(*f)
    def test_zero(self):
        r=self.observe(self.fixture());self.assertEqual(r["status"],audit.STATUS);self.assertEqual(r["pixel_context_class"],"keyword_on_zero_slots")
    def test_lit(self):self.assertEqual(self.observe(self.fixture("lit"))["pixel_context_class"],"keyword_on_lit_slots")
    def test_absent(self):self.assertEqual(self.observe(self.fixture("absent"))["pixel_context_class"],"keyword_absent")
    def test_bad_bit(self):
        f=self.fixture();f[0]["pixel_a"][0]["slots"]=f[0]["off"][0]["slots"]
        self.assertNotEqual(self.observe(f)["status"],audit.STATUS)
    def test_invalid_uniform(self):
        f=self.fixture();f[0]["pixel_a"][0]["slots"][2,2,0]=3
        self.assertNotEqual(self.observe(f)["status"],audit.STATUS)
    def test_missing_positive(self):
        f=self.fixture();f[0]["vertex_b"][0]["slots"]=f[0]["vertex_a"][0]["slots"]
        self.assertNotEqual(self.observe(f)["status"],audit.STATUS)
    def test_bad_tag(self):
        f=self.fixture();f[0]["vertex_b"][0]["meter-tag"]=f[0]["off"][0]["meter-tag"]
        self.assertNotEqual(self.observe(f)["status"],audit.STATUS)
    def test_zero_with_light_rejected(self):
        f=self.fixture();f[0]["pixel_a"][0]["lighting"]=f[0]["vertex_a"][0]["lighting"]
        self.assertNotEqual(self.observe(f)["status"],audit.STATUS)
    def test_nonfinite(self):
        f=self.fixture();f[0]["pixel_a"][0]["slots"][2,2,1]=np.nan
        self.assertNotEqual(self.observe(f)["status"],audit.STATUS)
    def test_prior_failure_not_promoted(self):
        r=self.observe(self.fixture());self.assertTrue(r["prior_strict_gate_failure_preserved"])
        self.assertFalse(r["original_stage_sharing_verified"]);self.assertFalse(r["projected_candidate_runtime_selection_verified"])

if __name__=="__main__":unittest.main()
