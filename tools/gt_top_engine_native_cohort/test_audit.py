import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_top_engine_native_cohort import audit as a

class Tests(unittest.TestCase):
    def raw(self,g):
        return ("    m_Texture: {fileID: 2800000, guid: "+g+", type: 3}\n").encode()
    def test_multiple_pointer_exact_bytes(self):
        g,h="1"*32,"2"*32
        raw=self.raw(g)+self.raw(h)+b"unchanged\n"
        self.assertEqual(a.patch_many(raw,[g,h]),raw.replace(b"type: 3",b"type: 2"))
    def test_duplicate_and_unknown_target(self):
        g="1"*32
        for targets in ([g,g],["2"*32]):
            with self.assertRaises(a.base.Failure):a.patch_many(self.raw(g),targets)
    def test_uv_signed_bit_identity(self):
        self.assertEqual(a.signed_uv([0,-1,1,-0.0]),[0,-1082130432,1065353216,-2147483648])
        with self.assertRaises(a.base.Failure):a.signed_uv([1,2,3])
    def test_native_meta_independent_digest(self):
        with TemporaryDirectory() as d:
            p=Path(d);raw=b"source";asset=b"saved";g="1"*32
            meta=("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  mainObjectFileID: 2800000\n").encode()
            (p/"source.raw").write_bytes(raw);(p/"t.asset").write_bytes(asset);(p/"t.asset.meta").write_bytes(meta)
            x=dict(asset_path="t.asset",raw_file="source.raw",raw_sha256=a.digest(raw),guid=g,file_id=2800000)
            t=dict(asset_sha256=a.digest(asset),meta_sha256=a.digest(meta))
            a.verify_file(p,p,x,t)
            (p/"t.asset.meta").write_bytes(meta.replace(b"2800000",b"2800001"))
            with self.assertRaises(a.base.Failure):a.verify_file(p,p,x,t)
    def test_population_rejects_empty(self):
        with self.assertRaisesRegex(a.base.Failure,"texture_population"):a.validate_plan(dict(items=[],materials=[]))
    def test_allowlist_no_private_identifiers(self):
        self.assertEqual(a.reason(a.base.Failure("native_file_meta")),"native_file_meta")
        self.assertEqual(a.reason(a.base.Failure("private text")),"other_or_schema_failure")
if __name__=="__main__":unittest.main()
