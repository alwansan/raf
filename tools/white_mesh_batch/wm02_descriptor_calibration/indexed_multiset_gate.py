"""Source-free result admission for the authored indexed multiset canary.

The oracle is the authored integer pixel sequence, not a comparison between
potentially equally wrong outputs. Controls are synthetic fixtures only.
This does not launch Vulkan, verify process provenance, or validate Unity.
"""
import argparse
import copy
import json
import struct
import tempfile
import unittest
from pathlib import Path

PREFIX = "WM02_INDEXED_MULTISET_CALIBRATION "
STATUS = "OBSERVED_AUTHORED_VULKAN_INDEXED_MULTISET_UBO_CALIBRATION"
COUNTS = {"draws": 2, "indexed_draws": 2, "descriptor_sets_per_draw": 2,
          "partial_bind_calls": 3, "integer_pixels": 4,
          "exact_gpu_readback_words": 16, "descriptor_copies": 1,
          "validation_errors": 0}
TRUE = ("retained_set_raster_exact", "copied_set_base_retained",
        "updated_original_base_observed", "nonzero_buffer_memory_binding",
        "base_plus_dynamic_offset_verified", "post_record_pre_submit_host_write_observed",
        "record_time_values_rejected", "input_host_coherent", "output_host_coherent",
        "lavapipe", "khronos_validation_enabled")
FALSE = ("explicit_input_flush", "explicit_output_invalidate", "android_runtime",
         "actual_case2_values_verified", "game_runtime", "XAPK")
ARM = ("layer_interception_verified", "layer_snapshot_matches_gpu", "authored_layer_enabled")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "duplicate_json_key")
        obj[key] = value
    return obj


def read_bounded(path, maximum):
    require(path.is_file() and not path.is_symlink(), "missing_or_nonregular_file")
    with path.open("rb") as f:
        data = f.read(maximum + 1)
    require(len(data) <= maximum, "oversized_file")
    return data


def expected_arm(on):
    result = dict(COUNTS, status=STATUS, layer_snapshot_words=16 if on else 0)
    result.update({k: True for k in TRUE})
    result.update({k: False for k in FALSE})
    result.update({k: on for k in ARM})
    return result


def read_arm(path, on):
    raw = read_bounded(path, 16384).decode("utf-8", errors="strict")
    lines = raw.splitlines()
    require(len(lines) == 1 and lines[0].startswith(PREFIX), "log_shape")
    value = json.loads(lines[0][len(PREFIX):], object_pairs_hook=unique_object)
    expected = expected_arm(on)
    require(isinstance(value, dict) and value.keys() == expected.keys(), "log_schema")
    require(all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()),
            "log_value")
    return value


def oracle():
    # Separate source oracle: authored post-record writes for three disjoint
    # UBO ranges. Pixel order is set0(draw0), retained set1, set0(draw1), retained set1.
    words = [0xa101, 0xb202, 0xc303, 0xd404]
    return b"".join(struct.pack("<4I", *(w + i for w in words)) for i in (0, 1, 2, 1))


def verify(root):
    require(not (root / "capture" / "capture-error").exists(), "layer_capture_error")
    read_arm(root / "off.log", False)
    read_arm(root / "on.log", True)
    off = read_bounded(root / "off" / "gpu-readback.bin", 64)
    on = read_bounded(root / "on" / "gpu-readback.bin", 64)
    snap = read_bounded(root / "capture" / "snapshot.bin", 64)
    require(len(off) == len(on) == len(snap) == 64, "readback_size")
    require(off == on == snap, "readback_or_snapshot_mismatch")
    require(off == oracle(), "independent_integer_oracle_mismatch")
    # Admission of files is intentionally separate from proof of how they
    # were produced. A real runner must bind fresh paths, binaries and exit codes.
    return dict(status="ACCEPTED_WM02_AUTHORED_INDEXED_MULTISET_FILES",
                exact_words=16, indexed_draws_reported=2, partial_binds_reported=3,
                byte_equality=True, authored_integer_oracle_exact=True,
                retained_set_rows_exact=True, validation_errors_reported=0,
                execution_provenance_verified=False, actual_gpu_execution_verified=False,
                actual_case2_values_verified=False, android_runtime=False,
                game_runtime=False, white_mesh_repair_verified=False, XAPK=False)


class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ("off", "on", "capture"):
            (self.root / name).mkdir()
        # Fixed independent fixture; do not generate test bytes via oracle().
        row0 = bytes.fromhex("01a1000002b2000003c3000004d40000")
        row1 = bytes.fromhex("02a1000003b2000004c3000005d40000")
        row2 = bytes.fromhex("03a1000004b2000005c3000006d40000")
        self.good = row0 + row1 + row2 + row1
        self.write_all(self.good)
        for name, on in (("off", False), ("on", True)):
            self.write_log(name, expected_arm(on))

    def write_all(self, data):
        for name in ("off/gpu-readback.bin", "on/gpu-readback.bin", "capture/snapshot.bin"):
            (self.root / name).write_bytes(data)

    def write_log(self, name, obj):
        (self.root / (name + ".log")).write_text(PREFIX + json.dumps(obj) + "\n")

    def test_exact_fixture(self):
        result = verify(self.root)
        self.assertTrue(result["authored_integer_oracle_exact"])
        self.assertFalse(result["actual_gpu_execution_verified"])

    def test_all_equal_wrong(self):
        self.write_all(bytes(64))
        with self.assertRaisesRegex(ValueError, "integer_oracle"):
            verify(self.root)

    def test_retained_set_changed_all_equal(self):
        self.write_all(self.good[:48] + self.good[:16])
        with self.assertRaisesRegex(ValueError, "integer_oracle"):
            verify(self.root)

    def test_layer_changes_output(self):
        (self.root / "on/gpu-readback.bin").write_bytes(bytes(64))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            verify(self.root)

    def test_snapshot_wrong(self):
        (self.root / "capture/snapshot.bin").write_bytes(bytes(64))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            verify(self.root)

    def test_capture_failure(self):
        (self.root / "capture/capture-error").touch()
        with self.assertRaisesRegex(ValueError, "capture_error"):
            verify(self.root)

    def test_short_and_long(self):
        for n in (63, 65):
            self.write_all(bytes(n))
            with self.subTest(n=n), self.assertRaises(ValueError):
                verify(self.root)

    def test_missing_output(self):
        (self.root / "off/gpu-readback.bin").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            verify(self.root)

    def test_symlink_output(self):
        f = self.root / "capture/snapshot.bin"
        f.unlink()
        f.symlink_to(self.root / "off/gpu-readback.bin")
        with self.assertRaisesRegex(ValueError, "nonregular"):
            verify(self.root)

    def test_false_mode(self):
        self.write_log("off", expected_arm(True))
        with self.assertRaisesRegex(ValueError, "log_value"):
            verify(self.root)

    def test_noncoherent_or_invalid_validation(self):
        for key, value in (("input_host_coherent", False), ("validation_errors", 1),
                           ("validation_errors", False), ("indexed_draws", 2.0),
                           ("game_runtime", True), ("actual_case2_values_verified", True)):
            obj = expected_arm(True)
            obj[key] = value
            self.write_log("on", obj)
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "log_value"):
                verify(self.root)

    def test_duplicate_key(self):
        p = self.root / "on.log"
        p.write_text(p.read_text().rstrip()[:-1] + ', "draws": 2}\n')
        with self.assertRaisesRegex(ValueError, "duplicate_json_key"):
            verify(self.root)

    def test_extra_line_or_schema(self):
        p = self.root / "on.log"
        p.write_text(p.read_text() + "extra\n")
        with self.assertRaisesRegex(ValueError, "log_shape"):
            verify(self.root)
        obj = expected_arm(True)
        obj["unrecognized"] = False
        self.write_log("on", obj)
        with self.assertRaisesRegex(ValueError, "log_schema"):
            verify(self.root)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("controls", "verify"))
    p.add_argument("--root", type=Path)
    a = p.parse_args()
    if a.mode == "controls":
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        print(json.dumps(dict(status="AUTHORED_WM02_INDEXED_MULTISET_FILE_GATE_CONTROLS",
                              controls=result.testsRun, errors=len(result.errors), failures=len(result.failures),
                              synthetic_fixtures_only=True, actual_gpu_execution_verified=False,
                              game_runtime=False, XAPK=False), sort_keys=True))
        return 0 if result.wasSuccessful() else 2
    if a.root is None:
        p.error("--root is required for verify")
    try:
        print(json.dumps(verify(a.root), sort_keys=True))
        return 0
    except (ValueError, OSError, UnicodeError):
        print(json.dumps(dict(status="REJECTED_WM02_INDEXED_MULTISET_FILES", actual_gpu_execution_verified=False)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
