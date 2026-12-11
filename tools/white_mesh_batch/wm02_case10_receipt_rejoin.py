"""Case10 aggregate-only rejoin of already verified private guest evidence.

No GPU execution, no replacement of the normal guest verifier, no public
packet, digest or frame data. Both camera modes must use the same APK.
"""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

RASTER_BYTES = 48 * 128 * 128 * 4
JSON_LIMIT = 8 * 1024 * 1024
HEX = re.compile(r"[0-9a-f]{64}\Z")
TRANSPORT = ("process_exit_observed", "clean_exit", "four_input_byte_comparisons",
             "layer_disabled_exact", "raster_pulled")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_bounded(path, limit):
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    need(len(raw) <= limit, "private_file_bound")
    return raw


def read_json(path):
    return json.loads(read_bounded(path, JSON_LIMIT))


def rejoin(root, packet, summary, run, mode, *, measure, check_arm):
    """Return APK digest privately; only call after the normal guest verifier."""
    need(type(mode) is int and mode in (0, 1), "mode")
    raw = read_bounded(root / "input.json", JSON_LIMIT)
    p = json.loads(raw)
    r = read_json(root / "receipt.json")
    g = read_json(root / "guest-safe.json")
    d = read_json(root / "boot-diagnostic-safe.json")
    need(p == packet and all(x["run_id"] == run for x in (p, r, g, summary)), "run_packet")
    need(all(type(x["case_index"]) is int and x["case_index"] == 10 and
             type(x["diagnostic_camera_mode"]) is int and x["diagnostic_camera_mode"] == mode
             for x in (p, r, summary)), "case_mode")
    need(r["input_sha256"] == hashlib.sha256(raw).hexdigest(), "input_digest")
    apk = g["apk_sha256"]
    need(type(apk) is str and HEX.fullmatch(apk) and d["apk_sha256"] == apk and
         type(d["exit"]) is int and d["exit"] == 0, "apk_transport")
    need(g["android_api"] == 30 and g["requested_gpu"] == "lavapipe" and
         all(g[k] is True for k in TRANSPORT), "transport")
    need(r["status"] == "OBSERVED" and r["phase"] == "complete" and
         r["unity_version"] == "2021.3.45f2" and r["guest_api"] == 30 and
         r["backend"] == "Vulkan" and r["device_family"] == "lavapipe" and
         r["graphics_multi_threaded"] is False and
         r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True and
         r["width"] == r["height"] == 128 and len(r["arms"]) == len(p["arms"]) == 3,
         "guest_environment")
    for x, z in zip(r["arms"], p["arms"], strict=True):
        check_arm(x, z, p["depth"], batch=True)
        need(x["camera_bounds_inside_frustum_views"] == x["camera_pose_exact_views"] == 2,
             "camera_arm")
    raster = read_bounded(root / "traced-raster.rgba", RASTER_BYTES)
    need(len(raster) == RASTER_BYTES, "raster_length")
    rows = measure(r["arms"], raster)
    need(rows == summary["views"], "raster_summary")
    return apk


def same_apk(a, b):
    need(type(a) is str and HEX.fullmatch(a) and a == b, "camera_apk_mismatch")


class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.p = dict(run_id="1-1", case_index=10, diagnostic_camera_mode=0, depth=10,
                      arms=[dict(name=n) for n in ("A", "B", "rollback")])
        self.write("input.json", self.p)
        self.r = dict(self.p, input_sha256=hashlib.sha256((self.root / "input.json").read_bytes()).hexdigest(),
                      status="OBSERVED", phase="complete", unity_version="2021.3.45f2",
                      guest_api=30, backend="Vulkan", device_family="lavapipe", graphics_multi_threaded=False,
                      android_player=True, linear=True, all_bundles_unloaded=True, width=128, height=128,
                      arms=[dict(x, camera_bounds_inside_frustum_views=2, camera_pose_exact_views=2)
                            for x in self.p["arms"]])
        self.g = dict(run_id="1-1", apk_sha256="a"*64, android_api=30, requested_gpu="lavapipe",
                      **{k: True for k in TRANSPORT})
        self.d = dict(apk_sha256="a"*64, exit=0)
        self.write("receipt.json", self.r)
        self.write("guest-safe.json", self.g)
        self.write("boot-diagnostic-safe.json", self.d)
        (self.root / "traced-raster.rgba").write_bytes(b"\0" * RASTER_BYTES)
        self.s = dict(run_id="1-1", case_index=10, diagnostic_camera_mode=0, views=[{"view": 0}, {"view": 1}])
        self.arm_checks = 0

    def write(self, file, obj):
        (self.root / file).write_text(json.dumps(obj, sort_keys=True) + "\n")

    def arm(self, x, z, depth, *, batch):
        need(x["name"] == z["name"] and depth == 10 and batch is True, "fixture_arm")
        self.arm_checks += 1

    def measure(self, arms, raw):
        # Stub: not a guest frame oracle or raster test.
        need(len(arms) == 3 and raw == b"\0" * RASTER_BYTES, "fixture_measure")
        return [{"view": 0}, {"view": 1}]

    def run_gate(self):
        return rejoin(self.root, self.p, self.s, "1-1", 0, measure=self.measure, check_arm=self.arm)

    def test_exact(self):
        self.assertEqual(self.run_gate(), "a"*64)
        self.assertEqual(self.arm_checks, 3)
        same_apk("a"*64, "a"*64)

    def test_input_bytes_not_just_json(self):
        path = self.root / "input.json"
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "input_digest"): self.run_gate()

    def test_wrong_run_and_mode(self):
        for k, v in (("run_id", "2-1"), ("diagnostic_camera_mode", 1), ("diagnostic_camera_mode", False)):
            self.write("receipt.json", dict(self.r, **{k: v}))
            with self.assertRaises(ValueError): self.run_gate()

    def test_apk(self):
        self.write("boot-diagnostic-safe.json", dict(self.d, apk_sha256="b"*64))
        with self.assertRaisesRegex(ValueError, "apk_transport"): self.run_gate()
        with self.assertRaisesRegex(ValueError, "camera_apk_mismatch"): same_apk("a"*64, "b"*64)

    def test_transport(self):
        self.write("guest-safe.json", dict(self.g, raster_pulled=False))
        with self.assertRaisesRegex(ValueError, "transport"): self.run_gate()

    def test_camera_and_environment(self):
        self.write("receipt.json", dict(self.r, graphics_multi_threaded=True))
        with self.assertRaisesRegex(ValueError, "guest_environment"): self.run_gate()
        self.r["arms"][0]["camera_pose_exact_views"] = 1
        self.write("receipt.json", self.r)
        with self.assertRaisesRegex(ValueError, "camera_arm"): self.run_gate()

    def test_summary_mismatch(self):
        self.s["views"][1]["view"] = 0
        with self.assertRaisesRegex(ValueError, "raster_summary"): self.run_gate()

    def test_raster_length(self):
        for n in (RASTER_BYTES-1, RASTER_BYTES+1):
            (self.root / "traced-raster.rgba").write_bytes(b"\0" * n)
            with self.assertRaises(ValueError): self.run_gate()


if __name__ == "__main__":
    unittest.main()
