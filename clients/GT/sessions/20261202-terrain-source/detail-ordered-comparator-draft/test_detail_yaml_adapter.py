"""Authored fixture files using the real reviewed YAML and trace helpers."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from detail_yaml_adapter import audit, strict_meta

A = ('fixture_terrain', 1)
E = ('fixture_terrain', 2)
T = ('fixture_texture', 3)
U = ('fixture_texture', 4)
G, H, I = 'a'*32, 'b'*32, 'c'*32
J = 'd'*32
P, Q = (G, 15600000, 2), (G, 15600001, 2)
X, Y = (G, 2800000, 2), (H, 2800000, 3)


def row(key, cid, ptr):
    return {'class_id':cid,'source':dict(zip(('owner','path_id'),key)),
            'export':dict(zip(('guid','file_id','type'),ptr))}


def entry(target, value):
    d = {k:value for k in ('holeTestRadius','maxHeight','maxWidth','minHeight','minWidth','noiseSpread')}
    d.update({k:0 for k in ('noiseSeed','renderMode','useInstancing','usePrototypeMesh')})
    d.update({k:{c:value for c in ('a','b','g','r')} for k in ('dryColor','healthyColor')})
    d.update(prototype=None,prototypeTexture=target)
    return d


def serialized(d, ref, zero='-0'):
    lines = []
    for k, v in d.items():
        if k=='prototype': v='{fileID: 0}'
        elif k=='prototypeTexture': v=ref
        elif isinstance(v, dict):
            v='{'+', '.join(c+': '+(zero if w==0 else str(w)) for c,w in v.items())+'}'
        elif isinstance(v,float): v=zero if v==0 else str(v)
        lines.append(('    - ' if not lines else '      ')+k+': '+str(v))
    return '\n'.join(lines)


class RealHelperFixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project=Path(self.tmp.name)
        self.assets=self.project/'Assets'
        self.assets.mkdir()
        self.terrain=self.assets/'terrain.asset'
        self.png=self.assets/'texture.png'
        self.source=[(A,[entry(T,-0.0),entry(U,0.5)]),(E,[])]
        self.targets={T:(1,{'m_TextureFormat':12,'m_LightmapFormat':0,'m_ColorSpace':1}),U:(1,{})}
        self.tr,self.w,self.b=[dict(schema_version=1,export_instance=J,objects=[]) for _ in range(3)]
        self.tr.update(objects=[row(A,156,P),row(E,156,Q)],nonexportable_terrain_data_objects_skipped=0)
        self.w['objects']=[row(('fixture_material',9),21,(I,2100000,2))]
        self.b.update(objects=[row(T,28,X),row(U,28,Y)],nonexportable_texture_objects_skipped=0)
        self.native='--- !u!28 &2800000\nTexture2D:\n  m_Width: 1\n'
        self.first=serialized(self.source[0][1][0],'{fileID: 2800000}')
        self.second=serialized(self.source[0][1][1],'{fileID: 2800000, guid: '+H+', type: 3}')
        self.write_terrain()
        self.png.write_bytes(b'\x89PNG\r\n\x1a\nfixture')
        self.meta(self.terrain,G,'NativeFormatImporter')
        self.meta(self.png,H,'TextureImporter')
    def meta(self,p,g,kind,extra=''):
        Path(str(p)+'.meta').write_text('fileFormatVersion: 2\nguid: '+g+'\n'+kind+': {}\n'+extra)
    def write_terrain(self):
        self.terrain.write_text('%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'
            '--- !u!156 &15600000\nTerrainData:\n  m_DetailDatabase:\n    m_DetailPrototypes:\n'
            +self.first+'\n'+self.second+'\n'
            +'--- !u!156 &15600001\nTerrainData:\n  m_DetailDatabase:\n    m_DetailPrototypes: []\n'
            +self.native)
    def run_audit(self):
        return audit(self.source,self.targets,self.tr,self.w,self.b,self.project)
    def partial(self):
        self.assertNotEqual(self.run_audit()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_exact(self):
        q=self.run_audit()
        self.assertEqual(q['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL',q)
        self.assertEqual(q['ordered_comparison']['counts']['float32_equal'],28)
        self.assertEqual(q['routes']['output_states'],{'native_texture_document':1,'png_texture_importer':1})
        self.assertFalse(q['actual_export'])
        self.assertFalse(q['detail_payload_verified'])
    def test_order(self):
        self.first,self.second=self.second,self.first
        self.write_terrain();self.partial()
    def test_signed_zero(self):
        self.first=self.first.replace('-0','0')
        self.write_terrain();self.partial()
    def test_missing_empty(self):
        s=self.terrain.read_text()
        self.terrain.write_text(s[:s.index('--- !u!156 &15600001')]+self.native)
        self.partial()
    def test_duplicate_yaml_field(self):
        self.first+='\n      maxWidth: 0.0'
        self.write_terrain();self.partial()
    def test_duplicate_meta_field(self):
        self.meta(self.png,H,'TextureImporter','TextureImporter: {}\n')
        self.partial()
    def test_conflicting_importer(self):
        self.meta(self.png,H,'TextureImporter','NativeFormatImporter: {}\n')
        self.partial()
    def test_wrong_native_class(self):
        self.native=self.native.replace('!u!28','!u!187').replace('Texture2D:','Texture2DArray:')
        self.write_terrain();self.partial()
    def test_wrong_fileid(self):
        self.second=self.second.replace('2800000','2800001')
        self.write_terrain();self.partial()
    def test_same_file_external_rejected(self):
        self.first=self.first.replace('prototypeTexture: {fileID: 2800000}',
            'prototypeTexture: {fileID: 2800000, guid: '+G+', type: 2}')
        self.write_terrain();self.partial()
    def test_bad_png(self):
        self.png.write_bytes(b'wrong')
        self.partial()
    def test_missing_trace(self):
        self.b['objects'].pop()
        q=self.run_audit()
        self.assertEqual(q['routes']['output_states']['missing_trace'],1)
        self.assertEqual(q['status'],'PARTIAL_NORMALIZED_FIXTURE')
    def test_different_instance(self):
        self.b['export_instance']='e'*32
        self.assertEqual(self.run_audit()['status'],'REJECTED_SCOPED_FIXTURE_CONTRACT')
    def test_non_integer(self):
        self.first=self.first.replace('noiseSeed: 0','noiseSeed: 0.0')
        self.write_terrain();self.partial()
    def test_quoted_float(self):
        self.first=self.first.replace('maxWidth: -0','maxWidth: "-0"')
        self.write_terrain();self.partial()
    def test_bad_null(self):
        self.first=self.first.replace('prototype: {fileID: 0}','prototype: {fileID: 0, guid: '+G+', type: 2}')
        self.write_terrain();self.partial()
    def test_meta_duplicate_guid(self):
        self.meta(self.png,H,'TextureImporter','guid: '+H+'\n')
        self.partial()
    def test_no_private_report(self):
        self.first+=' \n      private_marker: "/private/path"'
        self.write_terrain()
        q=json.dumps(self.run_audit())
        for s in ('fixture_terrain','private_marker','/private/path',G,H):
            self.assertNotIn(s,q)


if __name__=='__main__':
    unittest.main()
