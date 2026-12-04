import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_diagnostics import history,errors,line_ranges
class MultiUnityDiagnostics(unittest.TestCase):
    def test_history(self):history()
    def test_line_correspondence_not_pass_proof(self):
        raw=b"HLSLPROGRAM\ncode\nENDHLSL\nHLSLPROGRAM\ncode\nENDHLSL"
        self.assertEqual(line_ranges(raw),[(1,3),(4,6)])
        q=errors({"errors":3,"errorsTruncated":False,"errorRows":[{"categories":"packoffset,overlap","line":5,"count":2},{"categories":"other","line":-1,"count":1}]},raw)
        self.assertEqual(q["candidate_file_line_pass_counts"],{"1":2,"unmapped":1})
        self.assertEqual(q["error_category_counts"],{"packoffset":2,"overlap":2,"other":1})
    def test_private_category_rejected(self):
        with self.assertRaises(ValueError):errors({"errors":1,"errorsTruncated":False,"errorRows":[{"categories":"private_variable_name","line":2,"count":1}]},b"HLSLPROGRAM\nENDHLSL")
    def test_truncation_explicit(self):
        q=errors({"errors":2,"errorsTruncated":True,"errorRows":[{"categories":"other","line":1,"count":1}]},b"HLSLPROGRAM\nENDHLSL")
        self.assertTrue(q["error_rows_truncated"])
        with self.assertRaises(ValueError):errors({"errors":2,"errorsTruncated":False,"errorRows":[{"categories":"other","line":1,"count":1}]},b"HLSLPROGRAM\nENDHLSL")
