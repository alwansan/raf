"""Bounded byte/line census of the sole unavailable route1 document.

Preserve the prior 6519 reciprocal pairs, do not load the giant endpoint,
and publish only a fixed reason partition. No YAML payload or IDs leave CI.
"""
import re
from scripts.gt_original_scene_hierarchy_frontier_gap_actual import (
    HEADER, LIMIT, HARD_DOCUMENT_LIMIT, GUID, bounded_line, safe, need,
)

def size_census(path, selected, guids, limit=LIMIT):
    safe(path)
    need(path.is_file() and len(selected)==1 and guids and
         all(GUID.fullmatch(g) for g in guids) and type(limit) is int and 0<limit<=LIMIT,
         "census_args")
    probe=re.compile(rb"|".join(g.encode() for g in sorted(guids)),re.I)
    headers={};rows={};active=None;size=0;lines=0;long_lines=0;largest=0
    def finish():
        if active is None:return
        need(active not in rows,"census_duplicate")
        # Empty, cumulative overflow only, long line (also cumulative overflow),
        # or available. Counts are bounded by the authenticated file size.
        reason=0 if size==0 else 2 if long_lines else 1 if size>limit else 3
        rows[active]=dict(reason=reason,body_bytes=size,line_count=lines,
                          max_line_bytes=largest,long_lines=long_lines)
    with path.open("rb") as f:
        while True:
            before=f.tell();line,long=bounded_line(f,probe,LIMIT);n=f.tell()-before
            if not line and not long:
                need(n==0,"census_eof");break
            need(n>0,"census_size")
            m=None if long else HEADER.fullmatch(line)
            if m:
                finish();size=lines=long_lines=largest=0
                cls,local=int(m[1]),int(m[2])
                need(local!=0 and -2**63<=local<2**63 and local not in headers and len(headers)<HARD_DOCUMENT_LIMIT,
                     "census_header")
                headers[local]=(cls,line.rstrip(b"\r\n").endswith(b" stripped"))
                active=local if local in selected else None
                continue
            need(long or not line.startswith(b"---"),"census_header")
            if active is not None:
                size+=n;lines+=1;long_lines+=int(long);largest=max(largest,n)
                need(size<=path.stat().st_size and 0<=long_lines<=lines,"census_size")
        finish()
    need(set(rows)==selected,"census_missing")
    return headers,rows

def select_missing(rows, headers, load):
    """Only the previously unresolved scene's route1 first-discovery pairs."""
    route1=[(s,d) for k,s,d in rows if k==1]
    need(0<len(route1)<=18 and len(route1)==len(set(route1)),"census_route")
    wanted={v for p in route1 for v in p}
    docs=load(wanted)
    need(set(docs)==wanted,"census_partition")
    missing={i for i in wanted if docs[i] is None}
    need(len(missing)==1,"census_missing")
    endpoint=next(iter(missing))
    matches=[(s,d) for s,d in route1 if endpoint in (s,d)]
    need(len(matches)==1,"census_route")
    owner,component=matches[0]
    need(endpoint==component and headers[owner]==(1,False) and not headers[component][1] and
         docs[owner] is not None,"census_route")
    return endpoint
