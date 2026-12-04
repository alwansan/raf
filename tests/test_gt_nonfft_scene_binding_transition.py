import hashlib,tempfile,unittest
from pathlib import Path
from scripts.gt_nonfft_scene_binding_transition import verify_scene,verify_pair,partition,verify_identity_census,verify_destination_paths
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

    def test_casefold_destination_file_and_folder_collision(self):
        for occupied in ({"Assets/TEST.COMPUTE":(1,"x")},{"Assets/TEST.COMPUTE.META":(1,"x")}):
            with self.assertRaisesRegex(ValueError,"target_collision"):
                verify_destination_paths((occupied,set()),["Assets/test.compute"])
        with self.assertRaisesRegex(ValueError,"target_collision"):
            verify_destination_paths(({},{"Assets/TEST.COMPUTE"}),["Assets/test.compute"])
    def test_casefold_planned_collision(self):
        with self.assertRaisesRegex(ValueError,"target_collision"):
            verify_destination_paths(({},set()),["Assets/Test.compute","Assets/test.compute"])
        verify_destination_paths(({},set()),["Assets/Test.compute","Assets/Other.compute"])
    def test_global_meta_census_nonroot_and_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets").mkdir()
            def add(rel,data):
                q=p/rel;q.write_bytes(data);return rel,fingerprint(q)
            a=dict([add("Assets/target.asset",b"original"),
                    add("Assets/target.asset.meta",("fileFormatVersion: 2\nguid: "+G+"\nNativeFormatImporter:\n  mainObjectFileID: 7200000\n").encode()),
                    add("Assets/script.cs",b"source"),
                    add("Assets/script.cs.meta",("fileFormatVersion: 2\nguid: "+S+"\nMonoImporter: {}\n").encode()),
                    add("Assets/ref.asset.meta",("fileFormatVersion: 2\nguid: "+"f"*32+"\nNativeFormatImporter:\n  userData: "+G+"\n").encode())])
            owners={G:("Assets/target.asset.meta","other_asset"),S:("Assets/script.cs.meta","source_script_candidate")}
            self.assertEqual(verify_identity_census(p,(a,{"Assets"}),owners),3)
            a.update([add("Assets/duplicate.asset",b"x"),add("Assets/duplicate.asset.meta",("fileFormatVersion: 2\nguid: "+G+"\nNativeFormatImporter: {}\n").encode())])
            with self.assertRaisesRegex(ValueError,"meta_identity_collision"):
                verify_identity_census(p,(a,{"Assets"}),owners)
    def test_global_meta_census_malformed_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets").mkdir()
            q=p/"Assets/target.asset.meta";q.write_bytes(("guid: "+G+"\n[broken").encode())
            f={"Assets/target.asset.meta":fingerprint(q)}
            with self.assertRaisesRegex(ValueError,"meta_identity_collision"):
                verify_identity_census(p,(f,{"Assets"}),{G:("Assets/target.asset.meta","other_asset")})
    def test_global_meta_census_rejects_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets").mkdir()
            q=p/"Assets/target.asset.meta";q.write_bytes(b"a")
            f={"Assets/target.asset.meta":fingerprint(q)};q.write_bytes(b"b")
            with self.assertRaisesRegex(ValueError,"meta_drift"):
                verify_identity_census(p,(f,{"Assets"}),{G:("Assets/target.asset.meta","other_asset")})
