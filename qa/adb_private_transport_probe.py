"""Source-free app-private ADB transport discriminator; no Unity or RAFT data."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

PKG = "org.raft.qa.transport"
MODES = ("exec_in", "shell_no_pty")
SIZES = {"bundle": 5236210, "input.json": 200003}


def command(args, payload=None):
    try:
        with payload.open("rb") if payload else open("/dev/null", "rb") as f:
            r = subprocess.run(["adb", *args], stdin=f, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, timeout=75, check=False)
        return r.returncode, r.stdout[:4096]
    except subprocess.TimeoutExpired:
        return 124, b""
    except OSError:
        return 125, b""


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def probe(mode, name, path, call=command):
    assert mode in MODES and name in SIZES
    root = f"files/wm01-private/{mode}"
    remote = f"{root}/{name}"
    result = dict(mode=mode, file=name, size=path.stat().st_size,
                  phase="mkdir", rc=None, tmp_hash_exact=False,
                  final_hash_exact=False, passed=False)

    def step(phase, args, payload=None):
        result["phase"] = phase
        rc, stdout = call(args, payload)
        result["rc"] = rc
        return rc, stdout

    rc, _ = step("mkdir", ["shell", "-T", "run-as", PKG, "mkdir", "-p", root])
    if rc:
        return result
    shell = f"run-as {PKG} sh -c 'cat > {remote}.tmp'"
    args = ["exec-in", shell] if mode == "exec_in" else ["shell", "-T", shell]
    rc, _ = step("write", args, path)
    if rc:
        return result
    expected = digest(path)

    def exact(phase, p):
        rc, output = step(phase, ["exec-out", "run-as", PKG, "sha256sum", p])
        if rc:
            return False
        match = re.fullmatch(rb"([0-9a-f]{64})[ \t]+\*?" + re.escape(p.encode()) + rb"[\r\n]*", output)
        return bool(match and match[1].decode() == expected)

    result["tmp_hash_exact"] = exact("tmp_hash", remote + ".tmp")
    if not result["tmp_hash_exact"]:
        return result
    args = ["shell"] if mode == "exec_in" else ["shell", "-T"]
    rc, _ = step("rename", [*args, "run-as", PKG, "mv", remote + ".tmp", remote])
    if rc:
        return result
    result["final_hash_exact"] = exact("final_hash", remote)
    if not result["final_hash_exact"]:
        return result
    result.update(phase="complete", passed=True)
    return result


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "data"
        path.write_bytes(bytes(range(256)))
        sha = digest(path)
        for mode in MODES:
            def fake(args, payload):
                if "sha256sum" in args:
                    return 0, (sha + "  " + args[-1] + "\n").encode()
                if payload:
                    assert payload == path and args[0] == ("exec-in" if mode == "exec_in" else "shell")
                return 0, b""
            assert probe(mode, "bundle", path, fake)["passed"]
            def fail_write(args, payload):
                return (19, b"") if payload else fake(args, payload)
            r = probe(mode, "bundle", path, fail_write)
            assert r["phase"] == "write" and r["rc"] == 19 and not r["passed"]
            def bad_hash(args, payload):
                return (0, ("0" * 64 + "  " + args[-1] + "\n").encode()) if "sha256sum" in args else fake(args, payload)
            r = probe(mode, "bundle", path, bad_hash)
            assert r["phase"] == "tmp_hash" and r["rc"] == 0 and not r["passed"]
            def fail_final(args, payload):
                if "sha256sum" in args and not args[-1].endswith(".tmp"):
                    return 1, b""
                return fake(args, payload)
            r = probe(mode, "bundle", path, fail_final)
            assert r["phase"] == "final_hash" and r["tmp_hash_exact"] and not r["passed"]
    print("PASS_AUTHORED_TRANSPORT_CONTROLS=8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.out is None:
        p.error("--out required")
    with tempfile.TemporaryDirectory() as tmp:
        paths = {}
        for name, size in SIZES.items():
            path = Path(tmp) / name
            pattern = bytes(range(256))
            path.write_bytes((pattern * ((size + 255) // 256))[:size])
            paths[name] = path
        rows = [probe(mode, name, paths[name]) for mode in MODES for name in SIZES]
    passed = [mode for mode in MODES if all(r["passed"] for r in rows if r["mode"] == mode)]
    result = dict(status="OBSERVED_AUTHORED_TRANSPORT" if passed else "INCONCLUSIVE_TRANSPORT",
                  cases=rows, fully_passed_modes=passed, original_assets_loaded=False,
                  unity=False, physical_phone=False, XAPK=False)
    a.out.write_text(json.dumps(result, sort_keys=True) + "\n")
    print("QA_AUTHORED_ADB_TRANSPORT " + json.dumps(result, sort_keys=True))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
