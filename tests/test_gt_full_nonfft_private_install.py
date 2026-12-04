import tempfile,unittest
from pathlib import Path
from scripts.gt_full_nonfft_private_install import offsets,projected_hash,transaction
from scripts.gt_full_nonfft_consumer_census import patterns,snapshot
from scripts.gt_nonfft_same_export_importer import reference_patch
G="abcdef0123456789abcdef0123456789"
def ptr(t=2):return ("{fileID: 7200000, guid: "+G+", type: "+str(t)+"}").encode()
class Controls(unittest.TestCase):
    def test_exact_offset_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a";data=b"%YAML\n"+ptr()+b"\n"+ptr(3)+b"\n";p.write_bytes(data)
            pos,n=offsets(p,patterns({G}));self.assertEqual((len(pos),n),(1,1))
            import hashlib
            patched,_,_=reference_patch(data,{G})
            self.assertEqual(projected_hash(p,pos),(len(patched),hashlib.sha256(patched).hexdigest()))
    def test_noncanonical_and_binary(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a";p.write_bytes(ptr());self.assertIsNone(offsets(p,patterns({G})))
            for data in (ptr(1),G.encode(),ptr().replace(b", guid:",b",\n guid:")):
                p.write_bytes(b"%YAML\n"+data)
                with self.assertRaisesRegex(ValueError,"reference_shape"):offsets(p,patterns({G}))
    def test_large_file_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"project";p.mkdir();b=root/"backup";b.mkdir()
            old=p/"a.asset";old.write_bytes(b"old");old.with_suffix(".asset.meta").write_bytes(b"meta")
            large=p/"big.unity"
            with large.open("wb") as f:
                f.write(b"%YAML\n");f.seek(64*1024*1024+1);f.write(b"\n"+ptr()+b"\n")
            before=snapshot(p)
            r=transaction(p,before,[(old,old.with_suffix(".compute"),b"code",b"meta2")],{G},b,set())
            self.assertEqual((r["oversized_yaml_mapped"],r["oversized_converted_type2"],r["converted_type2"]),(1,1,1))
            self.assertEqual(snapshot(p),before)
    def test_protected_rejected_before_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"project";p.mkdir();b=root/"backup";b.mkdir()
            old=p/"a.asset";old.write_bytes(b"old");old.with_suffix(".asset.meta").write_bytes(b"meta")
            (p/"protected.asset").write_bytes(b"%YAML\n"+ptr()+b"\n");before=snapshot(p)
            with self.assertRaisesRegex(ValueError,"protected"):
                transaction(p,before,[(old,old.with_suffix(".compute"),b"code",b"meta2")],{G},b,{"protected.asset"})
            self.assertEqual(snapshot(p),before)
