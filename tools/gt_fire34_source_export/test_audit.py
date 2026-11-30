import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_source_export.audit import check_prior,patch
from scripts.w1_audit_export_material_shaders import ENGINE
KEY=("authored.assets",1)
PEER=("authored.assets",2)
PRIOR=dict(file_id=123,guid=sorted(ENGINE)[0],type=0)
def identity(k):return dict(owner=k[0],path_id=k[1])
def prior():return dict(selected=identity(KEY),peer=identity(PEER),prior=PRIOR,candidate_sha256="a"*64,alias_count=2)
def trace():
    return dict(objects=[dict(class_id=48,source=identity(PEER),export=PRIOR),
                         dict(class_id=48,source=identity(KEY),export=dict(file_id=4800000,guid="1"*32,type=3))])
class SourceExportTests(unittest.TestCase):
    def test_peer_unchanged(self):
        self.assertTrue(check_prior(prior(),KEY,dict(candidate_sha256="a"*64),trace()))
    def test_wrong_peer_or_candidate_rejected(self):
        with self.assertRaisesRegex(ValueError,"private_prior_shape"):
            check_prior(prior(),KEY,dict(candidate_sha256="b"*64),trace())
        t=trace();t["objects"][0]["export"]=dict(file_id=4800000,guid="2"*32,type=3)
        with self.assertRaisesRegex(ValueError,"prior_peer_not_preserved"):
            check_prior(prior(),KEY,dict(candidate_sha256="a"*64),t)
    def test_peer_still_shared_rejected(self):
        t=trace();t["objects"].append(dict(class_id=48,source=identity(("authored.assets",3)),export=PRIOR))
        with self.assertRaisesRegex(ValueError,"prior_peer_not_preserved"):
            check_prior(prior(),KEY,dict(candidate_sha256="a"*64),t)
    def test_disposable_patch_anchor_and_no_repeat(self):
        with TemporaryDirectory() as d:
            root=Path(d);dest=root/"Source/AssetRipper.Export.UnityProjects";dest.mkdir(parents=True)
            p=dest/"ProjectExporter.cs";c=root/"fixture.cs";c.write_text("authored source")
            p.write_text("\t\tList<IExportCollection> collections = CreateCollections(fileCollection);\nRaftExportLineage.Capture(container, collections);\n")
            patch(root,c)
            self.assertIn("RaftGTFire34SourceExporter.Register(this, fileCollection, CreateCollection);",p.read_text())
            self.assertEqual((dest/"RaftGTFire34SourceExporter.cs").read_text(),"authored source")
            with self.assertRaises(ValueError):patch(root,c)
