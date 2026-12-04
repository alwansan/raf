import hashlib,tempfile,unittest
from pathlib import Path
from scripts.gt_nonfft_script_redirect_destination import candidate,census
G="a"*32
def meta(importer="MonoImporter",guid=G):
    return ("fileFormatVersion: 2\nguid: "+guid+"\n"+importer+":\n  externalObjects: {}\n").encode()
class Controls(unittest.TestCase):
    def test_source_candidate(self):
        self.assertEqual(candidate(meta(),"Assets/x.cs.meta",{"Assets/x.cs"},set(),(G,11500000,3)),"source_script_candidate")
    def test_plugin_signed_candidate(self):
        self.assertEqual(candidate(meta("PluginImporter"),"Assets/x.dll.meta",{"Assets/x.dll"},set(),(G,-42,3)),"managed_plugin_candidate")
    def test_wrong_localid_and_type(self):
        for p in ((G,-42,3),(G,11500000,2)):
            self.assertEqual(candidate(meta(),"Assets/x.cs.meta",{"Assets/x.cs"},set(),p),"wrong_id_or_type")
    def test_wrong_importer(self):
        self.assertEqual(candidate(meta("PluginImporter"),"Assets/x.cs.meta",{"Assets/x.cs"},set(),(G,11500000,3)),"wrong_importer")
    def test_orphan(self):
        self.assertEqual(candidate(meta(),"Assets/x.cs.meta",set(),set(),(G,11500000,3)),"missing_asset")
    def test_nonmatching(self):
        self.assertIsNone(candidate(meta(guid="b"*32),"Assets/x.cs.meta",set(),set(),(G,11500000,3)))
    def test_duplicate_guid_key(self):
        self.assertEqual(candidate(meta()+("guid: "+G+"\n").encode(),"Assets/x.cs.meta",set(),set(),(G,11500000,3)),"invalid_meta")
    def test_competing_importer(self):
        self.assertEqual(candidate(meta()+b"PluginImporter: {}\n","Assets/x.cs.meta",set(),set(),(G,11500000,3)),"invalid_meta")
    def test_numeric_guid(self):
        g="1"*32
        self.assertEqual(candidate(meta(guid=g),"Assets/x.cs.meta",{"Assets/x.cs"},set(),(g,11500000,3)),"source_script_candidate")
    def test_no_unique_claim_with_duplicate(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"Assets").mkdir()
            files={}
            for name,data in (("x.cs",b"x"),("x.cs.meta",meta()),("y.cs",b"y"),("y.cs.meta",meta())):
                f=p/"Assets"/name;f.write_bytes(data);files["Assets/"+name]=(len(data),hashlib.sha256(data).hexdigest())
            result=census(p,(files,{"Assets"}),(G,11500000,3))
            self.assertEqual(result["target_meta_candidates"],2)
            self.assertFalse(result["unique_source_script_candidate"])
            self.assertFalse(result["original_script_identity_verified"])
            (p/"Assets/x.cs.meta").write_bytes(meta(guid="b"*32))
            with self.assertRaisesRegex(ValueError,"meta_drift"):census(p,(files,{"Assets"}),(G,11500000,3))
