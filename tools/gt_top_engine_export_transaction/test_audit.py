import tempfile
import unittest
from pathlib import Path
from tools.gt_top_engine_export_transaction import audit
class Transaction(unittest.TestCase):
    def fixture(self,root):
        target=root/"source.shader";meta=root/"source.shader.meta";backup=root/"backup"
        old=b'Shader "GT/Test" { SubShader { Pass {} } }\n//DummyShaderTextExporter\n'
        body="HLSLPROGRAM\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n#if defined(A)\nfloat4 gt_vs_main(float4 p:POSITION):SV_POSITION{return p;}\nfloat4 gt_fs_main():SV_Target{return 1;}\n"+audit.full.FALLTHROUGH+"\nENDHLSL"
        candidate=('Shader "GT/Test" {\nSubShader {\n'+"\n".join("Pass {\n"+body+"\n}" for _ in range(4))+"\n}\n}").encode()
        target.write_bytes(old);meta.write_bytes(b"guid: 1234567890abcdef1234567890abcdef\n")
        return target,meta,backup,old,candidate
    def test_exact_transaction_and_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td));mm=m.read_bytes()
            def check():
                self.assertEqual(t.read_bytes(),new);self.assertEqual(m.read_bytes(),mm);return 855
            self.assertEqual(audit.transact(t,m,new,b,check),855)
            self.assertEqual(t.read_bytes(),old);self.assertEqual(m.read_bytes(),mm);self.assertEqual((b/"original.shader").read_bytes(),old)
    def test_rollback_on_observation_failure(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td))
            def fail():raise ValueError("synthetic graph drift")
            with self.assertRaises(ValueError):audit.transact(t,m,new,b,fail)
            self.assertEqual(t.read_bytes(),old)
    def test_wrong_identity(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td))
            with self.assertRaises(ValueError):audit.transact(t,m,new.replace(b"GT/Test",b"GT/Other"),b,lambda:None)
            self.assertEqual(t.read_bytes(),old);self.assertFalse(b.exists())
    def test_wrong_dummy(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td));t.write_bytes(new)
            with self.assertRaises(ValueError):audit.transact(t,m,new,b,lambda:None)
            self.assertEqual(t.read_bytes(),new)
    def test_preexisting_backup(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td));b.mkdir()
            with self.assertRaises(ValueError):audit.transact(t,m,new,b,lambda:None)
            self.assertEqual(t.read_bytes(),old)
    def test_unmapped_guard(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td))
            with self.assertRaises(ValueError):audit.checked_candidate(old,new.replace(audit.full.FALLTHROUGH.encode(),b"#else\n#endif"))
    def test_private_selector_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td))
            with self.assertRaises(ValueError):audit.checked_candidate(old,new+b"\n// GT_ORIGINAL_921_P0_V0")
    def test_three_pass_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            t,m,b,old,new=self.fixture(Path(td))
            with self.assertRaises(ValueError):audit.checked_candidate(old,b'Shader "GT/Test" { SubShader { Pass {} Pass {} Pass {} } }')
if __name__=="__main__":unittest.main()
