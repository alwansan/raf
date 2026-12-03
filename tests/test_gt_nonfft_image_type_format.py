import struct
import unittest
from scripts.gt_nonfft_image_type_format import image_slots,category,verify_reflection,UNSUPPORTED
def op(code,*args):return [((1+len(args))<<16)|code,*args]
def fixture(fmt=0,dim=1,arrayed=0,scalar=22,access=(),duplicate=False):
    ty=op(scalar,1,32) if scalar==22 else op(scalar,1,32,0) if scalar==21 else op(scalar,1)
    ops=ty+op(25,2,1,dim,0,arrayed,0,2,fmt,*access)+op(32,3,0,2)+op(59,3,4,0)+op(71,4,33,0)+op(71,4,34,0)
    if duplicate:ops+=op(71,4,33,0)
    return struct.pack("<"+"I"*(5+len(ops)),0x07230203,0x10000,0,5,0,*ops)
class Controls(unittest.TestCase):
    def test_concrete_exact(self):
        a=image_slots(fixture(4))[0];self.assertEqual(category(a,a),1)
    def test_unknown_exact(self):
        a=image_slots(fixture())[0];self.assertEqual(category(a,a),2)
    def test_format_only(self):
        self.assertEqual(category(image_slots(fixture(1))[0],image_slots(fixture(4))[0]),3)
    def test_shape_only(self):
        self.assertEqual(category(image_slots(fixture())[0],image_slots(fixture(dim=2))[0]),4)
    def test_both_drift(self):
        self.assertEqual(category(image_slots(fixture(1))[0],image_slots(fixture(4,arrayed=1))[0]),5)
    def test_presence(self):
        a=image_slots(fixture())[0];self.assertEqual(category(None,a),6);self.assertEqual(category(None,None),0)
    def test_scalar_and_access(self):
        a=image_slots(fixture())[0];b=image_slots(fixture(scalar=21,access=(1,)))[0]
        self.assertEqual(category(a,b),4)
    def test_unsupported(self):
        self.assertEqual(image_slots(fixture(scalar=20))[0],UNSUPPORTED)
        self.assertEqual(category(UNSUPPORTED,None),7)
    def test_duplicate_binding(self):
        with self.assertRaises(ValueError):image_slots(fixture(duplicate=True))
    def test_reflection_crosscheck(self):
        a=image_slots(fixture());verify_reflection(a,{"images":[{"set":0,"binding":0}]})
        with self.assertRaises(ValueError):verify_reflection(a,{})
