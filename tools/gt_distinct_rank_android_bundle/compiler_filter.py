"""Source-to-engine exact key pair contract and safe callback counts."""
from scripts.gt_runtime_keyword_contract import keyword_set

COUNTS=(8,13,8,4)
MODES=("ForwardBase","ForwardAdd","Deferred","ShadowCaster")
def need(ok,why):
    if not ok:raise ValueError(why)
def pairs(source,expected):
    need(len(source)==len(expected)==4,"filter_pass_population")
    rows=[]
    for row,engine,mode,count in zip(source,expected,MODES,COUNTS,strict=True):
        need(len(row["routes"])==len(engine["variants"])==count and engine["passType"]==mode,"filter_route_population")
        aliases={};variants=[]
        for i,(original,e) in enumerate(zip(row["routes"],engine["variants"],strict=True)):
            full=keyword_set(original["enabled"]);key=keyword_set(e["keywords"])
            need(key<=full,"filter_source_engine_mapping")
            for k in (full,key):
                need(aliases.setdefault(k,i)==i,"filter_alias_collision")
            variants.append(dict(sourceKeywords=sorted(full),engineKeywords=sorted(key)))
        rows.append(dict(passType=mode,variants=variants))
    return rows
def summary(r):
    rows=r.get("compilerFilterRows")
    valid=r.get("compilerFilterConfigured") is True and type(rows) is list and 0<len(rows)<=8
    clean=[];seen=set()
    for row in rows if type(rows) is list and len(rows)<=8 else []:
        if type(row) is not dict:valid=False;continue
        p=row.get("passIndex");s=row.get("stage")
        if type(p) is not int or not 0<=p<4 or s not in ("Vertex","Fragment") or (p,s) in seen:
            valid=False;continue
        fields=("inputCount","keptCount","rejectedCount","distinctRoutes")
        if any(type(row.get(k)) is not int or not 0<=row[k]<=10000000 for k in fields):
            valid=False;continue
        if row["inputCount"]!=row["keptCount"]+row["rejectedCount"] or row["distinctRoutes"]>min(COUNTS[p],row["keptCount"]):
            valid=False;continue
        seen.add((p,s))
        clean.append(dict(pass_index=p,stage=s,**{k:row[k] for k in fields}))
    covered=valid and all(any(x["pass_index"]==i and x["stage"]=="Vertex" and x["distinctRoutes"]==n for x in clean)
                          for i,n in enumerate(COUNTS)) and all(x["distinctRoutes"]==COUNTS[x["pass_index"]] for x in clean if x["stage"]=="Fragment")
    pre=r.get("preBuildErrorCount");guard=r.get("preBuildUnmappedGuardCount")
    return dict(compiler_filter_configured=r.get("compilerFilterConfigured") is True,
        compiler_filter_rows_valid=valid,compiler_filter_route_coverage_exact=covered,
        compiler_filter_input_count=sum(x["inputCount"] for x in clean),
        compiler_filter_kept_count=sum(x["keptCount"] for x in clean),
        compiler_filter_rejected_count=sum(x["rejectedCount"] for x in clean),
        compiler_filter_rows=clean,pre_build_shader_error_count=pre if type(pre) is int and 0<=pre<=100000 else None,
        pre_build_unmapped_guard_count=guard if type(guard) is int and 0<=guard<=100000 else None)
