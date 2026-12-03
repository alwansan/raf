#!/usr/bin/env python3
"""Read-only audit of six previously published, authored Android diagnostics.
No emulator, game files, or original source. No ZIP extraction.
"""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import warnings
import zipfile

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com/repos/alwansan/raf"
MAX_ZIP = 1024 * 1024
MAX_UNPACKED = 8 * 1024 * 1024
MODES = ("swiftshader", "lavapipe")
COHORT = (
    ("compute_entry_47115043921.json", "87a961149d3ea115eb59160eb93c306cfd7bcfd3", 47115043921, "5ef85a7e96c9984a529b444e15ba29438d59475c", "mec", "MEC", "compute_entry_validate.py", 480, 24, 6),
    ("compute_entry_chain_47118228168.json", "f48f0341251c061df2bb17f48ec9cfd710a9109b", 47118228168, "a1297882a41dc1dfcaa7959de7fc3b261dcb216d", "mcc", "MCC", "compute_entry_chain_validate.py", 400, 20, 7),
    ("indirect_dispatch_47125965859.json", "7a7de2dcee95ab384f126e1dfd33597fe3c786d1", 47125965859, "598d4b6899fadbf8f5b0eda808c5d535685ec5bf", "mid", "MID", "indirect_dispatch_validate.py", 644, 35, 12),
)

def need(ok, label):
    if not ok:
        raise ValueError(label)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git_blob(data):
    return hashlib.sha1(("blob %d\0" % len(data)).encode() + data).hexdigest()

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class HTTPSRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def check_https(url):
    parsed = urllib.parse.urlsplit(url)
    need(parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password,
         "unsafe redirect")
    
def bounded(response, limit):
    with response:
        data = response.read(limit + 1)
    need(len(data) <= limit, "response size limit")
    return data

def get_api(endpoint, token, archive=False):
    # API credentials are used only on the fixed GitHub API host.
    req = urllib.request.Request(API + endpoint, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "raft-authored-evidence-audit",
    })
    opener = urllib.request.build_opener(NoRedirect)
    try:
        return bounded(opener.open(req, timeout=45), MAX_ZIP)
    except urllib.error.HTTPError as err:
        if not archive or err.code not in (301, 302, 303, 307, 308):
            raise ValueError("GitHub API HTTP %d" % err.code) from None
        url = err.headers.get("Location", "")
        err.close()
        check_https(url)
        # A fresh request: never forward the token or API headers to artifact storage.
        try:
            return bounded(urllib.request.build_opener(HTTPSRedirect).open(
                urllib.request.Request(url, headers={"User-Agent": "raft-authored-evidence-audit"}), timeout=45), MAX_ZIP)
        except urllib.error.HTTPError as exc:
            raise ValueError("artifact storage HTTP %d" % exc.code) from None

def get_json(endpoint, token):
    return json.loads(get_api(endpoint, token))

def zip_members(data, expected_bytes, expected_digest):
    need(0 < len(data) <= MAX_ZIP and len(data) == expected_bytes, "ZIP size mismatch")
    need("sha256:" + sha(data) == expected_digest, "ZIP digest mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos = z.infolist()
        need(0 < len(infos) <= 80, "ZIP member count")
        need(sum(x.file_size for x in infos) <= MAX_UNPACKED, "ZIP uncompressed size")
        names, files = set(), {}
        for info in infos:
            name = info.filename
            parts = PurePosixPath(name).parts
            need(name and "\\" not in name and not name.startswith("/") and
                 all(p not in ("", ".", "..") for p in name.rstrip("/").split("/")) and
                 len(parts) <= 2 and (len(parts) == 1 or parts[0] == "evidence"),
                 "unsafe ZIP path")
            need(name not in names, "duplicate ZIP path")
            names.add(name)
            kind = stat.S_IFMT(info.external_attr >> 16)
            need(kind in (0, stat.S_IFREG, stat.S_IFDIR) and not (info.flag_bits & 1),
                 "ZIP special or encrypted member")
            if info.is_dir():
                need(parts == ("evidence",), "unexpected ZIP directory")
                continue
            need(kind != stat.S_IFDIR and parts[-1] not in files, "duplicate ZIP basename")
            need(info.file_size <= MAX_UNPACKED, "ZIP member size")
            # ZipFile.read validates CRC. All content remains inert data.
            files[parts[-1]] = z.read(info)
            need(len(files[parts[-1]]) == info.file_size, "ZIP member size mismatch")
        need(files, "empty ZIP")
    return files

def rows_from(text, marker):
    result = []
    for line in text.splitlines():
        if line.startswith(marker + "_ROW "):
            m = re.fullmatch(marker + r"_ROW case=(\d+) buffer=([A-Za-z0-9]+) bits=([a-f0-9]+)", line)
            need(m is not None and len(m[3]) % 8 == 0, "malformed observed row")
            result.append({"case": int(m[1]), "buffer": m[2] if marker == "MEC" else int(m[2]), "bits": m[3]})
    return result

def read_hashes(data):
    out = {}
    for line in data.decode("utf-8").splitlines():
        m = re.fullmatch(r"([a-f0-9]{64})  (\S+)", line)
        need(m is not None, "invalid digest line")
        name = PurePosixPath(m[2]).name
        need(name not in out, "duplicate digest name")
        out[name] = m[1]
    return out

def validate_generator(data):
    s = data.decode("utf-8")
    entries = re.findall(r'OpEntryPoint GLCompute (%\S+) "main"', s)
    need(len(entries) == 1 and s.count("OpEntryPoint ") == 1, "generator entry")
    need(re.findall(r"OpExecutionMode " + re.escape(entries[0]) + r" LocalSize (\d+) (\d+) (\d+)", s) == [("1","1","1")], "generator local size")
    bindings = re.findall(r"OpDecorate (%\S+) Binding (\d+)", s)
    need(len(bindings) == 1 and bindings[0][1] == "0", "generator binding")
    need(re.findall(r"OpDecorate " + re.escape(bindings[0][0]) + r" DescriptorSet (\d+)", s) == ["0"], "generator set")
    need(len(re.findall(r"(?m)^\s*OpStore ", s)) == 6, "generator stores")

def run_validator(script, mode, payload, marker):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "input.txt"
        p.write_bytes(payload)
        result = subprocess.run([sys.executable, "-B", str(ROOT/"qa"/script), mode, str(p)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
    need(result.returncode == 0 and marker in result.stdout.decode("utf-8"), "independent validator failed")

def inspect_archive(data, record, mode, prefix, marker, validator, words, row_count, hash_count):
    artifact = record["artifact"]
    files = zip_members(data, artifact["bytes"], artifact["digest"])
    runtime = files[prefix + "-runtime.txt"]
    text = runtime.decode("utf-8")
    rows = rows_from(text, marker)
    need(rows == record["rows"] and len(rows) == row_count and
         sum(len(x["bits"])//8 for x in rows) == words, "retained row parity")
    backend = re.findall(r"^" + marker + r"_BACKEND device=(.+) api=([\d.]+)$", text, re.M)
    need(backend == [(record["device"], record["api"])], "backend identity")
    hashes = read_hashes(files[prefix + "-sha256.txt"])
    need(hashes == record.get("logged_hashes", record.get("hashes")) and len(hashes) == hash_count, "retained hash list")
    source_count = 0
    for name, digest in hashes.items():
        if name.endswith((".c", ".py", ".comp", ".spvasm", ".sh")):
            need(sha((ROOT/"qa"/name).read_bytes()) == digest, "checked-in source hash mismatch")
            source_count += 1
    identity = files[prefix + "-executable.txt"].decode("utf-8").splitlines()
    need(identity == ["host="+hashes[prefix], "guest="+hashes[prefix]], "host/guest ELF receipt")
    disassembly = files["compute-entry.spvasm"]
    run_validator("compute_entry_validate.py", "reflect", disassembly, "MEC_REFLECTION_PASS")
    run_validator(validator, mode, runtime, marker + "_VALIDATE_PASS")
    generator_digest = None
    if prefix == "mid":
        generator = files["indirect-generator.spvasm"]
        validate_generator(generator)
        generator_digest = sha(generator)
    return {
        "artifact_id": artifact["id"], "zip_sha256": sha(data), "zip_bytes": len(data),
        "members": len(files), "rows": len(rows), "words": words,
        "logged_hashes": len(hashes), "checked_in_source_hashes_recomputed": source_count,
        "runtime_sha256": sha(runtime), "entry_disassembly_sha256": sha(disassembly),
        "generator_disassembly_sha256": generator_digest,
        "host_guest_elf_receipt": hashes[prefix], "runtime_validator_pass": True,
        "entry_reflection_validator_pass": True,
    }

def selftest():
    def fixture(entries):
        buf = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
                for name, data in entries:
                    z.writestr(name, data)
        return buf.getvalue()
    good = fixture([("runtime.txt", b"ok")])
    def read(data, size=None, digest=None):
        return zip_members(data, len(data) if size is None else size, "sha256:"+sha(data) if digest is None else digest)
    def reject(fn):
        try:
            fn()
        except (ValueError, zipfile.BadZipFile):
            return
        raise ValueError("negative control accepted")
    need(read(good) == {"runtime.txt": b"ok"}, "positive ZIP")
    reject(lambda: read(good, size=len(good)+1))
    reject(lambda: read(good, digest="sha256:"+"0"*64))
    reject(lambda: read(fixture([("../outside", b"x")])))
    reject(lambda: read(fixture([("a", b"x"), ("a", b"y")])))
    reject(lambda: read(fixture([("a", b"x"), ("evidence/a", b"y")])))
    link = zipfile.ZipInfo("link")
    link.create_system = 3
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    reject(lambda: read(fixture([(link, b"/etc/passwd")])))
    reject(lambda: read(fixture([("big", b"x"*(MAX_UNPACKED+1))])))
    reject(lambda: read_hashes(("a"*64+"  x\n"+"b"*64+"  x\n").encode()))
    reject(lambda: rows_from("MID_ROW case=0 buffer=0 bits=abc\n","MID"))
    print("ARCHIVE_AUDIT_SELFTEST_PASS controls=10", flush=True)

def audit():
    need(os.environ.get("GITHUB_REPOSITORY") == "alwansan/raf" and
         os.environ.get("GITHUB_REF") == "refs/heads/qa/android-emulator", "branch scope")
    token = os.environ["GITHUB_TOKEN"]
    need(bool(token), "missing read token")
    results = []
    for name, blob, run, commit, prefix, marker, validator, words, rows, hashes in COHORT:
        raw = (ROOT/"qa"/"evidence"/name).read_bytes()
        need(git_blob(raw) == blob, "retained evidence blob pin")
        receipt = json.loads(raw)
        need(receipt["run"] == run and receipt["commit"] == commit and
             receipt["conclusion"] == "success" and receipt["production_admission"] is False,
             "retained run identity")
        meta = get_json("/actions/runs/%d" % run, token)
        need(meta["id"] == run and meta["head_sha"] == commit and
             meta["head_branch"] == "qa/android-emulator" and
             meta["status"] == "completed" and meta["conclusion"] == "success", "API run identity")
        pair = {}
        for mode in MODES:
            record = receipt["backends"][mode]
            artifact = record["artifact"]
            aid = artifact["id"]
            m = get_json("/actions/artifacts/%d" % aid, token)
            need(m["id"] == aid and m["expired"] is False and m["workflow_run"]["id"] == run and
                 m["digest"] == artifact["digest"] and m["size_in_bytes"] == artifact["bytes"],
                 "API artifact identity or expired")
            data = get_api("/actions/artifacts/%d/zip" % aid, token, archive=True)
            pair[mode] = inspect_archive(data, record, mode, prefix, marker, validator, words, rows, hashes)
            print("ARCHIVE_AUDIT_PASS run=%d artifact=%d backend=%s rows=%d words=%d" % (run, aid, mode, rows, words), flush=True)
        for key in ("entry_disassembly_sha256", "generator_disassembly_sha256", "host_guest_elf_receipt"):
            need(pair[MODES[0]][key] == pair[MODES[1]][key], "cross-backend " + key)
        need(receipt["backends"][MODES[0]]["rows"] == receipt["backends"][MODES[1]]["rows"], "cross-backend retained words")
        results.append({"run": run, "commit": commit, "receipt_blob": blob, "backends": pair})
    report = {"schema": 1, "status": "PASS", "scope": "six historical authored diagnostic ZIPs only",
              "archives": 6, "raw_words": sum(2*c[7] for c in COHORT), "reflection_pairs": 3,
              "archives_digest_and_crc_checked": True, "checked_in_source_hashes_recomputed": True,
              "raw_binary_spirv_or_elf_rehashed": False, "production_admission": False,
              "game": False, "native_arm64": False, "runs": results}
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/compute-archive-audit.json").write_text(json.dumps(report, indent=2)+"\n")
    print("COMPUTE_ARCHIVE_AUDIT_PASS archives=6 raw_words=3048 reflection_pairs=3 admission=false", flush=True)

if __name__ == "__main__":
    try:
        selftest()
        if sys.argv[1:] == ["--self-test"]:
            sys.exit(0)
        need(not sys.argv[1:], "unexpected arguments")
        audit()
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        # Never print redirect URLs, response bodies, headers or credentials.
        print("COMPUTE_ARCHIVE_AUDIT_FAIL type=" + type(exc).__name__, file=sys.stderr, flush=True)
        if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError):
            print("COMPUTE_ARCHIVE_AUDIT_CATEGORY " + str(exc), file=sys.stderr, flush=True)
        sys.exit(1)
