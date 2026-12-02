import unittest
from detail_outside_census import census

G='a'*32
H='b'*32

def ptr(g=G):
    return '{fileID: 2800000, guid: '+g+', type: 3}'

def raw(extra='', target=G):
    return ('%YAML 1.1\n--- !u!156 &1\nTerrainData:\n  m_DetailDatabase:\n    m_DetailPrototypes:\n    - prototypeTexture: '+ptr(target)+'\n'+extra).encode()

def offset(b):
    return (b.index(b'type: 3')+6,)

class Tests(unittest.TestCase):
    def test_paired(self):
        b=raw('  m_Other: '+ptr()+'\n')
        q=census(b,{G},offset(b),1)
        self.assertEqual(q['same_document_target_pairs'],1)
        self.assertEqual(q['outside_categories']['terrain_root_field'],1)
        self.assertEqual(q['documents_with_equal_nonempty_target_multisets'],1)
        self.assertNotIn(G,str(q));self.assertNotIn('m_Other',str(q))
        self.assertFalse(q['patch_applied'])
    def test_other_row(self):
        b=raw('      another: '+ptr()+'\n')
        self.assertEqual(census(b,{G},offset(b),1)['outside_categories']['prototype_other_field'],1)
    def test_different_target(self):
        b=raw('  m_Other: '+ptr(H)+'\n')
        q=census(b,{G,H},offset(b),1)
        self.assertEqual((q['unmatched_selected'],q['unmatched_outside']),(1,1))
    def test_same_counts_different_documents(self):
        b=raw()+('--- !u!156 &2\nTerrainData:\n  m_Other: '+ptr()+'\n').encode()
        self.assertEqual(census(b,{G},offset(b),1)['same_document_target_pairs'],0)
    def test_offset_mismatch(self):
        b=raw('  m_Other: '+ptr()+'\n')
        with self.assertRaises(ValueError):census(b,{G},(b.rindex(b'type: 3')+6,),1)
    def test_wrong_count(self):
        b=raw('  m_Other: '+ptr()+'\n')
        with self.assertRaises(ValueError):census(b,{G},offset(b),0)
    def test_noncanonical(self):
        b=raw('  m_Other: '+ptr().replace('type: 3','type: 2')+'\n')
        with self.assertRaises(ValueError):census(b,{G},offset(b),1)
    def test_duplicate_key(self):
        b=raw('  m_Other: '+ptr()+'\n  m_Other: '+ptr()+'\n')
        with self.assertRaises(ValueError):census(b,{G},offset(b),2)
    def test_utf8_bom_crlf(self):
        b=b'\xef\xbb\xbf'+raw('  label: caf\u00e9\n  m_Other: '+ptr()+'\n').replace(b'\n',b'\r\n')
        self.assertEqual(census(b,{G},offset(b),1)['same_document_target_pairs'],1)

if __name__=='__main__': unittest.main()
