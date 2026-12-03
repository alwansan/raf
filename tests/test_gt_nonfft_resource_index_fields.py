import unittest
from unittest.mock import patch
from scripts.gt_nonfft_resource_index_fields import category,shapes,rdef_category,FIELDS,KEYS

class Controls(unittest.TestCase):
    def test_absent(self):
        self.assertEqual(category({},"index"),0)
    def test_integer_and_sentinel(self):
        self.assertEqual([category({"index":x},"index") for x in (0,65535,-1,-2,65536)],[1,1,2,4,4])
    def test_bool_not_int(self):
        self.assertEqual([category({"index":x},"index") for x in (True,None,"3",3.0)],[3]*4)
    def test_duplicate_rows_preserved(self):
        s,r,c=shapes({"textures":[{"name":"x","index":1},{"name":"x","index":1}]})
        i=FIELDS.index("textures")
        self.assertEqual((s[i],r[i],c[i][KEYS.index("index")]),(1,2,[0,2,0,0,0]))
    def test_empty_and_malformed(self):
        s,r,c=shapes({"textures":[],"cbs":[{"name":None}],"inBuffers":None})
        self.assertEqual(s,[0,0,1,0,0])
        self.assertEqual(r,[0]*5)
    def test_rdef_presence_only(self):
        with patch("scripts.gt_nonfft_resource_index_fields.inspect") as m:
            for n in (0,1,2,4):
                m.return_value={"container":"DXBC","executable_shader_chunk":True,"chunk_tags":{"RDEF":n}}
                self.assertEqual(rdef_category(b"x"),min(n,2))
            m.return_value={"container":"DXIL","executable_shader_chunk":True,"chunk_tags":{}}
            with self.assertRaises(ValueError):
                rdef_category(b"x")
