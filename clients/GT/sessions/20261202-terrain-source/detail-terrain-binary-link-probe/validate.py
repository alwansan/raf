"""Source-free binary TerrainData observation, bound to authored Unity A/B/A receipts.
Do not print raw data, identifiers, paths, reader exceptions or private hashes.
"""
import contextlib,hashlib,json,os,re,sys
from pathlib import Path

TRUE=('private_guard','synthetic_only','unity','terrain_identity_exact','selected_native_storage_exact',
 'selected_native_guid_unique','native_meta_main_id_exact','other_bytes_exact','rollback_attempted',
 'rollback_bytes_exact','terrain_bytes_unchanged_before_setter')
FALSE=('original_source_read','original_terrain_links_loaded','production_integration','device','XAPK')
PHASES={'start','environment','guard','author','baseline_A','remove_selected_png','create_native',
 'rebind_native','direct_reimport','public_setter_control','candidate_B','restore','complete'}
ERRORS={'','InvalidOperationException','ArgumentException','IOException','UnityException',
 'NullReferenceException','FileNotFoundException','DecoderFallbackException'}
LABELS=('A','B','A_prime')
KEYS=('baseline','candidate','restored')
GUID=re.compile('[0-9a-f]{32}')
SHA=re.compile('[0-9a-f]{64}')
class Reject(ValueError):pass
def need(ok,reason='contract'):
    if not ok:raise Reject(reason)
def bounded(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,'snapshot_bound')
    raw=p.read_bytes();need(0<len(raw)<=limit,'snapshot_bound');return raw
def enum(v,allowed):return v if type(v) is str and v in allowed else 'unknown'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def encoded(g,mode):
    raw=bytes.fromhex(g)
    if mode=='direct':return raw
    if mode=='reverse_words':return b''.join(raw[i:i+4][::-1] for i in range(0,16,4))
    if mode=='swap_nibbles':return bytes((v>>4)|((v&15)<<4) for v in raw)
    if mode=='reverse_words_swap_nibbles':
        return encoded(encoded(g,'swap_nibbles').hex(),'reverse_words')
    raise Reject('guid_encoding')
MODES=('direct','reverse_words','swap_nibbles','reverse_words_swap_nibbles')
def resolve(p,externals,expected,mode):
    need(type(p) is dict and set(p)=={'m_FileID','m_PathID'},'pointer_shape')
    f,i=p['m_FileID'],p['m_PathID']
    need(type(f) is int and type(i) is int and 0<f<=len(externals) and i==2800000,'pointer_identity')
    e=externals[f-1];raw=getattr(e,'guid',None);t=getattr(e,'type',None)
    need(type(raw) is bytes and len(raw)==16 and type(t) is int and t in (0,1,2,3),'external_shape')
    ids=[k for k,g in expected.items() if raw==encoded(g,mode)]
    need(len(ids)==1,'guid_join');return ids[0],t
def binary_rows(data,externals,expected,mode):
    need(type(data) is dict and type(data.get('m_DetailDatabase')) is dict,'database_shape')
    db=data['m_DetailDatabase'];rows=db.get('m_DetailPrototypes')
    need(type(rows) in (list,tuple) and len(rows)==2,'prototype_shape')
    selected=[]
    for row in rows:
        need(type(row) is dict and 'prototypeTexture' in row,'prototype_shape')
        selected.append(resolve(row['prototypeTexture'],externals,expected,mode))
    need([k for k,t in selected]==['selected','retained'],'prototype_order')
    if 'm_PreloadTextureAtlasData' not in db:preload='field_absent';n=0;equal=False
    else:
        l=db['m_PreloadTextureAtlasData']
        if type(l) not in (list,tuple) or len(l)>4096:preload='shape_unproven';n=0;equal=False
        elif not l:preload='empty';n=0;equal=False
        else:
            n=len(l)
            try:
                resolved=[resolve(p,externals,expected,mode) for p in l]
                equal=[k for k,t in resolved]==['selected','retained']
                preload='ordered_equal' if equal else 'different_order_or_population'
            except Reject:preload='pointer_identity_unproven';equal=False
    return {'prototype_order_equal':True,'prototype_external_types':[t for k,t in selected],
            'preload_state':preload,'preload_rows':n,'preload_order_equal':equal}
def observe_binary(raw,r,mode=None):
    # UnityPy is the previously pinned reader. The input is only our own
    # authored TerrainData snapshot, not an APK, original source or game data.
    import UnityPy
    from UnityPy.files.SerializedFile import SerializedFile
    expected={'selected':r['selected_guid'],'retained':r['retained_guid']}
    with open(os.devnull,'w') as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        env=UnityPy.load(raw);f=env.file
        need(isinstance(f,SerializedFile),'binary_classification')
        need(f.unity_version=='2021.3.45f2','binary_version')
        need(isinstance(f.objects,dict) and len(f.objects)<=128,'binary_objects')
        obj=f.objects.get(r['terrain_id'])
        need(obj is not None and obj.type.name=='TerrainData' and obj.type.value==156,'binary_terrain_identity')
        need(getattr(f,'_enable_type_tree',False) is True,'binary_embedded_tree_unavailable')
        data=obj.read_typetree(check_read=True);externals=f.externals
        need(type(externals) is list and len(externals)<=128,'external_population')
        if mode is None:
            candidates=[]
            for m in MODES:
                try:candidates.append((m,binary_rows(data,externals,expected,m)))
                except Reject:pass
            need(len(candidates)==1,'guid_calibration_unproven')
            mode,q=candidates[0]
        else:q=binary_rows(data,externals,expected,mode)
    return mode,q
def editor_validate(r,run,exit_ok):
    need(type(r) is dict and r.get('run_id')==run,'run_identity')
    q={k:r.get(k) is True for k in TRUE}
    q.update({k:False for k in FALSE})
    q.update(editor_phase=enum(r.get('phase'),PHASES),editor_failure_category=enum(r.get('failure_category'),ERRORS),
        backend_vulkan=r.get('backend')=='Vulkan',version_exact=r.get('unity_version')=='2021.3.45f2',
        original_false_flags_exact=all(r.get(k) is False for k in FALSE),
        baseline_properties_absent=r.get('baseline_properties_absent') is True,
        public_setter_used=r.get('public_setter_used') is True,
        direct_native_links=r.get('direct_native_links') if type(r.get('direct_native_links')) is int and -1<=r['direct_native_links']<=2 else None,
        route=enum(r.get('route'),{'unobserved','same_guid_direct_import','synthetic_public_setter_required'}))
    for key in ('baseline_links','candidate_links','restored_links'):
        q[key]=r[key] if type(r.get(key)) is int and 0<=r[key]<=2 else None
    q['public_link_aba_proven']=False
    good=(exit_ok is True and r.get('status')=='OBSERVED_SYNTHETIC_BINARY_PUBLIC_LINK_ABA'
        and q['editor_phase']=='complete' and q['editor_failure_category']=='' and q['version_exact'] and q['backend_vulkan']
        and q['original_false_flags_exact'] and all(q[k] for k in TRUE)
        and type(r.get('public_setter_used')) is bool
        and q['baseline_links']==q['candidate_links']==q['restored_links']==2
        and ((q['route']=='same_guid_direct_import' and q['direct_native_links']==2 and not q['public_setter_used'])
         or (q['route']=='synthetic_public_setter_required' and q['direct_native_links'] in (0,1) and q['public_setter_used'])))
    return q,good
def validate_snapshots(root,r):
    ids=[r.get(k) for k in ('selected_guid','retained_guid','terrain_guid')]
    need(all(type(v) is str and GUID.fullmatch(v) and v!='0'*32 for v in ids) and len(set(ids))==3,'authored_identity')
    need(type(r.get('terrain_id')) is int and r['terrain_id']!=0 and r.get('texture_id')==2800000,'authored_identity')
    raws=[];representations=[]
    for label,key in zip(LABELS,KEYS,strict=True):
        s=r.get(key);need(type(s) is dict and s.get('label')==label and s.get('public_links')==2,'snapshot_identity')
        need(all(s.get(k) is True for k in ('selected_dependency','retained_dependency','wrong_dependency_absent')),'snapshot_dependencies')
        raw=bounded(root/(label+'.terrain.bytes'),32*1024*1024)
        need(type(s.get('sha256')) is str and SHA.fullmatch(s['sha256']) and digest(raw)==s['sha256'],'snapshot_hash')
        try:rep='yaml' if raw.decode('utf-8').startswith('%YAML') else 'other_utf8'
        except UnicodeDecodeError:rep='non_utf8'
        need(rep==s.get('representation'),'snapshot_representation')
        raws.append(raw);representations.append(rep)
    need(raws[0]==raws[2] and (r['public_setter_used'] or raws[0]==raws[1]),'snapshot_rollback')
    return raws,representations
def main():
    root=Path(sys.argv[1]);run=sys.argv[2];exit_ok=sys.argv[3]=='success'
    out={'status':'INCONCLUSIVE_SYNTHETIC_BINARY_PUBLIC_LINK_ABA','editor_phase':'receipt_unavailable',
        'public_link_aba_proven':False,'binary_ordered_links_proven':False,'runtime_preload_semantics_proven':False,
        'original_source_read':False,'original_terrain_links_loaded':False,'production_integration':False,'device':False,'XAPK':False}
    try:
        need(bounded(root/'editor-output-private',512).decode().strip()==run,'private_guard')
        r=json.loads(bounded(root/'receipt.json',32768))
        q,good=editor_validate(r,run,exit_ok);out.update(q)
        if good:
            raw,reps=validate_snapshots(root,r)
            out.update(public_link_aba_proven=True,snapshot_hashes_exact=True,representations=reps,
                       exact_terrain_snapshot_rollback=True,status='OBSERVED_SYNTHETIC_PUBLIC_LINK_ABA')
            out['binary_phase']='classify'
            try:
                mode,first=observe_binary(raw[0],r)
                out['binary_phase']='candidate_and_restore'
                _,second=observe_binary(raw[1],r,mode);_,third=observe_binary(raw[2],r,mode)
                out.update(binary_phase='complete',binary_ordered_links_proven=True,guid_encoding_calibrated=mode,
                    binary_observations=[first,second,third],binary_preload_order_equal_all=all(x['preload_order_equal'] for x in (first,second,third)))
            except Reject as e:
                out['binary_diagnostic']=str(e) if str(e) in {'binary_classification','binary_version','binary_objects',
                    'binary_terrain_identity','binary_embedded_tree_unavailable','external_population','guid_calibration_unproven',
                    'database_shape','prototype_shape','pointer_shape','pointer_identity','external_shape','guid_join','prototype_order'} else 'other'
            except Exception:out['binary_diagnostic']='reader_failed'
    except Exception:pass
    print('GT_TERRAIN_BINARY_LINK_PROBE '+json.dumps(out,sort_keys=True))
    return 0 if out['public_link_aba_proven'] else 2
if __name__=='__main__':raise SystemExit(main())
