import unittest
from scripts.gt_compute_resource_join import query, FFT, PINS

class QueryTests(unittest.TestCase):
    def setUp(self):
        self.target=next(k for k in PINS if k!=FFT)
        self.mapping={0:"globalgamemanagers",1:FFT[0],2:self.target[0]}
    def row(self,key,f,p):
        return ((key,{"m_FileID":f,"m_PathID":p}),self.mapping)
    def test_unique(self):
        r=query([self.row("a",1,FFT[1]),self.row("b",2,self.target[1])])
        self.assertEqual(r[0],{"key":"a","category":"fft","target":0})
        self.assertEqual(r[1]["category"],"nonfft")
        self.assertGreater(r[1]["target"],0)
    def test_duplicate_even_same_pointer(self):
        r=query([self.row("a",1,FFT[1]),self.row("a",1,FFT[1])])
        self.assertEqual(r,[{"key":"a","category":"duplicate","target":-1}])
    def test_duplicate_other_pointer(self):
        r=query([self.row("a",1,FFT[1]),self.row("a",0,0)])
        self.assertEqual(r[0]["category"],"duplicate")
    def test_ordinal_keys(self):
        self.assertEqual(len(query([self.row("a",1,FFT[1]),self.row("A",1,FFT[1])])),2)
    def test_null_unadmitted(self):
        r=query([self.row("a",0,0),self.row("b",99,FFT[1])])
        self.assertEqual([x["category"] for x in r],["null","unadmitted_slot"])
        self.assertTrue(all(x["target"]==-1 for x in r))
    def test_invalid_rejected(self):
        with self.assertRaises(ValueError):
            query([(("a",{}),self.mapping)])
