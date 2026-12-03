import unittest
from scripts.gt_compute_resource_layout import portable, resource_keys, classify, table_candidates, KINDS, FFT, PINS

class LayoutTests(unittest.TestCase):
    def test_portable(self):
        self.assertTrue(portable("Path/Compute 01"))
        for s in ("","../a","a//b","COM1","a/NUL.txt","a.","a\\b","a:b","é","a/ b"):
            self.assertFalse(portable(s))
    def test_resource_path(self):
        self.assertEqual(resource_keys("Foo/Resources/Folder/Name.asset"),["Folder/Name"])
        self.assertEqual(resource_keys("Foo/resources/Name.asset"),[])
        self.assertEqual(resource_keys("Resources/Name.asset.meta"),[])
    def test_nested_resources(self):
        self.assertEqual(resource_keys("Resources/a/Resources/b.asset"),["a/Resources/b","b"])
    def test_exact(self):
        self.assertEqual(classify("A/B","Resources/A/B.asset",{"a/b":[("Resources/A/B.asset","A/B",False)]}),KINDS[3])
    def test_case(self):
        self.assertEqual(classify("A/B","Resources/a/b.asset",{"a/b":[("Resources/a/b.asset","a/b",False)]}),KINDS[4])
    def test_conflict(self):
        self.assertEqual(classify("A","x.asset",{"a":[("Resources/A.png","A",False)]}),KINDS[2])
    def test_ambiguous(self):
        self.assertEqual(classify("A","x.asset",{"a":[("x.asset","A",False),("y.asset","a",False)]}),KINDS[1])
        self.assertEqual(classify("A","x.asset",{"a":[("x.asset","A",True)]}),KINDS[1])
    def test_absent_and_unsafe(self):
        self.assertEqual(classify("A","x.asset",{}),KINDS[5])
        self.assertEqual(classify("../A","x.asset",{}),KINDS[0])
    def test_duplicate_reject(self):
        t=next(k for k in PINS if k!=FFT)
        mapping={0:t[0]}
        row=lambda n: ((n,{"m_FileID":0,"m_PathID":t[1]}),mapping)
        self.assertEqual(table_candidates([row("a"),row("a")]),({},1))
        self.assertEqual(table_candidates([row("a"),row("A")]),({},2))
        self.assertEqual(table_candidates([row("a")]),({t:"a"},0))
