import tempfile,unittest
from pathlib import Path
from tools.gt_terrain_alpha_local_file_census import audit as a
H=b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
G="a"*32
def terrain(extra="",second=29):
    return ("--- !u!156 &156\nTerrainData:\n  m_SplatDatabase:\n    m_AlphaTextures:\n"
            "    - {fileID: 28}\n    - {fileID: "+str(second)+"}\n"+extra).encode()
T=b"--- !u!28 &28\nTexture2D:\n  m_PrefabAsset: {fileID: 0}\n"
U=T.replace(b"&28",b"&29")
def raw(extra="",tail=b"",second=29):return H+terrain(extra,second)+T+U+tail
class Controls(unittest.TestCase):
    def test_three_docs(self):
        d,c,e=a.file_census(raw(),156,[28,29])
        self.assertEqual(d,{"selected_terrain":1,"selected_alpha":2})
        self.assertEqual(c["alpha"],{"local_selected_alpha":2});self.assertEqual(c["other"],{"null":2});self.assertEqual(e,[])
    def test_extra_doc_and_reference(self):
        d,c,e=a.file_census(raw("    m_TerrainLayers:\n    - {fileID: 1953259897}\n",b"--- !u!1953259897 &1953259897\nTerrainLayer:\n  x: 0\n"),156,[28,29])
        self.assertEqual(d["additional_terrain_layer"],1);self.assertEqual(c["terrain_layers"],{"local_additional_terrain_layer":1})
    def test_missing_local(self):
        d,c,e=a.file_census(raw("    m_TerrainLayers:\n    - {fileID: 1953259897}\n"),156,[28,29])
        self.assertEqual(c["terrain_layers"],{"local_missing":1})
    def test_external_and_malformed(self):
        d,c,e=a.file_census(raw("    m_TerrainLayers:\n    - {fileID: 1953259897, guid: "+G+", type: 2}\n    - {fileID: 0, guid: "+G+", type: 2}\n"),156,[28,29])
        self.assertEqual(c["terrain_layers"],{"external2":1,"unproven":1})
        self.assertEqual(e,[("terrain_layers","external2",1953259897,G)])
    def test_swapped(self):
        with self.assertRaises(ValueError):a.file_census(raw(),156,[29,28])
    def test_bad_alpha_pointer(self):
        with self.assertRaises(ValueError):a.file_census(raw(second=28),156,[28,29])
    def test_duplicate_anchor(self):
        with self.assertRaises(ValueError):a.docs(raw(tail=T))
    def test_alias_rejected(self):
        with self.assertRaises(ValueError):a.file_census(raw("    x: &x {fileID: 0}\n    y: *x\n"),156,[28,29])
    def test_meta_shape(self):
        self.assertEqual(a.meta_fields(("guid: "+G+"\nNativeFormatImporter:\n  mainObjectFileID: 156\n").encode()),(G,156))
        with self.assertRaises(ValueError):a.meta_fields(("guid: "+G+"\nguid: "+G+"\n").encode())
    def test_direct_providers(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);assets=root/"Assets";assets.mkdir();p=assets/"layer.asset";m=assets/"layer.asset.meta"
            p.write_bytes(H+b"--- !u!1953259897 &1953259897\nTerrainLayer:\n  x: 0\n");m.write_bytes(("guid: "+G+"\n").encode())
            protected={};hits=a.index_meta(root,{G},protected);e=("terrain_layers","external2",1953259897,G)
            self.assertEqual(a.external_status(root,e,hits[G],protected,{}),"external2_anchor_terrain_layer")
            self.assertEqual(a.external_status(root,("terrain_layers","external2",196,G),hits[G],protected,{}),"external2_anchor_missing")
            self.assertEqual(a.external_status(root,("terrain_layers","external3",1953259897,G),hits[G],protected,{}),"external3_file_meta_present_id_unproven")
            self.assertEqual(a.external_status(root,e,[],protected,{}),"external_provider_missing")
            self.assertEqual(a.external_status(root,e,[m,m],protected,{}),"external_provider_ambiguous")
            p.unlink();self.assertEqual(a.external_status(root,e,hits[G],protected,{}),"external_provider_unproven")
    def test_field_families(self):
        d,c,e=a.file_census(raw("  m_DetailDatabase:\n    m_DetailPrototypes:\n    - prototypeTexture: {fileID: 28}\n    m_PreloadTextureAtlasData:\n    - {fileID: 29}\n"),156,[28,29])
        self.assertEqual(c["detail_prototype"],{"local_selected_alpha":1})
        self.assertEqual(c["preload"],{"local_selected_alpha":1})
    def test_pointer_integer_strict(self):
        for x in ("00","-0","9223372036854775808","1.0","1e2"):
            with self.assertRaises(ValueError):a.int64(x)
if __name__=="__main__":unittest.main()
