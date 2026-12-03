import unittest
from scripts.gt_nonfft_importer_join_diagnostic import meta_category,meta_shape,filename_ok
G="abcdef0123456789abcdef0123456789"
def meta(body="  mainObjectFileID: 7200000\n  externalObjects: {}\n"):
    return ("fileFormatVersion: 2\nguid: "+G+"\nNativeFormatImporter:\n"+body).encode()
class Controls(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(meta_category(meta(),G),10)
    def test_root_shape(self):
        self.assertEqual(meta_category(meta()+b"extra: 0\n",G),1)
    def test_missing_main(self):
        self.assertEqual(meta_category(meta("  externalObjects: {}\n"),G),5)
    def test_zero_main(self):
        data=meta("  mainObjectFileID: 0\n")
        self.assertEqual(meta_category(data,G),6);self.assertEqual(meta_shape(data)[8],1)
    def test_string_main(self):
        data=meta('  mainObjectFileID: "7200000"\n')
        self.assertEqual(meta_category(data,G),6);self.assertEqual(meta_shape(data)[9],1)
    def test_null_external(self):
        data=meta("  mainObjectFileID: 7200000\n  externalObjects:\n")
        self.assertEqual(meta_category(data,G),7);self.assertEqual(meta_shape(data)[12],1)
    def test_unknown_importer(self):
        self.assertEqual(meta_category(meta()+b"  unexpected: 0\n",G),8)
    def test_nonstring(self):
        self.assertEqual(meta_category(meta()+b"  userData: 42\n",G),9)
    def test_name(self):
        self.assertTrue(filename_ok("Some Name.compute"));self.assertFalse(filename_ok("bad/name.compute"));self.assertFalse(filename_ok(".compute"))
    def test_wrong_guid(self):
        self.assertEqual(meta_category(meta(),"b"*32),3)
    def test_non_mapping(self):
        self.assertEqual(meta_category(b"--- []",G),0);self.assertEqual(meta_shape(b"--- []"),[0]*16)
