"""Read-only diagnostic of a script redirect's exact exported meta destination.

A unique GUID/importer/path/ID shape is only a candidate. In particular, a
PluginImporter cannot authenticate a compiled TypeDef without an assembly join.
No metadata or source identifiers are returned by the aggregate function.
"""
from collections import Counter
import hashlib
import re
from pathlib import PurePosixPath
from scripts.gt_nonfft_same_export_importer import strict_yaml
from scripts.gt_zip2_payloads import safe

LIMIT=1024*1024
CATEGORIES=("missing_asset","folder","source_script_candidate","managed_plugin_candidate",
            "wrong_id_or_type","wrong_importer","other_asset","invalid_meta")

def need(ok,code):
    if not ok:raise ValueError(code)

def check_pointer(pointer):
    need(type(pointer) is tuple and len(pointer)==3,"pointer")
    g,f,t=pointer
    need(type(g) is str and re.fullmatch("[0-9a-f]{32}",g) is not None and int(g,16)!=0
         and type(f) is int and -2**63<=f<2**63 and f!=0
         and type(t) is int and t in (2,3),"pointer")

def candidate(data,rel,files,dirs,pointer):
    """Return None only for a proven nonmatch or another GUID root."""
    check_pointer(pointer);g,f,t=pointer
    need(type(data) is bytes and 0<len(data)<=LIMIT,"meta_bound")
    # Only the target GUID may be disclosed to the private parser; no output.
    if g.encode() not in data.lower():return None
    try:
        text=data.decode("utf-8-sig")
        need("\0" not in text and "\r" not in text.replace("\r\n",""),"meta_encoding")
        root,q=strict_yaml(text)
        keys={k.value:v for k,v in root.value}
        # Use lexical scalar to handle an all-decimal GUID without YAML typing.
        node=keys.get("guid")
        if node is None or getattr(node,"value",None)!=g:
            # A case variant or competing root GUID is ambiguous, not a match.
            if node is not None and isinstance(getattr(node,"value",None),str) and node.value.lower()==g:
                return "invalid_meta"
            if any(k.casefold()=="guid" and k!="guid" for k in keys):return "invalid_meta"
            return None
        need(type(q.get("fileFormatVersion")) is int and q["fileFormatVersion"]==2,"meta_version")
        need(all(k=="guid" or k.casefold()!="guid" for k in keys),"meta_guid")
        importers=[k for k in keys if k.casefold().endswith("importer")]
        need(len(importers)==1 and type(q[importers[0]]) is dict,"meta_importer")
    except (UnicodeError,ValueError,TypeError,RecursionError):
        # A malformed target-containing document may not hide a duplicate GUID.
        return "invalid_meta"
    a=rel[:-5]
    if a in dirs:return "folder"
    if a not in files:return "missing_asset"
    ext=PurePosixPath(a).suffix
    if ext not in (".cs",".dll"):return "other_asset"
    expected="MonoImporter" if ext==".cs" else "PluginImporter"
    if importers!=[expected]:return "wrong_importer"
    if t!=3 or (ext==".cs" and f!=11500000) or (ext==".dll" and not -2**31<=f<2**31):
        return "wrong_id_or_type"
    return "source_script_candidate" if ext==".cs" else "managed_plugin_candidate"

def census(project,before,pointer):
    """Scan all Assets metadata in an authenticated snapshot, reject drift.

    Caller must independently recheck the full project snapshot afterwards.
    """
    check_pointer(pointer);files,dirs=before
    need(type(files) is dict and isinstance(dirs,set) and len(files)<=100000,"snapshot")
    counts=Counter();scanned=0
    for rel,pin in files.items():
        if not rel.startswith("Assets/") or not rel.endswith(".meta"):continue
        rp=PurePosixPath(rel)
        need(not rp.is_absolute() and ".." not in rp.parts,"path")
        p=project/rel;safe(p);need(p.is_file(),"path")
        size,sha=pin
        need(0<size<=LIMIT and p.stat().st_size==size,"meta_bound")
        with p.open("rb") as stream:data=stream.read(LIMIT+1)
        need((len(data),hashlib.sha256(data).hexdigest())==pin,"meta_drift")
        scanned+=1
        category=candidate(data,rel,files,dirs,pointer)
        if category is not None:counts[category]+=1
    total=sum(counts.values())
    need(scanned>0,"meta_population")
    return dict(meta_files_scanned=scanned,target_meta_candidates=total,
                destination_categories=[counts[k] for k in CATEGORIES],
                unique_source_script_candidate=total==counts["source_script_candidate"]==1,
                unique_managed_plugin_candidate=total==counts["managed_plugin_candidate"]==1,
                original_script_identity_verified=False,declared_managed_field_type_verified=False,
                runtime_binding_verified=False,diagnostic_only=True)
