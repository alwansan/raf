import tempfile,unittest
from pathlib import Path
from scripts.gt_full_nonfft_scene_admission import paired_scene,admit
from scripts.gt_full_nonfft_private_install import offsets
from scripts.gt_full_nonfft_consumer_census import patterns
from scripts.gt_zip2_payloads import fingerprint
G="abcdef0123456789abcdef0123456789"
def fixture():return ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &1\nMonoBehaviour:\n  field: {fileID: 7200000, guid: "+G+", type: 2}\n").encode()
class Controls(unittest.TestCase):
    def test_exact_copy_AB(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"original.unity";q=Path(td)/"copy.unity";p.write_bytes(fixture());fp=fingerprint(p)
            pos,_=offsets(p,patterns({G}))
            r=paired_scene(p,{G},pos,q)
            self.assertEqual(len(r),1);self.assertEqual(fingerprint(p),fp)
            self.assertEqual(q.read_bytes(),fixture().replace(b"type: 2",b"type: 3"))
    def test_existing_copy_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"original.unity";q=Path(td)/"copy.unity";p.write_bytes(fixture());q.write_bytes(b"protect")
            pos,_=offsets(p,patterns({G}))
            with self.assertRaisesRegex(ValueError,"scope"):paired_scene(p,{G},pos,q)
            self.assertEqual(q.read_bytes(),b"protect")
    def test_structural_count_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"original.unity";q=Path(td)/"copy.unity";p.write_bytes(fixture())
            with self.assertRaisesRegex(ValueError,"structural_count"):paired_scene(p,{G},[1,2],q)
            self.assertFalse(q.exists())
    def test_wrong_prior(self):
        with self.assertRaisesRegex(ValueError,"prior"):admit({"actual_run":0})
