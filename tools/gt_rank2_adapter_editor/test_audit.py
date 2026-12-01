import copy,json,os,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from tools.gt_rank2_adapter_editor import audit as a
class Controls(unittest.TestCase):
    def setUp(self):
        self.e=dict(runId="123-1",unityVersion="2021.3.45f2",checkpoint="verified",failureType="",
          registeredRoutes=33,shaderErrors=0,bundleBytes=32,bundleSha256="0"*64,**{k:True for k in a.FLAGS})
    def test_history(self):a.history()
    def test_lifecycle_positive(self):a.editor_gate(self.e,"123-1",0)
    def test_nonzero_child_rejected(self):
        with self.assertRaisesRegex(ValueError,"editor_run"):a.editor_gate(self.e,"123-1",1)
    def test_stale_run_rejected(self):
        with self.assertRaisesRegex(ValueError,"editor_run"):a.editor_gate(self.e,"123-2",0)
    def test_all_missing_lifecycle_flags_rejected(self):
        for key in a.FLAGS:
            with self.subTest(key=key):
                e=copy.deepcopy(self.e);e[key]=False
                with self.assertRaisesRegex(ValueError,"editor_lifecycle"):a.editor_gate(e,"123-1",0)
    def test_route_drift_rejected(self):
        self.e["registeredRoutes"]=32
        with self.assertRaisesRegex(ValueError,"compiler_population"):a.editor_gate(self.e,"123-1",0)
    def test_shader_error_rejected(self):
        self.e["shaderErrors"]=1
        with self.assertRaisesRegex(ValueError,"compiler_population"):a.editor_gate(self.e,"123-1",0)
    def test_empty_bundle_rejected(self):
        self.e["bundleBytes"]=0
        with self.assertRaisesRegex(ValueError,"bundle_commitment"):a.editor_gate(self.e,"123-1",0)
    def test_scope_not_player(self):
        code=(a.HERE/"Rank2AdapterEditorValidation.cs").read_text()
        self.assertNotIn("BuildPipeline.BuildPlayer",code)
        for key in ("Rank2ProductionScope.Begin()", "scope.RequireComplete()", "BuildPipeline.BuildAssetBundles","original.shader.meta","scopePreloadRestored"):
            self.assertIn(key,code)
    def fixture(self,root,meta_bytes=None):
        shader=root/"Assets"/"authored.shader"
        shader.parent.mkdir(parents=True)
        raw=b'Shader "Hidden/GTAuthoredControl" { SubShader { Pass {} } }\n'
        guid="a"*32
        if meta_bytes is None:
            meta_bytes=b"\xef\xbb\xbffileFormatVersion: 2\r\nguid: "+guid.encode()+b"\r\nShaderImporter:\r\n  externalObjects: {}\r\n"
        shader.write_bytes(raw)
        shader.with_name(shader.name+".meta").write_bytes(meta_bytes)
        return shader,guid,raw,meta_bytes
    def test_actual_file_index_meta_text_and_raw_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            shader,guid,raw,meta=self.fixture(root)
            indexed=a.stage.p.resources.file_index(root,{guid})[guid]
            self.assertEqual(indexed[0],shader)
            self.assertIsInstance(indexed[1],str)
            self.assertNotEqual(indexed[1],shader.with_name(shader.name+".meta"))
            self.assertEqual(a.shader_input(root,guid),(raw,meta))
    def test_index_meta_drift_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);shader,guid,raw,meta=self.fixture(root)
            indexed=a.stage.p.resources.file_index(root,{guid})
            shader.with_name(shader.name+".meta").write_bytes(meta+b"\r\n")
            with patch.object(a.stage.p.resources,"file_index",return_value=indexed):
                with self.assertRaisesRegex(ValueError,"shader_meta_index_drift"):
                    a.shader_input(root,guid)
    def test_wrong_requested_guid_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            with self.assertRaisesRegex(ValueError,"shader_identity"):
                a.shader_input(root,"b"*32)
    def test_complete_prepare_uses_actual_index_and_retains_meta(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"ExportedProject"
            shader,guid,raw,meta=self.fixture(source)
            engine=b'{"authored_control":true}\n'
            config=json.dumps(dict(schema=1,admission_run=46615723314,candidate_sha256=a.digest(raw),
                engine_manifest_sha256=a.digest(engine),shader_guid=guid)).encode()
            a.write(source/"GTPrivateRank2/config.json",config)
            a.write(source/"GTPrivateRank2/engine.json",engine)
            for name,origin in a.SCRIPTS.items():
                if name!="Rank2AdapterEditorValidation.cs":
                    a.write(source/"Assets/Editor/RaftAndroid"/name,origin.read_bytes())
            receipt=root/"stage.json"
            receipt.write_text(json.dumps(a.load(a.HISTORY)["actual_report"]))
            args=SimpleNamespace(source=source,stage_receipt=receipt,project=root/"project",private=root/"private",run_id="authored-1")
            out={};old_umask=os.umask(0o077)
            try:
                with patch.object(a,"CANDIDATE",a.digest(raw)):a.prepare(args,out)
            finally:os.umask(old_umask)
            self.assertEqual(out["status"],"PREPARED_RANK2_ADAPTER_EDITOR_SLICE")
            self.assertEqual((args.private/"original.shader.meta").read_bytes(),meta)
            self.assertEqual((args.private/"original.shader").read_bytes(),raw)
            self.assertFalse((args.project/"Assets/GTRank2ProductionOriginal.shader").exists())
            self.assertEqual(a.load(args.private/"input.json")["meta_sha256"],a.digest(meta))
if __name__=="__main__":unittest.main()
