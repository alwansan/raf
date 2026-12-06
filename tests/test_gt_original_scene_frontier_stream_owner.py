import io
import tempfile
import unittest
from pathlib import Path
import yaml
from scripts.gt_original_scene_frontier_stream_owner import Span,stream_owner,locate_span,owner_list
G={"0"*32}

class Controls(unittest.TestCase):
    def read(self,body,limit=4000000):
        prefix=b"private prefix\n";suffix=b"ignored suffix\n"
        stream=Span(io.BytesIO(prefix+body+suffix),len(prefix),len(body))
        return stream_owner(stream,"MonoBehaviour",limit)
    def test_canonical(self):
        body=b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n  data: [1, 2, 3]\n"
        v,q=self.read(body)
        self.assertEqual(v,42);self.assertEqual(q["bytes_consumed"],len(body));self.assertEqual(q["top_level_fields"],2)
    def test_nested_decoy(self):
        v,_=self.read(b"MonoBehaviour:\n  nested: {m_GameObject: {fileID: 99}}\n  m_GameObject: {fileID: -42}\n")
        self.assertEqual(v,-42)
    def test_large_stream(self):
        body=b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n  payload:\n"+b"  - 12345678901234567890\n"*370000
        self.assertGreater(len(body),8388608)
        v,q=self.read(body);self.assertEqual(v,42);self.assertEqual(q["bytes_consumed"],len(body))
    def test_bad_shapes(self):
        cases=[
            b"Wrong:\n  m_GameObject: {fileID: 42}\n",
            b"MonoBehaviour:\n  nested: {m_GameObject: {fileID: 42}}\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n  m_GameObject: {fileID: 43}\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n  x: 1\n  x: 2\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42, guid: abc}\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 0}\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: '42'}\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42, fileID: 42}\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n  x: &a [1]\n  y: *a\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n  x: !!str a\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\nOther: {}\n",
            b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n---\nOther: {}\n",
        ]
        for body in cases:
            with self.subTest(case=cases.index(body)):
                with self.assertRaises((ValueError,yaml.YAMLError,StopIteration)):self.read(body)
    def test_event_bound(self):
        with self.assertRaises(ValueError):self.read(b"MonoBehaviour: {m_GameObject: {fileID: 42}}\n",5)
    def test_depth_bound(self):
        with self.assertRaises(ValueError):self.read(b"MonoBehaviour:\n  m_GameObject: {fileID: 42}\n  x: "+b"["*50+b"0"+b"]"*50+b"\n")
    def test_span(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"scene.unity";body=b"MonoBehaviour: {m_GameObject: {fileID: 2}}\n";head=b"--- !u!114 &1\n"
            p.write_bytes(head+body+b"--- !u!1 &2\nGameObject: {}\n")
            h,(start,n,q)=locate_span(p,1,G)
            self.assertEqual(h,{1:(114,False),2:(1,False)})
            self.assertEqual((start,n,q["line_count"],q["long_lines"]),(len(head),len(body),1,0))
    def test_owner(self):
        go=lambda ids:("GameObject:\n  m_Component:\n"+"".join("  - component: {fileID: %d}\n"%i for i in ids)).encode()
        self.assertEqual(owner_list(go([3,4]),3),(True,2))
        self.assertEqual(owner_list(go([3,4]),5),(False,2))
        with self.assertRaises(ValueError):owner_list(go([3,3]),3)
if __name__=="__main__":unittest.main()
