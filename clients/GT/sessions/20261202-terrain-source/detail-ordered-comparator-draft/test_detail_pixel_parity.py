"""Authored BC3 and metadata controls, no game resources."""
import struct
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from detail_pixel_parity import enum_contract,source_input,decode_top,route,expected_image,read_png,compare_images,importer_states
from hashlib import sha256

def enum_fixture():
    return dict(texture_usage_codes=[{'name':k,'code':v} for k,v in
        [('Default',0),('NormalmapDXT5nm',3),('NormalmapPlain',4),('NormalmapASTCnm',5),('Other',8)]],
        color_space_codes=[{'name':'Gamma','code':0},{'name':'Linear','code':1}],
        normal_usage_codes=[3,4,5],dxt5nm_usage=3,srgb_color_space=1,
        default_importer_type=0,normal_importer_type=1,format_bc1=10,format_bc3=12)

def block(rgb565,alpha):
    return bytes([alpha,alpha])+bytes(6)+struct.pack('<HHI',rgb565,rgb565,0)

def sample(usage=0,color=1):
    return dict(width=4,height=8,format=12,top=block(0xf800,64)+block(0x07e0,192),
                platform='StandaloneWindows64',usage=usage,color=color,mip_count=1,legacy_mipmap=False)

class Tests(unittest.TestCase):
    def setUp(self):self.e=enum_contract(enum_fixture())
    def test_fixed_orientation(self):
        im=decode_top(sample())
        self.assertEqual(im.size,(4,8))
        self.assertEqual(im.getpixel((0,0)),(0,255,0,192))
        self.assertEqual(im.getpixel((0,7)),(255,0,0,64))
    def test_exact_png(self):
        im=decode_top(sample())
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'fixture.png';im.save(p)
            self.assertEqual(compare_images(im,read_png(p)),('rgba8_equal',32,0,0))
    def test_flip_drift(self):
        im=decode_top(sample())
        self.assertEqual(compare_images(im,im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)),('rgba8_drift',32,32,32))
    def test_alpha_drift(self):
        im=decode_top(sample());other=im.copy();other.putalpha(255)
        self.assertEqual(compare_images(im,other),('rgba8_drift',32,0,32))
    def test_normal_unpack(self):
        before,after=expected_image(sample(3,0),self.e)
        self.assertEqual(after.getpixel((0,0))[0],before.getpixel((0,0))[3])
        self.assertEqual(after.getpixel((0,0))[3],before.getpixel((0,0))[0])
        self.assertNotEqual(compare_images(before,after)[0],'rgba8_equal')
    def test_other_usage_raw(self):
        self.assertEqual(route(sample(8,0),self.e),'raw_rgba')
    def test_unknown(self):
        self.assertEqual(route(sample(99,1),self.e),'source_usage_unproven')
        self.assertEqual(route(sample(0,99),self.e),'source_color_unproven')
    def test_unknown_platform(self):
        s=sample();s['platform']='XBox360'
        self.assertEqual(route(s,self.e),'source_platform_unproven')
        with self.assertRaises(ValueError):decode_top(s)
    def test_wrong_extent(self):
        s=sample();s['top']=s['top'][:-1]
        with self.assertRaises(ValueError):decode_top(s)
    def test_importer(self):
        meta={'TextureImporter':{'mipmaps':{'enableMipMap':0,'sRGBTexture':1},'textureType':0}}
        self.assertEqual(importer_states(sample(),meta,self.e),dict(mipmap_enabled='equal',srgb='equal',texture_type='equal'))
        self.assertEqual(importer_states(sample(3,0),meta,self.e),dict(mipmap_enabled='equal',srgb='drift',texture_type='drift'))
    def test_importer_unknown(self):
        self.assertEqual(importer_states(sample(),{},self.e),dict(mipmap_enabled='unproven',srgb='unproven',texture_type='unproven'))
    def test_public_enum_guard(self):
        q=enum_fixture();q['dxt5nm_usage']=9
        with self.assertRaises(ValueError):enum_contract(q)
    def test_private_top_capture(self):
        s=sample();raw=s['top'];lower=block(0,255)
        data={'image data':raw+lower,'m_LightmapFormat':0,'m_ColorSpace':1}
        fields={'m_Width':4,'m_Height':8,'m_TextureFormat':12,'m_MipCount':2}
        record=(len(raw+lower),sha256(raw+lower).digest(),fields)
        chain=('extent_equal','zero','bc3_color_srgb',((len(raw),sha256(raw).digest()),(len(lower),sha256(lower).digest())))
        self.assertEqual(source_input(data,record,chain,'StandaloneWindows64')['top'],raw)
        with self.assertRaises(ValueError):source_input({'image data':b'x'+(raw+lower)[1:]},record,chain,'StandaloneWindows64')
if __name__=='__main__':
    unittest.main()
