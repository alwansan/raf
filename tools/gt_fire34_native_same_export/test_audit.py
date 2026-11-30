import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from tools.gt_fire34_native_same_export.audit import FIELDS,EXPECTED,verify_native,patch

def fixture():
    src=dict(zip(FIELDS,EXPECTED))
    src.update(m_ColorSpace=1,m_LightmapFormat=0,m_MipsStripped=0,m_PlatformBlob=[],
               m_TextureSettings=dict(m_FilterMode=1,m_Aniso=1,m_MipBias=0.0,m_WrapU=0,m_WrapV=0,m_WrapW=0))
    raw=bytes((i%251 for i in range(1392)))
    dst=deepcopy(src)
    dst.update({"m_StreamData":{"path":"","offset":0,"size":0},"image data":1392,"_typelessdata":raw.hex()})
    return src,dst,raw
class NativeSameExportTests(unittest.TestCase):
    def test_exact_six_bc3_mips(self):
        s,d,r=fixture();result=verify_native(s,d,r)
        self.assertEqual(result["native_mip_lengths"],[1024,256,64,16,16,16])
        self.assertEqual(result["native_sampler_fields_matched"],6)
    def test_lower_mip_change_rejected(self):
        s,d,r=fixture();d["_typelessdata"]=(r[:-1]+bytes([r[-1]^1])).hex()
        with self.assertRaisesRegex(ValueError,"native_export_payload_mismatch"):verify_native(s,d,r)
    def test_stream_and_descriptor_drift(self):
        s,d,r=fixture();d["m_StreamData"]["size"]=1392
        with self.assertRaisesRegex(ValueError,"native_export_stream_not_cleared"):verify_native(s,d,r)
        s,d,r=fixture();d["m_MipCount"]=1
        with self.assertRaisesRegex(ValueError,"native_bc3_descriptor"):verify_native(s,d,r)
    def test_sampler_and_color_drift(self):
        s,d,r=fixture();d["m_TextureSettings"]["m_WrapV"]=1
        with self.assertRaises(ValueError):verify_native(s,d,r)
        s,d,r=fixture();d["m_ColorSpace"]=0
        with self.assertRaisesRegex(ValueError,"native_bc3_usage"):verify_native(s,d,r)
    def test_patch_requires_prior_shader_override(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);dest=root/"Source/AssetRipper.Export.UnityProjects";dest.mkdir(parents=True)
            p=dest/"ProjectExporter.cs";c=root/"fixture.cs";c.write_text("authored fixture")
            base="\t\tList<IExportCollection> collections = CreateCollections(fileCollection);\nRaftExportLineage.Capture(container, collections);\n"
            p.write_text(base)
            with self.assertRaisesRegex(ValueError,"native_override_patch_anchor"):patch(root,c)
            p.write_text("RaftGTFire34SourceExporter.Register(this, fileCollection, CreateCollection);\n"+base)
            patch(root,c)
            self.assertIn("RaftGTFire34NativeTextureExporter.Register(this, fileCollection, CreateCollection);",p.read_text())
            with self.assertRaises(ValueError):patch(root,c)
