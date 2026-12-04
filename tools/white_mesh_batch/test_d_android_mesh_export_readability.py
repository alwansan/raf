"""Check the exact export parser boundary on an authored, single Mesh YAML."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools.white_mesh_batch.d_android_mesh_contract import readability
from tools.white_mesh_batch.d_android_mesh_export_readability import exact_export_observation

class ExportReadability(unittest.TestCase):
    def test_readability_exact_types(self):
        for value,expected in ((False,False),(True,True),(0,False),(1,True)):
            self.assertIs(readability({"m_IsReadable":value}),expected)
        self.assertIsNone(readability({}))
        for value in ("0","1",2,1.0,None,[]):
            with self.assertRaisesRegex(ValueError,"mesh_readability_schema"):readability({"m_IsReadable":value})
    def test_actual_single_document_body_not_identity_placeholder(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"authored.asset"
            header="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!43 &4300000\n"
            # The complete geometry oracle has its own tests; use a real
            # identity/typed YAML/storage parser here, and check exact handoff.
            body="Mesh:\n  m_IsReadable: 0\n  m_VertexData:\n    m_DataSize: 3\n    _typelessdata: 000102\n  m_IndexBuffer: 00000100\n  m_StreamData:\n    size: 0\n    offset: 0\n    path: ''\n"
            path.write_text(header+body)
            with patch("tools.white_mesh_batch.d_android_mesh_export_readability.geo.geometry",return_value={"authored":True}) as g:
                obs,readable=exact_export_observation(path,4300000)
                self.assertIs(readable,False);self.assertEqual(obs,{"authored":True})
                args=g.call_args.args
                self.assertEqual(args[1],bytes((0,1,2)));self.assertEqual(args[2],bytes((0,0,1,0)))
                self.assertEqual(g.call_args.kwargs,{"exported":True})
                with self.assertRaisesRegex(ValueError,"wrong_exported_mesh_yaml_identity"):exact_export_observation(path,4300001)
                path.write_text(header+body.replace("m_IsReadable: 0","m_IsReadable: 0\n  m_IsReadable: 1"))
                with self.assertRaisesRegex(ValueError,"mesh_yaml_duplicate_mapping_key"):exact_export_observation(path,4300000)
