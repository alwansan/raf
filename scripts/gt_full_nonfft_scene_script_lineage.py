"""Private script-pointer extraction for already admitted structural scene rows.

This is a precursor to an original managed field join; no field type or runtime
identity is inferred from a script filename, GUID alone, or a shape match.
"""
from collections import Counter,defaultdict
import re
import yaml
from scripts.gt_full_nonfft_scene_documents import (
    HEADER,LIMIT,GUID,INT,STR,bounded_line,document_rows,
)

def need(ok,code):
    if not ok:raise ValueError(code)

DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]*)\Z")
def exact_pointer(body):
    try:
        s=body.decode("utf-8")
        # Match the admitted parser's token restrictions.
        for tok in yaml.scan(s,Loader=yaml.SafeLoader):
            need(not isinstance(tok,(yaml.tokens.AnchorToken,yaml.tokens.AliasToken,
                         yaml.tokens.TagToken,yaml.tokens.DirectiveToken)),"script_token")
        root=yaml.compose(s,Loader=yaml.SafeLoader)
    except (UnicodeError,yaml.YAMLError):
        raise ValueError("script_yaml") from None
    def mapping(n):
        need(isinstance(n,yaml.nodes.MappingNode),"script_mapping")
        d={}
        for k,v in n.value:
            need(isinstance(k,yaml.nodes.ScalarNode) and k.tag==STR and k.value not in d,"script_mapping")
            d[k.value]=v
        return d
    outer=mapping(root);need(set(outer)=={"MonoBehaviour"},"script_root")
    fields=mapping(outer["MonoBehaviour"]);need("m_Script" in fields,"script_missing")
    p=mapping(fields["m_Script"])
    need(set(p)=={"fileID","guid","type"} and all(isinstance(v,yaml.nodes.ScalarNode) for v in p.values()),"script_shape")
    f,g,t=p["fileID"],p["guid"],p["type"]
    need(f.tag==INT and DECIMAL.fullmatch(f.value) is not None and
         -2**63<=int(f.value)<2**63 and int(f.value)!=0 and
         GUID.fullmatch(g.value) is not None and int(g.value,16)!=0 and
         t.tag==INT and t.value in ("2","3"),"script_pointer")
    return (g.value.lower(),int(f.value),int(t.value))

def field_shape(path):
    """Only classify direct scalar/array syntax; nested types remain unresolved."""
    need(isinstance(path,tuple) and len(path)>=2 and path[0]=="MonoBehaviour"
         and isinstance(path[1],str) and 0<len(path[1])<=256,"field_path")
    if len(path)==2:return "direct",path[1]
    if len(path)==3 and type(path[2]) is int and path[2]>=0:return "sequence",path[1]
    return "nested",path[1]

def script_rows(path,admitted,guids,expected_type=2,limit=LIMIT):
    """Second read of known unique target documents; exact structural replay."""
    need(0<len(admitted)<=10000 and all(r[0]==114 and r[4] is True and r[3] in guids for r in admitted),"admitted_rows")
    by_id=defaultdict(list)
    for r in admitted:by_id[r[1]].append(r)
    need(len(set(admitted))==len(admitted),"admitted_rows")
    probe=re.compile(rb"|".join(g.encode() for g in sorted(guids)),re.I)
    seen=set();out=[];active=None;body=bytearray()
    def finish():
        if active is None:return
        expected=by_id[active]
        observed=document_rows(bytes(body),guids,expected_type,114,active)
        need(observed==expected,"structural_replay")
        script=exact_pointer(bytes(body))
        for row in observed:
            kind,field=field_shape(row[2])
            out.append(dict(scene_local_id=active,field_path=row[2],field=field,
                            field_shape=kind,target_guid=row[3],script_pointer=script))
    with path.open("rb") as f:
        while True:
            line,long=bounded_line(f,probe,limit)
            if long:
                need(active is None,"target_document_bound")
                continue
            if not line:break
            m=HEADER.fullmatch(line)
            if m:
                finish();body.clear();active=None
                local=int(m[2])
                if local in by_id:
                    need(int(m[1])==114 and local not in seen,"script_document_identity")
                    seen.add(local);active=local
                continue
            need(not line.startswith(b"---"),"document_header")
            if active is not None:
                need(len(body)+len(line)<=limit,"target_document_bound")
                body.extend(line)
        finish()
    need(seen==set(by_id) and len(out)==len(admitted),"script_partition")
    return out

def lineage_index(trace):
    """Exact tuple join. Shared GUID with different local ID is not a match."""
    need(type(trace) is dict and trace.get("schema_version")==1 and
         re.fullmatch(r"[0-9a-f]{32}",trace.get("export_instance","")) is not None,"trace_shape")
    rows=trace.get("objects")
    need(type(rows) is list and 0<len(rows)<=500000,"trace_bound")
    index=defaultdict(list)
    for row in rows:
        need(type(row) is dict,"trace_row")
        p=row.get("export")
        if not isinstance(p,dict) or set(p)!={"file_id","guid","type"}:continue
        g,f,t=p["guid"],p["file_id"],p["type"]
        if not (isinstance(g,str) and GUID.fullmatch(g) and int(g,16)!=0 and
                type(f) is int and -2**63<=f<2**63 and f!=0 and type(t) is int and t in (2,3)):continue
        # Include ALL classes in the tuple index, not just class115.
        index[(g.lower(),f,t)].append(row)
    return index

def join_script_trace(rows,trace):
    """Output private resolved source identities plus an aggregate partition.

    Source bytes and managed TypeDefs still require independent authentication.
    """
    index=lineage_index(trace);out=[];buckets=Counter()
    for r in rows:
        hits=index.get(r["script_pointer"],[])
        if not hits:kind="absent"
        elif len(hits)!=1:kind="ambiguous"
        elif hits[0].get("class_id")!=115:kind="wrong_class"
        elif hits[0].get("exportable") is not True:kind="not_exportable"
        else:
            s=hits[0].get("source")
            if not (type(s) is dict and set(s)=={"owner","path_id"} and
                    isinstance(s["owner"],str) and 0<len(s["owner"])<=1024 and
                    type(s["path_id"]) is int and s["path_id"]!=0):
                kind="invalid_source"
            else:
                kind="exact_tuple";out.append(dict(r,source_owner=s["owner"],source_path_id=s["path_id"]))
        buckets[kind]+=1
    need(sum(buckets.values())==len(rows) and len(out)==buckets["exact_tuple"],"trace_partition")
    order=("absent","ambiguous","wrong_class","not_exportable","invalid_source","exact_tuple")
    return out,dict(reference_rows=len(rows),script_trace_categories=[buckets[k] for k in order],
                    distinct_script_pointers=len({r["script_pointer"] for r in rows}),
                    distinct_exact_script_sources=len({(r["source_owner"],r["source_path_id"]) for r in out}),
                    field_shape_counts=[sum(r["field_shape"]==s for r in rows) for s in ("direct","sequence","nested")],
                    original_monoscript_bytes_authenticated=False,declared_managed_field_type_verified=False,
                    original_runtime_indices_verified=False,unity=False,production=False,device=False,XAPK=False)
