"""Read-only APK ABI header check; no extraction or execution, no signature claim."""
import argparse
import hashlib
import io
import json
import re
import stat
import struct
import sys
import warnings
import zipfile
from pathlib import Path

LIMIT = 512 * 1024 * 1024
REQUIRED = {"lib/x86_64/libunity.so", "lib/x86_64/libil2cpp.so"}
LIB = re.compile(r"lib/x86_64/[A-Za-z0-9_.+-]+\.so\Z")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha256(stream):
    stream.seek(0)
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(block)
    stream.seek(0)
    return h.hexdigest()


def elf_header(raw):
    need(len(raw) == 64 and raw[:7] == b"\x7fELF\x02\x01\x01", "elf_ident")
    kind, machine, version = struct.unpack_from("<HHI", raw, 16)
    need((kind, machine, version) == (3, 62, 1), "elf_architecture")
    need(struct.unpack_from("<H", raw, 52)[0] == 64, "elf_header_size")


def verify(stream, expected):
    need(re.fullmatch(r"[0-9a-f]{64}", expected) is not None, "expected_sha256")
    stream.seek(0, 2)
    size = stream.tell()
    need(0 < size <= LIMIT, "apk_extent")
    need(sha256(stream) == expected, "apk_digest")
    with zipfile.ZipFile(stream) as archive:
        infos = archive.infolist()
        names = [x.filename for x in infos]
        need(0 < len(names) <= 100000 and len(names) == len(set(names)), "zip_population")
        libs = [x for x in infos if x.filename.startswith("lib/") and not x.is_dir()]
        need(2 <= len(libs) <= 1024 and REQUIRED <= {x.filename for x in libs}, "required_libraries")
        for entry in libs:
            need(LIB.fullmatch(entry.filename) is not None, "library_path")
            need(64 <= entry.file_size <= LIMIT and not entry.flag_bits & 1, "library_extent")
            need(not stat.S_ISLNK(entry.external_attr >> 16), "library_symlink")
            with archive.open(entry) as member:
                elf_header(member.read(64))
    need(sha256(stream) == expected, "apk_digest_drift")
    return dict(status="PASS_APK_ELF_HEADER_ABI", apk_sha256=expected, apk_bytes=size,
                native_library_headers=len(libs), abi="x86_64", signature_verified=False,
                full_elf_verified=False, install_verified=False, runtime_verified=False)


def self_test():
    def header(machine=62, cls=2, kind=3, size=64):
        raw = bytearray(64)
        raw[:7] = bytes([127, 69, 76, 70, cls, 1, 1])
        struct.pack_into("<HHI", raw, 16, kind, machine, 1)
        struct.pack_into("<H", raw, 52, size)
        return bytes(raw)

    good = [(name, header()) for name in sorted(REQUIRED)]

    def check(entries, reason=None, wrong_hash=False):
        stream = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(stream, "w") as archive:
                for name, data in entries:
                    archive.writestr(name, data)
        expected = "0" * 64 if wrong_hash else hashlib.sha256(stream.getvalue()).hexdigest()
        try:
            result = verify(stream, expected)
        except ValueError as exc:
            assert reason is not None and str(exc) == reason, (reason, str(exc))
        else:
            assert reason is None and result["native_library_headers"] == len(entries)

    check(good)
    check([good[0], (good[1][0], header(machine=183))], "elf_architecture")
    check([good[0], (good[1][0], header(cls=1))], "elf_ident")
    check([good[0], (good[1][0], header(kind=2))], "elf_architecture")
    check([good[0], (good[1][0], header(size=0))], "elf_header_size")
    check([good[0], (good[1][0], b"x" * 64)], "elf_ident")
    check(good + [good[0]], "zip_population")
    check(good[:1], "required_libraries")
    check(good + [("lib/arm64-v8a/extra.so", header(machine=183))], "library_path")
    check(good, "apk_digest", wrong_hash=True)
    return {"status": "PASS_AUTHORED_CONTROLS", "cases": 10, "actual_apk_verified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("apk", type=Path, nargs="?")
    p.add_argument("--sha256")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        print(json.dumps(self_test(), sort_keys=True))
        return 0
    if a.apk is None or a.sha256 is None:
        p.error("APK and --sha256 are required")
    try:
        with a.apk.open("rb") as stream:
            result = verify(stream, a.sha256)
    except (ValueError, OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        reason = str(exc) if type(exc) is ValueError and re.fullmatch(r"[a-z_0-9]+", str(exc)) else "apk_read_failure"
        print(json.dumps({"status": "INCONCLUSIVE", "reason": reason}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
