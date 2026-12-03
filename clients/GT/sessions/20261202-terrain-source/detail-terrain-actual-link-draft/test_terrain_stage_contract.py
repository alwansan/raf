import tempfile,unittest
from pathlib import Path
from terrain_stage_contract import exact_plan,non_detail,descriptor,valid_descriptor,write_private,verify_private

G='a'*32;H='b'*32
def yaml_fixture():
    return ('%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!156 &10\nTerrainData:\n'
      '  m_DetailDatabase:\n    m_DetailPrototypes:\n'
      '    - prototypeTexture: {fileID: 2800000, guid: '+G+', type: 3}\n'
      '      prototype: {fileID: 0}\n'
      '    m_PreloadTextureAtlasData:\n'
      '    - {fileID: 2800000, guid: '+G+', type: 3}\n'
      '  m_Other: {fileID: 7, guid: '+H+', type: 2}\n'
      '  m_Null: {fileID: 0}\n  m_Local: {fileID: 10}\n  m_Unresolved: {fileID: 11}\n').encode()
class Tests(unittest.TestCase):
    def test_exact_plan(self):
        a=b'abc3z3';self.assertTrue(exact_plan(a,b'abc2z2',(3,5)))
    def test_extra_byte_rejected(self):
        with self.assertRaises(ValueError):exact_plan(b'abc3',b'abd2',(3,))
    def test_offsets_rejected(self):
        for x in ((3,3),(4,),(-1,),(True,)):
            with self.assertRaises(ValueError):exact_plan(b'abc3',b'abc2',x)
    def test_dependency_partition(self):
        q,ext=non_detail(yaml_fixture(),{(G,2800000)})
        self.assertEqual(q['null'],2);self.assertEqual(q['local_known_anchor'],1)
        self.assertEqual(q['local_unresolved'],1);self.assertEqual(q['external_outside_scope'],1)
        self.assertEqual(ext,{H});self.assertEqual(sum(q.values()),5)
        q,ext=non_detail(yaml_fixture(),{(G,2800000),(H,7)})
        self.assertEqual(q['external_admitted'],1);self.assertFalse(ext)
    def test_multiple_documents_rejected(self):
        with self.assertRaises(ValueError):non_detail(yaml_fixture()+b'--- !u!156 &11\nTerrainData: {}\n',set())
    def test_duplicate_field_rejected(self):
        with self.assertRaises(ValueError):non_detail(yaml_fixture()+b'  m_Local: {fileID: 0}\n',set())
    def test_descriptor(self):
        self.assertTrue(valid_descriptor(descriptor('a.bytes',b'1')))
        for k in ('../a.bytes','a/b.bytes','x.json','A.bytes'):
            with self.assertRaises(ValueError):descriptor(k,b'1')
    def test_private_roundtrip_and_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'private';blobs={k:b'1' for k in ('a.bytes','b.bytes','c.bytes','p.bytes','m.bytes')}
            cfg={'terrains':[dict(before=descriptor('a.bytes',b'1'),after=descriptor('b.bytes',b'1'),meta=descriptor('c.bytes',b'1'))],
                 'textures':[dict(selected=False,png=descriptor('p.bytes',b'1'),meta=descriptor('m.bytes',b'1'))]}
            write_private(p,blobs,cfg);self.assertTrue(verify_private(p,cfg))
            with self.assertRaises(ValueError):write_private(p,blobs,cfg)
            (p/'a.bytes').write_bytes(b'2')
            with self.assertRaises(ValueError):verify_private(p,cfg)
    def test_duplicate_private_blob_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'a.bytes').write_bytes(b'1');a=descriptor('a.bytes',b'1')
            cfg={'terrains':[dict(before=a,after=a,meta=a)],'textures':[]}
            with self.assertRaises(ValueError):verify_private(p,cfg)
if __name__=='__main__':unittest.main()
