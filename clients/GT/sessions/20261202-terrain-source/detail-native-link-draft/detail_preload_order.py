"""Exact ordered preload PPtr join on admitted TerrainData. No file writes.

Private rows are typed source keys, not names. A shared public schema does
not authorize changing any reference; require complete per-file byte joins.
"""
from collections import Counter
import yaml
from detail_yaml_adapter import helper, strict_node, mapping, pointer, resolve_target
from detail_ordered_comparator import require, identity
from detail_outside_census_join import _lexical
from detail_pointer_transaction import inspect, texture_maps, apply_checked

FIELD = 'm_PreloadTextureAtlasData'
MAX_ENTRIES = 65536
MAX_BYTES = 128*1024**2


def read_list(raw, members, textures, selected, representation=3):
    """Return private ordered rows and exact selected type-byte/GUID pairs."""
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES)
    require(type(members) is dict and bool(members) and len(members)<=4096)
    require(type(selected) is set and selected<=set(textures))
    text=raw.decode('utf-8-sig')
    bom=3 if raw.startswith(b'\xef\xbb\xbf') else 0
    require(text.startswith('%YAML') and text.encode('utf-8')==raw[bom:])
    heads=list(helper.DOC.finditer(text))
    anchors=[int(h[2]) for h in heads]
    require(len(anchors)==len(set(anchors)) and all(helper.pid(x) for x in anchors))
    require(all(type(p) is tuple and len(p)==3 and p[2]==2 for p in members.values()))
    by_anchor={p[1]:k for k,p in members.items()}
    require(len(by_anchor)==len(members) and set(by_anchor)=={int(h[2]) for h in heads if int(h[1])==156})
    result={}; offsets=set(); total=0
    for i,h in enumerate(heads):
        if int(h[1])!=156:continue
        require('stripped' not in h[0])
        key=by_anchor[int(h[2])];terrain=members[key]
        start=h.end();end=heads[i+1].start() if i+1<len(heads) else len(text)
        body=mapping(strict_node(text[start:end]))
        require(set(body)=={'TerrainData'})
        db=mapping(mapping(body['TerrainData'])['m_DetailDatabase'])
        values=db[FIELD]
        require(isinstance(values,yaml.SequenceNode) and values.tag=='tag:yaml.org,2002:seq'
                and len(values.value)<=4096)
        rows=[]
        for node in values.value:
            target=resolve_target(node,terrain,textures)
            rows.append(target)
            if target not in selected:continue
            f=mapping(node)
            require(set(f)=={'fileID','guid','type'} and pointer(node)==textures[target]
                    and textures[target][1:]==(2800000,representation)
                    and terrain[0]!=textures[target][0])
            tok=f['type']
            require(isinstance(tok,yaml.ScalarNode) and tok.style is None
                    and tok.tag=='tag:yaml.org,2002:int' and tok.value==str(representation)
                    and tok.end_mark.index==tok.start_mark.index+1)
            off=bom+len(text[:start+tok.start_mark.index].encode('utf-8'))
            pair=(off,textures[target][0])
            require(raw[off:off+1]==str(representation).encode() and pair not in offsets)
            offsets.add(pair)
        total+=len(rows);require(total<=MAX_ENTRIES)
        result[key]=tuple(rows)
    require(set(result)==set(members))
    return result,offsets


def compare_file(plan, members, source_preload, prototypes, textures, selected):
    """Private dual plan only after complete source order and offset checks."""
    require(set(source_preload)==set(prototypes)==set(members))
    require(all(type(v) is tuple and len(v)<=4096 and all(identity(k) in textures for k in v)
                for v in source_preload.values()))
    before=plan['before']; new_map=texture_maps(textures,selected)
    observed,preload=read_list(before,members,textures,selected)
    require(observed==source_preload)
    selected_ptrs={textures[k][0]:textures[k][1:] for k in selected}
    detail,other=_lexical(before,selected_ptrs,plan['offsets'])
    require(preload==other and len(preload)==plan['outside_selected_reference_count'])
    positions=tuple(sorted({p for p,g in detail|other}))
    require(len(positions)==len(detail)+len(other) and len(detail)==len(plan['offsets']))
    patched=bytearray(before)
    for off in positions:
        require(patched[off]==51)
        patched[off]=50
    after=bytes(patched)
    # Independently validate all original ordered prototype payload fields and
    # all preload rows after conversion. Nonselected references stay unchanged.
    _,counts,_=inspect(after,members,prototypes,new_map,2)
    require(counts==plan['counts'])
    newrows,new_offsets=read_list(after,members,new_map,selected,2)
    require(newrows==source_preload and new_offsets==preload)
    reverted=bytearray(after)
    for off in positions:reverted[off]=51
    require(bytes(reverted)==before)
    p=dict(before=before,after=after,offsets=positions)
    require(apply_checked(apply_checked(before,p),p,True)==before)
    sums=Counter(terrain_documents=len(members),ordered_preload_rows=sum(map(len,source_preload.values())),
                 selected_preload_links=len(preload),selected_prototype_links=len(detail),
                 exact_type_tokens=len(positions),equal_source_export_documents=len(members))
    for k,v in source_preload.items():
        detail_rows=tuple(x[2] for x in prototypes[k])
        sums['preload_equals_full_prototype_order_documents']+=int(v==detail_rows)
        sums['nonempty_preload_documents']+=int(bool(v))
        sums['preload_equals_selected_prototype_order_documents']+=int(tuple(x for x in v if x in selected)==tuple(x for x in detail_rows if x in selected))
    return p,sums


def compare_cohort(files,plans,source_preload,prototypes,terrain,textures,selected):
    try:
        require(set(files)==set(plans) and set(source_preload)==set(prototypes)==set(terrain))
        seen=set(); totals=Counter(); private={}
        for name,(raw,keys) in files.items():
            require(raw==plans[name]['before'] and type(keys) is set and keys and not seen&keys)
            seen.update(keys)
            p,q=compare_file(plans[name],{k:terrain[k] for k in keys},
                             {k:source_preload[k] for k in keys},{k:prototypes[k] for k in keys},textures,selected)
            private[name]=p; totals.update(q)
        require(seen==set(terrain) and totals['terrain_documents']==len(terrain))
        require(totals['ordered_preload_rows']<=MAX_ENTRIES and
                totals['selected_preload_links']+totals['selected_prototype_links']==totals['exact_type_tokens'])
        return private,dict(totals, status='OBSERVED_ORDERED_PRELOAD_AND_DUAL_TOKEN_PLAN',
                            source_export_order_equal=True,all_outside_offsets_rejoined=True,
                            byte_exact_inverse=True,patch_applied_to_disk=False,
                            runtime_consumer_identity_proven=False,production_integration=False,
                            unity=False,device=False,XAPK=False)
    except Exception:
        raise ValueError('preload_order_contract_rejected') from None
