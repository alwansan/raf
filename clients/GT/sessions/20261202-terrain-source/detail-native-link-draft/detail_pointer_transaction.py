"""Scoped TerrainData detail PPtr representation conversion plan.

Only selected external Texture2D prototypeTexture type tokens may change.
No original source acquisition, Unity, write to an export, or global replace.
Callers must authenticate source and same-instance maps before invoking.
Private patch plans contain bytes/offsets; never publish them.
"""
from collections import Counter
from hashlib import sha256
import yaml
from detail_yaml_adapter import helper, strict_node, mapping, normalize_row, pointer
from detail_ordered_comparator import require, documents, entry
from detail_export_identity import GUID

MAX_BYTES=128*1024**2
MAX_ENTRIES=65536

def texture_maps(textures,selected):
    require(type(textures) is dict and type(selected) is set and bool(selected)
            and selected<=set(textures) and len(textures)<=MAX_ENTRIES)
    require(all(type(p) is tuple and len(p)==3 and type(p[0]) is str
                and GUID.fullmatch(p[0]) and p[0]!='0'*32
                and type(p[1]) is int and p[1]!=0
                and type(p[2]) is int and p[2] in (2,3) for p in textures.values()))
    require(len({p[:2] for p in textures.values()})==len(textures))
    require(all(textures[k][1:]==(2800000,3) for k in selected))
    return {k:(p[0],p[1],2) if k in selected else p for k,p in textures.items()}

def checkpoint(diagnostic,phase):
    if diagnostic is not None:
        diagnostic['planner_phase']=phase

def outside_candidates(root,selected_nodes,selected_guids):
    # Only the selected DetailPrototype nodes are parsed as semantic PPtrs.
    # Other fields may legitimately contain a built-in type0/type1, unusual
    # null encoding, or an unrelated representation outside that contract.
    # Count selected GUID-shaped triples without declaring them valid PPtrs.
    # The separate byte inventory includes noncanonical and unknown forms.
    count=0
    stack=[root]
    while stack:
        node=stack.pop()
        if isinstance(node,yaml.MappingNode):
            fields=mapping(node)
            if id(node) in selected_nodes:continue
            if set(fields)=={'fileID','guid','type'}:
                g=fields['guid']
                if isinstance(g,yaml.ScalarNode) and g.value.lower() in selected_guids:
                    count+=1
            stack.extend(fields.values())
        elif isinstance(node,yaml.SequenceNode):
            stack.extend(node.value)
    return count

def inspect(raw,members,expected,textures,version,selected=frozenset(),diagnostic=None):
    """Observe exact members of one physical export file, return private offsets."""
    checkpoint(diagnostic,'document_envelope')
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES and type(members) is dict
            and bool(members) and set(members)==set(expected))
    bom=raw.startswith(b'\xef\xbb\xbf')
    text=raw.decode('utf-8-sig')
    require(text.startswith('%YAML') and text.encode('utf-8')==(raw[3:] if bom else raw))
    headers=list(helper.DOC.finditer(text))
    anchors=[int(h[2]) for h in headers]
    require(len(anchors)==len(set(anchors)) and all(helper.pid(x) for x in anchors))
    require(all(type(p) is tuple and len(p)==3 and p[2]==2 for p in members.values()))
    guids={p[0] for p in members.values()}
    require(len(guids)==1 and all(type(g) is str and GUID.fullmatch(g) for g in guids))
    by_anchor={p[1]:k for k,p in members.items()}
    require(len(by_anchor)==len(members)==len([h for h in headers if int(h[1])==156])
            and set(by_anchor)=={int(h[2]) for h in headers if int(h[1])==156})
    selected_guids={textures[k][0] for k in selected}
    positions=[];counts=Counter();outside=0
    for i,h in enumerate(headers):
        if int(h[1])!=156:continue
        require('stripped' not in h.group(0))
        key=by_anchor[int(h[2])];terrain=members[key]
        start=h.end();end=headers[i+1].start() if i+1<len(headers) else len(text)
        checkpoint(diagnostic,'document_schema')
        root=mapping(strict_node(text[start:end]))
        require(set(root)=={'TerrainData'})
        body=mapping(root['TerrainData'])
        db=mapping(body['m_DetailDatabase'])
        values=db['m_DetailPrototypes']
        require(isinstance(values,yaml.SequenceNode) and values.tag=='tag:yaml.org,2002:seq'
                and len(values.value)==len(expected[key])<=4096)
        selected_nodes=set()
        for node,source in zip(values.value,expected[key],strict=True):
            checkpoint(diagnostic,'ordered_detail_row')
            before=entry(normalize_row(node,terrain,textures,version))
            require(before==source)
            target=source[2];counts[target]+=1
            if target not in selected:continue
            checkpoint(diagnostic,'selected_pointer_identity')
            ptrnode=mapping(node)['prototypeTexture'];fields=mapping(ptrnode)
            require(terrain[0]!=textures[target][0] and pointer(ptrnode)==textures[target]
                    and set(fields)=={'fileID','guid','type'})
            checkpoint(diagnostic,'selected_type_token')
            tok=fields['type']
            require(isinstance(tok,yaml.ScalarNode) and tok.style is None
                    and tok.tag=='tag:yaml.org,2002:int' and tok.value=='3'
                    and tok.end_mark.index==tok.start_mark.index+1)
            a=start+tok.start_mark.index
            require(text[a:a+1]=='3')
            off=(3 if bom else 0)+len(text[:a].encode('utf-8'))
            require(raw[off:off+1]==b'3')
            positions.append(off);selected_nodes.add(id(ptrnode))
        checkpoint(diagnostic,'outside_reference_candidates')
        outside+=outside_candidates(root['TerrainData'],selected_nodes,selected_guids)
    checkpoint(diagnostic,'selected_offset_population')
    require(len(positions)==len(set(positions))==sum(counts[k] for k in selected))
    return sorted(positions),counts,outside

def plan_file(raw,members,expected,textures,selected,version=2,diagnostic=None):
    checkpoint(diagnostic,'texture_map')
    new_map=texture_maps(textures,selected)
    positions,counts,outside=inspect(raw,members,expected,textures,version,selected,diagnostic)
    checkpoint(diagnostic,'type_byte_replacement')
    result=bytearray(raw)
    for off in positions:
        require(result[off]==51)
        result[off]=50
    changed=bytes(result)
    checkpoint(diagnostic,'converted_detail_validation')
    _,after,_=inspect(changed,members,expected,new_map,version)
    checkpoint(diagnostic,'byte_inverse')
    require(after==counts and len(changed)==len(raw))
    require(all(changed[i]==50 and raw[i]==51 for i in positions))
    # Reconstruct A from B exactly; no YAML serialization or broad replacement.
    restored=bytearray(changed)
    for off in positions:restored[off]=51
    require(bytes(restored)==raw)
    return dict(before=raw,after=changed,offsets=tuple(positions),counts=counts,
                outside_selected_reference_count=outside)

def plan_cohort(files,source,terrain,textures,selected,version=2,diagnostic=None):
    """files: private opaque file IDs -> (raw bytes, exact source-key membership).
    Only return private plans after the complete cohort and all selected links
    are accounted for. No changes are applied by this function.
    """
    checkpoint(diagnostic,'cohort_admission')
    original,n=documents(source);new_map=texture_maps(textures,selected)
    require(set(original)==set(terrain) and set(textures)=={r[2] for v in original.values() for r in v})
    require(type(files) is dict and bool(files) and len(files)<=len(original))
    membership=set();plans={};weights=Counter();outside=changed=0;changed_docs=0
    for name,(raw,keys) in files.items():
        require(type(keys) is set and bool(keys) and not membership&keys and keys<=set(original))
        membership.update(keys)
        plan=plan_file(raw,{k:terrain[k] for k in keys},{k:original[k] for k in keys},textures,selected,version,diagnostic)
        if diagnostic is not None:
            diagnostic['physical_files_planned']=diagnostic.get('physical_files_planned',0)+1
        plans[name]=plan;weights.update(plan['counts'])
        changed+=len(plan['offsets']);outside+=plan['outside_selected_reference_count']
        changed_docs+=sum(any(r[2] in selected for r in original[k]) for k in keys)
    checkpoint(diagnostic,'cohort_population')
    require(membership==set(original) and sum(weights.values())==n
            and weights==Counter(r[2] for v in original.values() for r in v)
            and changed==sum(weights[k] for k in selected) and all(weights[k]>0 for k in selected))
    require(sum(len(p['offsets']) for p in plans.values())==changed)
    aggregate=dict(status='PREPARED_SCOPED_DETAIL_POINTER_TYPE_TRANSACTION',
                   terrain_documents=len(original),ordered_entries=n,texture_targets=len(textures),
                   selected_native_targets=len(selected),selected_detail_links=changed,
                   unchanged_detail_links=n-changed,affected_terrain_documents=changed_docs,
                   affected_files=sum(bool(p['offsets']) for p in plans.values()),
                   outside_selected_reference_count_in_class156=outside,
                   outside_selected_reference_candidates_semantically_verified=False,
                   exact_type_token_changes=changed,other_bytes_unchanged=True,byte_exact_inverse=True,
                   source_identity_rejoined=True,actual_export=False,unity=False,device=False,
                   original_terrain_texture_links_loaded=False,production_integration=False,XAPK=False)
    checkpoint(diagnostic,'cohort_complete')
    return plans,new_map,aggregate

def apply_checked(raw,plan,reverse=False):
    """Pure, compare-and-swap byte transform; no filesystem write."""
    require(type(reverse) is bool)
    before=plan['after'] if reverse else plan['before']
    after=plan['before'] if reverse else plan['after']
    require(raw==before)
    return after
