"""Private exact script and ComputeShader scene tuple transition, static only.

Call only after the full original-source named PPtr replay and same-instance
seven-object translation plan. This does not import scenes or run game code.
"""
import hashlib,re
from collections import defaultdict
from pathlib import PurePosixPath
from scripts.gt_zip2_payloads import fingerprint,safe
from scripts.gt_full_nonfft_consumer_census import snapshot,patterns
from scripts.gt_full_nonfft_private_install import offsets
from scripts.gt_full_nonfft_scene_admission import paired_scene
from scripts.gt_full_nonfft_scene_documents import header_census,scene_rows
from scripts.gt_full_nonfft_scene_script_lineage import script_rows
from scripts.gt_nonfft_same_export_importer import importer_meta
from scripts.gt_nonfft_script_redirect_destination import candidate

GUID=re.compile(r"[0-9a-f]{32}\Z")
FIELD=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,255}\Z")
def need(ok,code):
    if not ok:raise ValueError(code)
def digest(b):
    return len(b),hashlib.sha256(b).hexdigest()
def guid(g):
    return type(g) is str and GUID.fullmatch(g) is not None and int(g,16)!=0
def relpath(s):
    return type(s) is str and s.startswith("Assets/") and len(s)<=1024 and not any(x in ("",".","..") for x in s.split("/")) and "\\" not in s
def exact_script(pointer):
    return type(pointer) is tuple and len(pointer)==3 and guid(pointer[0]) and pointer[1:]==(11500000,3)
def row_key(row):
    need(type(row) is dict and type(row.get("scene_local_id")) is int and row["scene_local_id"]!=0 and
         type(row.get("field")) is str and FIELD.fullmatch(row["field"]) and row.get("field_shape")=="direct" and
         row.get("field_path")==("MonoBehaviour",row["field"]) and guid(row.get("target_guid")) and
         exact_script(row.get("script_pointer")),"tuple_shape")
    return (row["scene_local_id"],row["field"],row["target_guid"],row["script_pointer"])
def partition(rows):
    keys=[row_key(r) for r in rows]
    need(len(keys)==len(set(keys)),"duplicate_tuple")
    need(len({(k[0],k[1]) for k in keys})==len(keys),"duplicate_field")
    return set(keys)
def verify_scene(original,copy,guids,expected):
    """Create B using only type-byte edits. Re-extract exact script and field tuples."""
    safe(original);safe(copy)
    need(not copy.exists() and copy.parent.is_dir() and original!=copy,"copy_scope")
    pin=fingerprint(original)
    exp=partition(expected)
    need(bool(exp) and len(exp)<=10000 and {k[2] for k in exp}<=guids,"expected")
    pos,already=offsets(original,patterns(guids))
    need(already==0 and len(pos)==len(exp),"source_count")
    census=header_census(original,guids)
    need(census["duplicate_headers"]==0 and census["target_rows"]==len(exp),"headers")
    a=scene_rows(original,guids,2,max_documents=census["headers"])
    actual_a=script_rows(original,a,guids,expected_type=2)
    need(partition(actual_a)==exp,"source_tuple")
    paired_scene(original,guids,pos,copy,max_documents=census["headers"])
    b=scene_rows(copy,guids,3,max_documents=census["headers"])
    actual_b=script_rows(copy,b,guids,expected_type=3)
    need(partition(actual_b)==exp and a==b,"destination_tuple")
    need(fingerprint(original)==pin,"source_drift")
    return len(exp)

def verify_identity_census(project,before,owners):
    """Single pass over all Assets meta: exact owner only, no hidden collisions.

    owners maps each GUID to its expected .meta path and candidate category.
    The prior source and importer checks remain mandatory.
    """
    files,dirs=before
    need(type(owners) is dict and 0<len(owners)<=8 and all(guid(g) for g in owners),"identity_population")
    need(len({p for p,c in owners.values()})==len(owners),"identity_population")
    need(all(relpath(p) and p.endswith(".meta") and p in files and c in ("other_asset","source_script_candidate")
             for p,c in owners.values()),"identity_owner")
    hits=set();scanned=0
    for rel,pin in sorted(files.items()):
        if not rel.startswith("Assets/") or not rel.lower().endswith(".meta"):continue
        need(relpath(rel) and rel.endswith(".meta"),"meta_path")
        p=project/rel;safe(p)
        need(0<pin[0]<=1024*1024 and p.is_file() and p.stat().st_size==pin[0],"meta_bound")
        with p.open("rb") as stream:data=stream.read(1024*1024+1)
        need(digest(data)==pin,"meta_drift")
        scanned+=1
        lower=data.lower()
        for g,(expected,category) in owners.items():
            if g.encode() not in lower:continue
            ptr=(g,11500000,3) if category=="source_script_candidate" else (g,7200000,2)
            observed=candidate(data,rel,files,dirs,ptr)
            if observed is None:continue
            need(rel==expected and observed==category and g not in hits,"meta_identity_collision")
            hits.add(g)
    need(hits==set(owners),"meta_identity_missing")
    return scanned

def verify_destination_paths(before,paths):
    files,dirs=before
    occupied={x.casefold() for x in set(files)|dirs}
    proposed=set()
    for path in paths:
        need(relpath(path) and path.endswith(".compute"),"target_path")
        for name in (path,path+".meta"):
            key=name.casefold()
            need(key not in occupied and key not in proposed,"target_collision")
            proposed.add(key)

def verify_pair(project,before,pair,q):
    """Require exact existing native asset/meta and deterministic importer-only replacement."""
    old,new,code,meta=pair
    for p in (old,new,old.with_suffix(".asset.meta"),new.with_suffix(".compute.meta")):safe(p)
    a=old.relative_to(project).as_posix();b=new.relative_to(project).as_posix()
    need(relpath(a) and relpath(b) and old.suffix==".asset" and new==old.with_suffix(".compute"),"target_path")
    verify_destination_paths(before,[b])
    need(a in before[0] and a+".meta" in before[0] and b not in before[0] and b+".meta" not in before[0] and
         not new.exists() and not new.with_suffix(".compute.meta").exists(),"target_collision")
    need(fingerprint(old)==before[0][a] and fingerprint(old.with_suffix(".asset.meta"))==before[0][a+".meta"],"target_drift")
    g=q.get("guid")
    need(guid(g) and q.get("target")==new.name and type(code) is bytes and 0<len(code)<=2*1024*1024 and
         type(meta) is bytes and 0<len(meta)<=1024*1024,"target_shape")
    need(digest(code)[1]==q.get("sha") and digest(meta)[1]==q.get("metaSha"),"target_digest")
    need(importer_meta(old.with_suffix(".asset.meta").read_bytes(),g)==meta,"target_meta")
    return g,b
def prepare(project,before,rows,pairs,qrows,script_query,private):
    """Private B copies and aggregate; caller separately proves original-source and editor evidence."""
    for p in (project,private):safe(p)
    need(private.is_dir() and not any(private.iterdir()) and not private.resolve().is_relative_to(project.resolve()),"private_scope")
    need(len(rows)==9 and len(pairs)==len(qrows)==7,"population")
    targets=dict(verify_pair(project,before,p,q) for p,q in zip(pairs,qrows))
    need(len(targets)==7 and len(set(targets.values()))==7,"target_population")
    verify_destination_paths(before,targets.values())
    script=(script_query.get("guid"),11500000,3);need(exact_script(script),"script_identity")
    rel=script_query.get("path");need(relpath(rel) and rel.endswith(".cs") and rel in before[0] and rel+".meta" in before[0],"script_path")
    src=project/rel;m=project/(rel+".meta");safe(src);safe(m)
    need(fingerprint(src)==before[0][rel] and fingerprint(m)==before[0][rel+".meta"] and
         before[0][rel][1]==script_query.get("sha") and before[0][rel+".meta"][1]==script_query.get("metaSha"),"script_digest")
    need(candidate(m.read_bytes(),rel+".meta",*before,script)=="source_script_candidate","script_meta")
    need(script[0] not in targets,"script_target_guid_collision")
    owners={g:(str(PurePosixPath(path).with_suffix(".asset"))+".meta","other_asset") for g,path in targets.items()}
    owners[script[0]]=(rel+".meta","source_script_candidate")
    meta_scanned=verify_identity_census(project,before,owners)
    by_scene=defaultdict(list)
    for r in rows:
        k=row_key(r);need(k[3]==script and k[2] in targets,"row_join")
        s=r.get("scene_rel");need(relpath(s) and s.endswith(".unity") and s in before[0],"scene_path")
        by_scene[s].append(r)
    need(len(by_scene)==3 and sorted(map(len,by_scene.values()))==[3,3,3] and len({r["target_guid"] for r in rows})==1,"scene_population")
    total=0
    for i,(s,rr) in enumerate(sorted(by_scene.items())):
        p=project/s;need(fingerprint(p)==before[0][s],"scene_drift")
        total+=verify_scene(p,private/(str(i)+".unity"),set(targets),rr)
        need(fingerprint(p)==before[0][s],"scene_drift")
    need(total==9 and snapshot(project)==before,"export_drift")
    return dict(static_transition_exact_rows=total,static_script_tuple_preserved_rows=total,
        static_scene_copies=3,static_destination_importer_pairs=7,static_referenced_compute_targets=1,
        static_meta_files_scanned=meta_scanned,static_unique_root_guid_owners=8,static_casefold_destination_paths=14,
        full_export_unchanged=True,scene_loaded=False,unity=False,dispatch_executed=False,production=False,device=False,XAPK=False)
