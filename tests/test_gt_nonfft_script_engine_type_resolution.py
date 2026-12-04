import unittest
from scripts.gt_nonfft_script_engine_type_resolution import token,expected_path,public_instance
class Controls(unittest.TestCase):
    def test_token(self):
        self.assertEqual(token(b"12345678",False),b"12345678")
        self.assertIsNone(token(b"123",False))
        self.assertEqual(token(b"",False),b"")
    def test_full_key_token(self):
        import hashlib
        key=b"fixture public key"
        self.assertEqual(token(key,True),hashlib.sha1(key).digest()[-8:][::-1])
    def test_script_path(self):
        self.assertEqual(expected_path(("Assembly-CSharp.dll","Example.Ns","Fixture")),"Assets/Scripts/Assembly-CSharp/Example/Ns/Fixture.cs")
    def test_firstpass(self):
        self.assertEqual(expected_path(("Assembly-CSharp-firstpass.dll","","Fixture")),"Assets/Plugins/Assembly-CSharp-firstpass/Fixture.cs")
    def test_reject_unhandled_names(self):
        for x in (("A.dll","../N","X"),("A.dll","N","X`1"),("../A.dll","N","X"),("A.dll","N..N","X")):
            self.assertIsNone(expected_path(x))
    def test_public_instance_shape(self):
        self.assertTrue(public_instance(6))
        for mask in (1,2,3,4,5,6|0x10,6|0x20,6|0x40,6|0x80):
            self.assertFalse(public_instance(mask))
