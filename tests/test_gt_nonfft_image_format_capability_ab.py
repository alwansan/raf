import struct
import unittest
from scripts.gt_nonfft_image_format_capability_ab import capabilities,add_reference_caps,mask,diagnostic
from test_gt_nonfft_image_format_restore import fixture,op

def with_caps(raw,*caps):
    return raw[:20]+b"".join(struct.pack("<II",(2<<16)|17,x) for x in caps)+raw[20:]

class Controls(unittest.TestCase):
    def test_exact_reference_addition(self):
        a=with_caps(fixture(1),1,55,56,49)
        b=with_caps(fixture(1),1,55)
        out,m=add_reference_caps(a,b)
        self.assertEqual(m,2)
        self.assertEqual(capabilities(out)[0],{1,55,56})
        self.assertEqual(out[:28+8]+out[28+16:],b)
    def test_no_invented_caps(self):
        x=with_caps(fixture(),1,49);y=with_caps(fixture(),1)
        self.assertEqual(add_reference_caps(x,y),(y,0))
    def test_both_reference_caps(self):
        x=with_caps(fixture(),1,55,56);y=with_caps(fixture(),1)
        out,m=add_reference_caps(x,y)
        self.assertEqual(m,3);self.assertEqual(capabilities(out)[0],{1,55,56})
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):capabilities(with_caps(fixture(),1,55,55))
    def test_late_cap_rejected(self):
        x=with_caps(fixture(),1)+struct.pack("<II",(2<<16)|17,55)
        with self.assertRaises(ValueError):capabilities(x)
    def test_masks(self):
        self.assertEqual([mask(x) for x in (set(),{55},{56},{55,56})],[0,1,2,3])
    def test_fixed_diagnostic(self):
        self.assertEqual([diagnostic(1,x) for x in (b"error: StorageImageReadWithoutFormat",b"error: StorageImageWriteWithoutFormat",b"error: StorageImageReadWithoutFormat StorageImageWriteWithoutFormat",b"error: other\nStorageImageReadWithoutFormat")],[1,2,3,4])
        self.assertEqual(diagnostic(0,b""),0);self.assertEqual(diagnostic(None,b""),5)
