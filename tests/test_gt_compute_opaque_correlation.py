import struct
import unittest
from scripts.gt_compute_opaque_correlation import tail_matches, script_pointer, class_identity, SCRIPT_OWNER, FFT

class Controls(unittest.TestCase):
    def test_exact_tail(self):
        raw = bytes(256) + struct.pack("<iiq", 1, 0, FFT[1])
        self.assertTrue(tail_matches(raw, FFT[1]))
        self.assertFalse(tail_matches(raw[:-1], FFT[1]))
        self.assertFalse(tail_matches(raw[:256] + struct.pack("<iiq", 2, 0, FFT[1]), FFT[1]))

    def test_multiple_raw_candidates(self):
        p = struct.pack("<iq", 0, FFT[1])
        self.assertFalse(tail_matches(p + bytes(244) + struct.pack("<i", 1) + p, FFT[1]))

    def test_exact_script(self):
        p = {"m_Script": {"m_FileID": 1, "m_PathID": 2305}}
        self.assertTrue(script_pointer(p, [SCRIPT_OWNER]))
        self.assertFalse(script_pointer(p, [SCRIPT_OWNER, SCRIPT_OWNER]))
        self.assertFalse(script_pointer(p, ["archive:/" + SCRIPT_OWNER]))
        self.assertFalse(script_pointer({"m_Script": {"m_FileID": True, "m_PathID": 2305}}, [SCRIPT_OWNER]))

    def test_class_negative(self):
        self.assertFalse(class_identity({"m_ClassName": "Fixture", "m_Namespace": "Tests", "m_AssemblyName": "Assembly-CSharp"}))
        self.assertFalse(class_identity({}))

if __name__ == "__main__":
    unittest.main()
