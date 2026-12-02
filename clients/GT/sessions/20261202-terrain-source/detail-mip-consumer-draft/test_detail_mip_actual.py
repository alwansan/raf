"""Source-free negative controls for private lower-mip admission and rollback."""
import tempfile
import unittest
from pathlib import Path
import copy
import struct
from detail_mip_actual import exact_chain, verify_private_chain, snapshot_proof, verify_restored, protected_file, verify_protected
import detail_mip_actual as a
import detail_mip_consumer as c
import detail_actual_adapter as actual
from detail_pixel_parity import source_input
from tools.gt_top_engine_mip_import import audit as base

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
    def chain(self):
        raw,x=c.rectangular_calibration()
        data=dict(m_Width=x['width'],m_Height=x['height'],m_MipCount=x['mips'],m_TextureFormat=12,
                  m_CompleteImageSize=len(raw),m_ImageCount=1,m_MipsStripped=0,m_TextureDimension=2,
                  m_LightmapFormat=0,m_ColorSpace=1,
                  m_TextureSettings=dict(m_FilterMode=2,m_Aniso=1,m_MipBias=-0.0,m_WrapU=0,m_WrapV=1,m_WrapW=2))
        data['image data']=raw
        record=actual.snap.snapshot(data)
        chain=actual.layout.observe(data,record,actual.mip_audit.mip.layout)
        src=source_input(data,record,chain,'StandaloneWindows64')
        enums=dict(usage={'Default':0},color={'Gamma':0,'Linear':1},srgb=1,dxt5nm=3)
        return data,record,src,enums
    def test_exact_chain_and_sampler(self):
        d,r,s,e=self.chain()
        raw,sp=exact_chain(d,r,s,'StandaloneWindows64',e)
        self.assertEqual(raw,d['image data'])
        self.assertEqual(sp['mip_bias_bits'],-2147483648)
        self.assertEqual(sp['wrap_w'],2)
    def test_chain_mutations(self):
        d,r,s,e=self.chain()
        for name,value in [('image data',d['image data'][:-1]+b'\x01'),('m_MipsStripped',1),('m_LightmapFormat',9)]:
            t=dict(d);t[name]=value
            with self.subTest(name=name),self.assertRaises((ValueError,base.Failure)):
                exact_chain(t,r,s,'StandaloneWindows64',e)
    def test_invalid_sampler(self):
        d,r,s,e=self.chain()
        d['m_TextureSettings']['m_Aniso']=17
        with self.assertRaises(ValueError):exact_chain(d,r,s,'StandaloneWindows64',e)
    def fixture_files(self):
        raw,x=c.rectangular_calibration()
        for k,b in [('raw',raw),('png',b'png fixture'),('meta',b'meta fixture')]:
            x[k+'_file']=k
            x[k+'_sha256']=base.digest(b)
            (self.root/k).write_bytes(b)
        return x
    def test_private_oracle_recomputed(self):
        x=self.fixture_files()
        verify_private_chain(self.root,x)
        x['levels'][1]['expected'][0]^=1
        with self.assertRaises(base.Failure):verify_private_chain(self.root,x)
    def test_private_png_drift(self):
        x=self.fixture_files();(self.root/'png').write_bytes(b'changed')
        with self.assertRaises(base.Failure):verify_private_chain(self.root,x)
    def test_native_snapshot(self):
        guid='a'*32;raw=b'asset fixture'
        m=('fileFormatVersion: 2\nguid: '+guid+'\nNativeFormatImporter:\n  mainObjectFileID: 2800000\n').encode()
        (self.root/'saved-detail_tex0.asset.bytes').write_bytes(raw)
        p=self.root/'saved-detail_tex0.meta.bytes';p.write_bytes(m)
        t=dict(label='detail_tex0',guid=guid,file_id=2800000,saved_asset_sha256=base.digest(raw),saved_meta_sha256=base.digest(m))
        self.assertTrue(all(snapshot_proof(self.root,t).values()))
        p.write_bytes(m.replace(b'NativeFormatImporter',b'TextureImporter'))
        result=snapshot_proof(self.root,t)
        self.assertFalse(result['saved_meta_snapshot_sha_match'])
        self.assertFalse(result['saved_native_meta_schema_match'])
    def test_restored_exact_pair(self):
        p=self.root/'Assets/GTSource/0/a.png';p.parent.mkdir(parents=True)
        p.write_bytes(b'png');p.with_name(p.name+'.meta').write_bytes(b'meta')
        x=dict(asset_path=p.relative_to(self.root).as_posix(),png_sha256=base.digest(b'png'),meta_sha256=base.digest(b'meta'))
        verify_restored(self.root,x)
        p.with_suffix('.asset').write_bytes(b'leftover')
        with self.assertRaises(base.Failure):verify_restored(self.root,x)
    def test_protected_file_population(self):
        pins={}
        for i in range(12):
            p=self.root/('file%d'%i);p.write_bytes(b'fixture')
            k,v=protected_file(self.root,p,100);pins[k]=v
        verify_protected(self.root,pins)
        (self.root/'file3').write_bytes(b'drift')
        with self.assertRaises(base.Failure):verify_protected(self.root,pins)
if __name__=='__main__':
    unittest.main()
