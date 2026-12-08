"""Source-free Unity toolchain manifest and package-lock closure observation."""
import argparse
import hashlib
import json
import re
import unittest
from collections import deque
from pathlib import Path

MANIFEST = b'{\n  "dependencies": {\n    "com.unity.toolchain.linux-x86_64": "2.0.11"\n  }\n}\n'
MANIFEST_SHA = "cf8e09c6c02d7e65bcdce4bb700b86de9757104be33a94ab5bc5a77561e9c011"
ROOT = "com.unity.toolchain.linux-x86_64"
ROOT_VERSION = "2.0.11"
VERSION = b"m_EditorVersion: 2021.3.45f2\n"
FILES = ("Assets/Editor/GTGradientTextureNative.cs", "Assets/GTTextureReferenceWitness.cs")
FIXTURES = ("fixture.png", "fixture.raw", "texture-query.json")
NAME_RE = re.compile(r"com\.unity\.[a-z0-9][a-z0-9._-]{0,95}")
VERSION_RE = re.compile(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}(?:-[a-z0-9.-]{1,32})?")

def need(ok, code):
    if not ok:
        raise ValueError(code)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def read(p, limit):
    need(p.is_file() and not p.is_symlink() and 0 < p.stat().st_size <= limit, "bounded_file")
    return p.read_bytes()

def unique(pairs):
    d = {}
    for k, v in pairs:
        need(k not in d, "duplicate_key")
        d[k] = v
    return d

def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)

def lock_graph(raw):
    d = parse(raw)
    need(type(d) is dict and set(d) == {"dependencies"}, "lock_top_level")
    deps = d["dependencies"]
    need(type(deps) is dict and 1 <= len(deps) <= 32 and ROOT in deps, "lock_population")
    rows = {}
    for name, v in deps.items():
        need(NAME_RE.fullmatch(name) is not None, "package_name")
        need(type(v) is dict and set(v) in ({"version", "depth", "source", "dependencies", "url"}, {"version", "depth", "source", "dependencies"}), "lock_entry_schema")
        need(type(v["version"]) is str and VERSION_RE.fullmatch(v["version"]) is not None, "package_version")
        need(type(v["depth"]) is int and 0 <= v["depth"] <= 16, "package_depth")
        need(v["source"] in ("registry", "builtin"), "package_source")
        need((v["source"] == "registry" and v.get("url") == "https://packages.unity.com") or (v["source"] == "builtin" and "url" not in v), "package_registry")
        edges = v["dependencies"]
        need(type(edges) is dict and len(edges) <= 32, "package_edges")
        need(all(NAME_RE.fullmatch(k) and type(x) is str and VERSION_RE.fullmatch(x) for k, x in edges.items()), "edge_identity")
        rows[name] = {"version": v["version"], "depth": v["depth"], "source": v["source"], "dependencies": edges}
    need(rows[ROOT]["version"] == ROOT_VERSION and rows[ROOT]["depth"] == 0, "root_pin")
    distance = {ROOT: 0}
    queue = deque([ROOT])
    while queue:
        name = queue.popleft()
        for target, version in rows[name]["dependencies"].items():
            need(target in rows and rows[target]["version"] == version, "edge_resolution")
            if target not in distance:
                distance[target] = distance[name] + 1
                queue.append(target)
    need(set(distance) == set(rows), "unreachable_package")
    need(all(distance[k] == v["depth"] for k, v in rows.items()), "depth_mismatch")
    return rows

def snapshot(project, private):
    need(sha(MANIFEST) == MANIFEST_SHA and len(MANIFEST) == 77, "manifest_constant")
    need(read(project / "Packages/manifest.json", 65536) == MANIFEST, "preseed_manifest")
    need(read(project / "ProjectSettings/ProjectVersion.txt", 4096) == VERSION, "preseed_version")
    need(not (project / "Packages/packages-lock.json").exists(), "preexisting_lock")
    return {"runId": parse(read(private / "texture-query.json", 65536))["runId"],
            "code": {f: sha(read(project / f, 1048576)) for f in FILES},
            "private": {f: sha(read(private / f, 1048576)) for f in FIXTURES}}

def verify(project, private, before):
    need(before["runId"] == parse(read(private / "texture-query.json", 65536))["runId"], "run_identity")
    need(set(before["code"]) == set(FILES) and set(before["private"]) == set(FIXTURES), "input_population")
    need(all(sha(read(project / f, 1048576)) == v for f, v in before["code"].items()), "code_drift")
    need(all(sha(read(private / f, 1048576)) == v for f, v in before["private"].items()), "fixture_drift")
    need({f.relative_to(project).as_posix() for f in (project / "Assets").rglob("*.cs")} == set(FILES), "script_population")
    need(not any((project / "Assets").rglob("*.dll")), "dll_population")
    m = read(project / "Packages/manifest.json", 65536)
    v = read(project / "ProjectSettings/ProjectVersion.txt", 4096)
    need(m == MANIFEST, "manifest_mutation")
    need(re.fullmatch(rb"m_EditorVersion: 2021\.3\.45f2\r?\n(?:m_EditorVersionWithRevision: 2021\.3\.45f2 \([0-9a-f]{12}\)\r?\n)?", v), "version_mutation")
    lock = read(project / "Packages/packages-lock.json", 262144)
    rows = lock_graph(lock)
    return {"scope": "source_free_preseeded_toolchain_lock_observation", "manifest_exact": True,
            "manifest_sha256": sha(m), "manifest_bytes": len(m), "code_exact": True, "fixtures_exact": True,
            "version_normalized": True, "lock_sha256": sha(lock), "lock_bytes": len(lock),
            "package_count": len(rows), "packages": rows, "original_inputs_acquired": False,
            "original_manifest_equivalence_verified": False, "config_admission_relaxed": False,
            "original_pointer_remapped": False, "production": False, "device": False, "XAPK": False}

class Controls(unittest.TestCase):
    def fixture(self):
        return {"dependencies": {
            ROOT: {"version": ROOT_VERSION, "depth": 0, "source": "registry", "dependencies": {"com.unity.sysroot": "2.0.1"}, "url": "https://packages.unity.com"},
            "com.unity.sysroot": {"version": "2.0.1", "depth": 1, "source": "registry", "dependencies": {}, "url": "https://packages.unity.com"}}}
    def admit(self, d):
        return lock_graph(json.dumps(d).encode())
    def test_manifest(self):
        self.assertEqual((len(MANIFEST), sha(MANIFEST)), (77, MANIFEST_SHA))
    def test_positive(self):
        self.assertEqual(len(self.admit(self.fixture())), 2)
    def test_architecture_underscore(self):
        self.assertIsNotNone(NAME_RE.fullmatch(ROOT))
        self.assertIsNotNone(NAME_RE.fullmatch("com.unity.sysroot.linux-x86_64"))
        self.assertIsNone(NAME_RE.fullmatch("com.unity.pkg/unknown"))
    def test_duplicate(self):
        with self.assertRaises(ValueError): parse(b'{"dependencies":{},"dependencies":{}}')
    def test_version(self):
        d = self.fixture(); d["dependencies"][ROOT]["version"] = "2.0.12"
        with self.assertRaises(ValueError): self.admit(d)
    def test_edge_version(self):
        d = self.fixture(); d["dependencies"]["com.unity.sysroot"]["version"] = "2.0.2"
        with self.assertRaises(ValueError): self.admit(d)
    def test_edge_missing(self):
        d = self.fixture(); del d["dependencies"]["com.unity.sysroot"]
        with self.assertRaises(ValueError): self.admit(d)
    def test_registry(self):
        d = self.fixture(); d["dependencies"][ROOT]["url"] = "https://example.com"
        with self.assertRaises(ValueError): self.admit(d)
    def test_unreachable(self):
        d = self.fixture(); d["dependencies"][ROOT]["dependencies"] = {}
        with self.assertRaises(ValueError): self.admit(d)
    def test_depth(self):
        d = self.fixture(); d["dependencies"]["com.unity.sysroot"]["depth"] = 2
        with self.assertRaises(ValueError): self.admit(d)
    def test_source(self):
        d = self.fixture(); d["dependencies"][ROOT]["source"] = "git"
        with self.assertRaises(ValueError): self.admit(d)
    def test_unknown_key(self):
        d = self.fixture(); d["dependencies"][ROOT]["extra"] = True
        with self.assertRaises(ValueError): self.admit(d)
    def test_bad_name(self):
        d = self.fixture(); d["dependencies"]["private/package"] = d["dependencies"].pop("com.unity.sysroot")
        with self.assertRaises(ValueError): self.admit(d)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("selftest", "snapshot", "verify"))
    p.add_argument("--project", type=Path)
    p.add_argument("--private", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.mode == "selftest":
        r = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful(): print("GT_TOOLCHAIN_PRESEED_CONTROLS_PASS=" + str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        before = a.private / "toolchain-before.json"
        if a.mode == "snapshot":
            before.write_text(json.dumps(snapshot(a.project, a.private), sort_keys=True))
        else:
            q = verify(a.project, a.private, parse(read(before, 65536)))
            a.out.write_text(json.dumps(q, sort_keys=True))
            print("GT_TOOLCHAIN_PRESEED_CENSUS " + json.dumps(q, sort_keys=True))
    except Exception as e:
        code = str(e)
        print("GT_TOOLCHAIN_PRESEED_INCONCLUSIVE=" + (code if re.fullmatch(r"[a-z_]{1,80}", code) else "other"))
        raise SystemExit(2) from None

if __name__ == "__main__":
    main()
