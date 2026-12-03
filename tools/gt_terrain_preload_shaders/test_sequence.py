import unittest
from types import SimpleNamespace
from tools.gt_terrain_preload_shaders import sequence as s

def fixture():
    docs={};keys=[(s.PROVIDER,i) for i in range(10,20)]
    for j in range(33):
        owner=s.PROVIDER if j<2 else "synthetic"+str(j)+".assets"
        arr=[("engine_builtin_extra",None,1,7,None,None,None,None,None)]
        for k in keys:
            if j<2:arr.append(("local_shader_header",k,0,k[1],None,None,None,None,None))
            else:arr.append(("other_external",k,2,k[1],s.PROVIDER,"exact_bare_filename",(("int",0),bytes(16)),"integer","zero16"))
        docs[(owner,j)]=arr
    return docs,{k:True for k in keys}

class Controls(unittest.TestCase):
    def test_equal_sequence(self):
        docs,headers=fixture();q=s.summarize(docs,headers)
        self.assertEqual(q["sequence_comparison_counts"],{"ordered_equal_local_anchor":33})
        self.assertEqual(q["ordinal_matches_to_local_anchor"],330)
        self.assertEqual(q["distinct_owner_external_slots"],31)
        self.assertFalse(q["external_candidate_provider_identity_proven"])
    def test_reordered_external(self):
        d,h=fixture();a=d[("synthetic2.assets",2)];a[1],a[2]=a[2],a[1]
        q=s.summarize(d,h);self.assertEqual(q["sequence_comparison_counts"],{"ordered_equal_local_anchor":32,"same_multiset_different_order":1})
        self.assertEqual(q["ordinal_matches_to_local_anchor"],328)
    def test_repeated_target(self):
        d,h=fixture();a=d[("synthetic2.assets",2)];a[1]=a[2]
        q=s.summarize(d,h);self.assertEqual(q["sequence_comparison_counts"]["different_target_multiset"],1)
        self.assertEqual(q["unique_target_count_per_document"],{"9":1,"10":32})
    def test_conflicting_local_anchor(self):
        d,h=fixture();a=d[(s.PROVIDER,1)];a[1],a[2]=a[2],a[1]
        q=s.summarize(d,h);self.assertFalse(q["unanimous_distinct_local_anchor"])
        self.assertEqual(q["ordinal_comparisons_to_local_anchor"],0)
        self.assertEqual(q["sequence_comparison_counts"],{"no_unanimous_distinct_local_anchor":33})
    def test_header_missing(self):
        d,h=fixture();h[next(iter(h))]=False
        with self.assertRaises(ValueError):s.summarize(d,h)
    def test_engine_wrong_ordinal(self):
        d,h=fixture();a=d[("synthetic2.assets",2)];a[0],a[1]=a[1],a[0]
        with self.assertRaises(ValueError):s.summarize(d,h)
    def test_conflicting_slot_metadata(self):
        d,h=fixture();a=d[("synthetic2.assets",2)];r=list(a[1]);r[4]="archive:/synthetic/"+s.PROVIDER;r[5]="archive_path_suffix";a[1]=tuple(r)
        with self.assertRaises(ValueError):s.summarize(d,h)
    def test_exact_spelling(self):
        self.assertEqual(s.spelling(s.PROVIDER),"exact_bare_filename")
        self.assertEqual(s.spelling("archive:/synthetic/"+s.PROVIDER),"archive_path_suffix")
        self.assertEqual(s.spelling("elsewhere/"+s.PROVIDER),"other_path_suffix")
        with self.assertRaises(ValueError):s.spelling("unrelated.assets")
    def test_metadata_shapes(self):
        x=SimpleNamespace(type=0,guid=bytes(16));self.assertEqual(s.descriptor(x)[1:],("integer","zero16"))
        x.guid=b"a"*16;self.assertEqual(s.descriptor(x)[1:],("integer","nonzero16"))
        x.type=True;x.guid="synthetic";self.assertEqual(s.descriptor(x)[1:],("unproven","unproven"))
    def test_aggregate_privacy(self):
        d,h=fixture();q=s.summarize(d,h)
        import json
        raw=json.dumps(q)
        self.assertNotIn("synthetic2.assets",raw);self.assertNotIn(s.PROVIDER,raw)
        self.assertFalse(q["same_instance_export_sequence_comparison_performed"])
    def test_distinct_slots(self):
        d,h=fixture();a=d[("synthetic2.assets",2)];r=list(a[1]);r[2]=3;a[1]=tuple(r)
        q=s.summarize(d,h);self.assertEqual(q["distinct_external_slots_per_document"],{"0":2,"1":30,"2":1})
    def test_wrong_provider_owner(self):
        d,h=fixture();a=d[("synthetic2.assets",2)];r=list(a[1]);r[1]=("unapproved.assets",r[3]);a[1]=tuple(r)
        with self.assertRaises(ValueError):s.summarize(d,h)
if __name__=="__main__":unittest.main()
