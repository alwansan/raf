"""Private bounded original class72 same-export identity census, not a migration."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path,PurePosixPath
import re

import yaml
from scripts.gt_compute_typed_program_census import OWNERS,PINS,FFT,entries
from scripts.gt_zip2_payloads import fingerprint,safe

GUID=re.compile(r"(?m)^guid: ([a-fA-F0-9]{32})[ \t]*$")
DOC=re.compile(r"(?m)^--- !u!(\d+) &(-?\d+)(?: stripped)?[ \t]*$")
NAME=re.compile(r"(?m)^  m_Name:([^\r\n]*)$")
CATEGORIES=("trace_missing","trace_duplicate","trace_nonexportable","pointer_wrong",
            "trace_guid_collision","meta_missing","meta_duplicate","asset_unsafe_or_missing",
            "document_wrong","name_wrong","exact_identity")

# Only authored fixed codes may escape private processing. Never print arbitrary
# exceptions, file paths, exported names, trace rows or object identifiers.
SAFE_CODES=frozenset((
    "owner_population","owner_digest","object_population","object_digest",
    "variant_population","kernel_population","kernel_identity","variant_map_population",
    "source_name","source_population","file_bound","trace_schema","trace_bound",
    "trace_row","trace_source","unexpected_class72_identity","unexpected_class72_owner","unexpected_class72_path","assets_root",
    "meta_population_bound","meta_total_bound","ambiguous_meta_guid","partition",
    "source_rehash","report_partition","output_scope",
    "symlinked_original_or_stage","hardlinked_original_or_stage","unexpected_source_or_stage_kind",
))

def safe_failure(exc):
    if type(exc) is ValueError and len(exc.args)==1 and type(exc.args[0]) is str and exc.args[0] in SAFE_CODES:
        return exc.args[0]
    if isinstance(exc,UnicodeError):return "private_text_decode_error"
    if isinstance(exc,json.JSONDecodeError):return "private_json_decode_error"
    if isinstance(exc,FileNotFoundError):return "private_file_missing"
    if isinstance(exc,PermissionError):return "private_permission_error"
    if isinstance(exc,OSError):return "private_os_error"
    if isinstance(exc,ValueError):return "other_private_value_error"
    if isinstance(exc,TypeError):return "private_type_error"
    if isinstance(exc,KeyError):return "private_key_error"
    return "other_private_error"

def phase(name):
    print("GT_COMPUTE_IDENTITY_PHASE "+name,flush=True)

def source_names(root):
    import UnityPy
    phase("source_authentication")
    if set(p.name for p in root.iterdir())!=set(OWNERS):raise ValueError("owner_population")
    result={}
    for owner,pin in OWNERS.items():
        if fingerprint(root/owner)!=pin:raise ValueError("owner_digest")
        env=UnityPy.load(str(root/owner))
        for obj in env.file.objects.values():
            if obj.type.name!="ComputeShader":continue
            key=(owner,int(obj.path_id))
            if key not in PINS or key in result:raise ValueError("object_population")
            digest,count=PINS[key]
            if hashlib.sha256(obj.get_raw_data()).hexdigest()!=digest:raise ValueError("object_digest")
            tree=obj.read_typetree()
            entries(tree,count)
            name=tree.get("m_Name")
            if not isinstance(name,str) or not 0<len(name)<=256:raise ValueError("source_name")
            result[key]=name
        del env
    if set(result)!=set(PINS):raise ValueError("source_population")
    phase("source_names_admitted")
    return result

def text_file(path,limit):
    safe(path)
    if not path.is_file() or not 0<path.stat().st_size<=limit:raise ValueError("file_bound")
    return path.read_text(encoding="utf-8-sig")

def trace_index(trace,names,diagnostic=False):
    if not isinstance(trace,dict) or trace.get("schema_version")!=1 or not re.fullmatch(r"[0-9a-f]{32}",trace.get("export_instance","")):
        raise ValueError("trace_schema")
    rows=trace.get("objects")
    if not isinstance(rows,list) or len(rows)>100000:raise ValueError("trace_bound")
    indexed=defaultdict(list)
    foreign=[]
    all_guids=Counter()
    owners={k[0] for k in names}
    folded={(k[0].casefold(),k[1]) for k in names}
    paths={k[1] for k in names}
    for row in rows:
        if not isinstance(row,dict):raise ValueError("trace_row")
        if row.get("class_id")!=72:continue
        s=row.get("source")
        if not isinstance(s,dict) or set(s)!={"owner","path_id"} or not isinstance(s["owner"],str) or type(s["path_id"]) is not int:
            raise ValueError("trace_source")
        key=(PurePosixPath(s["owner"].replace("\\","/")).name,s["path_id"])
        g=raw_guid(row)
        if g is not None:all_guids[g]+=1
        if key not in names:
            code="unexpected_class72_path" if key[0] in owners else "unexpected_class72_owner"
            if not diagnostic:raise ValueError(code)
            # No alias is admitted, even if the case or path ID resembles
            # a pinned original. Foreign rows are classified separately.
            category=(0 if key[0] in owners else
                      1 if (key[0].casefold(),key[1]) in folded else
                      2 if key[1] in paths else 3)
            foreign.append((key,row,category,g))
            continue
        indexed[key].append(row)
    return indexed,foreign,all_guids

def raw_guid(row):
    p=row.get("export")
    g=p.get("guid") if isinstance(p,dict) else None
    return g.lower() if isinstance(g,str) and re.fullmatch("[0-9a-fA-F]{32}",g) and int(g,16)!=0 else None

def target(row):
    p=row.get("export")
    if not isinstance(p,dict) or set(p)!={"file_id","guid","type"} or type(p["file_id"]) is not int or type(p["type"]) is not int or p["file_id"]!=7200000 or p["type"]!=2:
        return None
    return raw_guid(row)

def metas(assets,selected):
    safe(assets)
    if not assets.is_dir():raise ValueError("assets_root")
    index=defaultdict(list);total=0
    for i,p in enumerate(assets.rglob("*.meta"),1):
        if i>60000:raise ValueError("meta_population_bound")
        t=text_file(p,1024*1024)
        total+=len(t)
        if total>128*1024*1024:raise ValueError("meta_total_bound")
        g=GUID.findall(t)
        relevant=[x.lower() for x in g if x.lower() in selected]
        if relevant:
            if len(g)!=1:raise ValueError("ambiguous_meta_guid")
            index[relevant[0]].append(p)
    return index

def document(path,expected):
    try:
        if path.suffix!=".asset":return CATEGORIES[7]
        t=text_file(path,32*1024*1024)
    except (OSError,ValueError,UnicodeError):return CATEGORIES[7]
    ds=DOC.findall(t)
    if ds!=[("72","7200000")] or len(re.findall(r"(?m)^ComputeShader:[ \t]*$",t))!=1:
        return CATEGORIES[8]
    m=NAME.findall(t)
    if len(m)!=1:return CATEGORIES[9]
    try:
        parsed=yaml.safe_load("m_Name:"+m[0])
    except yaml.YAMLError:return CATEGORIES[9]
    if not isinstance(parsed,dict) or parsed.get("m_Name")!=expected:return CATEGORIES[9]
    return CATEGORIES[10]

def audit(assets,trace,names,diagnostic=False):
    phase("trace_identity_index")
    indexed,foreign,all_guids=trace_index(trace,names,diagnostic)
    phase("trace_identity_partitioned")
    prelim={};targets={}
    for k in names:
        rs=indexed[k]
        if not rs:prelim[k]=CATEGORIES[0];continue
        if len(rs)!=1:prelim[k]=CATEGORIES[1];continue
        r=rs[0]
        if r.get("exportable") is not True:prelim[k]=CATEGORIES[2];continue
        guid=target(r)
        if guid is None:prelim[k]=CATEGORIES[3];continue
        targets[k]=guid
    # Include every class72 row, even a nonexportable or malformed pointer
    # with a parseable GUID. Never treat shared foreign GUIDs as unique.
    population=all_guids
    phase("meta_guid_scan")
    meta=metas(assets,set(targets.values()))
    phase("meta_guid_scan_complete")
    phase("physical_document_classification")
    for k,g in targets.items():
        if population[g]!=1:prelim[k]=CATEGORIES[4];continue
        paths=meta[g]
        if not paths:prelim[k]=CATEGORIES[5];continue
        if len(paths)!=1:prelim[k]=CATEGORIES[6];continue
        prelim[k]=document(paths[0].with_suffix(""),names[k])
    if set(prelim)!=set(names):raise ValueError("partition")
    if not diagnostic:return prelim
    categories=Counter(item[2] for item in foreign)
    selected=set(targets.values())
    extra={
        "trace_class72_rows":sum(len(rows) for rows in indexed.values())+len(foreign),
        "trace_expected_identity_rows":sum(len(rows) for rows in indexed.values()),
        "trace_unadmitted_rows":len(foreign),
        "unadmitted_identity_classes":[categories[i] for i in range(4)],
        "unadmitted_distinct_identity_count":len({x[0] for x in foreign}),
        "unadmitted_exportable_rows":sum(x[1].get("exportable") is True for x in foreign),
        "unadmitted_type2_class72_pointer_rows":sum(target(x[1]) is not None for x in foreign),
        "unadmitted_rows_sharing_candidate_guid":sum(x[3] in selected for x in foreign),
        "candidate_guids_shared_with_unadmitted_rows":len({x[3] for x in foreign if x[3] in selected}),
        "strict_trace_population_pass":not foreign,
        "unadmitted_rows_accepted":False,
        "migration_authorized":False,
    }
    if sum(extra["unadmitted_identity_classes"])!=len(foreign):raise ValueError("partition")
    return prelim,extra

def report(root,project,trace_path):
    names=source_names(root)
    phase("read_private_trace")
    trace=json.loads(text_file(trace_path,128*1024*1024))
    results,trace_counts=audit(project/"Assets",trace,names,diagnostic=True)
    phase("source_rehash")
    for owner,pin in OWNERS.items():
        if fingerprint(root/owner)!=pin:raise ValueError("source_rehash")
    counts=Counter(results.values())
    other=Counter(v for k,v in results.items() if k!=FFT)
    if sum(counts.values())!=9 or sum(other.values())!=8:raise ValueError("report_partition")
    return {"status":"COMPLETE_COMPUTE_SAME_EXPORT_IDENTITY_DIAGNOSTIC","source_owners":3,
        **trace_counts,
        "source_bytes":sum(x[0] for x in OWNERS.values()),"original_objects":9,
        "other_objects":8,"all_identity_categories":[counts[x] for x in CATEGORIES],
        "nonfft_identity_categories":[other[x] for x in CATEGORIES],
        "fft_identity_category":CATEGORIES.index(results[FFT]),
        "exact_original_guid_document_names":counts[CATEGORIES[10]],
        "exact_nonfft_guid_document_names":other[CATEGORIES[10]],
        "source_rehash_verified":True,"bounded_export_only":True,
        "full_dependency_closure":False,"consumer_pptr_verified":False,"kernel_runtime_indices_verified":False,
        "production":False,"unity":False,"device":False,"XAPK":False}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("root","project","trace","output"):p.add_argument(arg,type=Path)
    a=p.parse_args()
    try:
        if a.output.exists() or a.output.is_relative_to(a.root) or a.output.is_relative_to(a.project):
            raise ValueError("output_scope")
        r=report(a.root,a.project,a.trace);t=json.dumps(r,sort_keys=True)
        a.output.write_text(t+"\n");print("GT_COMPUTE_SAME_EXPORT "+t)
    except Exception as exc:
        print("GT_COMPUTE_SAME_EXPORT_INCONCLUSIVE code="+safe_failure(exc),flush=True)
        raise SystemExit(2)
