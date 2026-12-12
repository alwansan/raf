#!/usr/bin/env python3
"""GT restoration ledger validation: source, export, build and device remain distinct.

Audits only repository-owned safe aggregate JSON. It does NOT reconstruct or
publish game shaders/texture bytes, and does not certify rendered pixels.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from scripts.b09_spectrum_topology_contract import (
    TARGET as ORIGINAL_SPECTRUM_NAME,
    PASSES as ORIGINAL_SPECTRUM_PASSES,
    BLOB_SEQUENCES as ORIGINAL_SPECTRUM_BLOBS,
)
from scripts.b24_original_foam_stage_translation import TARGET as ORIGINAL_FOAM_NAME
from scripts.verify_water_render_contract import REQUIRED_PASS_COUNT

ORIGINAL_FOAM_PASSES = 2  # SHA-original B24 source, two 2-stage DXBC passes

PIN = "15964ea8f246b6e076ce26b60931ee2e1a9a2385"
EXPECTED_WORKSTREAMS = tuple(f"P{i:02d}" for i in range(12))
EXPECTED_MILESTONES = tuple(f"M{i}" for i in range(6))
KNOWN_STATUSES = frozenset(("complete", "active", "blocked", "pending"))
SOURCE_FIELDS = ("source_verified", "export_verified", "unity_verified",
                 "packaged", "device_verified")
MAX_JSON = 256 * 1024
ARRAY_INLINE_RECEIPT = "clients/GT/sessions/20261129-top-material-engine-context/b46-array-inline-storage-actual-49029808895.json"
ARRAY_INLINE_BLOB = "539f87a875cc61d1ff5d80ca5ed95211051cd796"
ARRAY_INLINE_CANONICAL = "9bd59214233e07471092b7bdb24ed5b4e9a848f9998efea018f6b65e01f49f39"


def _object(value, label):
    if not isinstance(value, dict):
        raise ValueError("missing_or_malformed_" + label)
    return value


def _strict_int(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("bad_" + label)
    return value


def _row(items, expected, kind):
    if not isinstance(items, list):
        raise ValueError("missing_" + kind)
    ids = [row.get("id") if isinstance(row, dict) else None for row in items]
    if tuple(ids) != expected:
        raise ValueError("duplicate_missing_or_reordered_" + kind)
    return {row["id"]: row for row in items}


def _same(actual, expected, key):
    if actual != expected or type(actual) is not type(expected):
        raise ValueError("source_proof_mismatch_" + key)


def _array_inline_correction(arrays, receipt_path):
    # Preserve the historic external-stream observation. Its "empty" count
    # meant zero external stream, not an independently inspected inline vector.
    for key, expected in (("logical_layers",52),("BC3_layers_with_source_bytes",50),
                          ("original_empty_pixel_layers",2),("original_gpu_streamed_bytes",69906400),
                          ("source_array_count",9),("material_refs_class187",28)):
        _same(arrays.get(key),expected,"P03_historical_"+key)
    r,raw=_read_bounded(receipt_path)
    _same(hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest(),
          ARRAY_INLINE_BLOB,"P03_inline_receipt_blob")
    _same(r.get("run"),49029808895,"P03_inline_run")
    _same(r.get("artifact"),16641120834,"P03_inline_artifact")
    _same(r.get("conclusion"),"success","P03_inline_conclusion")
    _same(r.get("artifact_digest"),"sha256:15236f96647d864ec33cf40c1a930db32357921cae36df2b10b1085abc0d1ac5","P03_inline_artifact_digest")
    for k in ("artifact_digest_locally_verified","actual_observed","independent_aggregate_pass","private_cleanup_pass"):
        _same(r.get(k),True,"P03_inline_"+k)
    o=_object(r.get("observed"),"P03_inline_observed")
    canonical=hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
    _same(canonical,ARRAY_INLINE_CANONICAL,"P03_inline_observed_digest")
    _same(r.get("canonical_observed_json_digest"),"sha256:"+canonical,"P03_inline_reported_digest")
    for k in ("device","game","production","XAPK","unity_executed","guard_relaxed","asset_install_performed"):
        _same(o.get(k),False,"P03_inline_"+k)
    _same(o.get("exact_full_rollback"),True,"P03_inline_rollback")
    _same(o.get("source_exact_failed_slots"),24,"P03_inline_exact_refs")
    e=_object(o.get("zero_source_structural_arm"),"P03_inline_arm")
    for k in ("complete_typetree_read","inline_vector_agreement","source_pixel_equivalence_verified","geometry_verified",
              "b46_structural_pass","existing_png_unchanged","material_pointers_unchanged"):
        _same(e.get(k),True,"P03_inline_"+k)
    for k in ("native_empty_verified","runtime_initialization_verified"):
        _same(e.get(k),False,"P03_inline_"+k)
    _same(e.get("storage_class"),"complete_inline_vector","P03_inline_storage")
    _same(e.get("source_stream_bytes"),0,"P03_inline_source_stream")
    _same(e.get("native_stream_bytes"),0,"P03_inline_native_stream")
    for k,v in (("source_width",1024),("source_height",1024),("source_logical_layers",2),
                ("source_declared_mips",11),("source_format_enum",100),("structurally_resolved_slots",20),
                ("remaining_failed_slots",0),("remaining_failed_targets",0)):
        _same(e.get(k),v,"P03_inline_"+k)
    layers=e["source_logical_layers"]
    size=layers*sum(((max(1,e["source_width"]>>m)+3)//4)*((max(1,e["source_height"]>>m)+3)//4)*16
                    for m in range(e["source_declared_mips"]))
    for k in ("source_pixel_bytes","source_expected_if_populated_bytes","native_inline_length",
              "native_declared_size","typetree_declared_size"):
        _same(e.get(k),size,"P03_inline_"+k)
    _same(e.get("typetree_inline_fields"),{"image data":{"kind":"bytes","length":size}},"P03_inline_typetree_vector")
    _same(e.get("source_layers_with_pixel_proof"),layers,"P03_inline_layer_proof")
    guard=_object(e.get("full_guard_summary"),"P03_inline_B46")
    _same(guard.get("export_texture_guid_target_integrity_verified"),True,"P03_inline_B46_integrity")
    for k in ("device_render_verified","ready_for_build","texture_pixel_color_verified","source_export_equivalence_verified"):
        _same(guard.get(k),False,"P03_inline_B46_"+k)
    result={"receipt_path":ARRAY_INLINE_RECEIPT,"receipt_blob":ARRAY_INLINE_BLOB,"run":r["run"],"artifact":r["artifact"],
            "inline_layers":layers,"inline_gpu_bytes":size,"old_streamed_layers":arrays["BC3_layers_with_source_bytes"],
            "old_streamed_gpu_bytes":arrays["original_gpu_streamed_bytes"],"old_zero_stream_layers":arrays["original_empty_pixel_layers"],
            "total_populated_layers":arrays["BC3_layers_with_source_bytes"]+layers,
            "total_gpu_bytes":arrays["original_gpu_streamed_bytes"]+size,
            "remaining_empty_layers":arrays["original_empty_pixel_layers"]-layers,
            "source_top_mip_exact":True,"device_verified":False}
    _same(result["total_populated_layers"]+result["remaining_empty_layers"],arrays["logical_layers"],"P03_inline_population")
    _same(arrays.get("inline_storage_correction"),result,"P03_inline_correction_record")
    return result


def check(plan: dict, state: dict, device: dict, *, array_inline_receipt=None) -> dict:
    plan = _object(plan, "plan")
    state = _object(state, "state")
    device = _object(device, "device_receipt")
    if (plan.get("schema_version") != 1 or plan.get("agent") != "GT"
            or plan.get("repository") != "alwansan/raf"
            or plan.get("write_branch") != "feature/android-native-port"):
        raise ValueError("untrusted_restoration_plan_identity")
    orig = _object(plan.get("original_source"), "original_source")
    if (orig.get("sha") != PIN or state.get("source", {}).get("sha") != PIN
            or orig.get("git_lfs_allowed") is not False
            or orig.get("original_meta_or_scene_guid_modification_allowed_without_proof")
            is not False):
        raise ValueError("original_source_policy_drift")
    rows = _row(plan.get("workstreams"), EXPECTED_WORKSTREAMS, "workstreams")
    milestones = _row(plan.get("milestones"), EXPECTED_MILESTONES, "milestones")
    for key, row in rows.items():
        for field in ("name_ar", "status", "restored_now", "missing", "next_action"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError("missing_workstream_description_" + key)
        _object(row.get("scope"), "scope_" + key)
        for field in SOURCE_FIELDS:
            value = row.get(field)
            if value is None or (type(value) not in (bool, str)
                                 or (type(value) is str and not value.strip())):
                raise ValueError("missing_stage_proof_" + key + "_" + field)
        if type(row["device_verified"]) is not bool:
            raise ValueError("device_acceptance_must_be_explicit_boolean_" + key)
        if row["device_verified"]:
            # A future verified device claim must have a new device session
            # and strict known-log gate PASS, not the owner failing baseline.
            proof = _object(row.get("device_acceptance"), "device_acceptance_" + key)
            if (proof.get("strict_known_log_gate_passed") is not True
                    or not re.fullmatch(r"[0-9a-f]{64}",
                                        str(proof.get("apk_sha256", "")))
                    or _strict_int(proof.get("phone_render_samples"),
                                   "phone_samples", 1) < 1
                    or proof.get("session_id") == state.get(
                        "proofs_20261112_chat20", {}).get("owner_device_log_session")):
                raise ValueError("unproven_device_acceptance_" + key)
        proof_ids = row.get("evidence")
        if (not isinstance(proof_ids, list) or not proof_ids or
                any(type(n) is not int or n < 100000 for n in proof_ids)):
            raise ValueError("missing_numbered_evidence_" + key)
    for key, row in milestones.items():
        if (row.get("status") not in KNOWN_STATUSES
                or not isinstance(row.get("action_ar"), str)
                or not row["action_ar"].strip()
                or not isinstance(row.get("gate"), str) or not row["gate"].strip()
                or not isinstance(row.get("evidence"), list)
                or not row["evidence"]):
            raise ValueError("incomplete_milestone_" + key)
        if key != "M0" and row["status"] == "complete" and not row.get(
                "acceptance_evidence"):
            raise ValueError("milestone_complete_without_acceptance_" + key)
    inv = _object(state.get("inventory"), "state_inventory")
    totals = _object(inv.get("totals"), "state_totals")
    usage = _object(inv.get("usage"), "state_usage")
    authenticated = _object(inv.get("source_authenticated"), "source_auth")
    original = _object(authenticated.get("full_native_graphics"), "graphics")
    r0 = rows["P00"]["scope"]
    for key, value in [
        ("original_files", original["original_file_count"]),
        ("original_bytes", original["original_bytes"]),
        ("stream_files", original["streams"]),
        ("serialised_owners", authenticated["owners"]),
        ("unity_scenes", usage["source_scenes"])]:
        _same(r0.get(key), value, "P00_"+key)
    for id, field, value in [
        ("P01", "meshes", totals["Mesh"]),
        ("P01", "scenes", usage["source_scenes"]),
        ("P02", "source_texture2d", totals["Texture2D"]),
        ("P02", "external_texture_streams",
         original["external_texture_streams_verified"]),
        ("P03", "arrays", totals["Texture2DArray"]),
        ("P04", "source_materials", totals["Material"]),
        ("P05", "source_shader_objects", totals["Shader"]),
        ("P07", "source_compute_shaders", totals["ComputeShader"]),
        ("P09", "source_particle_system_renderer_components",
         totals["ParticleSystemRenderer"])]:
        _same(rows[id]["scope"].get(field), value, id+"_"+field)
    proof = _object(authenticated["real_assetripper_export"], "export_proof")
    _same(rows["P04"]["scope"].get("exported_material_docs"),
          proof["material_yaml_files"], "P04_exported_materials")
    vendor = _object(proof["vendor_shader_restore"], "vendor")
    _same(rows["P04"]["scope"].get("custom_dummy_after_vendor_restorers"),
          vendor["post_vendor_restorers_dummy_material_docs"], "P04_dummy_docs")
    _same(rows["P04"]["scope"].get("postvendor_custom_non_dummy_docs"),
          vendor["non_dummy_custom_materials_gained"], "P04_vendor_docs")
    arrays = _object(proof["original_texture_arrays"], "arrays")
    if array_inline_receipt is None:
        array_inline_receipt=Path(__file__).resolve().parents[1]/ARRAY_INLINE_RECEIPT
    corrected=_array_inline_correction(arrays,Path(array_inline_receipt))
    for key,value in [
        ("logical_layers",arrays["logical_layers"]),
        ("original_nonempty_bc3_layers",corrected["total_populated_layers"]),
        ("original_empty_layers",corrected["remaining_empty_layers"]),
        ("original_streamed_bc3_layers",corrected["old_streamed_layers"]),
        ("original_inline_bc3_layers",corrected["inline_layers"]),
        ("material_references",arrays["material_refs_class187"]),
        ("original_gpu_bytes",corrected["total_gpu_bytes"]),
        ("original_streamed_gpu_bytes",corrected["old_streamed_gpu_bytes"]),
        ("original_inline_gpu_bytes",corrected["inline_gpu_bytes"])]:
        _same(rows["P03"]["scope"].get(key),value,"P03_"+key)
    if corrected["run"] not in rows["P03"]["evidence"]:
        raise ValueError("source_proof_mismatch_P03_inline_evidence")
    real = _object(state.get("proofs_20261112_chat20"), "chat20")
    r6 = rows["P06"]["scope"]
    # The device's maximum observed pass index gives only a lower bound.
    # Source-authentic shader topology is stricter: Spectrum has 7 complete
    # original passes with 28 referenced VS/FS variant programs, Foam 2 passes.
    if (ORIGINAL_SPECTRUM_PASSES != 7 or ORIGINAL_FOAM_PASSES != 2
            or len(ORIGINAL_SPECTRUM_BLOBS) != 2
            or sum(len(x) for x in ORIGINAL_SPECTRUM_BLOBS.values()) != 28
            or REQUIRED_PASS_COUNT.get(ORIGINAL_SPECTRUM_NAME) != 6
            or REQUIRED_PASS_COUNT.get(ORIGINAL_FOAM_NAME) != 2):
        raise ValueError("original_water_source_vs_device_baseline_contract_changed")
    for key, value in [
        ("source_authenticated_spectrum_passes", ORIGINAL_SPECTRUM_PASSES),
        ("source_authenticated_spectrum_vs_fs_stage_variants", 28),
        ("source_authenticated_foam_passes", ORIGINAL_FOAM_PASSES),
        ("expected_min_spectrum_passes", 6),
        ("expected_min_foam_global_passes", 2)]:
        _same(r6.get(key), value, "P06_"+key)
    r7 = rows["P07"]["scope"]
    r10 = rows["P10"]["scope"]
    for key, val in [
        ("device_invalid_pass_count", real["owner_phone_UltimateWater_invalid_pass_total"]),
        ("device_spectrum_errors", real["owner_phone_spectrum_invalid_pass"]),
        ("device_foam_global_errors", real["owner_phone_foam_global_invalid_pass"])]:
        _same(r6.get(key), val, "P06_"+key)
    _same(r7.get("device_invalid_kernel_index6"),
          real["owner_phone_invalid_compute_kernel_index_6_total"], "P07_kernel")
    _same(r10.get("cursor_rgba32_log_count"),
          real["owner_phone_cursor_RGBA32_warning_total"], "P10_cursor")
    _same(r10.get("obb_guid_load_failures"),
          real["owner_phone_OBB_GUID_load_failures"], "P10_obb")
    counts = _object(device.get("error_counts"), "device_counts")
    for key, val in [
        ("water_invalid_pass", r6["device_invalid_pass_count"]),
        ("water_spectrum_invalid_pass", r6["device_spectrum_errors"]),
        ("water_foam_global_invalid_pass", r6["device_foam_global_errors"]),
        ("invalid_kernel_index_6", r7["device_invalid_kernel_index6"]),
        ("cursor_rgba32_required", r10["cursor_rgba32_log_count"]),
        ("obb_guid_load_failed", r10["obb_guid_load_failures"])]:
        _same(counts.get(key), val, "CL_"+key)
    _same(plan["reference_runs"].get("new_native_active_at_snapshot"),
          state["proofs_20261112_chat19"]["latest_native_full_run"],
          "current_native_run")
    if (any(row["device_verified"] for row in rows.values())
            and device.get("failing_known_device_log_gate") is True):
        # Future successful device sessions need their *own* cited receipts.
        for row in rows.values():
            if (row["device_verified"] and row["device_acceptance"].get(
                    "session_id") == real["owner_device_log_session"]):
                raise ValueError("reused_failing_device_session")
    return {"status": "GT_SOURCE_BACKED_RESTORATION_LEDGER_VALID",
            "original_source_sha_pinned": True,
            "workstreams": len(rows), "milestones": len(milestones),
            "source_owner_count": r0["serialised_owners"],
            "remaining_postvendor_dummy_material_docs":
                rows["P04"]["scope"]["custom_dummy_after_vendor_restorers"],
            "owner_device_water_error_count": r6["device_invalid_pass_count"],
            "device_proof_workstreams": sum(x["device_verified"] for x in rows.values()),
            "native_build_latest_result_unverified": milestones["M1"]["status"] != "complete"}


def _read_bounded(path: Path):
    if (not path.is_file() or path.is_symlink()
            or not 0 < path.stat().st_size <= MAX_JSON):
        raise ValueError("unsafe_or_oversized_plan_document")
    def no_duplicate_keys(items):
        data = {}
        for key, value in items:
            if key in data:
                raise ValueError("duplicate_json_key")
            data[key] = value
        return data
    raw = path.read_bytes()
    if not 0 < len(raw) <= MAX_JSON:
        raise ValueError("unsafe_or_oversized_plan_document")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys), raw


def _read(path: Path):
    """Read a complete logical ledger; preserve legacy single-file readers."""
    value, _ = _read_bounded(path)
    if not isinstance(value, dict) or "ledger_parts" not in value:
        return value
    import hashlib
    parts = value.pop("ledger_parts")
    if not isinstance(parts, list) or not 1 <= len(parts) <= 32:
        raise ValueError("invalid_ledger_parts")
    directory = path.parent / "ledger"
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("unsafe_ledger_directory")
    seen_paths = set()
    for entry in parts:
        if not isinstance(entry, dict) or set(entry) != {"path", "blob_sha", "keys"}:
            raise ValueError("invalid_ledger_part")
        name, sha, keys = entry["path"], entry["blob_sha"], entry["keys"]
        if (not isinstance(name, str)
                or re.fullmatch(r"ledger/[0-9]{8}-(common|plan|state)-[0-9]{2}\.json", name) is None
                or name in seen_paths
                or not isinstance(sha, str)
                or re.fullmatch(r"[0-9a-f]{40}", sha) is None
                or not isinstance(keys, list) or not keys
                or any(not isinstance(k, str) or not k for k in keys)
                or keys != sorted(set(keys))
                or "ledger_parts" in keys):
            raise ValueError("invalid_ledger_part")
        seen_paths.add(name)
        part, payload = _read_bounded(path.parent / name)
        actual_sha = hashlib.sha1(
            b"blob " + str(len(payload)).encode("ascii") + b"\0" + payload
        ).hexdigest()
        if actual_sha != sha:
            raise ValueError("ledger_part_blob_mismatch")
        if not isinstance(part, dict) or sorted(part) != keys:
            raise ValueError("ledger_part_keys_mismatch")
        if value.keys() & part.keys():
            raise ValueError("ledger_part_duplicate_key")
        value.update(part)
    return value

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", type=Path, default=Path("clients/GT/RESTORATION_PLAN.json"))
    ap.add_argument("--state", type=Path, default=Path("clients/GT/state.json"))
    ap.add_argument("--device-receipt", type=Path,
                    default=Path("clients/GT/evidence/20261112_cl_device_graphics_failure_receipt.json"))
    args = ap.parse_args()
    print("GT_RESTORATION_PLAN_CHECK " + json.dumps(
        check(_read(args.plan), _read(args.state), _read(args.device_receipt)),
        sort_keys=True))


if __name__ == "__main__":
    main()
