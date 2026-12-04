import unittest,tempfile
from pathlib import Path
from tools.white_mesh_batch.d_native_binding import patch,texture_trace,failed_history,failed_material_history,material_documents,graph
class Patch(unittest.TestCase):
    def test_repeat_and_null(self):
        g="a"*32;h="b"*32
        raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"+"".join("    - "+n+":\n        m_Texture: "+p+"\n        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n" for n,p in (("_A","{fileID: 2800000, guid: "+g+", type: 3}"),("_B","{fileID: 2800000, guid: "+g+", type: 3}"),("_C","{fileID: 0}")))).encode()
        fixed,n=patch(raw,{g:h});self.assertEqual(n,2);self.assertEqual(fixed.count(h.encode()),2);self.assertIn(b"{fileID: 0}",fixed)
        with self.assertRaises(ValueError):patch(raw,{g:g})
        with self.assertRaises(ValueError):patch(raw.replace(b"type: 3",b"type: 2",1),{g:h})

    def test_minimal_b02_without_exportable(self):
        i="a"*32
        m=dict(class_id=21,source=dict(owner="m",path_id=1),export=dict(file_id=2100000,guid="b"*32,type=2),exportable=True,collection_type="Material")
        t=dict(class_id=28,source=dict(owner="t",path_id=2),export=dict(file_id=2800000,guid="c"*32,type=3),exportable=True,collection_type="Texture")
        b={k:v for k,v in t.items() if k not in ("exportable","collection_type")}
        w=dict(schema_version=1,export_instance=i,objects=[m,t]);x=dict(schema_version=1,export_instance=i,objects=[b]);out={}
        self.assertEqual(texture_trace(w,x,{("t",2)},out),{(28,"t",2):("c"*32,2800000)})
        self.assertEqual(out["binding_texture_trace"]["uniquely_traced_keys"],1)
        with self.assertRaises(ValueError):texture_trace(w,dict(x,export_instance="d"*32),{("t",2)},{})
        with self.assertRaises(ValueError):texture_trace(w,dict(x,objects=[dict(b,export=dict(b["export"],file_id=2800001))]),{("t",2)},{})
    def test_previous_failure(self):
        failed_history()

    def test_original_typed_and_link_readers_are_distinct(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/"Assets"/"source.mat";p.parent.mkdir()
            mg="a"*32;sg="b"*32;mk=(mg,2100000)
            p.write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n  m_Shader: {fileID: 4800000, guid: "+sg+", type: 3}\n  m_ShaderKeywords: ''\n  m_SavedProperties:\n    m_TexEnvs: []\n")
            p.with_name(p.name+".meta").write_text("fileFormatVersion: 2\nguid: "+mg+"\n")
            typed,link=material_documents(p,mk,root)
            self.assertEqual(typed["m_Shader"]["fileID"],4800000)
            self.assertEqual(link["m_Shader"]["fileID"],"4800000")
            self.assertEqual(graph.actual_key(link["m_Shader"],mg),(sg,4800000))
            with self.assertRaises(ValueError):graph.actual_key(typed["m_Shader"],mg)
        failed_material_history()
