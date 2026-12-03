import unittest
from detail_preload_order import read_list,compare_cohort
from detail_pointer_transaction import plan_cohort
from detail_ordered_comparator import COLORS,CHANNELS,FLOATS,INTS,documents

A=('fixture_owner',1); T=('fixture_texture',2); U=('fixture_texture',3)
G='a1'*16;H='b2'*16;K='c3'*16
TERRAIN={A:(K,1,2)}
TEXTURES={T:(G,2800000,3),U:(H,2800000,3)}
def row(t):
    d={k:0.5 for k in FLOATS};d.update({k:0 for k in INTS})
    d.update({k:{c:0.5 for c in CHANNELS} for k in COLORS})
    d.update(prototype=None,prototypeTexture=t);return d
def ptr(t):
    return '{fileID: 2800000, guid: '+TEXTURES[t][0]+', type: 3}'
def fixture(preload=(T,U), extra='', crlf=False):
    rows=[row(T),row(U)]
    s='%YAML 1.1\n--- !u!156 &1\nTerrainData:\n  m_DetailDatabase:\n    m_DetailPrototypes:\n'
    for t in (T,U):
        s+='    - serializedVersion: 2\n'
        for k in COLORS:s+='      '+k+': {a: 0.5, b: 0.5, g: 0.5, r: 0.5}\n'
        for k in FLOATS:s+='      '+k+': 0.5\n'
        for k in INTS:s+='      '+k+': 0\n'
        s+='      prototype: {fileID: 0}\n      prototypeTexture: '+ptr(t)+'\n'
    s+='    m_PreloadTextureAtlasData:'+('\n' if preload else ' []\n')
    for t in preload:s+='    - '+ptr(t)+'\n'
    s+=extra
    raw=s.encode()
    if crlf:raw=b'\xef\xbb\xbf'+raw.replace(b'\n',b'\r\n')
    docs=[(A,rows)];files={'private':(raw,{A})}
    plans,_,_=plan_cohort(files,docs,TERRAIN,TEXTURES,{T})
    return files,plans,documents(docs)[0]
class Controls(unittest.TestCase):
    def run_case(self,preload=(T,U),source=(T,U),extra='',crlf=False):
        files,plans,docs=fixture(preload,extra,crlf)
        p,q=compare_cohort(files,plans,{A:source},docs,TERRAIN,TEXTURES,{T})
        return p['private'],q
    def test_two_tokens_only(self):
        p,q=self.run_case()
        self.assertEqual(q['exact_type_tokens'],2)
        self.assertEqual(sum(a!=b for a,b in zip(p['before'],p['after'])),2)
        self.assertEqual(q['selected_preload_links'],1);self.assertEqual(q['selected_prototype_links'],1)
        self.assertTrue(q['byte_exact_inverse']);self.assertFalse(q['patch_applied_to_disk'])
        self.assertNotIn(G,str(q));self.assertNotIn('private',str(q))
    def test_same_multiset_wrong_source_order(self):
        with self.assertRaisesRegex(ValueError,'^preload_order_contract_rejected$'):
            self.run_case(source=(U,T))
    def test_source_export_same_but_different_prototype_order(self):
        _,q=self.run_case(preload=(U,T),source=(U,T))
        self.assertEqual(q['preload_equals_full_prototype_order_documents'],0)
    def test_extra_unjoined_outside_reference(self):
        with self.assertRaises(ValueError):
            self.run_case(extra='    m_Other: '+ptr(T)+'\n')
    def test_repeated_preload_reference(self):
        p,q=self.run_case(preload=(T,T,U),source=(T,T,U))
        self.assertEqual(q['exact_type_tokens'],3)
    def test_empty_preload(self):
        _,q=self.run_case(preload=(),source=())
        self.assertEqual(q['selected_preload_links'],0)
    def test_bom_crlf(self):
        _,q=self.run_case(crlf=True)
        self.assertEqual(q['exact_type_tokens'],2)
    def test_unknown_source_target(self):
        with self.assertRaises(ValueError):self.run_case(source=(T,('unknown',42)))
    def test_missing_field(self):
        f,p,d=fixture()
        raw=p['private']['before'].replace(b'm_PreloadTextureAtlasData',b'm_UnknownList')
        with self.assertRaises((KeyError,ValueError)):read_list(raw,TERRAIN,TEXTURES,{T})
    def test_plan_bytes_drift(self):
        f,p,d=fixture();f['private']=(b'bad',{A})
        with self.assertRaises(ValueError):compare_cohort(f,p,{A:(T,U)},d,TERRAIN,TEXTURES,{T})
    def test_member_identity(self):
        f,p,d=fixture();f['private']=(f['private'][0],{('other',1)})
        with self.assertRaises(ValueError):compare_cohort(f,p,{A:(T,U)},d,TERRAIN,TEXTURES,{T})
if __name__=='__main__':unittest.main()
