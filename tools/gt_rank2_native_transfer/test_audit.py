import tempfile,unittest
from pathlib import Path
from tools.gt_rank2_native_transfer import audit as a
class Controls(unittest.TestCase):
    def test_history(self):a.history()
    def fixture(self,root):
        p=root/"Assets"/"original.mat";p.parent.mkdir()
        p.write_bytes(b"before");q=root/"Assets"/"protected.png";q.write_bytes(b"keep")
        expected={"Assets/original.mat":a.digest(b"before"),"Assets/protected.png":a.digest(b"keep")}
        changes={"Assets/original.mat":(b"before",b"after")}
        added={"Assets/GTNative.meta":b"folder","Assets/GTNative/0.asset":b"native"}
        return expected,changes,added
    def test_transfer_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old,change,add=self.fixture(root)
            def check():
                self.assertEqual((root/"Assets/original.mat").read_bytes(),b"after")
                self.assertEqual((root/"Assets/GTNative/0.asset").read_bytes(),b"native")
                self.assertEqual((root/"Assets/protected.png").read_bytes(),b"keep")
                return 7
            self.assertEqual(a.transaction(root,old,change,add,check),7)
            a.snapshot(root,old)
    def test_failed_observation_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old,change,add=self.fixture(root)
            def fail():raise RuntimeError("authored")
            with self.assertRaisesRegex(RuntimeError,"authored"):a.transaction(root,old,change,add,fail)
            a.snapshot(root,old)
    def test_drift_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old,change,add=self.fixture(root)
            (root/"Assets/protected.png").write_bytes(b"changed")
            with self.assertRaisesRegex(Exception,"transfer_file_bytes"):a.transaction(root,old,change,add,lambda:None)
            self.assertFalse((root/"Assets/GTNative").exists())
    def test_addition_outside_scope_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old,change,add=self.fixture(root);add["Assets/extra.asset"]=b"x"
            with self.assertRaisesRegex(Exception,"transfer_addition_scope"):a.transaction(root,old,change,add,lambda:None)
            a.snapshot(root,old)
    def test_existing_root_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old,change,add=self.fixture(root);(root/"Assets/GTNative").mkdir()
            with self.assertRaisesRegex(Exception,"transfer_native_root_exists"):a.transaction(root,old,change,add,lambda:None)
    def test_typed_native(self):
        raw=b"%YAML 1.1\n--- !u!28 &2800000\nTexture2D:\n  m_Name: authored\n"
        a.typed_native(raw,2800000)
        with self.assertRaisesRegex(Exception,"transfer_native_type"):a.typed_native(raw.replace(b"!u!28",b"!u!205"),2800000)
        with self.assertRaisesRegex(Exception,"transfer_native_type"):a.typed_native(raw+raw,2800000)
    def test_meta_guid_and_importer(self):
        guid="a"*32;raw=("fileFormatVersion: 2\nguid: "+guid+"\nNativeFormatImporter:\n  mainObjectFileID: 2800000\n").encode()
        a.metadata(raw,guid)
        with self.assertRaisesRegex(Exception,"transfer_meta_identity"):a.metadata(raw,"b"*32)
        with self.assertRaisesRegex(Exception,"transfer_native_importer"):a.metadata(raw.replace(b"NativeFormatImporter",b"TextureImporter"),guid)
    def test_no_gpu_replay_or_player(self):
        code=(a.HERE/"Rank2NativeTransfer.cs").read_text()
        self.assertIn("CloneCreate(c.items[i],x,root,priv,null)",code)
        self.assertNotIn("CloneCalibration(",code)
        self.assertNotIn("BuildPlayer",code)
if __name__=="__main__":unittest.main()
