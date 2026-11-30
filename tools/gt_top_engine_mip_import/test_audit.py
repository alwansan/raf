import unittest
from tools.gt_top_engine_mip_import import audit as a
class Controls(unittest.TestCase):
    def test_three_routes(self):
        self.assertEqual(a.route(10,0,1),"bc1_color");self.assertEqual(a.route(12,0,0),"bc3_color")
        self.assertEqual(a.route(12,3,0),"bc3_normal");self.assertIsNone(a.route(12,3,1))
    def test_grid(self):
        self.assertEqual(a.coords(2,2),[(0,0),(1,0),(0,1),(1,1)])
        self.assertEqual(len(a.coords(4096,1024)),64)
    def test_calibration_asymmetric_and_mip_specific(self):
        for f,s in ((10,False),(12,True)):
            raw,c=a.calibration(f,s)
            self.assertEqual(len(c["levels"]),4)
            self.assertNotEqual(c["levels"][0]["expected"][:4],c["levels"][0]["expected"][-4:])
            self.assertNotEqual(c["levels"][0]["expected"][:4],c["levels"][-1]["expected"])
    def test_srgb_oracle(self):
        v=((128/255+.055)/1.055)**2.4
        self.assertEqual(a.raw_match([v,v,v,1],[128,128,128,255],True),[0,0,0,0])
        self.assertEqual(a.raw_match([v,v,v,1],[128,128,128,255],False),[1,1,1,0])
    def test_wrong_mip_and_channel(self):
        self.assertEqual(a.diff([0,0,0,1],[1,0,0,1]),(1,[1,0,0,0]))
    def test_native_raw_identity(self):
        _,x=a.calibration(10,False);x["raw_sha256"]="expected"
        with self.assertRaises(a.Failure):a.check_native(x,dict(raw_sha256="other"))
    def test_nonfinite(self):
        with self.assertRaises(a.Failure):a.raw_match([float("nan"),0,0,0],[0,0,0,0],False)
    def test_missing_readback(self):
        with self.assertRaises(a.Failure):a.diff([],[])
    def test_known_dds_bc1_bc3_block(self):
        import struct
        color=struct.pack("<HHI",0xf800,0,0)
        self.assertEqual(a.decode(color,4,4,10).getpixel((3,3)),(255,0,0,255))
        self.assertEqual(a.decode(bytes([47,0])+bytes(6)+color,4,4,12).getpixel((3,3)),(255,0,0,47))
    def test_rectangular_and_truncated_dds(self):
        import struct
        r=struct.pack("<HHI",0xf800,0,0);g=struct.pack("<HHI",0x07e0,0,0)
        img=a.decode(r+g,7,3,10)
        self.assertEqual(img.size,(7,3))
        self.assertEqual(img.getpixel((0,2)),(255,0,0,255))
        self.assertEqual(img.getpixel((6,2)),(0,255,0,255))
        with self.assertRaisesRegex(a.Failure,"decode_extent"):a.decode(r+g[:-1],7,3,10)
if __name__=="__main__":unittest.main()
