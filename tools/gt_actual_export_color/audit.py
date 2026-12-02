"""Bounded actual source-to-export color restoration. Aggregate-only receipts."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import stat

from scripts import b04_restore_original_color_settings as linear
from scripts import b11_restore_original_color_gamuts as gamut

SOURCE_COMMIT = "15964ea8f246b6e076ce26b60931ee2e1a9a2385"
MANIFEST = "4201fda426d80caba36c275ceaddb440b05c5b4e"
PINS = {
    "globalgamemanagers": (1914356, "6d1288cd08b91d8c321ed2526503404b64b978819985b9b7fa5a9a146c29a8f5", "ca92aec8af79dc1d315e5df4ccaafa4f6fe0898f"),
    "globalgamemanagers.assets": (758412, "b549af329d48244d80f28cb3cce6cd0b17769176081c249dc4646e1d62c58e28", "4eabb7cb093ead2f2b0c8f3451dd953a9f5ff0c9"),
    "level38": (178892, "205515429d83c0e502987f6c917fadd56bf3e8d5af18f6b38e95059db54a2932", "5f409291f6a819c738454111ba3b961be492453d"),
    "sharedassets38.assets": (4444508, "c9f6f9e5f2910ed830f7e4bd24a67729303cf878da4e2078f587c6568b596012", "32a88441422fec1f031635d0d5f4dff335c7684e"),
    "sharedassets39.assets": (4309804, "218564a191697b42304780da2499b35aa923bebaf49cd4010c8e867dbcde793d", "c6fa3f4f60274692390900a4b8a63493a3eee97e"),
    "sharedassets6.assets": (6607272, "0476792cfeffac19d16e920011ed8d2fb2da62973c2f09a8689bc59e1ac4b632", "abfd708f9bb5f5b7287ce4e1df524f816ed5d456"),
}
TARGET = "ProjectSettings/ProjectSettings.asset"
MAX_FILES = 100000
MAX_BYTES = 1024 * 1024 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def safe(path):
    require(".." not in path.parts and not any(p.is_symlink() for p in (path.absolute(), *path.absolute().parents)), "unsafe_path")
    return path


def file_hash(path, size, git=False):
    safe(path)
    st = path.stat()
    require(stat.S_ISREG(st.st_mode) and st.st_size == size and st.st_nlink == 1, "file_identity")
    h = hashlib.sha256()
    g = hashlib.sha1()
    g.update(f"blob {size}\0".encode("ascii"))
    total = 0
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            total += len(chunk)
            require(total <= size, "file_extent")
            h.update(chunk)
            if git:
                g.update(chunk)
    require(total == size, "file_extent")
    return h.hexdigest(), g.hexdigest()


def authenticate(source):
    manifest = safe(source / "RAFT_FILE_MANIFEST.tsv")
    require(manifest.stat().st_size < 1024 * 1024, "manifest_budget")
    require(file_hash(manifest, manifest.stat().st_size, True)[1] == MANIFEST, "manifest_pin")
    rows = {}
    for line in manifest.read_text(encoding="utf-8").splitlines()[1:]:
        fields = line.split("\t")
        require(len(fields) == 5, "manifest_schema")
        kind, size, digest, _, rel = fields
        if rel.startswith("Raft_Data/") and rel.removeprefix("Raft_Data/") in PINS:
            name = rel.removeprefix("Raft_Data/")
            require(name not in rows, "duplicate_source")
            rows[name] = (kind, size, digest)
    root = safe(source / "Raft" / "Raft_Data")
    require(set(rows) == set(PINS) and {p.name for p in root.iterdir()} == set(PINS), "source_population")
    for name, (size, digest, blob) in PINS.items():
        require(rows[name] == ("plain", str(size), digest), "manifest_row")
        require(file_hash(root / name, size, True) == (digest, blob), "source_bytes")
    return {"source_files_verified": len(PINS), "source_bytes_verified": sum(p[0] for p in PINS.values())}


def owner_fields(data):
    """Independent YAML node oracle, including exact byte edit spans."""
    import yaml
    require(0 < len(data) <= linear.MAX_PROJECT_SETTINGS_BYTES and b"\0" not in data, "settings_extent")
    source = data.decode("utf-8")
    docs = list(yaml.compose_all(source, Loader=yaml.BaseLoader))
    owners = []
    for doc in docs:
        if not isinstance(doc, yaml.MappingNode):
            continue
        names = [k.value for k, _ in doc.value if isinstance(k, yaml.ScalarNode)]
        if "PlayerSettings" not in names:
            continue
        require(names == ["PlayerSettings"] and len(doc.value) == 1, "owner_root")
        require(doc.tag in ("tag:unity3d.com,2011:129", "tag:yaml.org,2002:map"), "owner_class")
        owners.append(doc.value[0][1])
    require(len(owners) == 1 and isinstance(owners[0], yaml.MappingNode), "owner_population")
    root = owners[0]
    result = {}
    for k, v in root.value:
        if isinstance(k, yaml.ScalarNode) and k.value in ("m_ActiveColorSpace", "m_ColorGamuts"):
            require(k.value not in result and isinstance(v, yaml.ScalarNode) and v.style is None, "field_schema")
            start, end = v.start_mark.index, v.end_mark.index
            require(source[start:end] == v.value, "field_span")
            result[k.value] = (v.value, start, end)
    require(set(result) == {"m_ActiveColorSpace", "m_ColorGamuts"}, "field_population")
    require(result["m_ActiveColorSpace"][0] in ("0", "1"), "linear_enum")
    require(result["m_ColorGamuts"][0].lower() in ("00000000", "01000000", "02000000"), "gamut_enum")
    return source, result


def expected_bytes(data):
    source, fields = owner_fields(data)
    changes = [(a, b, value) for name, value in (("m_ActiveColorSpace", "1"), ("m_ColorGamuts", "00000000"))
               for _, a, b in (fields[name],)]
    for a, b, value in sorted(changes, reverse=True):
        source = source[:a] + value + source[b:]
    return source.encode("utf-8"), fields


def snapshot(project):
    safe(project)
    files, total = {}, 0
    for root, dirs, names in os.walk(project, followlinks=False):
        for name in dirs:
            safe(Path(root) / name)
        for name in names:
            path = safe(Path(root) / name)
            st = path.stat()
            require(len(files) < MAX_FILES and total + st.st_size <= MAX_BYTES, "export_budget")
            digest, _ = file_hash(path, st.st_size)
            files[path.relative_to(project).as_posix()] = (st.st_size, digest, stat.S_IMODE(st.st_mode))
            total += st.st_size
    require(TARGET in files, "settings_missing")
    return files, total


def restore(source, project, report):
    report.update(authenticate(source))
    original = source / "Raft" / "Raft_Data" / "globalgamemanagers"
    # The exact production adapters authenticate the same original metadata.
    with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        space = linear.original_color_space(original)
    require(type(space) is int and space == 1, "source_color_space")
    target = safe(project / TARGET)
    before_files, before_bytes = snapshot(project)
    before = target.read_bytes()
    expected, observed = expected_bytes(before)
    report.update(export_files=len(before_files), export_bytes=before_bytes,
                  exported_linear_before=observed["m_ActiveColorSpace"][0] == "1",
                  exported_srgb_before=observed["m_ColorGamuts"][0].lower() == "00000000")
    a = linear.restore_color_space(project, space, apply=True)
    b = gamut.restore_gamut(project, apply=True)
    after = target.read_bytes()
    require(after == expected, "exact_edit_mismatch")
    _, fields = owner_fields(after)
    require(fields["m_ActiveColorSpace"][0] == "1" and fields["m_ColorGamuts"][0] == "00000000", "actual_parity")
    require(a["parity_after"] is True and b["parity_after"] is True, "adapter_parity")
    after_files, after_bytes = snapshot(project)
    require(set(before_files) == set(after_files) and before_bytes == after_bytes, "export_population")
    changed = {k for k in before_files if before_files[k] != after_files[k]}
    require(changed == ({TARGET} if before != expected else set()), "unrelated_export_change")
    require(before_files[TARGET][2] == after_files[TARGET][2], "settings_mode")
    require(not linear.restore_color_space(project, space, apply=True)["changed"]
            and not gamut.restore_gamut(project, apply=True)["changed"], "idempotence")
    require(target.read_bytes() == expected, "idempotence_bytes")
    require(authenticate(source)["source_files_verified"] == len(PINS), "source_recheck")
    report.update(status="PASS_ACTUAL_BOUNDED_EXPORT_COLOR_RESTORATION",
                  actual_export_settings_verified=True, linear_changed=a["changed"], gamut_changed=b["changed"],
                  exact_edit_verified=True, unrelated_export_files_unchanged=True,
                  changed_file_count=len(changed), idempotence_verified=True, source_unchanged=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=("source", "restore"))
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--project", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = {"status": "INCONCLUSIVE", "source_commit": SOURCE_COMMIT,
              "full_game_export": False, "unity": False, "device": False, "XAPK": False}
    phase = a.phase
    try:
        if phase == "source":
            report.update(authenticate(a.source), status="PASS_BOUNDED_SOURCE")
        else:
            require(a.project is not None, "project_required")
            restore(a.source, a.project, report)
    except Exception as exc:
        # Never emit private paths, YAML values, source payload or exception messages.
        report.update(status="INCONCLUSIVE", phase=phase, error_category=type(exc).__name__
                      if type(exc).__name__ in ("ValueError", "OSError", "FileNotFoundError", "UnicodeDecodeError") else "Other")
    a.output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print("GT_ACTUAL_EXPORT_COLOR " + json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0 if report["status"].startswith("PASS_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
