"""Read-only exact ownership edge from a single large authenticated scene body.

A bounded span feeds the YAML event parser; never compose the large object tree.
Only the root label and direct m_GameObject field are semantically admitted.
Skipped subtree payload is not admitted as a complete dependency closure.
"""
import re
import yaml
from yaml import events as E
from scripts.gt_original_scene_hierarchy_frontier_gap_actual import (
    HEADER,LIMIT,HARD_DOCUMENT_LIMIT,GUID,bounded_line,safe,need,
)
from scripts.gt_original_scene_consumer_admission import mapping,parse_document,DECIMAL,STR,INT
from scripts.gt_original_scene_hierarchy_reciprocity import local_pointer
from scripts.gt_original_scene_dependency_frontier import COMPONENTS,LABELS

CHUNK=65536
MAX_DEPTH=48
MAX_SCALAR=65536
MAX_FIELDS=4096
MAX_EVENTS=4000000
RESOLVER=yaml.resolver.Resolver()

def locate_span(path,selected,guids):
    safe(path)
    need(path.is_file() and type(selected) is int and selected!=0 and guids and
         all(GUID.fullmatch(g) for g in guids),"stream_span_args")
    probe=re.compile(rb"|".join(g.encode() for g in sorted(guids)),re.I)
    headers={};span=None;active=False;start=lines=largest=long_lines=0
    def finish(end):
        nonlocal span
        if not active:return
        need(span is None and end>=start,"stream_span_duplicate")
        n=end-start
        reason=0 if n==0 else 2 if long_lines else 1 if n>LIMIT else 3
        span=(start,n,dict(reason=reason,body_bytes=n,line_count=lines,
                           max_line_bytes=largest,long_lines=long_lines))
    with path.open("rb") as f:
        while True:
            before=f.tell();line,long=bounded_line(f,probe,LIMIT);after=f.tell()
            if not line and not long:
                need(after==before,"stream_span_eof")
                finish(before);break
            n=after-before;need(n>0,"stream_span_size")
            m=None if long else HEADER.fullmatch(line)
            if m:
                finish(before);lines=largest=long_lines=0
                cls,local=int(m[1]),int(m[2])
                need(local!=0 and -2**63<=local<2**63 and local not in headers and len(headers)<HARD_DOCUMENT_LIMIT,"stream_span_header")
                headers[local]=(cls,line.rstrip(b"\r\n").endswith(b" stripped"))
                active=local==selected;start=after
                continue
            need(long or not line.startswith(b"---"),"stream_span_header")
            if active:
                lines+=1;largest=max(largest,n);long_lines+=int(long)
    need(span is not None,"stream_span_missing")
    return headers,span

class Span:
    """Borrow a private file handle with no read beyond the selected body."""
    def __init__(self,f,start,length):
        need(type(start) is int and type(length) is int and start>=0 and length>0,"stream_span_args")
        self.f=f;self.remaining=length;self.consumed=0
        self.f.seek(start)
    def read(self,n=CHUNK):
        need(type(n) is int and n>=0,"stream_read_bound")
        want=min(n,CHUNK,self.remaining)
        if not want:return b""
        b=self.f.read(want);need(len(b)==want,"stream_short_read")
        self.consumed+=len(b);self.remaining-=len(b);return b

def tag(e):
    need(isinstance(e,E.ScalarEvent) and e.tag is None,"stream_scalar")
    return RESOLVER.resolve(yaml.nodes.ScalarNode,e.value,e.implicit)

def stream_owner(reader,label,maximum_events=MAX_EVENTS):
    need(hasattr(yaml,"CSafeLoader") and type(maximum_events) is int and 0<maximum_events<=MAX_EVENTS,"stream_backend")
    ev=iter(yaml.parse(reader,Loader=yaml.CSafeLoader));count=0;depth=0;peak=0
    def take():
        nonlocal count,depth,peak
        e=next(ev);count+=1
        need(count<=maximum_events and not isinstance(e,E.AliasEvent) and
             getattr(e,"anchor",None) is None and getattr(e,"tag",None) is None,"stream_event")
        if isinstance(e,E.DocumentStartEvent):
            need(e.version is None and not e.tags,"stream_directive")
        if isinstance(e,E.ScalarEvent):need(len(e.value)<=MAX_SCALAR,"stream_scalar_bound")
        if isinstance(e,(E.MappingStartEvent,E.SequenceStartEvent)):
            depth+=1;peak=max(peak,depth);need(depth<=MAX_DEPTH,"stream_depth")
        if isinstance(e,(E.MappingEndEvent,E.SequenceEndEvent)):
            depth-=1;need(depth>=0,"stream_depth")
        return e
    def expect(t):
        e=take();need(isinstance(e,t),"stream_shape");return e
    def key(e):
        need(isinstance(e,E.ScalarEvent) and tag(e)==STR,"stream_key")
        return e.value
    def skip(e):
        if isinstance(e,E.ScalarEvent):return
        need(isinstance(e,(E.MappingStartEvent,E.SequenceStartEvent)),"stream_shape")
        stop=depth-1
        while depth>stop:take()
        need(depth==stop,"stream_shape")
    expect(E.StreamStartEvent);expect(E.DocumentStartEvent);expect(E.MappingStartEvent)
    need(key(take())==label,"stream_root");expect(E.MappingStartEvent)
    keys=set();owner=None
    while True:
        e=take()
        if isinstance(e,E.MappingEndEvent):break
        k=key(e);need(k not in keys and len(keys)<MAX_FIELDS,"stream_duplicate_key");keys.add(k)
        if k!="m_GameObject":skip(take());continue
        expect(E.MappingStartEvent)
        need(key(take())=="fileID","stream_pointer")
        v=expect(E.ScalarEvent)
        need(tag(v)==INT and DECIMAL.fullmatch(v.value),"stream_pointer")
        owner=int(v.value);need(owner!=0 and -2**63<=owner<2**63,"stream_pointer")
        expect(E.MappingEndEvent)
    need(owner is not None,"stream_owner_missing")
    expect(E.MappingEndEvent);expect(E.DocumentEndEvent);expect(E.StreamEndEvent)
    need(next(ev,None) is None and depth==0 and reader.remaining==0,"stream_end")
    return owner,dict(events=count,max_depth=peak,top_level_fields=len(keys),bytes_consumed=reader.consumed)

def owner_list(owner_body,component):
    fields=parse_document(owner_body,LABELS[1])
    seq=fields["m_Component"]
    need(isinstance(seq,yaml.nodes.SequenceNode) and len(seq.value)<=4096,"components")
    ids=[]
    for item in seq.value:
        entry=mapping(item);need(set(entry)=={"component"},"component_entry")
        ids.append(local_pointer(entry["component"]))
    need(all(i!=0 for i in ids) and len(ids)==len(set(ids)),"component_duplicate")
    return ids.count(component)==1,len(ids)

def audit(path,headers,span,component,owner,owner_body):
    need(component!=owner and component in headers and owner in headers and
         headers[owner]==(1,False) and not headers[component][1] and
         headers[component][0] in COMPONENTS,"stream_identity")
    cls=headers[component][0]
    start,length,census=span
    need(census["reason"]==1 and census["long_lines"]==0 and length==census["body_bytes"],"stream_census")
    with path.open("rb") as f:
        back,stats=stream_owner(Span(f,start,length),LABELS[cls])
    unique,n=owner_list(owner_body,component)
    return dict(stream=stats,owner_list_entries=n,unique_component_entry=unique,
                reciprocal_owner=back==owner,reciprocal_pair=unique and back==owner)
