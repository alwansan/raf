import unittest
from scripts.gt_nonfft_dxbc_cb_extent import declarations_words,extent_category

def shader(*words):return [0x50050,2+len(words),*words]
def decl(slot,n,dynamic=False):return [(4<<24)|89|(0x800 if dynamic else 0),0x208002,slot,n]
class Controls(unittest.TestCase):
    def test_two_declarations_and_access_patterns(self):
        self.assertEqual(declarations_words(shader(*decl(0,4),*decl(2,12,True))),{0:(4,False),2:(12,True)})
    def test_custom_data_skipped(self):
        self.assertEqual(declarations_words(shader(53,6,*decl(1,2),*decl(0,3))),{0:(3,False)})
    def test_zero_unknown(self):
        self.assertEqual(declarations_words(shader(*decl(0,0))),{0:(0,False)})
        self.assertEqual(extent_category(0,0,0),0)
    def test_duplicate(self):
        with self.assertRaises(ValueError):declarations_words(shader(*decl(0,3),*decl(0,4)))
    def test_relative_operand_rejected(self):
        d=decl(1,2);d[1]|=2<<22
        with self.assertRaises(ValueError):declarations_words(shader(*d))
    def test_extended_decl_rejected(self):
        d=decl(1,2);d[0]|=1<<31
        with self.assertRaises(ValueError):declarations_words(shader(*d))
    def test_truncated(self):
        with self.assertRaises(ValueError):declarations_words(shader(*decl(0,4)[:3]))
    def test_bad_custom_length(self):
        with self.assertRaises(ValueError):declarations_words(shader(53,1))
    def test_non_compute_rejected(self):
        s=shader(*decl(0,2));s[0]=0x50
        with self.assertRaises(ValueError):declarations_words(s)
    def test_extent_partition(self):
        self.assertEqual([extent_category(*x) for x in [(0,0,0),(4,None,64),(4,64,64),(4,16,32),(4,80,80),(4,64,32)]],list(range(6)))
