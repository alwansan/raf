"""Source-free negative controls for GT's persistent restoration plan."""
from __future__ import annotations
import copy
import json
import unittest
from pathlib import Path

from scripts.gt_restoration_plan_check import check, _read, ARRAY_INLINE_RECEIPT

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "clients/GT/RESTORATION_PLAN.json"
STATE = ROOT / "clients/GT/state.json"
EVIDENCE = ROOT / "clients/GT/evidence/20261112_cl_device_graphics_failure_receipt.json"


class GTRestorationLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = _read(PLAN)
        cls.state = _read(STATE)
        cls.evidence = _read(EVIDENCE)

    def verify(self, plan=None, state=None, evidence=None):
        return check(
            copy.deepcopy(self.plan if plan is None else plan),
            copy.deepcopy(self.state if state is None else state),
            copy.deepcopy(self.evidence if evidence is None else evidence))

    def test_real_source_and_owner_log_snapshots_consistent(self):
        result = self.verify()
        self.assertEqual(result["workstreams"], 12)
        self.assertEqual(result["milestones"], 6)
        self.assertEqual(result["source_owner_count"], 82)
        self.assertEqual(result["remaining_postvendor_dummy_material_docs"], 770)
        self.assertEqual(result["owner_device_water_error_count"], 42229)
        self.assertEqual(result["device_proof_workstreams"], 0)
        self.assertTrue(result["native_build_latest_result_unverified"])

    def test_array_inline_correction_preserves_historical_streamed_snapshot(self):
        s=self.state["inventory"]["source_authenticated"]["real_assetripper_export"]["original_texture_arrays"]
        p=self.plan["workstreams"][3]["scope"]
        self.assertEqual(s["BC3_layers_with_source_bytes"],50)
        self.assertEqual(s["original_empty_pixel_layers"],2)
        self.assertEqual(s["original_gpu_streamed_bytes"],69906400)
        self.assertEqual(p["original_nonempty_bc3_layers"],52)
        self.assertEqual(p["original_empty_layers"],0)
        self.assertEqual(p["original_gpu_bytes"],72702656)
        self.assertEqual(p["original_inline_bc3_layers"],2)
        self.assertEqual(p["original_inline_gpu_bytes"],2796256)
        self.assertFalse(self.plan["workstreams"][3]["device_verified"])
        self.verify()

    def test_array_legacy_or_fabricated_scope_rejected(self):
        for key,value in (("original_nonempty_bc3_layers",50),("original_empty_layers",2),
                          ("original_inline_gpu_bytes",0),("original_gpu_bytes",69906400),
                          ("original_streamed_bc3_layers",52),("original_inline_bc3_layers",3)):
            plan=copy.deepcopy(self.plan)
            plan["workstreams"][3]["scope"][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"P03_"+key):
                self.verify(plan=plan)
        plan=copy.deepcopy(self.plan)
        plan["workstreams"][3]["evidence"].remove(49029808895)
        with self.assertRaisesRegex(ValueError,"P03_inline_evidence"):
            self.verify(plan=plan)

    def test_array_historical_snapshot_and_correction_not_mutable(self):
        for key,value in (("BC3_layers_with_source_bytes",52),("original_empty_pixel_layers",0),
                          ("original_gpu_streamed_bytes",72702656)):
            state=copy.deepcopy(self.state)
            state["inventory"]["source_authenticated"]["real_assetripper_export"]["original_texture_arrays"][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"P03_historical_"+key):
                self.verify(state=state)
        for mode in ("missing","wrong_bytes","fake_device"):
            state=copy.deepcopy(self.state)
            a=state["inventory"]["source_authenticated"]["real_assetripper_export"]["original_texture_arrays"]
            if mode=="missing":del a["inline_storage_correction"]
            elif mode=="wrong_bytes":a["inline_storage_correction"]["inline_gpu_bytes"]=0
            else:a["inline_storage_correction"]["device_verified"]=True
            with self.subTest(mode=mode),self.assertRaisesRegex(ValueError,"P03_inline_correction_record"):
                self.verify(state=state)

    def test_array_inline_receipt_must_be_exact_pinned_blob(self):
        import tempfile
        original=ROOT/ARRAY_INLINE_RECEIPT
        with tempfile.TemporaryDirectory() as td:
            receipt=Path(td)/"proof.json"
            receipt.write_bytes(original.read_bytes())
            check(self.plan,self.state,self.evidence,array_inline_receipt=receipt)
            receipt.write_bytes(original.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"P03_inline_receipt_blob"):
                check(self.plan,self.state,self.evidence,array_inline_receipt=receipt)
            receipt.unlink()
            with self.assertRaisesRegex(ValueError,"unsafe_or_oversized_plan_document"):
                check(self.plan,self.state,self.evidence,array_inline_receipt=receipt)

    def test_original_source_sha_or_LFS_policy_changed_rejected(self):
        for mutation in ("bad_source", "lfs_allowed", "unsafe_meta"):
            plan = copy.deepcopy(self.plan)
            if mutation == "bad_source":
                plan["original_source"]["sha"] = "0"*40
            elif mutation == "lfs_allowed":
                plan["original_source"]["git_lfs_allowed"] = True
            else:
                plan["original_source"][
                    "original_meta_or_scene_guid_modification_allowed_without_proof"] = True
            with self.subTest(mutation=mutation), self.assertRaisesRegex(
                    ValueError, "original_source_policy_drift"):
                self.verify(plan=plan)

    def test_dropped_workstream_or_duplicate_milestone_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["workstreams"].pop()
        with self.assertRaisesRegex(ValueError, "workstreams"):
            self.verify(plan=plan)
        plan = copy.deepcopy(self.plan)
        plan["milestones"][2]["id"] = "M1"
        with self.assertRaisesRegex(ValueError, "milestones"):
            self.verify(plan=plan)

    def test_falsely_reduced_remaining_dummy_material_count_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["workstreams"][4]["scope"]["custom_dummy_after_vendor_restorers"] = 0
        with self.assertRaisesRegex(ValueError, "P04_dummy_docs"):
            self.verify(plan=plan)

    def test_fake_GPU_phone_evidence_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["workstreams"][6]["device_verified"] = True
        with self.assertRaisesRegex(ValueError, "device_acceptance"):
            self.verify(plan=plan)
        plan["workstreams"][6]["device_acceptance"] = {
            "strict_known_log_gate_passed": False,
            "apk_sha256": "a"*64, "phone_render_samples": 4,
            "session_id": "newer"}
        with self.assertRaisesRegex(ValueError, "unproven_device_acceptance"):
            self.verify(plan=plan)

    def test_water_drift_from_real_CL_receipt_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["workstreams"][6]["scope"]["device_spectrum_errors"] = 100
        with self.assertRaisesRegex(ValueError, "P06_device_spectrum_errors"):
            self.verify(plan=plan)
        evidence = copy.deepcopy(self.evidence)
        evidence["error_counts"]["invalid_kernel_index_6"] = 0
        with self.assertRaisesRegex(ValueError, "CL_invalid_kernel_index_6"):
            self.verify(evidence=evidence)

    def test_source_original_seven_passes_not_confused_with_log_min_six(self):
        plan = copy.deepcopy(self.plan)
        row = plan["workstreams"][6]["scope"]
        self.assertEqual(row["source_authenticated_spectrum_passes"], 7)
        self.assertEqual(row["expected_min_spectrum_passes"], 6)
        self.assertEqual(row["source_authenticated_spectrum_vs_fs_stage_variants"], 28)
        self.assertEqual(row["source_authenticated_foam_passes"], 2)
        row["source_authenticated_spectrum_passes"] = 6
        with self.assertRaisesRegex(ValueError, "P06_source_authenticated_spectrum_passes"):
            self.verify(plan=plan)
        plan = copy.deepcopy(self.plan)
        plan["workstreams"][6]["scope"][
            "source_authenticated_spectrum_vs_fs_stage_variants"] = 24
        with self.assertRaisesRegex(ValueError, "P06_source_authenticated_spectrum_vs_fs_stage_variants"):
            self.verify(plan=plan)

    def test_stale_new_build_run_rejected(self):
        plan = copy.deepcopy(self.plan)
        plan["reference_runs"]["new_native_active_at_snapshot"] = 1
        with self.assertRaisesRegex(ValueError, "current_native_run"):
            self.verify(plan=plan)

    def test_first_unproven_milestone_cannot_be_marked_complete(self):
        plan = copy.deepcopy(self.plan)
        plan["milestones"][1]["status"] = "complete"
        with self.assertRaisesRegex(ValueError, "milestone_complete_without_acceptance"):
            self.verify(plan=plan)

    def test_missing_proof_stage_or_numbered_evidence_rejected(self):
        plan = copy.deepcopy(self.plan)
        del plan["workstreams"][0]["export_verified"]
        with self.assertRaisesRegex(ValueError, "missing_stage_proof"):
            self.verify(plan=plan)
        plan = copy.deepcopy(self.plan)
        plan["workstreams"][0]["evidence"] = []
        with self.assertRaisesRegex(ValueError, "missing_numbered_evidence"):
            self.verify(plan=plan)


    def test_sharded_ledger_retains_history_and_rejects_invalid_parts(self):
        import hashlib
        import tempfile
        from scripts.gt_restoration_plan_check import MAX_JSON
        self.assertIn("current_handoff", self.plan)
        self.assertIn("current_handoff", self.state)
        self.assertLessEqual(PLAN.stat().st_size, MAX_JSON)
        self.assertLessEqual(STATE.stat().st_size, MAX_JSON)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "ledger").mkdir()
            name = "ledger/20261128-common-01.json"
            part = root / name
            def manifest(data):
                payload = json.dumps(data).encode()
                part.write_bytes(payload)
                return {"path": name, "keys": sorted(data),
                        "blob_sha": hashlib.sha1(b"blob " + str(len(payload)).encode()
                                                  + b"\0" + payload).hexdigest()}
            doc = root / "state.json"
            def read(entry):
                doc.write_text(json.dumps({"live": 1, "ledger_parts": [entry]}), encoding="utf-8")
                return _read(doc)
            entry = manifest({"historic": {"proof": 2}})
            self.assertEqual(read(entry), {"live": 1, "historic": {"proof": 2}})
            with self.assertRaisesRegex(ValueError, "duplicate_key"):
                read(manifest({"live": 2}))
            entry = manifest({"historic": 2})
            with self.assertRaisesRegex(ValueError, "keys_mismatch"):
                read({**entry, "keys": ["other"]})
            with self.assertRaisesRegex(ValueError, "blob_mismatch"):
                read({**entry, "blob_sha": "0"*40})
            with self.assertRaisesRegex(ValueError, "invalid_ledger_part"):
                read({**entry, "path": "../escape.json"})
            part.write_bytes(b"x" * (MAX_JSON + 1))
            with self.assertRaisesRegex(ValueError, "oversized"):
                read(entry)
            part.unlink()
            with self.assertRaisesRegex(ValueError, "unsafe"):
                read(entry)

if __name__ == "__main__":
    unittest.main()
