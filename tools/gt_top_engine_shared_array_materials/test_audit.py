import unittest
from copy import deepcopy
from tools.gt_top_engine_shared_array_materials import audit

class Shared(unittest.TestCase):
    def material(self):
        guid="1"*32
        body="\nMaterial:\n  m_Shader: {fileID: 4800000, guid: "+"2"*32+", type: 3}\n  m_SavedProperties:\n    m_TexEnvs:\n      _Array:\n        m_Texture: {fileID: 18700000, guid: "+guid+", type: 3}\n        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000"+body).encode()
        return raw,body,guid
    def test_one_byte(self):
        raw,b,g=self.material();fixed=audit.material_bytes(raw,b,"_Array",g,18700000)
        self.assertEqual(sum(x!=y for x,y in zip(raw,fixed)),1)
    def test_crlf_preserved(self):
        raw,b,g=self.material();raw=raw.replace(b"\n",b"\r\n");fixed=audit.material_bytes(raw,b,"_Array",g,18700000)
        self.assertEqual(sum(x!=y for x,y in zip(raw,fixed)),1);self.assertEqual(raw.count(b"\r\n"),fixed.count(b"\r\n"))
    def test_other_document(self):
        raw,b,g=self.material()
        with self.assertRaises(ValueError):audit.material_bytes(raw+b"--- !u!21 &2\nMaterial: {}\n",b,"_Array",g,18700000)
    def test_wrong_guid(self):
        raw,b,g=self.material()
        with self.assertRaises(ValueError):audit.material_bytes(raw,b,"_Array","3"*32,18700000)
    def fixture(self):
        mats=[dict(guid=str(i),graph_count=45 if i<13 else 46,slots=[dict(cls=187),dict(cls=28),dict(cls=28),dict(cls=28),dict(cls=0),dict(cls=0)]) for i in range(14)]
        cfg=dict(run_id="1",materials=mats,assets=[dict(guid=str(i+100)) for i in range(42)])
        phase=dict(materials=14,material_ids=14,shader_ids=14,instancing_matches=14,array_pointer_expected=14,yaml_exact=14,meta_exact=14,
            serialized_slots_and_uv=84,texture2d_runtime_exact=42,declared_numbers=50,runtime_numbers_exact=50,keywords_stable=14)
        er=dict(run_id="1",phase="complete",failure_category="",texture_identities=42,texture_files_exact=42,texture_metas_exact=42,
            native_array_identity=True,native_array_bytes_exact=True,native_array_sampler_exact=True,
            phases=[dict(name=n,**phase) for n in ("before","corrected","restored")])
        return cfg,er
    def test_complete(self):
        r=audit.summarize(*self.fixture());self.assertTrue(r["shared_array_runtime_pptr_correction_verified"]);self.assertFalse(r["shared_renderer_actual_draws_verified"])
    def test_missing_reference(self):
        c,e=self.fixture();e["phases"][1]["array_pointer_expected"]=13
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_restore_failure(self):
        c,e=self.fixture();e["phases"][2]["yaml_exact"]=13
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_non_array_pointer(self):
        c,e=self.fixture();e["phases"][1]["texture2d_runtime_exact"]=41
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_bad_raw_array(self):
        c,e=self.fixture();e["native_array_bytes_exact"]=False
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
    def test_no_values(self):
        c,e=self.fixture();e["phases"][1]["declared_numbers"]=e["phases"][1]["runtime_numbers_exact"]=0
        self.assertNotEqual(audit.summarize(c,e)["status"],audit.STATUS)
if __name__=="__main__":unittest.main()
