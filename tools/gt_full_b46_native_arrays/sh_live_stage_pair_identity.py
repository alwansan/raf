"""Private exact-byte stage-pair comparator, not a route or descriptor admission gate.

Caller must independently authenticate capture marker, static candidate provenance and
spirv-val results in the same run. No module bytes, hashes, paths or entry names are
included in the public aggregate. The fixtures are parser-only, not valid GPU shaders.
"""
import argparse
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_unity_live_graphics_canary.verify import inspect, binary

LIMIT = 1048576
FAMILIES = ("cpu_translated", "unity_static")
STAGES = ("vertex", "fragment")

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def read_file(root, name, limit):
    need(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}\.spv", name), "module_name")
    p = root / name
    need(p.is_file() and not p.is_symlink() and 0 < p.stat().st_size <= limit, "module_extent")
    b = p.read_bytes()
    need(0 < len(b) <= limit, "module_extent")
    return b

def load_pair(root, row):
    need(isinstance(row, dict) and set(row) == set(STAGES), "stage_population")
    out = []
    for stage, model in zip(STAGES, (0, 4)):
        s = row[stage]
        need(isinstance(s, dict) and set(s) == {"file", "entry", "sha256"}, "stage_schema")
        need(isinstance(s["entry"], str) and isinstance(s["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", s["sha256"]), "stage_pin")
        b = read_file(root, s["file"], LIMIT)
        need(hashlib.sha256(b).hexdigest() == s["sha256"], "stage_pin")
        inspect(b, model, s["entry"])
        out.append((b, s["entry"]))
    return tuple(out)

def compare(root, manifest):
    need(root.is_dir() and not root.is_symlink(), "private_root")
    need(isinstance(manifest, dict) and set(manifest) == {"live", "candidates"}, "manifest_schema")
    live = load_pair(root, manifest["live"])
    rows = manifest["candidates"]
    need(isinstance(rows, list) and 1 <= len(rows) <= 16, "candidate_bound")
    seen = set()
    result = {f: dict(candidates=0, vertex_equal=0, fragment_equal=0, pair_equal=0,
                      vertex_only=0, fragment_only=0, neither=0) for f in FAMILIES}
    for row in rows:
        need(isinstance(row, dict) and set(row) == {"family", "route", "stages"}, "candidate_schema")
        f, r = row["family"], row["route"]
        need(f in FAMILIES and isinstance(r, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,48}", r), "candidate_identity")
        need((f, r) not in seen, "duplicate_candidate")
        seen.add((f, r))
        candidate = load_pair(root, row["stages"])
        v, p = live[0] == candidate[0], live[1] == candidate[1]
        q = result[f]
        q["candidates"] += 1
        q["vertex_equal"] += int(v)
        q["fragment_equal"] += int(p)
        q["pair_equal"] += int(v and p)
        q["vertex_only"] += int(v and not p)
        q["fragment_only"] += int(p and not v)
        q["neither"] += int(not v and not p)
    for q in result.values():
        need(q["candidates"] == q["pair_equal"] + q["vertex_only"] + q["fragment_only"] + q["neither"], "partition")
        q["ambiguous_pair"] = q["pair_equal"] > 1
        q["unique_pair_byte_match"] = q["pair_equal"] == 1
        q["split_stage_match_without_pair"] = q["pair_equal"] == 0 and q["vertex_equal"] > 0 and q["fragment_equal"] > 0
    return dict(scope="private_stage_pair_byte_comparison_only", families=result,
                candidate_provenance_verified=False, capture_provenance_verified=False,
                original_binary_module_identity_verified=False, runtime_route_verified=False,
                actual_runtime_descriptor_values_verified=False, production=False, device=False, XAPK=False)

class Controls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.live = self.pair("live")
    def module(self, name, model, loc, variant=0):
        b = bytearray(binary(model, loc))
        b[8:12] = variant.to_bytes(4, "little")
        b = bytes(b)
        f = name + ".spv"
        (self.root / f).write_bytes(b)
        return dict(file=f, entry="main", sha256=hashlib.sha256(b).hexdigest())
    def pair(self, name, v=0, f=0):
        return dict(vertex=self.module(name+"-v", 0, [], v), fragment=self.module(name+"-f", 4, [0], f))
    def candidate(self, route, v=0, f=0, family="unity_static"):
        return dict(route=route, family=family, stages=self.pair(route, v, f))
    def run_rows(self, *rows):
        return compare(self.root, dict(live=self.live, candidates=list(rows)))
    def test_pair(self):
        q=self.run_rows(self.candidate("a"))
        self.assertTrue(q["families"]["unity_static"]["unique_pair_byte_match"])
        self.assertFalse(q["runtime_route_verified"])
    def test_ambiguous(self):
        q=self.run_rows(self.candidate("a"),self.candidate("b"))["families"]["unity_static"]
        self.assertEqual(q["pair_equal"],2)
        self.assertTrue(q["ambiguous_pair"])
        self.assertFalse(q["unique_pair_byte_match"])
    def test_split(self):
        q=self.run_rows(self.candidate("a",0,1),self.candidate("b",1,0))["families"]["unity_static"]
        self.assertTrue(q["split_stage_match_without_pair"])
        self.assertEqual(q["pair_equal"],0)
    def test_neither(self):
        self.assertEqual(self.run_rows(self.candidate("a",1,1))["families"]["unity_static"]["neither"],1)
    def test_families_separate(self):
        q=self.run_rows(self.candidate("a",0,1),self.candidate("b",1,0,"cpu_translated"))["families"]
        self.assertFalse(any(x["split_stage_match_without_pair"] for x in q.values()))
    def test_duplicate(self):
        a=self.candidate("a")
        with self.assertRaisesRegex(ValueError,"duplicate_candidate"): self.run_rows(a,a)
    def test_hash_drift(self):
        a=self.candidate("a")
        a["stages"]["vertex"]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"stage_pin"): self.run_rows(a)
    def test_stage_swap(self):
        a=self.candidate("a")
        a["stages"]["vertex"],a["stages"]["fragment"]=a["stages"]["fragment"],a["stages"]["vertex"]
        with self.assertRaisesRegex(ValueError,"entry_model"): self.run_rows(a)
    def test_path_escape(self):
        a=self.candidate("a")
        a["stages"]["vertex"]["file"]="../a.spv"
        with self.assertRaisesRegex(ValueError,"module_name"): self.run_rows(a)
    def test_symlink(self):
        a=self.candidate("a")
        p=self.root/a["stages"]["vertex"]["file"]
        p.unlink();p.symlink_to(self.root/self.live["vertex"]["file"])
        with self.assertRaisesRegex(ValueError,"module_extent"): self.run_rows(a)
    def test_empty(self):
        with self.assertRaisesRegex(ValueError,"candidate_bound"): self.run_rows()
    def test_wrong_entry(self):
        a=self.candidate("a");a["stages"]["vertex"]["entry"]="other"
        with self.assertRaisesRegex(ValueError,"entry_model"): self.run_rows(a)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    p.add_argument("--root",type=Path)
    p.add_argument("--manifest",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful(): print("GT_SH_LIVE_STAGE_PAIR_IDENTITY_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        need(a.manifest.is_file() and not a.manifest.is_symlink() and 0<a.manifest.stat().st_size<=65536,"manifest_extent")
        q=compare(a.root,json.loads(a.manifest.read_bytes()))
        with a.out.open("x") as f: json.dump(q,f,sort_keys=True)
        print("GT_SH_LIVE_STAGE_PAIR_IDENTITY "+json.dumps(q,sort_keys=True))
    except Exception as e:
        reason=str(e)
        print("GT_SH_LIVE_STAGE_PAIR_INCONCLUSIVE="+(reason if re.fullmatch(r"[a-z0-9_]{1,80}",reason) else "other"))
        raise SystemExit(2) from None

if __name__=="__main__":main()
