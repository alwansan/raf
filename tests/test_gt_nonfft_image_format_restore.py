import struct
import unittest
from scripts.gt_nonfft_image_format_restore import make_candidate,transition,population_index
from scripts.gt_nonfft_image_type_format import image_slots,UNSUPPORTED
def op(code,*args):return [((1+len(args))<<16)|code,*args]
def fixture(a=0,b=None,share=False,unbound=False,dim=1):
    words=op(22,1,32)+op(25,2,1,dim,0,0,0,2,a)+op(32,3,0,2)+op(59,3,4,0)+op(71,4,33,0)+op(71,4,34,0)
    if b is not None:
        if share:ptr=3
        else:
            words+=op(25,5,1,dim,0,0,0,2,b)+op(32,6,0,5);ptr=6
        words+=op(59,ptr,7,0)+op(71,7,33,1)+op(71,7,34,0)
    if unbound:words+=op(59,3,8,0)
    return struct.pack("<"+"I"*(5+len(words)),0x07230203,0x10000,0,9,0,*words)
class Controls(unittest.TestCase):
    def test_population_all_three_states(self):
        concrete=image_slots(fixture(1))[0]
        unknown=image_slots(fixture(0))[0]
        self.assertEqual([population_index(x) for x in (None,concrete,unknown,UNSUPPORTED)],[0,1,1,2])
    def test_exact_no_edit(self):
        x=fixture();self.assertEqual(make_candidate(x,x),(0,x,0))
    def test_reversible_format_only(self):
        a,b=fixture(1),fixture(4)
        self.assertEqual(make_candidate(a,b),(5,a,1))
    def test_shared_agreement(self):
        a,b=fixture(1,1,True),fixture(4,4,True)
        self.assertEqual(make_candidate(a,b),(5,a,1))
    def test_shared_conflict(self):
        a,b=fixture(1,4),fixture(4,4,True)
        self.assertEqual(make_candidate(a,b),(1,None,0))
    def test_unbound_scope(self):
        self.assertEqual(make_candidate(fixture(1,unbound=True),fixture(4,unbound=True)),(2,None,0))
    def test_shape_drift_rejected(self):
        with self.assertRaises(ValueError):make_candidate(fixture(1),fixture(4,dim=2))
    def test_slot_population_rejected(self):
        with self.assertRaises(ValueError):make_candidate(fixture(1,4),fixture(4))
    def test_transition_directions(self):
        a,b,c=[image_slots(fixture(i))[0] for i in (0,1,4)]
        self.assertEqual([transition(a,b),transition(b,a),transition(b,c)],[0,1,2])
    def test_no_change_to_unrelated_slot(self):
        a,b=fixture(1,4),fixture(0,4)
        self.assertEqual(make_candidate(a,b),(5,a,1))
