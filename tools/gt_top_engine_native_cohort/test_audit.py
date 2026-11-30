import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_top_engine_native_cohort import audit as a

class Tests(unittest.TestCase):
    def raw(self,g):
        return ("    m_Texture: {fileID: 2800000, guid: "+g+", type: 3}\n").encode()
    def test_multiple_pointer_exact_bytes(self):
        g,h="1"*32,"2"*32
        raw=self.raw(g)+self.raw(h)+b"unchanged\n"
        self.assertEqual(a.patch_many(raw,[g,h]),raw.replace(b"type: 3",b"type: 2"))
    def test_duplicate_and_unknown_target(self):
        g="1"*32
        for targets in ([g,g],["2"*32]):
            with self.assertRaises(a.base.Failure):a.patch_many(self.raw(g),targets)
    def test_uv_signed_bit_identity(self):
        self.assertEqual(a.signed_uv([0,-1,1,-0.0]),[0,-1082130432,1065353216,-2147483648])
        with self.assertRaises(a.base.Failure):a.signed_uv([1,2,3])
    def test_native_meta_independent_digest(self):
        with TemporaryDirectory() as d:
            p=Path(d);raw=b"source";asset=b"saved";g="1"*32
            meta=("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  mainObjectFileID: 2800000\n").encode()
            (p/"source.raw").write_bytes(raw);(p/"t.asset").write_bytes(asset);(p/"t.asset.meta").write_bytes(meta)
            x=dict(asset_path="t.asset",raw_file="source.raw",raw_sha256=a.digest(raw),guid=g,file_id=2800000)
            t=dict(asset_sha256=a.digest(asset),meta_sha256=a.digest(meta))
            a.verify_file(p,p,x,t)
            (p/"t.asset.meta").write_bytes(meta.replace(b"2800000",b"2800001"))
            with self.assertRaises(a.base.Failure):a.verify_file(p,p,x,t)
    def test_population_rejects_empty(self):
        with self.assertRaisesRegex(a.base.Failure,"texture_population"):a.validate_plan(dict(items=[],materials=[]))
    def test_allowlist_no_private_identifiers(self):
        self.assertEqual(a.reason(a.base.Failure("native_file_meta")),"native_file_meta")
        self.assertEqual(a.reason(a.base.Failure("private text")),"other_or_schema_failure")
    def test_array_and_texture_patch_exact_bytes(self):
        g,h="1"*32,"2"*32
        raw=self.raw(g)+self.raw(h).replace(b"2800000",b"18700000")+b"unchanged\n"
        self.assertEqual(a.patch_material(raw,[dict(cls=28,guid=g),dict(cls=187,guid=h),dict(cls=0)]),raw.replace(b"type: 3",b"type: 2"))
    def test_array_patch_rejects_wrong_anchor_and_duplicate(self):
        g="1"*32
        raw=self.raw(g).replace(b"2800000",b"18700000")
        for b in (self.raw(g),raw+raw,raw.replace(b"type: 3",b"type: 2")):
            with self.assertRaisesRegex(a.base.Failure,"array_pointer_byte"):a.patch_array_pointer(b,g)
    def test_array_calibration_reference_distinguishes_layers(self):
        from tools.gt_top_resource_closure.selected_array_native import cal_payload
        x=a.array_spec(cal_payload(),8,8,2,4,"array_calibration")
        self.assertEqual(len(x["array_levels"]),8)
        self.assertNotEqual(x["array_levels"][0]["expected"],x["array_levels"][4]["expected"])
        self.assertEqual(sum(len(m["points"]) for m in x["array_levels"]),170)
    def test_array_gpu_gate_rejects_layer_and_sample_drift(self):
        row=dict(layer=0,level=0,width=1,height=1,points=[dict(x=0,y=0)],expected=[0,0,0,255])
        x=dict(label="authored",width=1,height=1,depth=1,mips=1,graphics_format=100,srgb=True,raw_sha256="raw",array_levels=[row])
        t={k:v for k,v in x.items() if k!="array_levels"}
        t["levels"]=[dict(layer=0,level=0,width=1,height=1,values=[0,0,0,1])]
        self.assertEqual(a.verify_array_samples(x,t),1)
        t["levels"][0]["layer"]=1
        with self.assertRaisesRegex(a.base.Failure,"array_level_identity"):a.verify_array_samples(x,t)
        t["levels"][0]["layer"]=0;t["levels"][0]["values"][3]=0
        with self.assertRaisesRegex(a.base.Failure,"array_gpu_oracle"):a.verify_array_samples(x,t)
    def authored_yaml(self,raw,readable=0):
        return ("%YAML 1.1\n--- !u!28 &2800000\nTexture2D:\n  m_Width: 4\n  m_Height: 4\n  m_MipCount: 1\n  m_TextureFormat: 10\n  m_CompleteImageSize: "+str(len(raw))+"\n  m_IsReadable: "+str(readable)+"\n  image data: "+str(len(raw))+"\n  _typelessdata: "+raw.hex()+"\n  m_StreamData:\n    offset: 0\n    size: 0\n    path: \n").encode()
    def test_disk_yaml_exact_raw_and_nonreadable_flag(self):
        raw=b"\x01\x02\x03\x04\x05\x06\x07\x08"
        x=dict(file_id=2800000,width=4,height=4,mips=1,format=10,source_bytes=8,raw_sha256=a.digest(raw))
        with TemporaryDirectory() as d:
            p=Path(d)/"authored.asset";p.write_bytes(self.authored_yaml(raw))
            self.assertEqual(a.disk_texture_payload(p,x),"text")
            p.write_bytes(self.authored_yaml(raw,1))
            with self.assertRaisesRegex(a.base.Failure,"readability_disk_flag"):a.disk_texture_payload(p,x)
            p.write_bytes(self.authored_yaml(b"\x00"*8))
            with self.assertRaisesRegex(a.base.Failure,"readability_disk_raw_sha"):a.disk_texture_payload(p,x)
    def test_disk_yaml_rejects_external_and_ambiguous_fields(self):
        x=dict(file_id=2800000,width=4,height=4,mips=1,format=10,source_bytes=8)
        b=self.authored_yaml(b"\x00"*8)
        for raw in (b.replace(b"size: 0",b"size: 8"),b.replace(b"path: ",b"path: unknown"),b.replace(b"m_IsReadable: 0",b"m_IsReadable: 0\n  m_IsReadable: 0")):
            with self.assertRaises(a.base.Failure):a.yaml_texture_payload(raw,x)
    def test_final_readability_requires_explicit_false(self):
        with self.assertRaisesRegex(a.base.Failure,"readability_final_identity"):
            a.verify_final_readability(Path("."),Path("."),dict(source_readable=False),dict(final_readability=dict(phase="complete",readable=True)),{})
    def test_disk_yaml_rejects_wrong_document(self):
        x=dict(file_id=2800000,width=4,height=4,mips=1,format=10,source_bytes=8)
        with self.assertRaisesRegex(a.base.Failure,"readability_yaml_document"):
            a.yaml_texture_payload(self.authored_yaml(b"\x00"*8).replace(b"&2800000",b"&2800001"),x)
if __name__=="__main__":unittest.main()
