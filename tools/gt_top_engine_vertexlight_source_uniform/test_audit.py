import unittest
import numpy as np
from tools.gt_top_engine_vertexlight_source_uniform import audit
from tools.gt_top_engine_vertexlight_slots import test_audit as slot_tests

class SourceUniform(unittest.TestCase):
    def fixture(self):
        rows,ids,projection,bit=slot_tests.Slots().fixture("lit")
        for s in rows:
            for r in rows[s]:
                r["source-normal"]=r["candidate"].copy()
                r["source-tag"]=r["meter-tag"].copy()
                r["source-slots"]=r["slots"].copy()
        return rows,ids,projection,bit,{m:4 for m in projection}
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
        f=self.fixture();f[4][4]=0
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
    def source_fixture(self,size=8,span=128,columns=4,access="cb3_0_m0[1].xyz"):
        member=dict(name="unity_LightColor",type=0,matrix=False,array_size=size,columns=columns,index=0,rows=1)
        b=dict(name="UnityLighting",members=[member],structs=[],source_slot=3,translated_binding=5,
            translated_register_span_bytes=span,variant_size_bytes=max(span,size*16))
        body="cbuffer UnityLighting {\nfloat"+str(columns)+" unity_LightColor["+str(size)+"] : packoffset(c0.x);\n};\n"
        raw="cbuffer cb3_0 : register(b5) { float4 cb3_0_m0["+str(span//16)+"] : packoffset(c0); };\nfloat3 test(){return "+access+";}"
        return body,[dict(stage=1,source_constant_buffer_layouts=[b]),dict(stage=0)],raw
    def test_eight_member_exact(self):
        d={};self.assertEqual(audit.source_member(*self.source_fixture(),d),4)
        self.assertEqual(d["array_elements"],8);self.assertEqual(d["static_rgb_slots_referenced"],1)
    def test_four_member_exact(self):
        self.assertEqual(audit.source_member(*self.source_fixture(size=4,span=64)),4)
    def test_two_member_exact(self):
        self.assertEqual(audit.source_member(*self.source_fixture(size=2,span=32)),2)
    def test_short_span(self):
        self.assertEqual(audit.source_member(*self.source_fixture(span=32)),2)
    def test_declared_shape_mismatch(self):
        body,rows,raw=self.source_fixture()
        with self.assertRaises(ValueError):audit.source_member(body.replace("[8]","[4]"),rows,raw)
    def test_unsupported_shape(self):
        d={};self.assertEqual(audit.source_member(*self.source_fixture(columns=2),d),0)
        self.assertEqual(d["classification"],"unsupported_member_shape")
    def test_dynamic_not_proven(self):
        d={};self.assertEqual(audit.source_member(*self.source_fixture(access="cb3_0_m0[idx].xyz"),d),0)
        self.assertEqual(d["dynamic_register_reads"],1)
    def test_alpha_only_not_rgb(self):
        self.assertEqual(audit.source_member(*self.source_fixture(access="cb3_0_m0[1].www")),0)
    def test_raw_slot_mismatch(self):
        body,rows,raw=self.source_fixture()
        with self.assertRaises(ValueError):audit.source_member(body,rows,raw.replace("register(b5)","register(b6)"))
    def test_two_prefix_no_full_claim(self):
        rows,ids,projection,bit,available=self.fixture()
        prefix={m:2 for m in available}
        r=audit.summarize(rows,ids,projection,bit,prefix)
        self.assertEqual(r["status"],audit.STATUS)
        self.assertEqual(r["source_four_slot_prefix_coverage"],0)
        self.assertEqual(r["source_route_member_coverage"],8)
        self.assertFalse(r["full_four_slot_upload_claimed"])

if __name__=="__main__":unittest.main()
