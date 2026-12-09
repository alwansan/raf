import copy,json,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import gt_install_exact_postfx_histogram_cli as cli
from scripts import gt_install_exact_postfx_histogram as tx
from test_gt_install_exact_postfx_histogram import Controls as Fixture,SOURCE,INCS

ROOT=Path("clients/GT/sessions")
class ReceiptControls(unittest.TestCase):
    def setUp(self):
        self.i=cli.read_receipt(ROOT/"20261209-postfx-histogram-original-identity-actual-48248878424.json",cli.PINS_RECEIPTS["identity_receipt"])
        self.c=cli.read_receipt(ROOT/"20261209-postfx-histogram-retained-controls-actual-48250035188.json",cli.PINS_RECEIPTS["controls_receipt"])
        self.n=cli.read_receipt(ROOT/"20261209-postfx-histogram-numeric-comparison-actual-48245809045.json",cli.PINS_RECEIPTS["numeric_receipt"])
        self.r=json.loads((ROOT/"20261209-postfx-retained-export-histogram-actual-48231639890.json").read_text())["retained"]
    def admit(self):cli.admit(self.i,self.c,self.n,self.r)
    def test_admit(self):self.admit()
    def test_forged_pin(self):
        with self.assertRaisesRegex(ValueError,"receipt_pin"):
            cli.read_receipt(ROOT/"20261209-postfx-histogram-original-identity-actual-48248878424.json","0"*40)
    def test_identity(self):
        self.i["observed"]["originalExportIdentityAfter"]=False
        with self.assertRaisesRegex(ValueError,"original_identity"):self.admit()
    def test_gather(self):
        self.i["observed"]["vulkan_module"]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"gather_identity"):self.admit()
    def test_controls(self):
        self.c["controls_passed"]=[9,13]
        with self.assertRaisesRegex(ValueError,"retained_controls"):self.admit()
    def test_numeric(self):
        self.n["observed"]["original_vendor_exact_cases"]=3
        with self.assertRaisesRegex(ValueError,"numeric_receipt"):self.admit()
    def test_fallback(self):
        self.r["no_generated_fallbacks"]=False
        with self.assertRaisesRegex(ValueError,"shader_retained"):self.admit()
    def test_guard_rollback(self):
        f=Fixture();f.setUp();self.addCleanup(f.doCleanups)
        def reject():raise ValueError("source_trace_rehash")
        with patch.object(tx,"verified_source",return_value=SOURCE):
            with self.assertRaisesRegex(ValueError,"source_trace_rehash"):
                tx.install_candidate(f.p,f.backup,f.trace,f.k,b"fixture",INCS,["KEyeHistogram"],revalidate=reject)
        self.assertEqual(tx.snapshot(f.p),f.before)
        self.assertFalse(f.output.exists())
        self.assertEqual(f.o.read_bytes(),f.orig)
    def test_guard_called_after_mutation(self):
        f=Fixture();f.setUp();self.addCleanup(f.doCleanups)
        calls=[]
        def confirm():
            self.assertFalse(f.o.exists());self.assertTrue(f.output.is_file());calls.append(1)
        with patch.object(tx,"verified_source",return_value=SOURCE):
            q=tx.install_candidate(f.p,f.backup,f.trace,f.k,b"fixture",INCS,["KEyeHistogram"],revalidate=confirm)
        self.assertEqual(calls,[1]);self.assertTrue(q["exact_migration_delta"])
