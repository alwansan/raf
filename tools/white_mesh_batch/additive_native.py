"""Private, additive-only WM01 native Texture2D repair transaction.

Caller must independently prove source payload, source/export identity and
native Unity save/reload before supplying bytes. This gate proves only scoped
B46 target registration, exact missing-reference delta, and rollback.
Never prints private paths, GUIDs, hashes or payloads. No production mutation.
"""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path, PurePosixPath
import os
import re
import stat
from tools.gt_rank2_b46_missing_guid import census
from scripts import verify_exported_material_texture_links as registry

MAX_TARGETS = 16
MAX_ADDITION_BYTES = 64 * 1024**2

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

@dataclass(frozen=True)
class Entry:
    # Exact original missing external pointer, not a generated GUID.
    pointer: tuple
    relative: str
    asset: bytes
    meta: bytes

def inventory(project):
    root = Path(os.path.abspath(project))
    assets = root / "Assets"
    need(assets.is_dir() and not any(p.is_symlink() for p in (assets, *assets.parents)),
         "unsafe_project_root")
    files, dirs = registry.physical_entries(assets)
    result = {}
    for p in sorted(files):
        with p.open("rb") as f:
            st = os.fstat(f.fileno())
            need(stat.S_ISREG(st.st_mode), "nonregular_asset")
            digest = sha256()
            while True:
                block = f.read(1024**2)
                if not block:
                    break
                digest.update(block)
            need(os.fstat(f.fileno()).st_size == st.st_size, "file_extent_changed")
        result[p.relative_to(root).as_posix()] = (st.st_size, digest.hexdigest(), stat.S_IMODE(st.st_mode))
    return result, {p.relative_to(root).as_posix() for p in dirs}

def plan(project, entries, before, files, dirs):
    need(type(entries) in (list, tuple) and 0 < len(entries) <= MAX_TARGETS,
         "batch_population")
    pointers, guids, paths, adds = set(), set(), set(), {}
    occupied = {x.casefold() for x in (*files, *dirs)}
    for entry in entries:
        need(type(entry) is Entry and type(entry.pointer) is tuple and len(entry.pointer) == 3,
             "entry_shape")
        fid, guid, kind = entry.pointer
        need(type(fid) is int and fid == 2800000 and type(guid) is str
             and re.fullmatch("[0-9a-f]{32}", guid) is not None and guid not in registry.RESERVED_META_GUIDS
             and type(kind) is int and kind in (2, 3), "target_pointer")
        need(guid not in guids, "duplicate_target_guid")
        pointers.add(entry.pointer)
        guids.add(guid)
        rel = entry.relative
        need(type(rel) is str and "\\" not in rel and not rel.startswith("/") and
             all(x not in ("", ".", "..") for x in rel.split("/")), "target_path")
        p = PurePosixPath(rel)
        need(len(p.parts) >= 2 and p.parts[0] == "Assets" and p.suffix == ".asset"
             and (str(p.parent) == "Assets" or str(p.parent) in dirs), "target_parent_or_type")
        need(type(entry.asset) is bytes and 0 < len(entry.asset) <= registry.NATIVE_TEXTURE2D_LIMIT
             and type(entry.meta) is bytes and 0 < len(entry.meta) <= registry.TEXT_LIMIT, "target_extent")
        for name, data in ((rel, entry.asset), (rel + ".meta", entry.meta)):
            folded = name.casefold()
            need(folded not in occupied and folded not in paths, "target_collision")
            paths.add(folded)
            adds[name] = data
    need(sum(map(len, adds.values())) <= MAX_ADDITION_BYTES, "batch_byte_budget")
    removed = Counter({row:n for row,n in before.items() if row[4] in guids})
    # Whole GUID cohort, exact original typed pointers and every consumer.
    # Never allow one pointer with a different localID/type to disappear merely
    # because a GUID was registered.
    need({row[3:] for row in removed} == pointers, "missing_target_scope")
    return adds, removed

def transaction(project, entries):
    """Install only in a disposable export; always remove owned additions.

    The caller's source verification is separate. Existing files must not be
    rewritten, including Materials: missing pointers resolve by original GUID.
    A failure never publishes arbitrary exception details or private data.
    """
    project = Path(os.path.abspath(project))
    before_files, before_dirs = inventory(project)
    before = census.census(project, set())
    adds, removed = plan(project, entries, before, before_files, before_dirs)
    owned = []
    try:
        for rel, data in sorted(adds.items()):
            p = project / rel
            with p.open("xb") as f:
                owned.append(p)
                f.write(data)
        for e in entries:
            p = project / e.relative
            meta = registry.read(p.with_name(p.name + ".meta"))
            guid, folder = registry.meta_identity(meta)
            need(guid == e.pointer[1] and not folder, "installed_meta_identity")
            # Run the existing strict single-class28 native format check even
            # for small assets, then the unchanged general B46 target check.
            need(registry.large_native_texture2d(p, meta, e.pointer[0])
                 and registry.is_texture(p, meta, e.pointer[0]), "installed_native_type")
        installed_files, installed_dirs = inventory(project)
        need(installed_dirs == before_dirs and set(installed_files) == set(before_files) | set(adds)
             and all(installed_files[k] == v for k,v in before_files.items()), "installed_inventory_drift")
        need(all(installed_files[k][:2] == (len(v), sha256(v).hexdigest()) for k,v in adds.items()),
             "installed_payload_drift")
        installed = census.census(project, set())
        need(installed == before - removed, "missing_identity_delta")
    finally:
        for p in reversed(owned):
            p.unlink()
        need(inventory(project) == (before_files, before_dirs), "rollback_inventory_drift")
        need(census.census(project, set()) == before, "rollback_missing_identity_drift")
    return dict(status="OBSERVED_SCOPED_ADDITIVE_NATIVE_TARGET_DELTA",
                baseline_missing_targets=len({r[3:] for r in before}),
                baseline_missing_slots=sum(before.values()),
                scoped_registered_targets=len(entries),
                exact_removed_slots=sum(removed.values()),
                remaining_missing_targets=len({r[3:] for r in installed}),
                remaining_missing_slots=sum(installed.values()),
                new_missing_slots=0, exact_rollback=True, old_asset_bytes_and_modes_unchanged=True,
                scoped_native_type_admitted=True, full_b46_pass_asserted=False,
                source_payload_authenticated=False, original_game_runtime_verified=False,
                production=False, android_device=False, XAPK=False)
