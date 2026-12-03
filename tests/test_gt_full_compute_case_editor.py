import unittest
from scripts.gt_full_compute_case_editor import case_rows

class Controls(unittest.TestCase):
    def fixture(self,*extra):
        names={1:"folder/a"}
        paths={1:"Other/Resources/Folder/A.asset"}
        src="Assets/"+paths[1]
        b=({p:(1,"x") for p in (src,src+".meta",*extra)},set())
        return names,paths,b
    def test_case_only(self):
        n,p,b=self.fixture()
        self.assertEqual(case_rows(n,p,b),[(1,"folder/a","Folder/A","Assets/Other/Resources/Folder/A.asset")])
    def test_exact_is_not_case_only(self):
        n,p,b=self.fixture()
        with self.assertRaises(ValueError):case_rows({1:"Folder/A"},p,b)
    def test_cross_type_collision(self):
        n,p,b=self.fixture("Assets/Resources/folder/a.png")
        with self.assertRaises(ValueError):case_rows(n,p,b)
    def test_missing_meta(self):
        n,p,b=self.fixture()
        del b[0]["Assets/"+p[1]+".meta"]
        with self.assertRaises(ValueError):case_rows(n,p,b)
    def test_casefold_nonascii_rejected(self):
        n,p,b=self.fixture()
        p={1:"Resources/\u017f.asset"};n={1:"s"}
        b=({"Assets/"+p[1]:(1,"x"),"Assets/"+p[1]+".meta":(1,"x")},set())
        with self.assertRaises(ValueError):case_rows(n,p,b)
    def test_nested_resources_rejected(self):
        p={1:"Resources/Resources/A.asset"};n={1:"a"}
        b=({"Assets/"+p[1]:(1,"x"),"Assets/"+p[1]+".meta":(1,"x")},set())
        with self.assertRaises(ValueError):case_rows(n,p,b)
