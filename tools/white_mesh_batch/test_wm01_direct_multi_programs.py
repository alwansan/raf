"""Source-free stage identity and translation receipt controls."""
import hashlib,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch.wm01_direct_multi_programs import history,partition,translate_one
class MultiPrograms(unittest.TestCase):
    def test_actual_payload_history(self):history()
    def test_exact_bucket_partition(self):
        v={(0,"a"):1,(1,"b"):2,(0,"c"):3}
        f={(0,"a"):4,(0,"b"):5}
        self.assertEqual(partition(v,f),({(0,"a")},{(1,"b"),(0,"c")},{(0,"b")}))
    def test_reject_empty_stage(self):
        with self.assertRaises(ValueError):partition({},{"a":1})
    def test_translation_identity_and_incomplete_result_not_promoted(self):
        code=b"authored";ident=(1,hashlib.sha256(code).hexdigest())
        def tool(raw,stage,d):
            (d/"source.dxbc").write_bytes(raw)
            return dict(dxbc_sha256=ident[1],stage=stage,bytes=len(raw),vulkan11_valid=True,hlsl_recovered=True,roundtrip_vulkan11_valid=False)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(translate_one((ident,code),Path(d)/"one",tool),(ident,(True,True,False)))
            def wrong(raw,stage,p):
                r=tool(raw,stage,p);(p/"source.dxbc").write_bytes(b"changed");return r
            with self.assertRaises(ValueError):translate_one((ident,code),Path(d)/"two",wrong)
