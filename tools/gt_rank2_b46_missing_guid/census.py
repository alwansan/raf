"""Private diagnostic for B46 missing external Texture GUIDs.

No new admission rule. Reuse B46's bounded readers, canonical registry and
Material/TexEnv parser; retain exact reference identities only in memory.
Do not publish paths, names, GUIDs, fileIDs, pointer hashes or YAML.
"""
from collections import Counter
import os
from pathlib import Path
from scripts import verify_exported_material_texture_links as registry

MAX_SLOTS=250000

def census(project, selected):
    root=Path(os.path.abspath(project))
    if any(p.is_symlink() for p in (root,*root.parents)):
        registry.fail("symlinked_project_root")
    assets=root/"Assets"
    if not assets.is_dir() or assets.is_symlink():
        registry.fail("missing_assets_root")
    files,dirs=registry.physical_entries(assets)
    targets=set()
    for meta in sorted(files):
        if not meta.name.lower().endswith(".meta"):
            continue
        if not meta.name.endswith(".meta"):
            registry.fail("noncanonical_meta_suffix")
        guid,folder=registry.meta_identity(registry.read(meta))
        target=meta.with_name(meta.name[:-5])
        if guid in targets or guid in registry.RESERVED_META_GUIDS:
            registry.fail("duplicate_or_reserved_meta_guid")
        if target in dirs:
            if not folder:
                registry.fail("folder_meta_flag_required")
        elif target in files:
            if folder:
                registry.fail("folder_meta_targets_file")
            if target.name.lower().endswith(".meta"):
                registry.fail("meta_targets_meta")
        else:
            registry.fail("orphan_asset_meta")
        targets.add(guid)
    mats=sorted(p for p in files if p.suffix.lower()==".mat")
    if not mats:
        registry.fail("missing_exported_materials")
    if not selected <= {p.relative_to(root).as_posix() for p in mats}:
        registry.fail("missing_selected_material")
    missing=Counter()
    slots=0
    for mat in mats:
        if mat.with_name(mat.name+".meta") not in files:
            registry.fail("missing_material_meta")
        docs,local=registry.material_docs(registry.read(mat))
        rel=mat.relative_to(root).as_posix()
        for di,doc in enumerate(docs):
            for si,(fid,guid,kind) in enumerate(registry.texenv(doc)):
                slots+=1
                if slots>MAX_SLOTS:
                    registry.fail("missing_guid_census_slot_bound")
                if fid==0:
                    if guid is not None and (guid!=registry.ZERO or kind!=0):
                        registry.fail("invalid_null_texture_pointer")
                elif fid<0:
                    registry.fail("negative_texture_file_id")
                elif guid is None or guid==registry.ZERO:
                    if kind not in (None,0) or local.get(fid) not in registry.CLASSES:
                        registry.fail("unresolved_local_texture")
                elif guid in registry.BUILTIN:
                    if kind!=0:
                        registry.fail("invalid_builtin_texture_type")
                else:
                    if kind not in (2,3):
                        registry.fail("invalid_external_texture_type")
                    if guid not in targets:
                        # Exact private tuple; document and slot position distinguish
                        # two identical references belonging to different consumers.
                        missing[(rel,di,si,fid,guid,kind)]+=1
    return missing

def summary(rows, selected):
    return {
        "missing_slots":sum(rows.values()),
        "missing_distinct_guids":len({r[4] for r in rows}),
        "missing_distinct_typed_targets":len({r[3:] for r in rows}),
        "missing_material_files":len({r[0] for r in rows}),
        "missing_selected_slots":sum(n for r,n in rows.items() if r[0] in selected),
        "missing_outside_selected_slots":sum(n for r,n in rows.items() if r[0] not in selected),
    }

def compare(before,installed,restored,selected):
    a,b,r=(summary(x,selected) for x in (before,installed,restored))
    return {
        "before":a,"installed":b,"restored":r,
        "installed_missing_identity_multiset_exact":before==installed,
        "restored_missing_identity_multiset_exact":before==restored,
        "new_missing_slots":sum((installed-before).values()),
        "removed_missing_slots":sum((before-installed).values()),
        "selected_missing_slots_all_zero":all(x["missing_selected_slots"]==0 for x in (a,b,r)),
        "outside_selected_baseline_only":bool(before) and before==installed==restored
            and all(x["missing_selected_slots"]==0 for x in (a,b,r)),
    }
