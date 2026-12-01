"""Bounded compiler-error observations; private text and keyword names never returned."""
import re
from collections import Counter

CATEGORIES=frozenset(("unmapped_original_keyword_set","entry point","undeclared identifier",
    "redefinition","already defined","no matching","cannot convert","cannot map","invalid semantic",
    "duplicate","unsupported","unexpected token","syntax error","unrecognized","out of bounds",
    "overlapping","failed to compile","packoffset","constant buffer","cbuffer","overlap","not supported",
    "not allowed","invalid","expected","missing","unimplemented","conflict","other"))
GROUP=re.compile(r"([a-z0-9_, ]+) firstLine=(-?\d{1,8}) count=(\d{1,6})\Z")
CONTEXT=re.compile(r"Compiling Subshader:\s*(\d+),\s*Pass:\s*([^,\r\n]+),\s*(Vertex|Fragment|Geometry|Hull|Domain) program with\s*(.*)$",re.I)
KEYWORD=re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
PASS=re.compile(r"(?:<Unnamed Pass\s+(\d+)>|(\d+))\Z",re.I)
MODES=("forwardbase","forwardadd","deferred","shadowcaster")
MAX_LOG=64*1024*1024

def line_table(shader):
    lines=shader.decode("utf-8").splitlines()
    ranges=[];start=None
    for n,line in enumerate(lines,1):
        if line.strip()=="HLSLPROGRAM":
            if start is not None:return lines,[]
            start=n
        elif line.strip()=="ENDHLSL":
            if start is None:return lines,[]
            ranges.append((start,n));start=None
    return lines,ranges if len(ranges)==4 and start is None else []

def groups(receipt,shader):
    lines,ranges=line_table(shader)
    values=receipt.get("compilerErrorGroups")
    if type(values) is not list or len(values)>16:
        return dict(compiler_groups=[],compiler_group_schema_valid=False,compiler_group_error_count=0)
    rows=[];valid=True
    for x in values:
        m=GROUP.fullmatch(x) if type(x) is str and len(x)<=512 else None
        if not m:valid=False;continue
        cats=m[1].split(", ")
        if not cats or not set(cats)<=CATEGORIES or int(m[3])<=0:
            valid=False;continue
        line=int(m[2])
        # This is a source-file line correspondence, not proof Unity used a
        # particular pass-relative line number. An exact guard-line match is separate.
        pass_index=next((i for i,(lo,hi) in enumerate(ranges) if lo<=line<=hi),None)
        rows.append(dict(categories=cats,reported_line=line,count=int(m[3]),candidate_file_line_pass=pass_index,
                         candidate_file_line_is_unmapped_guard=0<line<=len(lines) and
                         lines[line-1].strip()=="#error Unmapped_original_keyword_set"))
    return dict(compiler_groups=rows,compiler_group_schema_valid=valid,
                compiler_group_error_count=sum(x["count"] for x in rows))

def context(line,source,engine):
    m=CONTEXT.search(line)
    if not m:return None
    sub=int(m[1]);tag=m[2].strip();p=PASS.fullmatch(tag)
    index=int(p[1] or p[2]) if p else (MODES.index(tag.casefold()) if tag.casefold() in MODES else None)
    if sub!=0 or index not in range(4):index=None
    raw=m[4].strip();words=raw.split()
    if raw.casefold() in ("<no keywords>","no keywords","none"):words=[]
    if not all(KEYWORD.fullmatch(w) for w in words) or len(set(words))!=len(words):keys=None
    else:keys=frozenset(words)
    kind="unresolved"
    if keys is not None and index is not None:
        full={frozenset(r["enabled"]) for r in source["routes"][index]["routes"]}
        matches_full=keys in full;matches_engine=keys in engine[index]
        kind=("both" if matches_full and matches_engine else "source_only" if matches_full else
              "engine_only" if matches_engine else "neither")
    return (index if index is not None else -1,m[3].lower(),kind)

def log_observations(private,source,engine):
    totals=Counter();contexts=Counter();files=0;skipped=0
    for name in ("editor.log","editor-stdout.log"):
        path=private/name
        if not path.is_file() or path.is_symlink():continue
        if path.stat().st_size>MAX_LOG:skipped+=1;continue
        files+=1;remaining=0;error_type=None
        with path.open(encoding="utf-8",errors="replace") as f:
            for line in f:
                low=line.lower()
                if "shader error in " in low:
                    error_type="unmapped_guard" if "unmapped_original_keyword_set" in low else "other_shader_error"
                    totals[error_type]+=1;remaining=12
                    continue
                if remaining:
                    remaining-=1
                    hit=context(line,source,engine)
                    if hit is not None:
                        contexts[(error_type,*hit)]+=1;remaining=0
    rows=[dict(error_category=k[0],reported_pass_index=None if k[1]<0 else k[1],
               stage=k[2],logged_keyword_set_relation=k[3],records=n)
          for k,n in sorted(contexts.items())]
    return dict(private_compiler_log_files_observed=files,oversized_compiler_logs_skipped=skipped,
                shader_error_log_records=dict(totals),compiler_context_records=rows,
                # Log contexts are not a complete list of engine preprocessor
                # macros; repeated lines across logs are not unique variants.
                compiler_context_proves_effective_macro_set=False)

def observe(receipt,shader,source,engine,private):
    out=groups(receipt,shader)
    out.update(log_observations(private,source,engine))
    out["compiler_group_count_matches_editor"]=out["compiler_group_schema_valid"] and out["compiler_group_error_count"]==receipt.get("errors")
    return out
