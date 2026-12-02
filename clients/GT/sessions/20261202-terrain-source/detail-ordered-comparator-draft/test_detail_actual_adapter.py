"""Source-free controls of private source normalization; no original reads."""
import copy
import unittest
from detail_actual_adapter import normalize, detail
from detail_ordered_comparator import entry

OWNER='fixture_owner'
OTHER='fixture_provider'
def sample():
    row={k:1.0 for k in detail.FLOATS}
    row.update({k:0 for k in detail.INTS})
    row.update({k:{c:-0.0 for c in detail.COMPONENTS} for k in detail.COLORS})
    row['prototype']={'m_FileID':0,'m_PathID':0}
    row['prototypeTexture']={'m_FileID':0,'m_PathID':5}
    return row
def observe(row,target=(OWNER,5),state='local_candidate'):
    def resolve(x,k):
        return ('exact_null',None) if k=='prototype' else (state,target)
    return detail.observe_entry(row,resolve,{OWNER:{},OTHER:{}},OWNER)
class Tests(unittest.TestCase):
    def test_local(self):
        row=sample()
        n=normalize(row,observe(row),OWNER)
        self.assertEqual(n['prototypeTexture'],(OWNER,5))
        self.assertEqual(entry(n)[0][0],b'\x00\x00\x00\x80')
        self.assertIsNone(n['prototype'])
    def test_external(self):
        row=sample();row['prototypeTexture']['m_FileID']=1
        self.assertEqual(normalize(row,observe(row,(OTHER,5),'external_candidate'),OWNER)['prototypeTexture'],(OTHER,5))
    def test_bad_float(self):
        row=sample();row['maxHeight']=True
        with self.assertRaises(ValueError): normalize(row,observe(row),OWNER)
    def test_extra_key(self):
        row=sample();row['unknown']=1
        with self.assertRaises(ValueError): normalize(row,observe(row),OWNER)
    def test_bad_null(self):
        row=sample();row['prototype']['m_PathID']=9
        with self.assertRaises(ValueError): normalize(row,observe(row),OWNER)
    def test_wrong_path_id(self):
        row=sample()
        with self.assertRaises(ValueError): observe(row,(OWNER,8))
    def test_bad_external_owner(self):
        row=sample();row['prototypeTexture']['m_FileID']=1
        with self.assertRaises(ValueError): normalize(row,observe(row,(OWNER,5),'external_candidate'),OWNER)
    def test_unproven(self):
        row=sample();row['prototypeTexture']['m_FileID']=1
        with self.assertRaises(ValueError): normalize(row,observe(row,None,'external_slot_unknown'),OWNER)
if __name__=='__main__':
    unittest.main()
