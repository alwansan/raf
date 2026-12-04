"""Authored capture-receipt guards; no Unity payloads."""
import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import d_native_transfer as m
class Capture(unittest.TestCase):
    def test_prior_actual_binding(self):
        m.history()
    def test_commitment_and_no_extra_files(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"transfer-native";root.mkdir();fb=b"authored folder";(root/"folder.meta").write_bytes(fb)
            cfg=dict(items=[],native_items=[]);r=dict(transfer_serialization_restored=True,transfer_folder_meta_sha=m.tx.digest(fb),native=[])
            for i in range(12):
                label=f"authored{i}";g=m.tx.digest(label.encode())[:32];h=m.tx.digest((label+"new").encode())[:32];sha=m.tx.digest(label.encode())
                cfg["items"].append(dict(label=label,guid=g,raw_sha256=sha));cfg["native_items"].append(dict(label=label,guid=h,raw_sha256=sha))
                b=label.encode();mb=b"authored meta";(root/f"{i}.asset").write_bytes(b);(root/f"{i}.asset.meta").write_bytes(mb)
                r["native"].append(dict(label=label,raw_sha256=sha,asset_sha256=m.tx.digest(b),meta_sha256=m.tx.digest(mb),raw_exact=True,native_identity_exact=True,sampler_exact=True,png_preserved=True))
            a=SimpleNamespace(private=Path(td));rows,folder,_=m.payloads(a,cfg,r);self.assertEqual(len(rows),12);self.assertEqual(folder,fb)
            (root/"0.asset").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError,"native_transfer_editor_capture"):m.payloads(a,cfg,r)
            (root/"0.asset").write_bytes(b"authored0");(root/"unexpected").touch()
            with self.assertRaisesRegex(ValueError,"native_transfer_editor_capture"):m.payloads(a,cfg,r)
