"""Authored class72 metadata fixtures; no original game payload."""
import struct
import unittest
from scripts.gt_compute_typed_program_census import entries,classify,classify_object,CLASSES,GROUPS

def dxbc(tag=b"SHEX",payload=b"\0\0\0\0"):
    n=44+len(payload)
    return b"DXBC"+b"\0"*16+struct.pack("<IIII",1,n,1,36)+tag+struct.pack("<I",len(payload))+payload
def kernel(values,name="fixture"):
    return {"name":name,"variantMap":[([],values)]}
def tree(*ks):return {"variants":[{"kernels":list(ks)}]}

class TestCensus(unittest.TestCase):
    def test_valid_direct_bytes(self):
        a,b,d=classify(kernel({"program":dxbc(),"threads":[64,1,1]}))
        self.assertEqual((a,b),(CLASSES[0],GROUPS[0]));self.assertIsNotNone(d)
    def test_valid_byte_sequence(self):
        self.assertEqual(classify(kernel({"program":list(dxbc())}))[0],CLASSES[0])
    def test_missing_and_ambiguous(self):
        self.assertEqual(classify(kernel({"other":b"not a program"}))[0],CLASSES[1])
        self.assertEqual(classify(kernel({"a":dxbc(),"b":dxbc()}))[0],CLASSES[2])
    def test_invalid_and_nonexecutable(self):
        self.assertEqual(classify(kernel({"program":b"DXBC"}))[0],CLASSES[3])
        self.assertEqual(classify(kernel({"program":dxbc(b"TEST")}))[0],CLASSES[3])
    def test_triplet_ambiguous_and_outside_bound(self):
        self.assertEqual(classify(kernel({"a":[1,1,1],"b":[2,2,2]}))[1],GROUPS[2])
        self.assertEqual(classify(kernel({"a":[1024,1024,1]}))[1],GROUPS[1])
    def test_unsupported_map(self):
        self.assertEqual(classify({"variantMap":[{"unknown":1}]})[:2],(CLASSES[4],GROUPS[3]))
    def test_population_rejects(self):
        for t,n in [(tree(kernel({})),2),({"variants":[]},0),(tree({"name":"k","variantMap":[]}),1)]:
            with self.assertRaises(ValueError):entries(t,n)
    def test_multiset_duplicate_not_reused(self):
        b=dxbc();x=classify_object(tree(kernel({"p":b}),kernel({"p":b})),b,2)
        self.assertEqual((x["typed"],x["raw_executable"],x["joined"],x["typed_unmatched"],x["raw_unmatched"]),(2,1,1,1,0))
    def test_raw_unmatched_and_name_count(self):
        a=dxbc();b=dxbc(payload=b"\1\0\0\0")
        x=classify_object(tree(kernel({"p":a},"same")),a+b,1)
        self.assertEqual((x["joined"],x["raw_unmatched"],x["unique_names"]),(1,1,1))
if __name__=="__main__":unittest.main()
