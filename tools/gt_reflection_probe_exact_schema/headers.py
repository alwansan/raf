"""Authenticated serialized-file version headers only; no object or asset decoding."""
import csv
import hashlib
import json
import re
import struct
import sys
import unittest
from pathlib import Path

PIN = "15964ea8f246b6e076ce26b60931ee2e1a9a2385"
MANIFEST = "4201fda426d80caba36c275ceaddb440b05c5b4e"
OWNERS = {
    "level0": (3927436, "33e7855a700ae0d90d04f50d8ea75ab6f14e9d5aa0314a32e91b96fb1f6a3a62", (("level0", 3927436, "2aec4377058baf72656a2ba0daea9aefc67fcb7e"),)),
    "level1": (2001504, "9ca3a83f4d8841d4052a4899d0855a2bb0fcc87d5378b8c50fb17902cd2418a0", (("level1", 2001504, "1944f11673108f8db2084906ff5899003c97fc4a"),)),
    "sharedassets0.assets": (115978112, "0498f738dc86e90ebfb2c29da6860ba74e5f81de727ff279d419497c1628a3c3", (
        ("sharedassets0.assets/part-00000", 47185920, "ea227b69f100f7ca50a11d552420a489ace214ce"),
        ("sharedassets0.assets/part-00001", 47185920, "18e669b8d56ccb28d6dd2dda88deac66baf5f289"),
        ("sharedassets0.assets/part-00002", 21606272, "0f4a5a6f015c644220d65619693cf4b49e7e8a7f"),
    )),
}
VERSION = re.compile(rb"20[0-9]{2}\.[0-9]{1,2}\.[0-9]{1,3}[abfp][0-9]{1,4}")


def require(ok):
    if not ok:
        raise ValueError("unproven")


def version_header(prefix, actual_size):
    require(len(prefix) >= 64)
    metadata, declared, fmt, data = struct.unpack_from(">4I", prefix)
    require(9 <= fmt <= 22 and prefix[16] in (0, 1))
    start = 20
    if fmt == 22:
        metadata, declared, data = struct.unpack_from(">IQQ", prefix, 20)
        start = 48
    require(declared == actual_size and 13 <= metadata and start + metadata <= data <= actual_size)
    end = prefix.find(b"\0", start, min(start + metadata, start + 32))
    require(end > start)
    token = prefix[start:end]
    require(VERSION.fullmatch(token) is not None)
    return token.decode("ascii")


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def verify(root):
    manifest = root / "RAFT_FILE_MANIFEST.tsv"
    require(manifest.is_file() and not manifest.is_symlink())
    raw = manifest.read_bytes()
    require(git_blob(raw) == MANIFEST)
    rows = list(csv.DictReader(raw.decode("utf8").splitlines(), delimiter="\t"))
    data = root / "Raft/Raft_Data"
    require(data.is_dir() and not data.is_symlink() and not data.parent.is_symlink())
    require({p.name for p in data.iterdir()} == set(OWNERS))
    versions = {}
    for owner, (size, expected, parts) in OWNERS.items():
        matches = [x for x in rows if x["relative_path_under_Raft"] == "Raft_Data/" + owner]
        kind = "plain" if len(parts) == 1 else "split"
        require(len(matches) == 1 and (matches[0]["kind"], matches[0]["bytes"], matches[0]["sha256"]) == (kind, str(size), expected))
        if kind == "split":
            folder = data / owner
            require(folder.is_dir() and not folder.is_symlink()
                    and {x.name for x in folder.iterdir()} == {Path(p[0]).name for p in parts})
        full = hashlib.sha256()
        prefix = b""
        count = 0
        for name, part_size, blob in parts:
            path = data / name
            require(path.is_file() and not path.is_symlink() and path.stat().st_size == part_size)
            h = hashlib.sha1(f"blob {part_size}\0".encode("ascii"))
            n = 0
            with path.open("rb") as f:
                while block := f.read(1024 * 1024):
                    if len(prefix) < 128:
                        prefix += block[:128 - len(prefix)]
                    h.update(block)
                    full.update(block)
                    n += len(block)
            require(n == part_size and h.hexdigest() == blob)
            count += n
        require(count == size and full.hexdigest() == expected)
        versions[owner] = version_header(prefix, size)
    require(set(versions) == set(OWNERS))
    return {"status": "AUTHENTICATED_OWNER_VERSION_HEADERS", "source_commit": PIN,
            "owner_count": 3, "verified_bytes": sum(v[0] for v in OWNERS.values()),
            "verified_split_parts": 3, "owner_versions": versions, "object_decode": False,
            "actual_export": False, "Unity_import_verified": False, "production_integration": False, "XAPK": False}


class Controls(unittest.TestCase):
    def sample(self, fmt=22, token=b"2021.3.45f2", size=4096):
        b = bytearray(128)
        if fmt == 22:
            struct.pack_into(">4I", b, 0, 0, 0, fmt, 0)
            struct.pack_into(">IQQ", b, 20, 100, size, 160)
            pos = 48
        else:
            struct.pack_into(">4I", b, 0, 100, size, fmt, 160)
            pos = 20
        b[pos:pos + len(token)] = token
        return bytes(b)

    def test_two_header_layouts(self):
        for fmt in (17, 22):
            self.assertEqual(version_header(self.sample(fmt), 4096), "2021.3.45f2")

    def test_wrong_length(self):
        with self.assertRaises(ValueError):
            version_header(self.sample(), 4097)

    def test_invalid_version_text(self):
        for token in (b"private-path", b"2021.3.45", b"2021.3.45f2\x01"):
            with self.assertRaises(ValueError):
                version_header(self.sample(token=token), 4096)

    def test_metadata_bounds(self):
        b = bytearray(self.sample())
        struct.pack_into(">I", b, 20, 1000)
        with self.assertRaises(ValueError):
            version_header(bytes(b), 4096)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    else:
        try:
            require(len(sys.argv) == 3)
            report = verify(Path(sys.argv[1]))
            Path(sys.argv[2]).write_text(json.dumps(report, sort_keys=True) + "\n")
            print("GT_REFLECTION_OWNER_VERSION " + json.dumps(report, sort_keys=True))
        except Exception:
            print('GT_REFLECTION_OWNER_VERSION {"status":"INCONCLUSIVE_OWNER_VERSION"}')
            raise SystemExit(2)
