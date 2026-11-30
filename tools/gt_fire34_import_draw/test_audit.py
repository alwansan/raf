import json,tempfile,unittest
from pathlib import Path
from tools.gt_fire34_import_draw.audit import checked_receipt
class ReceiptTests(unittest.TestCase):
    def test_missing_guard_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(checked_receipt(Path(t),"new",0)["status"],"INCONCLUSIVE")
    def test_stale_guard_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"editor-output-private").write_text("old")
            self.assertEqual(checked_receipt(p,"new",0)["failure_reason"],"guard_identity")
    def test_bad_packet_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"editor-output-private").write_text("new")
            (p/"packet.json").write_text(json.dumps({"runId":"new","items":[]}))
            self.assertEqual(checked_receipt(p,"new",0)["failure_reason"],"packet_identity")
    def test_private_path_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"editor-output-private").write_text("new")
            (p/"packet.json").write_text(json.dumps({"runId":"new","items":[{"rel":"../private"}]*3}))
            self.assertEqual(checked_receipt(p,"new",0)["failure_reason"],"packet_path")
if __name__=="__main__":unittest.main()
