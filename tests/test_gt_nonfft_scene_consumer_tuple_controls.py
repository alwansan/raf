"""Synthetic scene tuple controls for the read-only original consumer join."""
import copy
import tempfile
import unittest
from pathlib import Path
from scripts.gt_nonfft_original_scene_consumer import join,scene_guid,COLLECTION
from scripts.gt_zip2_payloads import fingerprint

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="gt-scene-tuple-fixture-")
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/"Assets").mkdir()
        self.files={}
        self.guids=["0123456789abcdef0123456789abcdef","abcdef0123456789abcdef0123456789","12345678901234567890123456789012"]
        self.scenes=["Assets/Fixture%d.unity"%i for i in range(3)]
        self.known=["Raft_Data/level%d"%i for i in range(3)]
        self.rows=[]; self.trace={"schema_version":1,"export_instance":"f"*32,"objects":[]}
        for i,rel in enumerate(self.scenes):
            self.meta(i,self.guids[i])
            for k in range(3):
                # Reuse local IDs across different scenes: global ID-only joins must fail.
                local=100+k
                self.rows.append(dict(scene_rel=rel,scene_local_id=local,field="field"))
                self.trace["objects"].append(dict(class_id=114,collection_type=COLLECTION,exportable=True,
                    source=dict(owner="level%d"%i,path_id=local),export=dict(guid=self.guids[i],file_id=local,type=2)))
    def meta(self,i,g,importer="DefaultImporter"):
        rel=self.scenes[i]+".meta";p=self.root/rel
        p.write_text("fileFormatVersion: 2\nguid: "+g+"\n"+importer+": {}\n",encoding="utf-8")
        self.files[rel]=fingerprint(p)
    def run_join(self):
        return join(self.rows,self.trace,self.root,(self.files,set()),self.known)
    def test_exact_scene_scoped_identity(self):
        rows,counts=self.run_join()
        self.assertEqual(counts,[0,0,0,0,9])
        self.assertEqual([r["consumer_owner"] for r in rows],sum(([k]*3 for k in self.known),[]))
        self.assertEqual(len({(r["consumer_owner"],r["consumer_id"]) for r in rows}),9)
    def test_missing_pointer_type(self):
        self.trace["objects"][0]["export"]["type"]=3
        self.assertEqual(self.run_join()[1],[1,0,0,0,8])
    def test_ambiguous_exact_tuple_not_silently_selected(self):
        self.trace["objects"].append(copy.deepcopy(self.trace["objects"][0]))
        self.assertEqual(self.run_join()[1],[0,1,0,0,8])
    def test_wrong_class_and_scope(self):
        self.trace["objects"][0]["class_id"]=1
        self.trace["objects"][1]["collection_type"]="OtherCollection"
        self.trace["objects"][2]["exportable"]=False
        self.assertEqual(self.run_join()[1],[0,0,3,0,6])
    def test_generated_or_foreign_source_ids_not_admitted(self):
        self.trace["objects"][0]["source"]["path_id"]=999
        self.trace["objects"][1]["source"]["owner"]="missing.assets"
        self.assertEqual(self.run_join()[1],[0,0,0,2,7])
    def test_duplicate_source_owner_ambiguity(self):
        self.known.append("Foreign/level0")
        self.assertEqual(self.run_join()[1],[0,0,0,3,6])
    def test_duplicate_consumer_identity_rejected(self):
        self.rows[1]=dict(self.rows[0])
        with self.assertRaisesRegex(ValueError,"consumer_duplicate"):
            self.run_join()
    def test_duplicate_scene_guid_rejected(self):
        self.meta(1,self.guids[0])
        with self.assertRaisesRegex(ValueError,"scene_guid_partition"):
            self.run_join()
    def test_wrong_importer_rejected(self):
        self.meta(0,self.guids[0],"MonoImporter")
        with self.assertRaisesRegex(ValueError,"scene_meta"):
            self.run_join()
    def test_snapshot_drift_rejected(self):
        (self.root/(self.scenes[0]+".meta")).write_text("changed",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"scene_meta"):
            self.run_join()
    def test_decimal_guid_lexical_value(self):
        self.assertEqual(scene_guid(self.root,(self.files,set()),self.scenes[2]),self.guids[2])
