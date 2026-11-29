#!/usr/bin/env python3
"""Byte admission of the three pinned public build-112 OBB transport parts.

No installation, execution, archive extraction, alternative XAPK or APK download,
or artifact upload. All downloaded and assembled files are temporary.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = "alwansan/raf"
TAG = "android-early-test-44053092399-1"
SOURCE = "f5115a4eb3593e91228d2f05727604ab69b1eaf6"
RELEASE_ID = 448643340
OBB = "main.112.com.alwansan.raft.androidtest.obb"
TOTAL = 2328611160
DIGEST = "62fe4d5d136911a0b5f96780df41929d1bb727d32406a2c10c95ce364bdd450a"
# name, byte length, SHA-256, immutable asset ID
PARTS = (
    (OBB + ".part001", 1073741824, "4e5650034850a80360b72486c975ebf01477724b62f1b5ddf6d673cf2b3d24e2", 759103169),
    (OBB + ".part002", 1073741824, "438e258064a698e88975cc0fa5ac578e20f1b6ae19ff3fedfd8d8990695c9142", 759105533),
    (OBB + ".part003", 181127512, "7f661a6a44ae76030c1eb152090dd37c80eb87bc75901bada4fbc3d8523af5a9", 759105959),
)
METADATA = (
    ("delivery.json", 2171, "e9da140890285fa2006741ba61eea46699ed5e381cf5bdea46a3e0f0859c0acc", 759103127),
    ("SHA256SUMS", 730, "df01ee1be493bff25e10aef09f96263aa65d0d168419189576bf239625516644", 759103098),
)
BLOCK = 8 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(path, size, digest):
    require(path.is_file() and not path.is_symlink(), f"Missing or unsafe file: {path.name}")
    require(path.stat().st_size == size, f"Length mismatch: {path.name}")
    h = hashlib.sha256()
    count = 0
    with path.open("rb") as stream:
        while block := stream.read(BLOCK):
            h.update(block)
            count += len(block)
    require(count == size, f"Read length mismatch: {path.name}")
    require(h.hexdigest() == digest, f"SHA256 mismatch: {path.name}")


def assemble(directory, rows, output, size, digest, report=False):
    names = [row[0] for row in rows]
    require(len(names) == len(set(names)), "Duplicate transport names")
    require(sum(row[1] for row in rows) == size, "Transport length total mismatch")
    for name, length, sha, _ in rows:
        verify(directory / name, length, sha)
        if report:
            print(f"OBB_PART_VERIFIED name={name} bytes={length} sha256={sha}", flush=True)
    # A new file, ordered concatenation of the exact already-verified parts.
    with output.open("xb") as dst:
        for name in names:
            with (directory / name).open("rb") as src:
                shutil.copyfileobj(src, dst, BLOCK)
    # Read the assembled file independently, not just the source-part digests.
    verify(output, size, digest)
    if report:
        print(f"OBB_ASSEMBLED_VERIFIED name={output.name} bytes={size} sha256={digest}", flush=True)


def self_test():
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    with tempfile.TemporaryDirectory(prefix="obb-audit-control-") as tmp:
        root = Path(tmp)
        blobs = (b"abc\x00", b"XY\xff", b"98765")
        rows = tuple((f"synthetic.part{i:03d}", len(b), digest(b), i)
                     for i, b in enumerate(blobs, 1))
        joined = b"".join(blobs)
        out = root / "assembled"
        for row, b in zip(rows, blobs):
            (root / row[0]).write_bytes(b)
        assemble(root, rows, out, len(joined), digest(joined))
        require(out.read_bytes() == joined, "Synthetic output mismatch")
        out.unlink()

        def reject(label, expected_error, operation):
            try:
                operation()
            except ValueError as exc:
                require(expected_error in str(exc), f"Wrong rejection for {label}: {exc}")
                print(f"OBB_CONTROL_REJECTED {label}", flush=True)
            else:
                raise ValueError(f"Negative control accepted: {label}")
            finally:
                out.unlink(missing_ok=True)

        def run(test_rows=rows, sha=digest(joined)):
            assemble(root, test_rows, out, len(joined), sha)

        first = root / rows[0][0]
        first.write_bytes(b"Xbc\x00")
        reject("same_length_corruption", "SHA256 mismatch", run)
        first.write_bytes(blobs[0][:-1])
        reject("short_part", "Length mismatch", run)
        first.unlink()
        reject("missing_part", "Missing or unsafe file", run)
        first.write_bytes(blobs[0])
        reject("swapped_order", "SHA256 mismatch: assembled", lambda: run(rows[::-1]))
        reject("wrong_logical_digest", "SHA256 mismatch: assembled", lambda: run(sha="0" * 64))
        reject("duplicate_part", "Duplicate transport names",
               lambda: run((rows[0], rows[0], rows[2])))
    print("OBB_SYNTHETIC_CONTROLS_PASS count=6", flush=True)


def actual(consumer=None):
    require(os.environ.get("GITHUB_REPOSITORY") == REPO, "Wrong repository")
    require(os.environ.get("GITHUB_REF") == "refs/heads/qa/android-emulator", "Wrong branch")
    require(os.environ.get("GITHUB_ACTIONS") == "true", "Expected isolated Actions job")
    runner_temp = Path(os.environ["RUNNER_TEMP"])
    require(shutil.disk_usage(runner_temp).free >= 2 * TOTAL + 256 * 1024**2,
            "Insufficient temporary disk for parts and reassembled OBB")
    rows = METADATA + PARTS
    release = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/releases/tags/{TAG}"], text=True))
    require(release["id"] == RELEASE_ID and release["tag_name"] == TAG
            and release["target_commitish"] == SOURCE, "Release identity mismatch")
    for name, size, sha, asset_id in rows:
        matching = [a for a in release["assets"] if a["name"] == name]
        require(len(matching) == 1, f"Missing or duplicate release asset: {name}")
        a = matching[0]
        require((a["id"], a["size"], a.get("digest")) == (asset_id, size, "sha256:" + sha),
                f"Release asset metadata mismatch: {name}")
    print("OBB_RELEASE_IDENTITY_PASS tag=" + TAG + " source=" + SOURCE, flush=True)

    with tempfile.TemporaryDirectory(prefix="raft-obb-112-", dir=runner_temp) as tmp:
        root = Path(tmp)
        def download(selected):
            command = ["gh", "release", "download", TAG, "--repo", REPO, "--dir", tmp]
            for name, *_ in selected:
                command += ["--pattern", name]
            subprocess.run(command, check=True)

        download(METADATA)
        require({p.name for p in root.iterdir()} == {r[0] for r in METADATA},
                "Unexpected metadata download")
        for name, size, sha, _ in METADATA:
            verify(root / name, size, sha)
        delivery = json.loads((root / "delivery.json").read_text(encoding="utf-8"))
        require(delivery["package"] == "com.alwansan.raft.androidtest"
                and delivery["version_code"] == "112"
                and delivery["companion_required"] is True
                and delivery["transport_only_parts"] is True, "Delivery identity mismatch")
        matches = [r for r in delivery["files"] if r["name"] == OBB]
        expected = dict(name=OBB, bytes=TOTAL, sha256=DIGEST,
                        parts=[dict(name=n, bytes=s, sha256=h) for n, s, h, _ in PARTS])
        require(matches == [expected], "Ordered OBB delivery metadata mismatch")
        sums = (root / "SHA256SUMS").read_text(encoding="ascii").splitlines()
        obb_sums = [line for line in sums if "  " + OBB in line]
        require(obb_sums == [f"{h}  {n}" for n, _, h, _ in PARTS],
                "OBB transport checksums mismatch")
        print("OBB_PINNED_METADATA_PASS logical_files=1 transport_parts=3", flush=True)
        download(PARTS)
        require({p.name for p in root.iterdir()} == {r[0] for r in rows},
                "Unexpected download set")
        assembled = root / OBB
        assemble(root, PARTS, assembled, TOTAL, DIGEST, report=True)
        # Independent implementation against the assembled on-disk bytes.
        sha_line = subprocess.check_output(["sha256sum", str(assembled)], text=True)
        require(sha_line.split()[0] == DIGEST, "sha256sum independent mismatch")
        print("OBB_ASSEMBLED_SHA256SUM_PASS sha256=" + DIGEST, flush=True)
        if consumer is not None:
            for name, *_ in PARTS:
                (root / name).unlink()
            print("OBB_HOST_BYTE_GATE_PASS build=112", flush=True)
            consumer(assembled)
    if consumer is not None:
        print("OBB_HOST_TEMPORARY_FILES_REMOVED true", flush=True)
        return
    print("HISTORICAL_OBB_HOST_BYTE_ADMISSION_PASS build=112 parts=3 "
          "obb_bytes_verified=true temporary_files_removed=true "
          "apk_downloaded=false xapk_downloaded=false installed=false "
          "guest_obb_verified=false app_obb_open_verified=false "
          "unity_loaded=false gameplay_verified=false", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif not sys.argv[1:]:
        actual()
    else:
        raise SystemExit("Usage: old_obb_audit.py [--self-test]")
