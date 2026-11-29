import unittest
import numpy as np
from tools.gt_top_engine_vertexlight_source_uniform import audit
from tools.gt_top_engine_vertexlight_slots.test_audit import Slots

class SourceUniform(unittest.TestCase):
    def fixture(self):
        rows,ids,projection,bit=Slots().fixture("lit")
        for s in rows:
            for r in rows[s]:
                r["source-normal"]=r["candidate"].copy()
                r["source-tag"]=r["meter-tag"].copy()
                r["source-slots"]=r["slots"].copy()
        return rows,ids,projection,bit,{m:True for m in projection}
    def test_good(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertFalse(r["original_stage_sharing_verified"])
    def test_bad_upload(self):
        f=self.fixture();f[0]["pixel_b"][0]["source-slots"]=f[0]["pixel_a"][0]["source-slots"]
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_normal_drift(self):
        f=self.fixture();f[0]["vertex_a"][0]["source-normal"]=f[0]["off"][0]["source-normal"]
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_wrong_tag(self):
        f=self.fixture();f[0]["pixel_a"][0]["source-tag"]=f[0]["off"][0]["source-tag"]
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_missing_metadata(self):
        f=self.fixture();f[4][4]=False
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_nonfinite(self):
        f=self.fixture();f[0]["vertex_a"][0]["source-slots"][2,2,1]=np.nan
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_split(self):
        names=["A","B","C","D","VERTEXLIGHT_ON"];bodies={m:"body"+str(m)+"\n" for m in range(16)}
        raw=audit.base.wrapper(names,bodies)
        self.assertEqual(audit.split_bodies(raw,names,bodies),bodies)
    def test_split_wrong(self):
        names=["A","B","C","D","VERTEXLIGHT_ON"];bodies={m:"body"+str(m) for m in range(16)}
        with self.assertRaises(ValueError):audit.split_bodies(audit.base.wrapper(names,bodies),names,range(15))
    def test_fs_only_metadata(self):
        self.assertFalse(audit.source_member("",[dict(stage=1,source_constant_buffer_layouts=[]),dict(stage=0,source_constant_buffer_layouts=[])]))
    def test_source_member_shape(self):
        b=dict(name="UnityLighting",members=[dict(name="unity_LightColor",type=0,matrix=False,array_size=2,columns=4,index=0)])
        with self.assertRaises(ValueError):audit.source_member("",[dict(stage=1,source_constant_buffer_layouts=[b]),dict(stage=0)])

if __name__=="__main__":unittest.main()
