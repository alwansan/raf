import json
import unittest
from collections import Counter
from tools.gt_terrain_texture_stream import audit as a

NAME="sharedassets1.assets.resS"
M={NAME:(100,"plain")}
def tree(path=NAME,offset=10,size=20,inline=b""):
    return {"image data":inline,"m_StreamData":{"path":path,"offset":offset,"size":size}}

class Controls(unittest.TestCase):
    def test_plan(self):
        rows,_=a.plan()
        self.assertEqual(sum(p["bytes"] for p in rows.values()),150866500)
    def test_valid_and_archive(self):
        self.assertEqual(a.descriptor(tree(),M),("stream_extent_within_manifest_not_staged",NAME))
        self.assertEqual(a.descriptor(tree("archive:/synthetic/"+NAME),M),("stream_extent_within_manifest_not_staged",NAME))
    def test_inline_and_empty(self):
        self.assertEqual(a.descriptor(tree(inline=b"abc"),M),("inline_nonempty",None))
        self.assertEqual(a.descriptor(tree("",0,0),M),("empty_inline_and_stream",None))
        self.assertEqual(a.descriptor({"m_StreamData":{}},M),("inline_field_absent",None))
    def test_bad_extent_and_bool(self):
        self.assertEqual(a.descriptor(tree(offset=True),M)[0],"stream_field_type_unknown")
        self.assertEqual(a.descriptor(tree(offset=90),M)[0],"stream_extent_outside_manifest")
        self.assertEqual(a.descriptor(tree(size=a.MAX_TEXTURE_BYTES+1),M)[0],"stream_extent_or_path_invalid")
    def test_safe_path(self):
        for p in ("../"+NAME,"archive:/../"+NAME,"private/path/"+NAME,"archive:/secret\n/"+NAME):
            s,n=a.descriptor(tree(p),M)
            self.assertIsNone(n)
            self.assertNotIn("secret",s)
        self.assertEqual(a.descriptor(tree("private.resS"),M),("stream_provider_outside_fixed_scope",None))
        self.assertEqual(a.descriptor(tree("sharedassets0.assets.resS"),M),("stream_provider_manifest_missing",None))
    def test_partition_not_causal_proof(self):
        s=Counter({"stream_extent_within_manifest_not_staged":19})
        r=a.summarize(s,Counter({"stream_extent_within_manifest_not_staged":26}),{NAME:19},19)
        self.assertEqual(r["status"],a.PASS)
        self.assertFalse(r["missing_export_cause_proven"])
        self.assertFalse(r["stream_payload_read"])
        with self.assertRaises(Exception): a.summarize(s,Counter({"inline_nonempty":25}),{NAME:19},19)
    def test_partial_decode(self):
        r=a.summarize(Counter({"strict_reader_unresolved":19}),Counter({"strict_reader_unresolved":26}),{},0)
        self.assertNotEqual(r["status"],a.PASS)
        self.assertNotIn("path_id",json.dumps(r))
