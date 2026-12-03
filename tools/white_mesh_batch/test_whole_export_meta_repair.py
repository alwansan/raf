"""Authored registry-census controls; no original game assets."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.white_mesh_batch import whole_export_meta_repair as r
from tools.gt_rank2_b46_missing_guid.test_census import material,pp,meta,G,H,I,M,N

class Controls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name);self.a=self.p/"Assets";self.a.mkdir()
    def png(self,name,g,shape,rows,cols):
        p=self.a/name
        Image.new("RGBA",(8,4),(100,60,40,255)).save(p)
        p.with_name(p.name+".meta").write_text(f"fileFormatVersion: 2\nguid: {g}\nTextureImporter:\n  textureShape: {shape}\n  flipbookRows: {rows}\n  flipbookColumns: {cols}\n")
        return p
    def test_all_rejected_not_only_first(self):
        self.png("a.png",G,4,0,0);self.png("b.png",H,4,0,0)
        self.png("c.png",I,1,0,0)
        material(self.a/"m.mat",M,[pp(G,fid=18700000),pp(G,fid=18700000),pp(H,fid=18700000),pp(I),"{fileID: 0}"])
        bad,targets,checks,counts=r.scan(self.p)
        self.assertEqual(len(bad),2);self.assertEqual(sum(map(len,bad.values())),3)
        self.assertEqual(counts["accepted"],1);self.assertEqual(counts["slots"],5)
        self.assertEqual(r.guard(self.p),(False,"reference_target_not_verified_texture"))
    def test_exact_meta_delta_and_full_guard(self):
        p=self.png("a.png",G,4,0,0)
        material(self.a/"m.mat",M,[pp(G,fid=18700000),pp(G,fid=18700000)])
        a,_,_,_=r.scan(self.p);self.assertEqual(len(a),1)
        mp=p.with_name(p.name+".meta")
        mp.write_bytes(r.four.corrected_meta(mp,G,2,1))
        b,_,_,c=r.scan(self.p)
        self.assertFalse(b);self.assertEqual(c["accepted"],2)
        self.assertTrue(r.guard(self.p)[0])
    def test_missing_distinct_from_type(self):
        self.png("a.png",G,4,0,0)
        material(self.a/"m.mat",M,[pp(G,fid=18700000),pp(H)])
        bad,_,checks,counts=r.scan(self.p)
        self.assertEqual(len(bad),2)
        self.assertEqual(counts["missing_guid"],1)
        self.assertEqual(counts["type_rejected"],1)
    def test_duplicate_meta_rejected(self):
        self.png("a.png",G,1,0,0);self.png("b.png",G,1,0,0)
        material(self.a/"m.mat",M,[pp(G)])
        with self.assertRaisesRegex(ValueError,"registry_population"):r.scan(self.p)
    def test_wrong_importer_type_not_flat(self):
        self.png("a.png",G,4,1,2)
        material(self.a/"m.mat",M,[pp(G)])
        b,_,_,c=r.scan(self.p)
        self.assertEqual(len(b),1);self.assertEqual(c["type_rejected"],1)
    def test_invalid_external_type_rejected(self):
        self.png("a.png",G,1,0,0)
        material(self.a/"m.mat",M,[pp(G,kind=1)])
        with self.assertRaisesRegex(ValueError,"registry_population"):r.scan(self.p)
if __name__=="__main__":unittest.main()
