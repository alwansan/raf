"""Independent private post-editor gate; no original inputs used in fixtures.
Raw C# receipt cannot assert source/export rehash. Re-admit original and
staged owners using the retained authenticated adapter before finalization.
"""
import json,re
from collections import Counter
from pathlib import Path,PurePosixPath
import terrain_cohort_binary as binary

def need(ok):
    if not ok:raise ValueError("cohort_post_editor_contract")
def digest(raw):return binary.sha(raw)
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d);d[k]=v
    return d
def read_json(path,limit=256*1024):
    return json.loads(binary.bounded(path,limit),object_pairs_hook=unique)
def safe_export(root,rel):
    need(type(rel) is str and "\\" not in rel and not rel.startswith("/") and
         len(rel)<=1024 and all(p not in ("",".","..") for p in rel.split("/")))
    p=root
    for part in PurePosixPath(rel).parts:
        p=p/part;need(not p.is_symlink())
    need(p.resolve().is_relative_to(root.resolve()))
    return p
def protected_rehash(root,protected,manifest):
    need(root.is_dir() and not root.is_symlink() and type(protected) is dict and len(protected)==92)
    # Bind exact source-export content+meta pairs to the independently staged
    # input descriptors. Duplicate hashes alone cannot stand in for pairs.
    expected=Counter()
    for key,ext in (("terrains",".asset"),("textures",".png")):
        for row in manifest[key]:
            a=row["before" if key=="terrains" else "png"];b=row["meta"]
            expected[(ext,a["sha256"],b["sha256"])]+=1
    found=Counter()
    for rel,sha in protected.items():
        need(type(sha) is str and re.fullmatch("[0-9a-f]{64}",sha))
        p=safe_export(root,rel)
        need(digest(binary.bounded(p,128*1024**2))==sha)
        if rel.endswith(".meta"):
            need(rel[:-5] in protected);continue
        ext=p.suffix
        need(ext in (".asset",".png") and rel+".meta" in protected)
        found[(ext,sha,protected[rel+".meta"])]+=1
    need(found==expected)
    return 92

def raw_receipt(r,run,input_hash):
    need(type(r) is dict and r.get("run_id")==run and r.get("input_sha256")==input_hash)
    need(r.get("status")=="OBSERVED_EDITOR_PUBLIC_COHORT_ABA" and r.get("phase")=="complete" and
         r.get("failure_category")=="" and r.get("private_guard") is True and r.get("rollback_attempted") is True and
         r.get("rollback_bytes_exact") is True and r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2")
    need(all(r.get(k) is False for k in ("public_setter_used","device","production_integration","XAPK","full_dependency_closure_proven")))
    for k,n in (("baseline_links",196),("candidate_links",196),("restored_links",196),
                ("native_storage_exact",6),("restored_textures",13)):
        need(type(r.get(k)) is int and r[k]==n)
    # The raw editor is not an independent verifier of the source.
    need("source_export_rehash_exact" not in r)
    return dict(run_id=run,input_sha256=input_hash,private_guard=True,public_setter_used=False,
        rollback_bytes_exact=True,backend=r["backend"],unity_version=r["unity_version"],
        device=False,production_integration=False,XAPK=False,full_dependency_closure_proven=False,
        snapshots={phase:r.get(phase) for phase in binary.PHASES})
def finalize(private,project,run,verify_owners,verify_blobs):
    private=Path(private);project=Path(project)
    need(private.is_dir() and not private.is_symlink() and
         not private.resolve().is_relative_to(project.resolve()))
    need(binary.bounded(private/"editor-output-private",512).decode("ascii").strip()==run)
    raw=binary.bounded(private/"input.json",256*1024)
    m=json.loads(raw,object_pairs_hook=unique);binary.manifest(m);need(m["run_id"]==run)
    r=raw_receipt(read_json(private/"editor-cohort-raw.json"),run,digest(raw))
    # Check all 131 private stage descriptors again, then exact source and
    # staged-owner admission; never derive those booleans from the editor.
    need(verify_blobs(private,m) is True)
    verify_owners()
    n=protected_rehash(project,read_json(private/"protected.json"),m)
    need(n==92)
    r["source_export_rehash_exact"]=True
    phases=binary.descriptors(r,run,digest(raw))
    for phase,rows in phases.items():
        for row in rows:
            b=binary.bounded(private/row["blob"],128*1024**2)
            need(len(b)==row["bytes"] and digest(b)==row["sha256"])
    # Exclusive write only after all rehash and receipt checks.
    with (private/"cohort-editor-receipt.json").open("x",encoding="utf-8") as f:
        json.dump(r,f,sort_keys=True,separators=(",",":"));f.write("\n")
    return dict(status="EDITOR_PUBLIC_AND_SOURCE_EXPORT_REHASH_PASS",public_rows_each=196,
        saved_native_chains=6,restored_textures=13,protected_export_files=92,private_snapshots=99,
        original_assets_production_integrated=False,device=False,production_integration=False,XAPK=False,
        binary_order_type_proven=False,full_dependency_closure_proven=False)
def main():
    import argparse
    p=argparse.ArgumentParser()
    for key in ("source","destination","project","private"):p.add_argument("--"+key,required=True,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_EDITOR_COHORT_REHASH",binary_order_type_proven=False,production_integration=False,device=False,XAPK=False)
    try:
        import detail_actual_adapter as actual
        from terrain_stage_contract import verify_private
        def owners():
            plan=actual.plan()
            actual.verify_original(a.source,plan[5]);actual.verify_staged(a.destination,plan[5])
        out=finalize(a.private,a.project,a.run_id,owners,verify_private)
    except Exception:out["failure_category"]="private_post_editor_contract_rejected"
    print("GT_TERRAIN_COHORT_POST_EDITOR "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="EDITOR_PUBLIC_AND_SOURCE_EXPORT_REHASH_PASS" else 2
if __name__=="__main__":raise SystemExit(main())
