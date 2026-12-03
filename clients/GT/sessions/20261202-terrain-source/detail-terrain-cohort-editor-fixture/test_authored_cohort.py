"""Synthetic staging and safe diagnostic controls; no Unity or original source."""
import json,tempfile,unittest
from pathlib import Path
import authored_cohort as f
import terrain_cohort_binary as b
RUN="1-1-"+"a"*40
class Tests(unittest.TestCase):
    def test_scope(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"priv";m=f.generate(p,RUN);f.verify_input(p,RUN)
            self.assertEqual(len(list(p.glob("*.bytes"))),131)
            self.assertEqual(sum(x["exact_type_tokens"] for x in m["terrains"]),290)
            self.assertEqual(sum(x["mips"]-1 for x in m["textures"] if x["selected"]),45)
    def test_bytes(self):
        self.assertEqual(len(f.raw_bc3(8,8,4)),112)
        self.assertTrue(f.png(8,8,0).startswith(b"\x89PNG\r\n\x1a\n"))
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"priv";f.generate(p,RUN);(p/"d00_after.bytes").write_bytes(b"changed")
            with self.assertRaises(ValueError):f.verify_input(p,RUN)
    def test_wrong_run(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"priv";f.generate(p,RUN)
            with self.assertRaises(ValueError):f.verify_input(p,"2-1-"+"a"*40)
    def test_missing_guard(self):
        with tempfile.TemporaryDirectory() as td:
            q=f.diagnostic(Path(td),RUN,"failure")
            self.assertFalse(q["compiled"]);self.assertFalse(q["original_source_read"])
    def test_sanitized_bridge_failure(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"editor-output-private").write_text(RUN)
            (p/"fixture-bridge.json").write_text(json.dumps(dict(run_id=RUN,synthetic_only=True,compiled=True,
                unity_version="2021.3.45f2",backend="Vulkan",phase="texture_metas",failure_category="/private/raw")))
            q=f.diagnostic(p,RUN,"failure")
            self.assertTrue(q["compiled"]);self.assertEqual(q["bridge_failure"],"unknown")
            self.assertFalse(q["authored_meta_ready"]);self.assertNotIn("/private/raw",str(q))
    def test_no_forged_original_attestation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"priv";f.generate(p,RUN);(p/"editor-output-private").write_text(RUN)
            (p/"fixture-bridge.json").write_text(json.dumps(dict(run_id=RUN,synthetic_only=True,compiled=True,
                unity_version="2021.3.45f2",backend="Vulkan",phase="ready",failure_category="",texture_metas=13,terrain_metas=33)))
            q=f.diagnostic(p,RUN,"success")
            self.assertTrue(q["authored_meta_ready"]);self.assertFalse(q["source_export_rehash_exact"])
            self.assertFalse(q["public_aba_proven"]);self.assertFalse(q["binary_order_type_proven"])
if __name__=="__main__":unittest.main()
