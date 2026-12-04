"""Private alternate decompiler source comparison; no source is published."""
import json
import os
import subprocess
from collections import defaultdict
from pathlib import Path
from scripts.gt_zip2_payloads import safe,fingerprint

def need(x,code):
    if not x:raise ValueError(code)

def empty():
    return dict(attempted=False,complete=False,cohort_counts=[0]*4,
        compared_queries=0,baseline_site_roles=[0]*13,baseline_roles=[0]*13,alternate_roles=[0]*13,
        baseline_parse_errors=0,alternate_parse_errors=0,baseline_missing_sites=0,
        owner_file_changed_count=0,token_count_relation=[0]*3,semantic_binding_verified=False)

def validate(row,sites):
    arrays=("baseline_roles","alternate_roles","baseline_site_roles")
    counts=("baseline_tokens","alternate_tokens","baseline_missing_sites","baseline_parse_errors","alternate_parse_errors")
    need(isinstance(row,dict) and set(row)==set(arrays)|set(counts),"qualified_schema")
    for k in arrays:
        need(isinstance(row[k],list) and len(row[k])==13 and all(type(v) is int and 0<=v<=8*1024*1024 for v in row[k]),"qualified_array")
    for k in counts:need(type(row[k]) is int and 0<=row[k]<=8*1024*1024,"qualified_count")
    need(sum(row["baseline_roles"])==row["baseline_tokens"] and sum(row["alternate_roles"])==row["alternate_tokens"],"qualified_tokens")
    need(sum(row["baseline_site_roles"])+row["baseline_missing_sites"]==sites,"qualified_sites")
    return row

def compare(project,s,locations):
    result=empty()
    root=os.environ.get("GT_QUALIFIED_TRIAL_ROOT")
    tool=os.environ.get("GT_QUALIFIED_TRIAL_SYNTAX_TOOL")
    if not root or not tool or not locations:return result
    result["attempted"]=True
    try:
        assembly=s["target_assembly"]
        prefix="Assets/"+("Plugins" if assembly=="Assembly-CSharp-firstpass" else "Scripts")+"/"+assembly+"/"
        base=Path(root)/assembly;safe(base)
        marker=base/".gt-trial-complete";safe(marker)
        need(marker.is_file() and marker.read_text()=="complete","qualified_trial_incomplete")
        expected={k[len(prefix):]:tuple(pin) for k,pin in s["inputs"].items() if k.startswith(prefix) and k.endswith(".cs")}
        actual={}
        total=0
        for p in base.rglob("*.cs"):
            safe(p);need(p.is_file(),"qualified_file")
            size,digest=fingerprint(p)
            total+=size
            need(size<=8*1024*1024 and total<=256*1024*1024 and len(actual)<10000,"qualified_bound")
            actual[p.relative_to(base).as_posix()]=(size,digest)
        need(0<len(expected)<=10000 and len(actual)<=10000,"qualified_cohort_bound")
        shared=set(expected)&set(actual)
        result["cohort_counts"]=[len(expected),len(actual),len(shared),sum(expected[k]!=actual[k] for k in shared)]
        grouped=defaultdict(list)
        for path,line,col,name in locations:
            if path.startswith(prefix):grouped[(path,name)].append((line,col))
        need(0<len(grouped)<=32,"qualified_queries")
        # Cohort equality required; file paths never substituted heuristically.
        need(set(expected)==set(actual),"qualified_cohort_mismatch")
        agg=empty()
        changed=set()
        for (path,name),positions in sorted(grouped.items()):
            rel=path[len(prefix):]
            need(rel in shared,"qualified_file_missing")
            p=project/path;q=base/rel
            need(fingerprint(p)==expected[rel] and fingerprint(q)==actual[rel],"qualified_input_pin")
            proc=subprocess.run(["dotnet",tool,str(p),str(q)],input=json.dumps(dict(name=name,locations=positions)),
                text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,check=False)
            need(proc.returncode==0 and len(proc.stdout)<=8192,"qualified_analyzer")
            row=validate(json.loads(proc.stdout),len(positions))
            for k in ("baseline_roles","alternate_roles","baseline_site_roles"):
                for i,v in enumerate(row[k]):agg[k][i]+=v
            for k in ("baseline_parse_errors","alternate_parse_errors","baseline_missing_sites"):
                agg[k]+=row[k]
            a,b=row["baseline_tokens"],row["alternate_tokens"]
            agg["token_count_relation"][0 if b<a else 1 if b==a else 2]+=1
            if expected[rel]!=actual[rel]:changed.add(rel)
            need(fingerprint(p)==expected[rel] and fingerprint(q)==actual[rel],"qualified_input_drift")
        agg.update(attempted=True,complete=True,cohort_counts=result["cohort_counts"],
            compared_queries=len(grouped),owner_file_changed_count=len(changed))
        return agg
    except Exception:
        return result
