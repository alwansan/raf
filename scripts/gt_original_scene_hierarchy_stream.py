"""One-pass bounded Transform reciprocity audit of an explicit pair population.

Keep one selected body at a time; retain only pair-indexed structural states.
Never traverse additional references, load a Unity scene, publish identifiers,
or infer runtime/callback safety. The old exact pair classifier remains intact.
"""
import re
from collections import Counter,defaultdict
import yaml
from scripts.gt_original_scene_consumer_admission import (
    GUID,HEADER,LIMIT,HARD_DOCUMENT_LIMIT,bounded_line,safe,parse_document,need,
)
from scripts.gt_original_scene_dependency_closure import LABELS
from scripts.gt_original_scene_hierarchy_reciprocity import (
    OUTCOMES,TRANSFORM_CLASSES,local_pointer,
)

MAX_STREAM_PAIRS=8192

def audit_stream(path,pairs,headers,guids,sample_pairs=(),limit=LIMIT):
    need(type(limit) is int and 0<limit<=LIMIT and 0<len(pairs)<=MAX_STREAM_PAIRS,
         "stream_bound")
    need(all(type(p) is tuple and len(p)==2 and all(type(i) is int and i!=0 for i in p)
             and p[0]!=p[1] for p in pairs),"stream_pair_shape")
    need(len(set(pairs))==len(pairs),"stream_pair_duplicate")
    sample=set(sample_pairs)
    need(len(sample)==len(sample_pairs) and sample<=set(pairs),"stream_sample")
    safe(path)
    need(path.is_file() and guids and all(GUID.fullmatch(g) for g in guids),"stream_args")
    # Parent and child endpoint checks are independent and only required for
    # otherwise admissible pairs. Header failures take precedence as before.
    initial=[None]*len(pairs);parent_state=[None]*len(pairs);child_state=[None]*len(pairs)
    by_parent=defaultdict(list);by_child=defaultdict(list)
    for n,(p,c) in enumerate(pairs):
        if p not in headers or c not in headers:initial[n]=0
        elif headers[p][1] or headers[c][1]:initial[n]=1
        elif headers[p][0] not in TRANSFORM_CLASSES or headers[c][0] not in TRANSFORM_CLASSES:initial[n]=2
        else:
            by_parent[p].append((n,c));by_child[c].append((n,p))
    wanted=set(by_parent)|set(by_child)
    seen=set();processed=set();available=0;unavailable=0;peak=0
    probe=re.compile(rb"|".join(g.encode() for g in sorted(guids)),re.I)
    body=bytearray();active=None;over=False
    bad=(KeyError,ValueError,UnicodeError,yaml.YAMLError,RecursionError)
    def finish():
        nonlocal available,unavailable,peak
        if active is None:return
        need(active not in processed,"stream_duplicate_body")
        processed.add(active)
        if over or not body:
            unavailable+=1
            return
        available+=1;peak=max(peak,len(body))
        try:fields=parse_document(bytes(body),LABELS[headers[active][0]])
        except bad:return
        if active in by_parent:
            try:
                children=fields.get("m_Children")
                need(isinstance(children,yaml.nodes.SequenceNode) and len(children.value)<=4096,"children")
                ids=[local_pointer(n) for n in children.value]
                need(all(i!=0 for i in ids),"null_child")
                counts=Counter(ids);dupes=len(counts)!=len(ids)
                for n,child in by_parent[active]:
                    count=counts[child]
                    # Match exact old classifier precedence: missing or duplicate
                    # requested child, then unrelated duplicate, then father.
                    parent_state[n]=4 if count==0 else 5 if count!=1 else 3 if dupes else 7
            except bad:pass
        if active in by_child:
            try:
                father=local_pointer(fields["m_Father"])
                for n,parent in by_child[active]:child_state[n]=(father==parent)
            except bad:pass
    with path.open("rb") as f:
        while True:
            line,long=bounded_line(f,probe,LIMIT)
            if long:
                if active is not None:over=True;body.clear()
                continue
            if not line:break
            m=HEADER.fullmatch(line)
            if m:
                finish();body.clear();over=False
                cls,local=int(m[1]),int(m[2]);stripped=line.rstrip(b"\r\n").endswith(b" stripped")
                need(local!=0 and -2**63<=local<2**63 and local not in seen
                     and len(seen)<HARD_DOCUMENT_LIMIT and headers.get(local)==(cls,stripped),"stream_header_replay")
                seen.add(local);active=local if local in wanted else None
                continue
            need(not line.startswith(b"---"),"stream_header")
            if active is not None and not over:
                if len(body)+len(line)>limit:over=True;body.clear()
                else:body.extend(line)
        finish()
    need(len(seen)==len(headers) and processed==wanted and available+unavailable==len(wanted),"stream_endpoint_partition")
    counts=[0]*8;sample_counts=[0]*8;remaining_counts=[0]*8
    for n,p in enumerate(pairs):
        if initial[n] is not None:outcome=initial[n]
        elif parent_state[n] is None or child_state[n] is None:outcome=3
        elif parent_state[n]!=7:outcome=parent_state[n]
        else:outcome=7 if child_state[n] else 6
        counts[outcome]+=1
        (sample_counts if p in sample else remaining_counts)[outcome]+=1
    need(sum(counts)==len(pairs) and sum(sample_counts)==len(sample)
         and sum(remaining_counts)==len(pairs)-len(sample),"stream_outcome_partition")
    return dict(pairs=len(pairs),outcome_columns=list(OUTCOMES),outcomes=counts,
        sample_pairs=len(sample),sample_outcomes=sample_counts,
        remaining_pairs=len(pairs)-len(sample),remaining_outcomes=remaining_counts,
        distinct_candidate_parents=len({p for p,_ in pairs}),
        distinct_candidate_children=len({c for _,c in pairs}),
        distinct_endpoint_documents_requested=len(wanted),distinct_endpoint_documents_available=available,
        unavailable_endpoint_documents=unavailable,max_selected_body_bytes=peak,
        full_header_replay=True,scene_passes=1,
        projection_authorized=False,original_scene_loaded=False,callback_safety_verified=False,
        external_resolution_verified=False,production=False,device=False,XAPK=False)
