"""Authored-only controls; no game images or source payload."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.white_mesh_batch import array_flipbook_repair as f

class Controls(unittest.TestCase):
    def test_exact_grid(self):
        c,r=f.grid(1024,1024,6)
        self.assertEqual(c*r,6)
        self.assertLessEqual(max(c,r),3)
    def test_grid_bound(self):
        with self.assertRaisesRegex(ValueError,"array_geometry"):f.grid(16384,16384,2)
    def test_no_padding_for_prime_depth(self):
        c,r=f.grid(8,8,7)
        self.assertEqual(c*r,7)
    def test_rebuild_and_layer_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a.png"
            frames=[Image.new("RGBA",(4,4),(i*60,0,0,255)) for i in range(3)]
            f.write_atlas(p,frames,4,4,3,1)
            self.assertTrue(f.atlas_matches(p,frames,4,4,3,1))
            self.assertFalse(f.atlas_matches(p,list(reversed(frames)),4,4,3,1))
            self.assertEqual(f.inferred_grid(p,4,4,3),(3,1))
            self.assertIsNone(f.inferred_grid(p,4,4,4))
            for frame in frames:frame.close()
    def test_meta_keeps_guid_and_other_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a.png.meta";g="a"*32
            p.write_text("fileFormatVersion: 2\nguid: "+g+"\nTextureImporter:\n  textureShape: 4\n  flipbookRows: 0\n  flipbookColumns: 0\n  sRGBTexture: 1\n")
            raw=f.corrected_meta(p,g,3,2).decode()
            self.assertIn("flipbookRows: 2",raw);self.assertIn("flipbookColumns: 3",raw)
            self.assertIn("guid: "+g,raw);self.assertIn("sRGBTexture: 1",raw)
            self.assertIn("flipbookRows: 0",p.read_text())
    def test_meta_rejects_wrong_guid_or_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a.png.meta"
            p.write_text("fileFormatVersion: 2\nguid: "+"a"*32+"\nTextureImporter:\n  textureShape: 1\n  flipbookRows: 0\n  flipbookColumns: 0\n")
            with self.assertRaisesRegex(ValueError,"array_meta_invalid"):f.corrected_meta(p,"a"*32,2,1)
    def test_bc3_independent_order(self):
        # 4x4 two layers, three mips, each block opaque constant RGB565.
        import struct
        def block(c):return bytes([255,255])+bytes(6)+struct.pack("<HHI",c,c,0)
        raw=b"".join(block(c) for c in (0xf800,0x07e0,0x001f,0xffff,0x001f,0x07e0))
        frames=[Image.new("RGBA",(4,4),color) for color in ((255,0,0,255),(255,255,255,255))]
        modes=f.layer_modes(raw,frames,4,4,2,3)
        self.assertEqual({x[0] for x in modes},{"slice_major"})
        for frame in frames:frame.close()
if __name__=="__main__":unittest.main()
