import hashlib,tempfile,unittest
from pathlib import Path
from scripts.gt_nonfft_scene_binding_transition import verify_scene,verify_pair,partition
from scripts.gt_nonfft_same_export_importer import importer_meta
from scripts.gt_zip2_payloads import fingerprint
G="abcdef0123456789abcdef0123456789"
S="11223344556677889900aabbccddeeff"
def fixture(script=S,field="field",target=G,typ=2):
    return ("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &1\nMonoBehaviour:\n  m_Script: {fileID: 11500000, guid: "+script+", type: 3}\n  "+field+": {fileID: 7200000, guid: "+target+", type: "+str(typ)+"}\n").encode()
def row(**kwargs):
    r=dict(scene_local_id=1,field="field",field_path=("MonoBehaviour","field"),field_shape="direct",target_guid=G,script_pointer=(S,11500000,3))
    r.update(kwargs);return r
def sha(b):return hashlib.sha256(b).hexdigest()
class Controls(unittest.TestCase):
    def test_exact_scene(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.unity";q=Path(d)/"b.unity";p.write_bytes(fixture());pin=fingerprint(p)
            self.assertEqual(verify_scene(p,q,{G},[row()]),1)
            self.assertEqual(fingerprint(p),pin);self.assertEqual(q.read_bytes(),fixture(typ=3))
    def test_wrong_script(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.unity";q=Path(d)/"b.unity";p.write_bytes(fixture(script="f"*32))
            with self.assertRaisesRegex(ValueError,"source_tuple"):verify_scene(p,q,{G},[row()])
            self.assertFalse(q.exists())
    def test_wrong_field(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.unity";q=Path(d)/"b.unity";p.write_bytes(fixture(field="wrong"))
            with self.assertRaisesRegex(ValueError,"source_tuple"):verify_scene(p,q,{G},[row()])
    def test_wrong_target(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.unity";q=Path(d)/"b.unity";p.write_bytes(fixture(target="f"*32))
            with self.assertRaisesRegex(ValueError,"source_count"):verify_scene(p,q,{G},[row()])
    def test_already_migrated(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.unity";q=Path(d)/"b.unity";p.write_bytes(fixture(typ=3))
            with self.assertRaisesRegex(ValueError,"source_count"):verify_scene(p,q,{G},[row()])
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate_tuple"):partition([row(),row()])
    def test_wrong_script_localid(self):
        with self.assertRaisesRegex(ValueError,"tuple_shape"):partition([row(script_pointer=(S,12,3))])
    def test_wrong_path(self):
        with self.assertRaisesRegex(ValueError,"tuple_shape"):partition([row(field_path=("MonoBehaviour","nested","field"))])
    def test_pair(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets").mkdir();a=p/"Assets/test.asset";b=a.with_suffix(".compute")
            a.write_bytes(b"original");m=a.with_suffix(".asset.meta");m.write_bytes(("fileFormatVersion: 2\nguid: "+G+"\nNativeFormatImporter:\n  mainObjectFileID: 7200000\n  externalObjects: {}\n").encode())
            before=({"Assets/test.asset":fingerprint(a),"Assets/test.asset.meta":fingerprint(m)},{"Assets"})
            code=b"private compute";meta=importer_meta(m.read_bytes(),G);q=dict(guid=G,target=b.name,sha=sha(code),metaSha=sha(meta))
            self.assertEqual(verify_pair(p,before,(a,b,code,meta),q),(G,"Assets/test.compute"))
            with self.assertRaisesRegex(ValueError,"target_digest"):verify_pair(p,before,(a,b,code+b"x",meta),q)
            bad=meta.replace(b"currentAPIMask: 4",b"currentAPIMask: 5")
            with self.assertRaisesRegex(ValueError,"target_meta"):verify_pair(p,before,(a,b,code,bad),dict(q,metaSha=sha(bad)))
            b.write_bytes(b"occupied")
            with self.assertRaisesRegex(ValueError,"target_collision"):verify_pair(p,before,(a,b,code,meta),q)
