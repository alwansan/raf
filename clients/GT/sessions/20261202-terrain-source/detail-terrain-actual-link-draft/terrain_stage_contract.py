"""Private isolated TerrainData cohort staging contract. No game project writes.

Call only after the existing authenticated source/trace/ordered dual plan
has succeeded. Every private identity and blob stays outside Assets until
the licensed editor's existing private log guard is active.
"""
from collections import Counter
import hashlib,json,re
from pathlib import Path
import yaml
from detail_yaml_adapter import helper,strict_node,mapping,integer
from detail_ordered_comparator import require
from detail_pointer_transaction import apply_checked,inspect,texture_maps
from detail_preload_order import read_list

GUID=re.compile('[0-9a-f]{32}')
MAX_BLOB=128*1024**2
MAX_TOTAL=2*1024**3
STATES=('null','local_known_anchor','local_unresolved','external_admitted','external_outside_scope',
        'builtin_zero_guid','other_pointer_shape')
BASE=('TerrainData','m_DetailDatabase')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def need(ok):
    if not ok:raise ValueError('private_terrain_stage_contract')
def guid(g):return type(g) is str and GUID.fullmatch(g) is not None and g!='0'*32
def pointer_kind(f,anchors,admitted):
    try:
        keys=set(f)
        if keys not in ({'fileID'},{'fileID','guid','type'}):return 'other_pointer_shape'
        ident=integer(f['fileID'])
        if keys=={'fileID'}:
            return 'null' if ident==0 else 'local_known_anchor' if ident in anchors else 'local_unresolved'
        g=f['guid'];t=integer(f['type'])
        if not isinstance(g,yaml.ScalarNode) or g.style is not None or not GUID.fullmatch(g.value):
            return 'other_pointer_shape'
        if g.value=='0'*32 or (g.value.startswith('0000000000000000') and t==0):
            return 'builtin_zero_guid'
        if ident==0 or t not in (2,3):return 'other_pointer_shape'
        return 'external_admitted' if (g.value,ident) in admitted else 'external_outside_scope'
    except Exception:return 'other_pointer_shape'
def non_detail(raw,admitted):
    """Classify non-detail PPtr-shaped mappings, no values in public report.

    Keep unknown/other dependency states distinct. Not full dependency closure.
    """
    need(type(raw) is bytes and 0<len(raw)<=MAX_BLOB)
    text=raw.decode('utf-8-sig')
    need(text.startswith('%YAML'))
    heads=list(helper.DOC.finditer(text))
    need(len(heads)==1 and int(heads[0][1])==156 and 'stripped' not in heads[0][0])
    anchors={int(h[2]) for h in heads};root=strict_node(text[heads[0].end():])
    need(set(mapping(root))=={'TerrainData'})
    stack=[(root,())];seen=set();counts=Counter();external=set()
    while stack:
        node,path=stack.pop()
        need(id(node) not in seen and len(seen)<1000000 and len(path)<=64);seen.add(id(node))
        if isinstance(node,yaml.MappingNode):
            f=mapping(node)
            detail=(len(path)==5 and path[:3]==BASE+('m_DetailPrototypes',)
                    and type(path[3]) is int and path[4]=='prototypeTexture')
            preload=(len(path)==4 and path[:3]==BASE+('m_PreloadTextureAtlasData',)
                     and type(path[3]) is int)
            if 'fileID' in f and not (detail or preload):
                state=pointer_kind(f,anchors,admitted);counts[state]+=1
                if state=='external_outside_scope':
                    external.add(f['guid'].value)
            stack.extend((v,path+(k,)) for k,v in f.items())
        elif isinstance(node,yaml.SequenceNode):stack.extend((v,path+(j,)) for j,v in enumerate(node.value))
    return dict((k,counts[k]) for k in STATES),external

def exact_plan(before,after,offsets):
    need(type(before) is bytes and type(after) is bytes and 0<len(before)==len(after)<=MAX_BLOB)
    need(type(offsets) is tuple and tuple(sorted(set(offsets)))==offsets
         and all(type(i) is int and 0<=i<len(before) for i in offsets))
    changed=bytearray(before)
    for i in offsets:
        need(changed[i]==51 and after[i]==50);changed[i]=50
    need(bytes(changed)==after)
    for i in offsets:changed[i]=51
    need(bytes(changed)==before)
    return True

def descriptor(label,raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BLOB and re.fullmatch('[a-z0-9_]+[.]bytes',label))
    return {'blob':label,'bytes':len(raw),'sha256':digest(raw)}
def valid_descriptor(row):
    return (type(row) is dict and set(row)=={'blob','bytes','sha256'} and
            type(row['blob']) is str and re.fullmatch('[a-z0-9_]+[.]bytes',row['blob']) and
            type(row['bytes']) is int and 0<row['bytes']<=MAX_BLOB and
            type(row['sha256']) is str and re.fullmatch('[0-9a-f]{64}',row['sha256']))
def write_private(directory,blobs,manifest):
    """Exclusive writes into a fresh private directory; no Assets paths."""
    need(not directory.exists() and not directory.is_symlink()
         and directory.parent.is_dir() and not directory.parent.is_symlink())
    need(0<len(blobs)<=200 and sum(len(v) for v in blobs.values())<=MAX_TOTAL)
    need(all(valid_descriptor(descriptor(k,v)) for k,v in blobs.items()))
    directory.mkdir(mode=0o700)
    for name,raw in blobs.items():
        with (directory/name).open('xb') as stream:stream.write(raw)
    raw=(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n').encode()
    need(len(raw)<=256*1024)
    with (directory/'input.json').open('xb') as stream:stream.write(raw)
    verify_private(directory,manifest)
def verify_private(directory,manifest):
    need(not directory.is_symlink() and directory.is_dir())
    desc=[]
    for r in manifest['terrains']:desc.extend(r[k] for k in ('before','after','meta'))
    for r in manifest['textures']:
        desc.extend(r[k] for k in ('png','meta'))
        if r['selected']:desc.append(r['raw'])
    need(len(desc)==len({x['blob'] for x in desc}) and sum(x['bytes'] for x in desc)<=MAX_TOTAL)
    for r in desc:
        need(valid_descriptor(r));p=directory/r['blob']
        need(p.is_file() and not p.is_symlink() and p.stat().st_size==r['bytes'])
        need(digest(p.read_bytes())==r['sha256'])
    return True

def stage(directory,run_id,files,dual,original,preload,terrain,textures,selected,texture_bytes,chains):
    """All arguments private, already admitted by retained actual adapter.

    files: exact export relative paths -> (bytes, source member keys)
    texture_bytes: typed texture key -> (PNG bytes, meta bytes)
    chains: selected typed key -> (exact raw compressed bytes, sampler dict,
                                 width, height, mip count, format, srgb bool)
    """
    need(type(run_id) is str and re.fullmatch('[0-9]+-[0-9]+-[0-9a-f]{40}',run_id))
    need(set(files)==set(dual) and set(original)==set(preload)==set(terrain))
    need(set(texture_bytes)==set(textures) and set(chains)==selected and selected<=set(textures))
    need(len(files)==len(terrain)==33 and len(textures)==13 and len(selected)==6)
    allptr=list(terrain.values())+list(textures.values())
    need(all(type(p) is tuple and len(p)==3 and guid(p[0]) and type(p[1]) is int and p[1]!=0 for p in allptr))
    need(len({p[0] for p in allptr})==46 and all(p[2]==2 for p in terrain.values())
         and all(p[1:]==(2800000,3) for p in textures.values()))
    admitted={p[:2] for p in allptr};converted=texture_maps(textures,selected)
    indices={key:i for i,key in enumerate(sorted(textures))}
    blobs={};cfg={'run_id':run_id,'terrains':[],'textures':[]}
    def add(name,raw):
        need(name not in blobs);blobs[name]=raw;return descriptor(name,raw)
    for k,i in indices.items():
        g,f,_=textures[k];png,meta=texture_bytes[k]
        row=dict(index=i,guid=g,file_id=f,selected=k in selected,
                 asset_path='Assets/GTOriginal/Textures/t%02d.png'%i,
                 png=add('t%02d_png.bytes'%i,png),meta=add('t%02d_meta.bytes'%i,meta))
        if k in selected:
            raw,sampler,w,h,m,fmt,srgb=chains[k]
            need(type(w) is int and type(h) is int and 0<w<=8192 and 0<h<=8192
                 and type(m) is int and 1<m<=15 and fmt==12 and srgb is True)
            need(type(sampler) is dict and all(type(v) is int for v in sampler.values()))
            row.update(raw=add('t%02d_raw.bytes'%i,raw),sampler=sampler,width=w,height=h,mips=m,format=fmt,srgb=srgb)
        cfg['textures'].append(row)
    seen=set();totals=Counter();outside_guids=set()
    for i,(rel,(before,keys)) in enumerate(sorted(files.items())):
        # Exactly one TerrainData per admitted physical file. No extra
        # subassets copied, and no identity inferred from a filename.
        need(type(keys) is set and len(keys)==1 and not seen&keys)
        key=next(iter(keys));seen.add(key);ptr=terrain[key];plan=dual[rel]
        need(plan['before']==before and exact_plan(before,plan['after'],plan['offsets']))
        need(apply_checked(apply_checked(before,plan),plan,True)==before)
        need(tuple(x[2] for x in original[key])==preload[key])
        _,counts,_=inspect(before,{key:ptr},{key:original[key]},textures,2)
        _,counts_after,_=inspect(plan['after'],{key:ptr},{key:original[key]},converted,2)
        need(counts==counts_after)
        a,_=read_list(before,{key:ptr},textures,selected)
        b,_=read_list(plan['after'],{key:ptr},converted,selected,2)
        need(a==b=={key:preload[key]})
        nd,ext=non_detail(before,admitted);nd2,ext2=non_detail(plan['after'],admitted)
        need(nd==nd2 and ext==ext2);outside_guids.update(ext);totals.update(nd)
        proto=[indices[x[2]] for x in original[key]];pre=[indices[x] for x in preload[key]]
        n=sum(x in selected for x in preload[key]);need(len(plan['offsets'])==2*n)
        # Original metadata is admitted by the caller; opaque private bytes
        # are passed through rather than generated or normalized.
        meta=plan['terrain_meta']
        cfg['terrains'].append(dict(index=i,guid=ptr[0],file_id=ptr[1],
          asset_path='Assets/GTOriginal/Terrain/d%02d.asset'%i,prototype_indices=proto,preload_indices=pre,
          exact_type_tokens=len(plan['offsets']),before=add('d%02d_before.bytes'%i,before),
          after=add('d%02d_after.bytes'%i,plan['after']),meta=add('d%02d_meta.bytes'%i,meta)))
    need(seen==set(original))
    need(sum(len(r['prototype_indices']) for r in cfg['terrains'])==196
         and sum(len(r['preload_indices']) for r in cfg['terrains'])==196
         and sum(r['exact_type_tokens'] for r in cfg['terrains'])==290
         and sum(r['mips']-1 for r in cfg['textures'] if r['selected'])==45)
    cfg['non_detail']={k:totals[k] for k in STATES}
    cfg['outside_guid_count']=len(outside_guids)
    write_private(directory,blobs,cfg)
    return {'status':'PREPARED_PRIVATE_TERRAIN_COHORT_BUNDLE','terrain_files':33,'texture_png_pairs':13,
            'selected_native_chains':6,'selected_lower_levels':45,'prototype_rows':196,'preload_rows':196,
            'dual_type_tokens':290,'private_blobs':len(blobs),'private_total_bytes':sum(map(len,blobs.values())),
            'non_detail_reference_states':cfg['non_detail'],'outside_guid_count':cfg['outside_guid_count'],
            'exact_inverse_verified':True,'original_assets_in_Unity_Assets':False,
            'full_dependency_closure_proven':False,'unity':False,'device':False,'production_integration':False,'XAPK':False}
