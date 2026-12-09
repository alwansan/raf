"""Validate exact source-level native PostFX wiring, never run native build."""
import hashlib,json,re,unittest
from pathlib import Path
from scripts.gt_install_exact_postfx_shaders import admit_receipt
ROOT=Path(__file__).resolve().parents[1]
WORKFLOW=ROOT/".github/workflows/raft-unity-editor-android-import.yml"
RECEIPT=ROOT/"clients/GT/sessions/20261209-postfx-exact-export-android-bundle-actual-48227913908.json"
CONTROL=ROOT/"clients/GT/sessions/20261209-postfx-retained-install-controls-actual-48229218721.json"
PRIOR=ROOT/"clients/GT/sessions/20261209-original-postfx-vendor-pass-states-actual-48219032551.json"
def blob(p):
    b=p.read_bytes()
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
class NativeExactPostfx(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text=WORKFLOW.read_text(encoding="utf-8")
        cls.block=cls.text.split("- name: Restore exact original PostFX Shader48 identities with admitted Android Vulkan evidence",1)[1].split("\n      - name: ",1)[0]
    def test_actual_receipts_and_source_pins(self):
        self.assertEqual(blob(RECEIPT),"b5fc029cbd6ebacb8f4984e2903e6b7813fc83fb")
        self.assertEqual(blob(CONTROL),"2989e4cdfed1c4bc3a3b2813dcf8e798dae66b6f")
        self.assertEqual(blob(PRIOR),"6f591a1c87a5a3a5b27a38faa72820b2b8b0bd6a")
        r=json.loads(RECEIPT.read_text());admit_receipt(r)
        self.assertEqual(r["observed"]["findMatchesBefore"],14);self.assertEqual(r["observed"]["findMatchesAfter"],14)
        c=json.loads(CONTROL.read_text())
        self.assertEqual((c["run"],c["conclusion"],c["total_passed"],c["authored_only"]),(48229218721,"success",33,True))
        self.assertFalse(c["actual_retained_original_install"])
    def test_exact_installer_only_no_fallback(self):
        self.assertEqual(self.text.count("python3 -B -m scripts.gt_install_exact_postfx_shaders"),1)
        self.assertNotIn("python3 -m scripts.restore_postfx_shaders --project",self.text)
        self.assertIn("set -euo pipefail",self.block)
        self.assertNotIn("continue-on-error",self.block)
        self.assertNotIn("|| true",self.block)
        self.assertIn("no_generated_fallbacks",self.block)
        self.assertIn('q["target_counts"]==[0,0,0,0,0,0,14]',self.block)
    def test_pristine_source_and_same_export_trace(self):
        for arg in ('--source "$RUNNER_TEMP/w1-original/Raft_Data"','--zip2 zip2-original','--trace "$RUNNER_TEMP/private-export-lineage.json"','--project "$RUNNER_TEMP/project/ExportedProject"','--backup "$RUNNER_TEMP/original-postfx-shaders"','--output "$RUNNER_TEMP/gt-native-exact-postfx-install.json"'):
            self.assertIn(arg,self.block)
        self.assertNotIn('--source "$RUNNER_TEMP/input/Raft_Data"',self.block)
        self.assertLess(self.text.index("python3 -m scripts.w1_full_engine_sources --zip2-checkout"),self.text.index("python3 -B -m scripts.gt_install_exact_postfx_shaders"))
        self.assertLess(self.text.index("RAFT_PRIVATE_EXPORT_LINEAGE:"),self.text.index("python3 -B -m scripts.gt_install_exact_postfx_shaders"))
    def test_pinned_receipts_before_install(self):
        for p in (RECEIPT,CONTROL,PRIOR):
            self.assertIn('test "$(git hash-object '+str(p.relative_to(ROOT)) +')" = '+blob(p),self.block)
            self.assertLess(self.block.index(str(p.relative_to(ROOT))),self.block.index("python3 -B -m scripts.gt_install_exact_postfx_shaders"))
        self.assertIn("--exact-editor-receipt "+str(RECEIPT.relative_to(ROOT)),self.block)
    def test_compute_and_other_vendors_preserved(self):
        a=self.text.index("python3 -m scripts.restore_tmp_shaders --project")
        b=self.text.index("python3 -B -m scripts.gt_install_exact_postfx_shaders")
        c=self.text.index("python3 -m scripts.restore_postfx_compute --project")
        d=self.text.index("python3 -m scripts.restore_volumetric_shaders --project")
        self.assertTrue(a<b<c<d)
        self.assertEqual(self.text.count("python3 -m scripts.restore_postfx_compute --project"),1)
    def test_only_aggregate_uploaded(self):
        block=self.text.split("- name: Retain only admitted exact PostFX native installation aggregate",1)[1].split("\n      - name: ",1)[0]
        self.assertIn("if: always()",block)
        self.assertIn("path: ${{ runner.temp }}/gt-native-exact-postfx-install.json",block)
        self.assertNotIn("original-postfx-shaders",block)
        self.assertNotIn("private-export-lineage",block)
    def test_request_trigger_unchanged(self):
        trigger=self.text.split("\non:",1)[1].split("# Preserve the existing delivery mutex",1)[0]
        self.assertIn("'.github/raft-native-build-request.json'",trigger)
        self.assertNotIn("scripts/",trigger)
        self.assertNotIn("raft-unity-editor-android-import.yml",trigger)
        self.assertIn('test "$NATIVE_REQUESTED" = "true"',self.text)
