"""Bounded read-only inventory of selected GUID occurrences in exported Assets.

The already structurally proved detail type offsets are counted exactly.
Other flow PPtrs are lexical candidates, not proof of Unity consumption.
Any noncanonical, binary, oversized or unmatched occurrence stays unresolved.
No source path, raw GUID, original bytes or private fingerprints in reports.
"""
from collections import Counter
from pathlib import Path
import os
import re
import hashlib
from bisect import bisect_right
from detail_ordered_comparator import require
from detail_export_identity import GUID

MAX_FILE=128*1024**2
MAX_TOTAL=8*1024**3
MAX_FILES=100000
MAX_HITS=100000
CHUNK=4*1024**2
WS=rb'[ \t\r\n]{0,32}'
PPTR=re.compile(rb'\{'+WS+rb'fileID:'+WS+rb'(?P<fid>-?[0-9]{1,19})'+WS+rb','+WS+
    rb'guid:'+WS+rb'(?P<guid>[0-9a-f]{32})'+WS+rb','+WS+rb'type:'+WS+rb'(?P<type>[0-9]{1,3})'+WS+rb'\}')
DOC=re.compile(rb'(?m)^--- !u!([0-9]{1,10}) &(-?[0-9]{1,19})(?: stripped)?[ \t]*\r?$')
OWNER=re.compile(rb'(?m)^guid:[ \t]*(?P<guid>[0-9a-f]{32})[ \t]*\r?$')
STATES=('selected_detail_proven','selected_meta_owner','other_class156_pointer_candidate',
        'other_native_class_pointer_candidate','meta_pointer_candidate','other_type_or_fileid_candidate',
        'unclassified_guid_occurrence','oversized_guid_occurrence')

def selected_pattern(selected):
    require(type(selected) is dict and bool(selected) and len(selected)<=13)
    require(all(type(k) is str and GUID.fullmatch(k) and k!='0'*32 and v==(2800000,3)
                for k,v in selected.items()))
    return re.compile(b'|'.join(k.encode('ascii') for k in sorted(selected)),re.I)

def scan_file(raw,selected,meta_owner=None,planned_offsets=(),is_meta=False):
    pattern=selected_pattern(selected)
    require(type(raw) is bytes and len(raw)<=MAX_FILE and type(is_meta) is bool and type(planned_offsets) in (tuple,list)
            and len(set(planned_offsets))==len(planned_offsets))
    hits=list(pattern.finditer(raw))
    require(len(hits)<=MAX_HITS)
    positions={m.start():m.group().lower().decode('ascii') for m in hits}
    planned=set(planned_offsets);observed=set();states=Counter();claimed=set()
    owners=Counter()
    native=raw.startswith((b'%YAML',b'\xef\xbb\xbf%YAML'))
    heads=list(DOC.finditer(raw)) if native else []
    starts=[h.start() for h in heads]
    if meta_owner is not None:
        require(meta_owner in selected)
        defs=[m for m in OWNER.finditer(raw) if m.group('guid').decode('ascii')==meta_owner]
        for m in defs:
            pos=m.start('guid')
            require(positions.get(pos)==meta_owner and pos not in claimed)
            claimed.add(pos);states['selected_meta_owner']+=1;owners[meta_owner]+=1
    for m in PPTR.finditer(raw):
        pos=m.start('guid')
        if pos not in positions:continue
        require(pos not in claimed)
        g=positions[pos]
        ptr=(int(m.group('fid')),int(m.group('type')))
        h=bisect_right(starts,m.start())-1
        cls=int(heads[h][1]) if h>=0 else None
        off=m.start('type')
        if off in planned:
            require(cls==156 and ptr==selected[g] and m.group('type')==b'3')
            label='selected_detail_proven';observed.add(off)
        elif ptr!=selected[g] and (cls is not None or is_meta):
            label='other_type_or_fileid_candidate'
        elif cls==156:
            label='other_class156_pointer_candidate'
        elif cls is not None:
            label='other_native_class_pointer_candidate'
        elif is_meta:
            label='meta_pointer_candidate'
        else:
            # It may be literal text in a shader, script, binary file, or an
            # unknown serialization. Do not label it a semantic PPtr.
            continue
        claimed.add(pos);states[label]+=1
    states['unclassified_guid_occurrence']+=len(positions)-len(claimed)
    require(sum(states.values())==len(hits) and observed<=planned)
    return states,observed,owners

def file_stream(path,pattern):
    # Scan every byte, including files with no matches; bounded overlap ensures
    # a GUID spanning the read boundary is counted once.
    require(path.is_file() and not path.is_symlink())
    size=path.stat().st_size
    require(0<=size<=MAX_TOTAL)
    count=0;total=0;carry=b'';digest=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(CHUNK),b''):
            total+=len(block);require(total<=size)
            digest.update(block)
            window=carry+block
            count+=sum(m.end()>len(carry) for m in pattern.finditer(window))
            require(count<=MAX_HITS)
            carry=window[-31:]
    require(total==size and path.stat().st_size==size)
    return total,count,digest.digest()

def inventory(project,selected,meta_owners,plans):
    pattern=selected_pattern(selected)
    assets=project/'Assets'
    require(assets.is_dir() and not any(p.is_symlink() for p in (assets,*assets.parents)))
    require(set(meta_owners.values())==set(selected) and len(meta_owners)==len(selected))
    require(not set(meta_owners)&set(plans))
    states=Counter();owners=Counter();file_count=total=hit_files=0
    visited=set();observed=0;total_hits=0
    for root,dirs,files in os.walk(assets,followlinks=False):
        dirs.sort();files.sort();directory=Path(root)
        require(all(not (directory/d).is_symlink() for d in dirs))
        for name in files:
            path=directory/name
            require(path.resolve().is_relative_to(assets.resolve()) and not path.is_symlink())
            rel=path.relative_to(project).as_posix()
            require(rel not in visited)
            visited.add(rel);file_count+=1;require(file_count<=MAX_FILES)
            size,hits,digest=file_stream(path,pattern)
            total+=size;total_hits+=hits
            require(total<=MAX_TOTAL and total_hits<=MAX_HITS)
            if hits:hit_files+=1
            plan=plans.get(rel);meta=meta_owners.get(rel)
            if plan is not None:
                require(size==len(plan['before']) and digest==hashlib.sha256(plan['before']).digest())
            if size>MAX_FILE:
                require(plan is None and meta is None)
                states['oversized_guid_occurrence']+=hits
                continue
            if hits or plan is not None or meta is not None:
                raw=path.read_bytes()
                require(len(raw)==size and hashlib.sha256(raw).digest()==digest)
                # Recognize ordinary .meta file PPtrs as lexical candidates,
                # even when the file is not one of the selected meta owners.
                counts,offsets,defs=scan_file(raw,selected,meta,plan['offsets'] if plan else (),rel.endswith('.meta'))
                require(sum(counts.values())==hits)
                states.update(counts);owners.update(defs);observed+=len(offsets)
    require(set(plans)|set(meta_owners)<=visited and sum(states.values())==total_hits)
    expected=sum(len(p['offsets']) for p in plans.values())
    require(observed<=expected)
    unresolved=states['unclassified_guid_occurrence']+states['oversized_guid_occurrence']
    other=sum(states[k] for k in STATES if k not in ('selected_detail_proven','selected_meta_owner',
                                                   'unclassified_guid_occurrence','oversized_guid_occurrence'))
    return dict(status='OBSERVED_BOUNDED_EXPORT_GUID_INVENTORY',
                assets_files_scanned=file_count,assets_bytes_scanned=total,
                files_with_selected_guid_occurrences=hit_files,selected_guid_occurrences=total_hits,
                occurrence_states={k:states[k] for k in STATES},
                selected_meta_owners_exact=owners==Counter({k:1 for k in selected}),
                structurally_planned_detail_links=expected,detail_offsets_rejoined=observed,
                unmatched_detail_offsets=expected-observed,other_pointer_candidates=other,
                unresolved_guid_occurrences=unresolved,
                bounded_export_assets_scan_complete=True,
                other_reference_consumers_possible=other>0 or unresolved>0 or observed!=expected,
                full_dependency_closure_proven=False,original_runtime_references_proven=False,
                production_integration=False,device=False,XAPK=False)
