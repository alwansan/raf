import unittest
import struct
from scripts.gt_nonfft_joint_capability_necessity_ab import remove_write_capability
from scripts.gt_nonfft_image_format_capability_ab import capabilities

def binary(caps):
    words=[0x07230203,0x00010000,0,20,0]
    for x in caps:words.extend([(2<<16)|17,x])
    words.extend([(3<<16)|14,0,1])
    return struct.pack("<%dI"%len(words),*words)

class Controls(unittest.TestCase):
    def test_remove_exact_word_pair(self):
        self.assertEqual(remove_write_capability(binary([1,56])),binary([1]))
    def test_preserve_other_caps(self):
        self.assertEqual(remove_write_capability(binary([1,55,56,49])),binary([1,55,49]))
    def test_absent_rejected(self):
        with self.assertRaises(ValueError):remove_write_capability(binary([1,55]))
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):remove_write_capability(binary([1,56,56]))
