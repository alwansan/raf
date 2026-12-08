"""Independent full-scene ABA raster admission. No source acquisition.

This checks private evidence consistency, not the authenticity of the source or
the runtime collector. A passing result is NOT an in-game proof by itself.
All digests below must come from independent same-export/runtime receipts.
Only aggregate counts are returned; raw frames and masks never leave the runner.
"""
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

HEX = re.compile(r"[0-9a-f]{64}\Z")
ARMS = ("A", "B", "R")
INVARIANTS = ("source_scene_sha", "export_scene_sha", "loaded_scene_graph_sha",
              "target_renderer_sha", "geometry_sha", "camera_sha",
              "effective_lighting_sha", "material_bindings_sha",
              "render_settings_sha", "frame_state_sha", "runtime_build_sha",
              "control_renderer_sha", "target_attribution_sha")
MAX_PIXELS = 1920 * 1080
MIN_BASELINE_WHITE = 64
MIN_RECOVERY_PERCENT = 50

def require(ok, code):
    if not ok:
        raise ValueError(code)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify(meta, raw):
    """raw maps arm to (RGB24, RGB24 repeat, target mask, control mask)."""
    require(meta.get("schema") == 1, "schema")
    require(meta.get("scene_scope") == "full_original_game_scene", "not_full_scene")
    require(meta.get("android") is True and meta.get("graphics_api") == "Vulkan", "not_android_vulkan")
    require(meta.get("intervention") == "shader_only", "not_single_shader_intervention")
    require(meta.get("original_scene_admission_verified") is True and
            meta.get("runtime_target_attribution_verified") is True and
            meta.get("actual_light_values_observed") is True and
            meta.get("actual_material_bindings_observed") is True and
            meta.get("observed_program_identity_verified") is True and
            meta.get("observer_raster_parity_verified") is True, "missing_independent_admission")
    require(set(meta.get("arms", {})) == set(ARMS) and set(raw) == set(ARMS), "arm_set")
    w, h = meta.get("width"), meta.get("height")
    require(type(w) is int and type(h) is int and 0 < w <= 1920 and
            0 < h <= 1080 and w*h <= MAX_PIXELS, "frame_size")
    n = w*h
    arms = meta["arms"]
    for field in INVARIANTS:
        vals = [arms[a].get(field) for a in ARMS]
        require(all(isinstance(v, str) and HEX.fullmatch(v) for v in vals), "missing_" + field)
        require(vals[0] == vals[1] == vals[2], "changed_" + field)
    programs = [arms[a].get("observed_program_sha") for a in ARMS]
    require(all(isinstance(v, str) and HEX.fullmatch(v) for v in programs), "missing_program")
    require(programs[0] == programs[2] and programs[0] != programs[1], "not_program_aba")
    for a in ARMS:
        frame, repeat, target, control = raw[a]
        require(len(frame) == len(repeat) == 3*n and len(target) == len(control) == n, "payload_size")
        require(frame == repeat, "unstable_repeat_" + a)
        require(set(target) <= {0,1} and set(control) <= {0,1}, "mask_encoding")
        require(any(target) and any(control) and not any(t and c for t,c in zip(target,control)), "mask_empty_or_overlap")
        for field, data in zip(("frame_sha","repeat_sha","target_mask_sha","control_mask_sha"),raw[a]):
            require(arms[a].get(field) == digest(data), "payload_digest_" + field)
    a,b,r = (raw[x] for x in ARMS)
    require(a[0] == r[0], "rollback_frame_drift")
    require(a[2] == b[2] == r[2], "target_coverage_drift")
    require(a[3] == b[3] == r[3], "control_coverage_drift")
    counts = dict(target_pixels=sum(a[2]), control_pixels=sum(a[3]),
                  baseline_white=0, white_to_chromatic=0, new_white=0,
                  new_magenta=0, white_to_black=0, outside_target_delta=0,
                  control_delta=0)
    def white(p): return min(p) >= 240 and max(p)-min(p) <= 8
    def chromatic(p): return max(p)-min(p) >= 16 and max(p) >= 32 and not magenta(p)
    def magenta(p): return p[0] >= 220 and p[2] >= 220 and p[1] <= 48
    for i,(t,c) in enumerate(zip(a[2],a[3])):
        x,y = a[0][3*i:3*i+3], b[0][3*i:3*i+3]
        if c and x != y: counts["control_delta"] += 1
        if not t:
            if x != y: counts["outside_target_delta"] += 1
            continue
        if white(x):
            counts["baseline_white"] += 1
            if chromatic(y): counts["white_to_chromatic"] += 1
            if max(y) <= 16: counts["white_to_black"] += 1
        if not white(x) and white(y): counts["new_white"] += 1
        if not magenta(x) and magenta(y): counts["new_magenta"] += 1
    require(counts["baseline_white"] >= MIN_BASELINE_WHITE, "baseline_not_white")
    require(counts["white_to_chromatic"] * 100 >= MIN_RECOVERY_PERCENT * counts["baseline_white"], "no_chromatic_recovery")
    require(not any(counts[k] for k in ("new_white","new_magenta","white_to_black","control_delta","outside_target_delta")), "regression_or_unstable_scene")
    return {"status":"PASS_RASTER_CONSISTENCY_ONLY", **counts,
            "in_game_proof_admitted":False, "original_payload_exported":False,
            "distribution_authorized":False, "XAPK":False}

def load(directory):
    root = Path(directory).resolve(strict=True)
    require(root.is_dir(), "input_not_directory")
    def safe(name, limit):
        p = root / name
        require(p.is_file() and not p.is_symlink() and p.resolve().parent == root, "unsafe_path")
        require(p.stat().st_size <= limit, "input_bound")
        return p.read_bytes()
    meta = json.loads(safe("receipt.json",65536))
    raw = {a:tuple(safe(a+s,MAX_PIXELS*3) for s in (".rgb",".repeat.rgb",".target.mask",".control.mask")) for a in ARMS}
    return verify(meta,raw)

class Controls(unittest.TestCase):
    def fixture(self):
        a = bytes([255,255,255])*64 + bytes([45,70,100, 40,40,40])
        b = bytes([120,70,25])*64 + bytes([45,70,100, 40,40,40])
        raw = {x:(f,f,bytes([1])*64+bytes([0,0]),bytes([0])*64+bytes([1,0])) for x,f in zip(ARMS,(a,b,a))}
        meta = {"schema":1,"scene_scope":"full_original_game_scene","android":True,
                "graphics_api":"Vulkan","intervention":"shader_only",
                "original_scene_admission_verified":True,"runtime_target_attribution_verified":True,
                "actual_light_values_observed":True,"actual_material_bindings_observed":True,
                "observed_program_identity_verified":True,"observer_raster_parity_verified":True,"width":66,"height":1,"arms":{}}
        for x in ARMS:
            m = {k:"1"*64 for k in INVARIANTS}
            m["observed_program_sha"] = ("2" if x == "B" else "3")*64
            meta["arms"][x] = m
        self.rehash(meta,raw)
        return meta,raw
    def rehash(self,m,r):
        for a in ARMS:
            for k,v in zip(("frame_sha","repeat_sha","target_mask_sha","control_mask_sha"),r[a]):
                m["arms"][a][k] = digest(v)
    def reject(self,mutator,code):
        m,r=self.fixture()
        mutator(m,r)
        with self.assertRaisesRegex(ValueError,code):
            verify(m,r)
    def test_good_is_not_proof(self):
        m,r=self.fixture()
        x=verify(m,r)
        self.assertEqual(x["white_to_chromatic"],64)
        self.assertFalse(x["in_game_proof_admitted"])
    def test_reduced_scene(self):
        self.reject(lambda m,r:m.update(scene_scope="reduced_scene"),"not_full_scene")
    def test_missing_actual_light(self):
        self.reject(lambda m,r:m.update(actual_light_values_observed=False),"missing_independent_admission")
    def test_lighting_drift(self):
        self.reject(lambda m,r:m["arms"]["B"].update(effective_lighting_sha="9"*64),"changed_effective_lighting")
    def test_material_drift(self):
        self.reject(lambda m,r:m["arms"]["B"].update(material_bindings_sha="9"*64),"changed_material_bindings")
    def test_camera_drift(self):
        self.reject(lambda m,r:m["arms"]["B"].update(camera_sha="9"*64),"changed_camera")
    def test_scene_drift(self):
        self.reject(lambda m,r:m["arms"]["B"].update(loaded_scene_graph_sha="9"*64),"changed_loaded_scene_graph")
    def test_same_program(self):
        self.reject(lambda m,r:m["arms"]["B"].update(observed_program_sha="3"*64),"not_program_aba")
    def test_unstable_repeat(self):
        def mut(m,r): r["B"]=(r["B"][0],r["A"][0],*r["B"][2:]);self.rehash(m,r)
        self.reject(mut,"unstable_repeat")
    def test_bad_rollback(self):
        def mut(m,r): r["R"]=r["B"];self.rehash(m,r)
        self.reject(mut,"rollback_frame_drift")
    def test_coverage_drift(self):
        def mut(m,r): r["B"]=(*r["B"][:2],bytes([1])*64+bytes([0,1]),r["B"][3]);self.rehash(m,r)
        self.reject(mut,"target_coverage_drift")
    def test_control_drift(self):
        def mut(m,r):
            f=bytearray(r["B"][0]);f[192]=46;r["B"]=(bytes(f),bytes(f),*r["B"][2:]);self.rehash(m,r)
        self.reject(mut,"regression_or_unstable_scene")
    def test_outside_target_drift(self):
        def mut(m,r):
            f=bytearray(r["B"][0]);f[195]=41;r["B"]=(bytes(f),bytes(f),*r["B"][2:]);self.rehash(m,r)
        self.reject(mut,"regression_or_unstable_scene")
    def test_no_recovery(self):
        def mut(m,r):r["B"]=r["A"];self.rehash(m,r)
        self.reject(mut,"no_chromatic_recovery")
    def test_digest_mismatch(self):
        self.reject(lambda m,r:m["arms"]["B"].update(frame_sha="0"*64),"payload_digest")
    def test_non_vulkan(self):
        self.reject(lambda m,r:m.update(graphics_api="OpenGLES3"),"not_android_vulkan")
    def test_missing_observer_parity(self):
        self.reject(lambda m,r:m.update(observer_raster_parity_verified=False),"missing_independent_admission")
    def test_one_pixel_is_not_recovery(self):
        def mut(m,r):
            f=r["B"][0][:3]+r["A"][0][3:];r["B"]=(f,f,*r["B"][2:]);self.rehash(m,r)
        self.reject(mut,"no_chromatic_recovery")
    def test_missing_attribution(self):
        self.reject(lambda m,r:m.update(runtime_target_attribution_verified=False),"missing_independent_admission")

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif len(sys.argv) == 2:
        try:
            print(json.dumps(load(sys.argv[1]),sort_keys=True))
        except (ValueError,OSError,KeyError,TypeError) as exc:
            # Do not print paths or original private values.
            print(json.dumps({"status":"REJECTED","error_code":str(exc) if type(exc) is ValueError and re.fullmatch(r"[a-zA-Z0-9_]+",str(exc)) else "invalid_input"}))
            sys.exit(1)
    else:
        sys.exit("usage: proof_gate.py --self-test | PRIVATE_RECEIPT_DIRECTORY")
