import tempfile
import unittest
from pathlib import Path
from scripts.gt_original_scene_frontier_unavailable import size_census, select_missing, LIMIT
G={"0"*32}

class Controls(unittest.TestCase):
    def scan(self,body,limit=32):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"scene.unity"
            p.write_bytes(b"--- !u!114 &1\n"+body+b"--- !u!1 &2\nGameObject:\n")
            h,r=size_census(p,{1},G,limit)
            self.assertEqual(h,{1:(114,False),2:(1,False)})
            return r[1]
    def test_available(self):
        self.assertEqual(self.scan(b"MonoBehaviour:\n"),dict(reason=3,body_bytes=15,line_count=1,max_line_bytes=15,long_lines=0))
    def test_empty(self):
        self.assertEqual(self.scan(b"")["reason"],0)
    def test_cumulative(self):
        r=self.scan(b"  x: 1234567890\n"*3)
        self.assertEqual((r["reason"],r["line_count"],r["long_lines"]),(1,3,0))
    def test_actual_long(self):
        r=self.scan(b"x"*(LIMIT+1)+b"\n")
        self.assertEqual((r["reason"],r["long_lines"],r["max_line_bytes"]),(2,1,LIMIT+2))
    def test_exact_bound(self):
        self.assertEqual(self.scan(b"x"*31+b"\n")["reason"],3)
    def test_duplicate_header(self):
        with self.assertRaises(ValueError): self.scan(b"--- !u!114 &1\n")
    def test_missing_endpoint(self):
        h={1:(1,False),2:(114,False),3:(4,False)}
        self.assertEqual(select_missing([(1,1,2),(1,1,3)],h,lambda _: {1:b"go",2:None,3:b"tr"}),2)
    def test_wrong_missing_owner(self):
        h={1:(1,False),2:(114,False)}
        with self.assertRaises(ValueError): select_missing([(1,1,2)],h,lambda _: {1:None,2:b"comp"})
    def test_multiple_missing(self):
        h={1:(1,False),2:(114,False),3:(4,False)}
        with self.assertRaises(ValueError): select_missing([(1,1,2),(1,1,3)],h,lambda _: {1:b"go",2:None,3:None})
if __name__=="__main__":unittest.main()
