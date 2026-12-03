import unittest
from scripts.gt_nonfft_dxbc_descriptors import compare

class Controls(unittest.TestCase):
    def test_unique_exact(self):
        a,b=compare([[2],[],[2],[],[]],[(0,0,2,1),(2,0,2,1)])
        self.assertEqual(a[0], [1,0,0,0,0]);self.assertEqual(a[2],[1,0,0,0,0])
        self.assertEqual(b[0],[1,0,0,0]);self.assertEqual(b[2],[1,0,0,0])
    def test_same_index_wrong_class(self):
        a,b=compare([[2],[],[],[],[]],[(3,0,2,1)])
        self.assertEqual(a[0],[0,0,1,0,0]);self.assertEqual(b[3],[0,0,1,0])
    def test_duplicate_original(self):
        a,b=compare([[2,2],[],[],[],[]],[(0,0,2,1)])
        self.assertEqual(a[0],[0,2,0,0,0]);self.assertEqual(b[0],[0,1,0,0])
    def test_duplicate_declarations(self):
        a,b=compare([[2],[],[],[],[]],[(0,0,2,1),(0,0,2,1)])
        self.assertEqual(a[0],[0,1,0,0,0]);self.assertEqual(b[0],[0,2,0,0])
    def test_array_and_space(self):
        a,b=compare([[2,3],[],[],[],[]],[(0,0,2,3),(0,1,3,1)])
        self.assertEqual(a[0],[0,1,0,1,0]);self.assertEqual(b[0],[0,0,0,2])
    def test_failed_scan(self):
        a,b=compare([[2],[],[],[],[]],None)
        self.assertEqual(a[0],[0,0,0,0,1]);self.assertEqual(sum(map(sum,b)),0)
