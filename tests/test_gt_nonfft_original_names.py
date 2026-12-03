import unittest
import struct
from scripts.gt_nonfft_original_names import rename,names_and_slots,name_op,observed_names

def op(code,*args):
    return [((len(args)+1)<<16)|code,*args]

def fixture(second="other"):
    w=[0x07230203,0x10000,0,20,0]
    w+=name_op(4,"old")+name_op(5,second)
    for t,b in [(4,0),(5,1)]:
        w+=op(71,t,34,0)+op(71,t,33,b)
    w+=op(59,2,4,0)+op(59,2,5,0)
    return struct.pack("<%dI"%len(w),*w)

class Controls(unittest.TestCase):
    def test_replace_only_names(self):
        raw=fixture();r,c=rename(raw,{0:"resource"})
        self.assertEqual(c,{0:2});h,ops,n,s=names_and_slots(r)
        self.assertEqual(n,{4:"resource",5:"other"})
        self.assertEqual([(o,w) for o,w in ops if o!=5],[(o,w) for o,w in names_and_slots(raw)[1] if o!=5])
    def test_nonidentifier(self):
        raw=fixture();r,c=rename(raw,{0:"$Global"})
        self.assertEqual(c,{0:0});self.assertEqual(r,raw)
    def test_existing_collision(self):
        raw=fixture();r,c=rename(raw,{0:"other"})
        self.assertEqual(c,{0:1});self.assertEqual(r,raw)
    def test_duplicate_source_name(self):
        raw=fixture();r,c=rename(raw,{0:"same",1:"same"})
        self.assertEqual(c,{0:1,1:1});self.assertEqual(r,raw)
    def test_unknown_slot(self):
        with self.assertRaises(ValueError):rename(fixture(),{9:"resource"})
    def test_reflection_slot_exactness(self):
        j={"ubos":[{"set":0,"binding":0,"name":"A"},{"set":0,"binding":1,"name":"B"}]}
        self.assertEqual(observed_names(j,{0:"A",1:"A"}),1)
        j["ubos"].append({"set":0,"binding":0,"name":"A"})
        self.assertEqual(observed_names(j,{0:"A"}),0)
