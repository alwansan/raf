"""Private compiler-site to original CLR owner and name-clue census.

Exact path candidates and metadata name equality are diagnostics only.
No decompiled source edits, raw identifiers, signature/IL resolution or runtime claim.
"""
import contextlib
import io
import json
import os
import subprocess
from pathlib import Path
import re
from collections import defaultdict
from scripts.gt_nonfft_script_engine_type_resolution import expected_path
from scripts.gt_zip2_payloads import fingerprint,safe

def need(ok,code):
    if not ok:raise ValueError(code)

def rows(t,name,limit=100000):
    table=getattr(t,name,None)
    out=table.rows if table is not None else []
    need(len(out)<=limit,"owner_metadata_bound")
    return out

def deref(index):
    row=getattr(index,"row",None)
    need(row is not None,"owner_metadata_index")
    return row

def owner_index(assembly,types,nesting):
    """Map exact canonical top-level export paths to original type families.

    Nested types map only through explicit NestedClass metadata. Generic or
    sanitized file names are not guessed. Duplicate paths remain ambiguous.
    """
    by_id={id(r):r for r in types}
    need(0<len(types)<=50000 and len(by_id)==len(types),"owner_type_population")
    parents={}
    for child,parent in nesting:
        c,p=id(child),id(parent)
        need(c in by_id and p in by_id and c!=p and c not in parents,"owner_nested_index")
        parents[c]=p
    family=defaultdict(list)
    for k in by_id:
        root=k;visited=set()
        while root in parents:
            need(root not in visited and len(visited)<128,"owner_nested_cycle")
            visited.add(root);root=parents[root]
        family[root].append(by_id[k])
    paths=defaultdict(list)
    for root,group in family.items():
        r=by_id[root]
        path=expected_path((assembly,str(r.TypeNamespace or ""),str(r.TypeName)))
        if path is not None:paths[path].append(group)
    return dict(paths)

def metadata_owner_index(t,assembly):
    types=rows(t,"TypeDef",50000)
    nesting=[(deref(r.NestedClass),deref(r.EnclosingClass)) for r in rows(t,"NestedClass",50000)]
    return owner_index(assembly,types,nesting)

def family_clues(t,family):
    """Original declaration names only; not a C# binding or IL reference."""
    type_ids={id(r) for r in family}
    method_ids=set();members=set()
    for r in family:
        for field in r.FieldList:members.add(str(deref(field).Name))
        for method in r.MethodList:
            m=deref(method);method_ids.add(id(m));members.add(str(m.Name))
    for table,list_name in (("PropertyMap","PropertyList"),("EventMap","EventList")):
        for mapping in rows(t,table,50000):
            if id(deref(mapping.Parent)) in type_ids:
                members.update(str(deref(i).Name) for i in getattr(mapping,list_name))
    generics=set();global_generics=set()
    for param in rows(t,"GenericParam"):
        name=str(param.Name);global_generics.add(name)
        if id(deref(param.Owner)) in type_ids or id(deref(param.Owner)) in method_ids:
            generics.add(name)
    refs={str(r.Name) for r in rows(t,"MemberRef")}
    return generics,global_generics,members,refs

def token_context(line,column,name):
    """Bounded lexical clues at an independently validated UTF16 token."""
    raw=line.encode("utf-16-le");start=(column-1)*2
    need(0<=start<len(raw),"owner_token_offset")
    left=raw[:start].decode("utf-16-le")
    right=raw[start:].decode("utf-16-le")
    m=re.match(r"@?"+re.escape(name)+r"(?![\w])",right)
    need(m is not None and not(left and (left[-1].isalnum() or left[-1]=="_")),"owner_token")
    tail=right[m.end():]
    # Ordered mutually exclusive lexical categories; no parser semantics.
    if re.match(r"^\s*(?:global\s+)?using\b",line):return 0
    if re.match(r"^\s*\[",line):return 1
    if re.search(r"(?:\.|::)\s*$",left) or re.match(r"^\s*(?:\.|::)",tail):return 2
    if re.search(r"\bnew\s*$",left):return 3
    if re.search(r"[<,]\s*$",left) or re.match(r"^\s*[,>]",tail):return 4
    return 5

def summarize_sites(sites,paths,clues):
    """Only fixed counts leave private memory; sites already authenticated."""
    file_counts=[0]*3;site_counts=[0]*3;contexts=[0]*6
    matches=[0]*4
    grouped=defaultdict(list)
    for path,name,context in sites:
        need(type(context) is int and 0<=context<6,"owner_context")
        grouped[path].append((name,context));contexts[context]+=1
    for path,sites_at_path in grouped.items():
        candidates=paths.get(path,[])
        category=0 if not candidates else 1 if len(candidates)>1 else 2
        file_counts[category]+=1;site_counts[category]+=len(sites_at_path)
        if category!=2:continue
        sets=clues(candidates[0]);need(len(sets)==4,"owner_clues")
        for name,_ in sites_at_path:
            for i,names in enumerate(sets):matches[i]+=int(name in names)
    return dict(cs0246_owner_distinct_files=len(grouped),cs0246_owner_file_categories=file_counts,
        cs0246_owner_site_categories=site_counts,cs0246_owner_token_context_categories=contexts,
        cs0246_owner_name_clue_counts=matches)

IL_COUNTS=("types","methods","bodies","instructions","no_body_methods")
IL_ARRAYS={"type_reference_occurrences":10,"exact_name_occurrences":10,"arity_name_occurrences":10,
    "generated_name_occurrences":10,"nested_reference_occurrences":10,"il_operand_categories":6}
def empty_il():
    return {**{k:0 for k in IL_COUNTS},**{k:[0]*v for k,v in IL_ARRAYS.items()}}
def validate_il(row,expected_types):
    need(isinstance(row,dict) and set(row)==set(IL_COUNTS)|set(IL_ARRAYS),"owner_il_schema")
    for k in IL_COUNTS:need(type(row[k]) is int and 0<=row[k]<=500000,"owner_il_count")
    for k,n in IL_ARRAYS.items():
        need(isinstance(row[k],list) and len(row[k])==n and all(type(v) is int and 0<=v<=500000 for v in row[k]),"owner_il_array")
    need(row["types"]==expected_types and 0<expected_types<=512,"owner_il_types")
    need(row["methods"]<=8192 and row["methods"]==row["bodies"]+row["no_body_methods"],"owner_il_bodies")
    need(sum(row["il_operand_categories"])==row["instructions"],"owner_il_operands")
    total=row["type_reference_occurrences"]
    need(all(x+y<=z for x,y,z in zip(row["exact_name_occurrences"],row["arity_name_occurrences"],total)),"owner_il_matches")
    for k in ("generated_name_occurrences","nested_reference_occurrences"):
        need(all(x<=y for x,y in zip(row[k],total)),"owner_il_partition")
    return row

def original_il_census(p,pin,assembly,accepted,paths,t):
    # Authenticated RID families and compiler token via private stdin only.
    result=dict(cs0246_owner_il_attempted=False,cs0246_owner_il_scan_performed=False,
        cs0246_owner_il_queries=0,cs0246_owner_il_aggregate=empty_il())
    tool=os.environ.get("GT_ORIGINAL_SCRIPT_OWNER_IL_TOOL")
    if not tool:return result
    ids={id(row):i+1 for i,row in enumerate(rows(t,"TypeDef",50000))}
    requests=set()
    for path,name,_ in accepted:
        candidates=paths.get(path,[])
        if len(candidates)==1:
            requests.add((tuple(sorted(ids[id(row)] for row in candidates[0])),name))
    if not requests:return result
    result["cs0246_owner_il_attempted"]=True
    try:
        need(len(requests)<=32,"owner_il_requests")
        tool=Path(tool);safe(tool);need(tool.is_file(),"owner_il_tool")
        aggregate=empty_il()
        for rids,name in sorted(requests):
            need(0<len(rids)<=512 and 0<len(name)<=256,"owner_il_request_bound")
            need(fingerprint(p)==pin,"owner_il_source_digest")
            request=dict(sha256=pin[1],assembly=assembly,token=name,type_rids=rids)
            proc=subprocess.run(["dotnet",str(tool),str(p)],input=json.dumps(request),text=True,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=False)
            need(proc.returncode==0 and len(proc.stdout)<=8192,"owner_il_analyzer")
            row=validate_il(json.loads(proc.stdout),len(rids))
            for k in IL_COUNTS:aggregate[k]+=row[k]
            for k,n in IL_ARRAYS.items():
                for i in range(n):aggregate[k][i]+=row[k][i]
        result.update(cs0246_owner_il_scan_performed=True,cs0246_owner_il_queries=len(requests),
            cs0246_owner_il_aggregate=aggregate)
    except Exception:
        pass
    finally:
        need(fingerprint(p)==pin,"owner_il_source_drift")
    return result

def diagnose(log,stage,project,managed,s,error_locations,token_at):
    sites,_,_=error_locations(log);accepted=[];locations=[]
    root="Assets/"+("Plugins" if s["target_assembly"]=="Assembly-CSharp-firstpass" else "Scripts")+"/"+s["target_assembly"]+"/"
    for path,line,col,name in sorted(sites):
        if not path.startswith(root) or path not in s["inputs"]:continue
        pin=tuple(s["inputs"][path]);src=stage/path;orig=project/path
        safe(src);safe(orig)
        if not src.is_file() or not orig.is_file() or fingerprint(src)!=pin or fingerprint(orig)!=pin:continue
        need(0<pin[0]<=8*1024*1024,"owner_source_bound")
        try:lines=src.read_text(encoding="utf-8-sig").splitlines()
        except UnicodeError:continue
        if line>len(lines) or not token_at(lines[line-1],col,name):continue
        accepted.append((path,name,token_context(lines[line-1],col,name)))
        locations.append((path,line,col,name))
    # Always keep a complete fixed aggregate, even with no owner match.
    result=summarize_sites(accepted,{},lambda _:())
    result.update(cs0246_owner_authenticated_token_sites=len(accepted),
        cs0246_owner_metadata_authenticated=False,cs0246_owner_metadata_readable=False,
        cs0246_owner_scope_only=True,cs0246_owner_il_scan_performed=False,
        cs0246_owner_il_attempted=False,cs0246_owner_il_queries=0,cs0246_owner_il_aggregate=empty_il(),
        cs0246_owner_decompiler_cause_proven=False)
    from scripts.gt_original_script_qualified_trial import compare as qualified_compare
    result["cs0246_qualified_trial"]=qualified_compare(project,s,locations)
    if not accepted:return result
    assembly=s["target_assembly"];p=managed/(assembly+".dll")
    safe(p);pin=tuple(s["managed_pins"][assembly])
    need(p.is_file() and 0<pin[0]<=128*1024*1024 and fingerprint(p)==pin,"owner_provider_digest")
    result["cs0246_owner_metadata_authenticated"]=True
    pe=None
    try:
        import dnfile
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            pe=dnfile.dnPE(str(p))
            t=pe.net.mdtables if pe.net is not None else None
            a=rows(t,"Assembly",1) if t is not None else []
            need(len(a)==1 and str(a[0].Name)==assembly,"owner_assembly_identity")
            paths=metadata_owner_index(t,assembly)
            result.update(summarize_sites(accepted,paths,lambda f:family_clues(t,f)))
            result["cs0246_owner_metadata_readable"]=True
            result.update(original_il_census(p,pin,assembly,accepted,paths,t))
    except Exception:
        # No partial metadata admission or private exception text.
        pass
    finally:
        if pe is not None:pe.close()
        need(fingerprint(p)==pin,"owner_provider_drift")
    return result
