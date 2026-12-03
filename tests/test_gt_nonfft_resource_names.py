import unittest
from collections import Counter
from scripts.gt_nonfft_resource_names import classify_name,typed_names,hlsl_tokens,compare

class Controls(unittest.TestCase):
    def test_categories(self):
        cases=[("x.y",0,0,0,0),("foo",0,0,0,1),("foo",0,0,1,2),("foo",1,0,1,3),
               ("foo",0,1,1,4),("foo",1,1,0,5),("foo",1,1,1,6),("foo",2,1,1,7)]
        for n,a,b,c,expected in cases:
            self.assertEqual(classify_name(n,Counter({n:a}),Counter({n:b}),Counter({n:c})),expected)
    def test_no_substring_comment_or_string(self):
        h=hlsl_tokens('foo2; // foo\n/*foo*/ "foo"; foobar;')
        self.assertEqual(h["foo"],0)
    def test_exact_case(self):
        self.assertEqual(classify_name("Foo",Counter({"foo":1}),Counter({"foo":1}),Counter({"foo":1})),1)
    def test_malformed_fields_distinct_from_empty(self):
        k={"variantMap":[[[],{"cbs":[],"inBuffers":[{"name":"ok"}],"textures":[{"wrong":"x"}],"outBuffers":None}]]}
        self.assertEqual(typed_names(k),[[],["ok"],None,None,None])
    def test_per_field_partition(self):
        k={"variantMap":[[[],{"cbs":[{"name":"X"}],"textures":[{"name":"Y"}],"outBuffers":[]}]]}
        d={"ubos":[{"name":"X"}]};r={"ubos":[{"name":"X"}]}
        s,c=compare(k,d,r,"float X;")
        self.assertEqual(s,[1,0,1,1,0])
        self.assertEqual(c[0][6],1);self.assertEqual(c[2][1],1)
        self.assertEqual(sum(map(sum,c)),2)
    def test_duplicate_source_occurrences_not_deduped(self):
        k={"variantMap":[[[],{"textures":[{"name":"T"},{"name":"T"}]}]]}
        s,c=compare(k,{},{},"T")
        self.assertEqual(c[2][2],2)
