import tempfile,unittest
from pathlib import Path
from scripts.gt_nonfft_same_export_importer import importer_meta,reference_patch,transaction,snapshot,admit
G="abcdef0123456789abcdef0123456789";OTHER="1234567890abcdef1234567890abcdef"
def meta(g=G):return ("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 7200000\n  userData: keep\n  assetBundleName: \n  assetBundleVariant: \n").encode()
def ptr(g=G,t=2,i=7200000):return ("{fileID: "+str(i)+", guid: "+g+", type: "+str(t)+"}").encode()
class Controls(unittest.TestCase):
    def test_meta_guid_and_settings(self):
        v=importer_meta(meta(),G);self.assertIn(("guid: "+G+"\nComputeShaderImporter:").encode(),v);self.assertIn(b'userData: "keep"',v)
    def test_wrong_guid(self):
        with self.assertRaises(ValueError):importer_meta(meta(),OTHER)
    def test_wrong_main(self):
        with self.assertRaises(ValueError):importer_meta(meta().replace(b"7200000",b"1"),G)
    def test_reference_patch(self):
        p=b"%YAML\n"+ptr()+b"\n"+ptr(G,3)+b"\n"+ptr(OTHER);v,n,a=reference_patch(p,{G})
        self.assertEqual((n,a),(1,1));self.assertEqual(v,b"%YAML\n"+ptr(G,3)+b"\n"+ptr(G,3)+b"\n"+ptr(OTHER))
    def test_unadmitted_reference(self):
        for p in (ptr(G,2,7200001),ptr(G,1),G.encode()):
            with self.assertRaises(ValueError):reference_patch(b"%YAML\n"+p,{G})
    def test_no_non_yaml_rewrite(self):
        p=ptr();self.assertEqual(reference_patch(p,{G}),(p,0,0))
    def test_transaction(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/"Project";p.mkdir();b=root/"Backup";b.mkdir()
            old=p/"fixture.asset";old.write_bytes(b"original");old.with_suffix(".asset.meta").write_bytes(meta())
            (p/"consumer.asset").write_bytes(b"%YAML\n"+ptr());(p/"unrelated").write_bytes(b"keep")
            before=snapshot(p);r=transaction(p,[(old,old.with_suffix(".compute"),b"candidate",importer_meta(meta(),G))],{G},b)
            self.assertEqual(snapshot(p),before);self.assertEqual(r["converted_type2"],1);self.assertTrue(r["private_transaction_rollback_exact"])
    def test_collision(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/"Project";p.mkdir();b=root/"Backup";b.mkdir()
            old=p/"fixture.asset";old.write_bytes(b"original");old.with_suffix(".asset.meta").write_bytes(meta());(p/"FIXTURE.compute").write_bytes(b"occupied")
            before=snapshot(p)
            with self.assertRaises(ValueError):transaction(p,[(old,old.with_suffix(".compute"),b"candidate",importer_meta(meta(),G))],{G},b)
            self.assertEqual(snapshot(p),before)
    def test_protected_file_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/"Project";p.mkdir();b=root/"Backup";b.mkdir()
            old=p/"fixture.asset";old.write_bytes(b"original");old.with_suffix(".asset.meta").write_bytes(meta())
            (p/"protected.asset").write_bytes(b"%YAML\n"+ptr())
            before=snapshot(p)
            with self.assertRaises(ValueError):transaction(p,[(old,old.with_suffix(".compute"),b"candidate",importer_meta(meta(),G))],{G},b,{"protected.asset"})
            self.assertEqual(snapshot(p),before)
    def test_prior(self):
        with self.assertRaises(ValueError):admit({"actual_run":0})
