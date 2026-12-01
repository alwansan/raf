import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools.gt_rank2_production_stage import audit as a

class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(a.history()["candidate_sha256"],a.bundle.DIAGNOSTIC_SHA)
    def test_native_instance_mismatch(self):
        w={"schema_version":1,"export_instance":"1"*32,"objects":[]}
        m={"schema_version":1,"export_instance":"2"*32,"meshes":[]}
        r={"schema_version":1,"export_instance":"1"*32,"components":[]}
        with self.assertRaisesRegex(ValueError,"native_trace_instance"):a.split_native(w,m,r)
    def test_native_typed_views_no_mutation(self):
        head={"schema_version":1,"export_instance":"1"*32}
        w=dict(head,objects=[{"class_id":21},{"class_id":48},{"class_id":28},{"class_id":187}])
        m=dict(head,meshes=[{"exportable":True},{"exportable":False}])
        r=dict(head,components=[{"class_id":23,"exportable":True},{"class_id":33,"exportable":True},{"class_id":137,"exportable":True}])
        old=copy.deepcopy(w)
        with patch.object(a.p.exp.trace_contract,"check") as check:
            v=a.split_native(w,m,r);check.assert_called_once_with(*v)
        self.assertEqual(w,old)
        self.assertEqual([[x["class_id"] for x in p["objects"]] for p in v],[[21,48],[28],[23,33,43]])
    def test_native_trace_missing_required_view_rejected(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as d:
            w=Path(d)/"w";w.write_text('{"objects":[]}')
            args=SimpleNamespace(w1=w,native_mesh_trace=None,native_components=w,b02=None,renderer_trace=None)
            with self.assertRaisesRegex(ValueError,"native_trace_schema"):a.trace_views(args)
    def test_stage_files_outside_original_shader(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"Assets").mkdir()
            original=root/"Assets/original.mat";original.write_bytes(b"unchanged")
            files=a.stage_files(root,b"config",b"engine")
            self.assertEqual(len(files),4)
            self.assertEqual(original.read_bytes(),b"unchanged")
            self.assertEqual((root/"GTPrivateRank2/config.json").read_bytes(),b"config")
            self.assertEqual((root/"Assets/Editor/RaftAndroid/Rank2BundleCompilerFilter.cs").read_bytes(),
                (a.ROOT/"tools/gt_distinct_rank_android_bundle/Rank2BundleCompilerFilter.cs").read_bytes())
    def test_stage_files_reject_existing_private_contract(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"Assets").mkdir();(root/"GTPrivateRank2").mkdir()
            with self.assertRaisesRegex(ValueError,"private_contract_exists"):a.stage_files(root,b"c",b"e")
    def test_stage_files_reject_existing_editor_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);editor=root/"Assets/Editor/RaftAndroid";editor.mkdir(parents=True)
            f=editor/"Rank2BundleCompilerFilter.cs";f.write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError,"private_contract_exists"):a.stage_files(root,b"c",b"e")
            self.assertEqual(f.read_bytes(),b"keep")
            self.assertFalse((root/"GTPrivateRank2").exists())
    def test_production_scope_is_sha_guid_and_vulkan_bound(self):
        s=(Path(a.__file__).parent/"Rank2ProductionScope.cs").read_text()
        for text in (a.bundle.DIAGNOSTIC_SHA,"GUIDToAssetPath","Hash(shaderPath)==CandidateSha",
                     "GraphicsDeviceType.Vulkan","collection.variantCount==33","Rank2BundleCompilerFilter.Begin",
                     "Rank2BundleCompilerFilter.End","SetPreloadedAssets(prior)","DeleteAsset(VariantPath)"):
            self.assertIn(text,s)
        self.assertIn("public long admission_run",s)
        self.assertIn("Path.Combine(root,assetPath)",s)
        self.assertNotIn("BuildPipeline.BuildPlayer",s)
    def test_full_transaction_requires_fresh_consumer_scope(self):
        s=Path(a.__file__).read_text()
        self.assertLess(s.index("p.consumer_scope(refs)"),s.index("result=install("))
        self.assertLess(s.index("p.fanout_delta("),s.index("created=stage_files("))
if __name__=="__main__":unittest.main()
