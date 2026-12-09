"""Prepared strict one-kernel transaction for an authenticated same-export target.

Not wired into the native build. A future production caller must independently
admit the original-source and actual original-export editor receipts, reauthenticate
owners/trace and public source manifest, and supply the exact same-export key.
This module has no CLI and never requests a Player.
"""
import hashlib
import re
from pathlib import Path
from scripts.gt_postfx_histogram_same_export import exact_target
from scripts.gt_compute_same_export_identity import metas
from scripts.gt_install_original_compute_resources import snapshot
from scripts.gt_zip2_payloads import safe,fingerprint
from scripts.restore_postfx_compute import verified_source
from scripts.restore_postfx_shaders import INCLUDES
from scripts.restore_tmp_shaders import rewrite_includes

DEST="Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute"
DIRECTIVE=b"#pragma kernel KEyeHistogramClear"
PATTERN=rb"(?m)^#pragma kernel (\w+)[ \t]*\r?$"

def need(v,c):
    if not v:raise ValueError(c)

def pin(b):
    return len(b),hashlib.sha256(b).hexdigest()

def single_program(raw,include_sources):
    text=verified_source(raw)
    need(all(n in include_sources for n in ("Common.cginc","EyeAdaptation.cginc")),"include_population")
    src=rewrite_includes(text,{n:include_sources[n] for n in ("Common.cginc","EyeAdaptation.cginc")},INCLUDES).encode("utf-8")
    need(re.findall(PATTERN,src)==[b"KEyeHistogram",b"KEyeHistogramClear"] and src.count(DIRECTIVE)==1,"kernel_shape")
    result=src.replace(DIRECTIVE,b"// "+DIRECTIVE,1)
    need(re.findall(PATTERN,result)==[b"KEyeHistogram"] and result.replace(b"// "+DIRECTIVE,DIRECTIVE,1)==src,"kernel_delta")
    return result

def importer(g):
    need(re.fullmatch(r"[a-f0-9]{32}",g) is not None and int(g,16)!=0,"export_guid")
    return ("fileFormatVersion: 2\nguid: "+g+"\nComputeShaderImporter:\n  externalObjects: {}\n  currentAPIMask: 4\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode("utf-8")

def identity(p):
    s=p.stat()
    return s.st_dev,s.st_ino

def exclusive(p,b,created):
    safe(p)
    with p.open("xb") as f:
        created.append((p,identity(p)))
        f.write(b)
    need(fingerprint(p)==pin(b),"write_pin")

def remove_owned(created):
    failed=False
    for p,i in reversed(created):
        try:
            if p.exists() or p.is_symlink():
                safe(p)
                need(identity(p)==i,"rollback_foreign")
                p.unlink()
        except (OSError,ValueError,RuntimeError):failed=True
    return not failed

def install_candidate(project,backup,trace,key,raw,include_sources,original_names,revalidate=None):
    need(revalidate is None or callable(revalidate),"retained_guard")
    for p in (project,backup):safe(p)
    need(project.is_absolute() and backup.is_absolute() and not backup.exists() and not backup.is_relative_to(project),"scope")
    need(original_names==["KEyeHistogram"],"original_kernel_contract")
    old,g=exact_target(project,trace,key)
    om=Path(str(old)+".meta")
    before=snapshot(project)
    files,dirs=before
    output=project/DEST;dm=Path(str(output)+".meta")
    for p in (old,om,output,dm):safe(p)
    for n in ("Common.cginc","EyeAdaptation.cginc"):
        p=project/INCLUDES/n;safe(p)
        need(n in include_sources and p.is_file() and p.read_bytes()==rewrite_includes(include_sources[n],include_sources,INCLUDES).encode("utf-8"),"include_identity")
    program=single_program(raw,include_sources);meta=importer(g)
    orig=old.read_bytes();origmeta=om.read_bytes()
    expected=dict(files)
    for p,b in ((old,orig),(om,origmeta)):
        need(expected.pop(p.relative_to(project).as_posix())==pin(b),"old_pin")
    occupied={x.casefold() for x in set(files)|dirs}
    for rel in files:
        lower=rel.casefold()
        if "/resources/shaders/eyehistogram." in lower and not lower.endswith(".meta"):
            need(rel==old.relative_to(project).as_posix(),"resource_conflict")
    newdirs=set()
    for p,b in ((output,program),(dm,meta)):
        rel=p.relative_to(project).as_posix()
        need(rel.casefold() not in occupied and not p.exists(),"destination_conflict")
        expected[rel]=pin(b)
        for parent in p.parents:
            if parent==project:break
            rel=parent.relative_to(project).as_posix()
            if rel not in dirs:
                need(rel.casefold() not in occupied and (rel+".meta").casefold() not in occupied,"directory_conflict")
                newdirs.add(rel)
    saved=backup/old.relative_to(project);sm=Path(str(saved)+".meta")
    need(snapshot(project)==before,"preflight_drift")
    backups=[]
    try:
        backup.mkdir(exist_ok=False)
        saved.parent.mkdir(parents=True,exist_ok=True)
        exclusive(saved,orig,backups);exclusive(sm,origmeta,backups)
    except BaseException:
        remove_owned(backups)
        raise
    created=[];removed=[];created_dirs=[]
    try:
        for d in sorted(newdirs,key=lambda x:(x.count("/"),x)):
            p=project/d;safe(p);p.mkdir();created_dirs.append(p)
        exclusive(output,program,created);exclusive(dm,meta,created)
        need(old.read_bytes()==orig and om.read_bytes()==origmeta,"original_drift")
        need(saved.read_bytes()==orig and sm.read_bytes()==origmeta,"backup_pin")
        old.unlink();removed.append((old,orig))
        om.unlink();removed.append((om,origmeta))
        need(metas(project/"Assets",{g})=={g:[dm]},"unique_guid")
        need(snapshot(project)==(expected,dirs|newdirs),"snapshot_delta")
        if revalidate is not None:revalidate()
        need(snapshot(project)==(expected,dirs|newdirs),"post_guard_snapshot_delta")
    except BaseException as e:
        ok=True
        for p,b in removed:
            try:
                exclusive(p,b,[])
            except (OSError,ValueError,RuntimeError):ok=False
        ok=remove_owned(created) and ok
        for d in reversed(created_dirs):
            try:d.rmdir()
            except OSError:pass # never delete a foreign arrival
        if not ok:raise RuntimeError("rollback_conflict") from e
        raise
    return dict(status="RETAINED_ONE_KERNEL_HISTOGRAM_CANDIDATE",
                exact_migration_delta=True,original_export_guid_preserved=True,exact_backup_pair=True,
                original_type2_fileid=7200000,kernels=1,pragma_only_source_delta=True,
                unique_resource_path=True,original_program_equivalence=False,
                original_runtime_verified=False,original_guid_imported=False,production=False,device=False,XAPK=False)
