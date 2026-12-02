"""Private six-chain staging and verification for the retained detail Mip oracle.

The only original resources entering the disposable editor project are six
same-instance PNG/meta pairs, after the existing private log guard. The
authenticated whole compressed chains and oracle never leave the runner.
"""
import argparse
import contextlib
import json
import os
import re
from pathlib import Path
from collections import Counter
import detail_actual_adapter as actual
import detail_pixel_parity as pixel
from detail_export_identity import join, output_kind
from detail_ordered_comparator import documents
from detail_yaml_adapter import safe_bytes, strict_meta, helper
import detail_mip_consumer as consumer
from tools.gt_top_engine_mip_import import audit as base

ROOT=actual.ROOT
STAGE='PREPARED_SCOPED_DETAIL_NATIVE_MIP_INPUT'
FALSE=dict(production_integration=False,device=False,XAPK=False,
           all_mip_export_parity_verified=False,original_runtime_mip_order_proven=False,
           original_terrain_texture_links_loaded=False,private_pixels_or_digests_published=False)
need=base.need

def history():
    q=actual.dep.c.pinned_json(ROOT/'terrain-detail-top-mip-png-actual-46985987413.json',
                              'b7737308c12242c9cb9e58fc036ba9d6ce6e5942')
    p=q['observed']['pixel_and_importer_comparison']
    need(q['run']==46985987413 and q['conclusion']=='success'
         and p['top_mip_rgba8_all_equal'] is True and p['importer_fields_all_equal'] is True
         and p['public_color_states']=={'color__Linear':13}
         and p['public_usage_states']=={'usage__AlwaysPadded':7,'usage__Default':6}
         and p['pixel_counts']=={'alpha_mismatch_pixels':0,'pixel_coordinates_compared':1097728,'rgb_mismatch_pixels':0}
         and q['observed']['ordered_detail_candidate_values_equal'] is True,'prior_detail_receipt')
    f=actual.dep.c.pinned_json(ROOT/'terrain-detail-lower-mip-fixture-actual-46989266400.json',
                              'dd28b97a8054da90ea49a3703bb85cd770680750')
    need(f['run']==46989266400 and f['conclusion']=='success' and f['controls_passed']==12
         and f['retained_scope_passed'] is True and f['original_source_read'] is False
         and f['unity'] is False,'prior_fixture_receipt')

def exact_chain(data,record,source,platform,enums):
    need(actual.snap.snapshot(data)==record,'source_chain_snapshot')
    chain=actual.layout.observe(data,record,actual.mip_audit.mip.layout)
    need(pixel.source_input(data,record,chain,platform)==source,'source_chain_top_identity')
    need(source['mip_count']>1 and source['format']==12 and pixel.route(source,enums)=='raw_rgba'
         and source['color']==enums['srgb'],'source_chain_route')
    raw=bytes(data['image data'])
    sampler=base.source_sampler(data)
    return raw,sampler

def capture_chains(args,p,records,pixels,selected,enums):
    import UnityPy
    manifest=actual.mip_audit.manifest_sizes(args.source)
    result={}
    with open(os.devnull,'w') as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in sorted({k[0] for k in selected}):
            env=UnityPy.load(str(args.destination/'Raft_Data'/owner))
            need(env.file.unity_version==actual.detail.VERSION and isinstance(env.file.objects,dict)
                 and len(env.file.objects)<=actual.dep.scene.MAX_OBJECTS,'source_owner_contract')
            for key in selected:
                if key[0]!=owner:continue
                obj=env.file.objects.get(key[1])
                need(obj is not None and actual.dep.prior.native_id(obj,key[1],('Texture2D',28)),
                     'source_texture_identity')
                data=obj.read_typetree(check_read=True)
                need(actual.mip_audit.descriptor(data,manifest)==('inline_only',None),'source_inline_contract')
                platform=getattr(getattr(env.file,'target_platform',None),'name',None)
                if platform is None:
                    platform=getattr(getattr(obj,'platform',None),'name',None)
                result[key]=exact_chain(data,records[key],pixels[key],platform,enums)
            del env
    need(set(result)==set(selected) and len(result)==6,'source_chain_population')
    return result

def protected_file(project,path,limit):
    need(path.resolve().is_relative_to(project.resolve()) and path.is_file(),'protected_file_scope')
    return path.relative_to(project).as_posix(),base.digest(safe_bytes(path,limit))

def verify_protected(project,expected):
    need(type(expected) is dict and len(expected)==12,'protected_file_population')
    for rel,digest in expected.items():
        path=project/rel
        need(path.relative_to(project).as_posix()==rel and path.resolve().is_relative_to(project.resolve())
             and base.digest(safe_bytes(path,128*1024**2))==digest,'protected_export_drift')

def write_project(args):
    need(not args.unity_project.exists() and not args.private.exists(),'fresh_private_project')
    args.private.mkdir(mode=0o700)
    template=Path(base.__file__).parent
    files={
        'Assets/Editor/MipImportValidation.cs':consumer.editor_source((template/'MipImportValidation.cs').read_text()).encode(),
        'Assets/MipRead.compute':(template/'MipRead.compute').read_bytes(),
        'Packages/manifest.json':b'{"dependencies":{}}\n',
        'ProjectSettings/ProjectVersion.txt':b'm_EditorVersion: 2021.3.45f2\n',
        'ProjectSettings/ProjectSettings.asset':b'%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTDetailMip\n  m_ActiveColorSpace: 1\n'
    }
    for rel,data in files.items():
        f=args.unity_project/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)

def stage(args,out):
    out['phase']='retained_scope'
    history()
    p=actual.plan()
    actual.verify_original(args.source,p[5]);actual.verify_staged(args.destination,p[5])
    need(actual.version_contract(args.detail_schema)==2,'public_detail_version')
    enums=pixel.enum_contract(json.loads(safe_bytes(args.detail_schema,128*1024)))
    out['phase']='same_instance_source_graph'
    docs,targets,records,pixels=actual.rehydrate(args.destination,args.source,p)
    native,_=documents(docs)
    tr,w1,b02=[helper.read_trace(x) for x in (args.trace,args.w1,args.b02)]
    _,tex=join(tr,w1,b02,set(native),set(targets),helper)
    need(set(tex)==set(targets)==set(records)==set(pixels) and len(tex)==13,'trace_population')
    selected=sorted(k for k,r in records.items() if r[2]['m_MipCount']>1)
    need(len(selected)==6 and sum(records[k][2]['m_MipCount']-1 for k in selected)==45,
         'source_multi_mip_population')
    out['phase']='capture_authenticated_chains'
    chains=capture_chains(args,p,records,pixels,selected,enums)
    out['phase']='private_project_stage'
    write_project(args)
    cfg=dict(run_id=args.run_id,items=[],calibration=[],protected={})
    cal=[base.calibration(10,False),base.calibration(12,True),consumer.rectangular_calibration()]
    for i,(raw,row) in enumerate(cal):
        name='cal%d.raw'%i
        row.update(raw_file=name,raw_sha256=base.digest(raw),material_link_enabled=False)
        (args.private/name).write_bytes(raw);cfg['calibration'].append(row)
    for i,key in enumerate(selected):
        src=pixels[key];ptr=tex[key]
        raw,sampler=chains[key]
        need(output_kind(args.project,ptr,helper,strict_meta)=='png_texture_importer','png_trace_identity')
        path=helper.file_for_guid(args.project,ptr[0],{'.png'})
        meta=path.with_name(path.name+'.meta')
        # This is an admission check on the new disposable instance's six
        # inputs, not a replay of the previously accepted 13-target audit.
        parsed=strict_meta(path)
        need(parsed['guid']==ptr[0] and all(v=='equal' for v in pixel.importer_states(src,parsed,enums).values()),
             'png_importer_identity')
        need(pixel.compare_images(pixel.decode_top(src),pixel.read_png(path))[0]=='rgba8_equal',
             'png_top_admission')
        png= safe_bytes(path,128*1024**2)
        mb=safe_bytes(meta,256*1024)
        names=('source%d.raw'%i,'source%d.png.bytes'%i,'source%d.meta.bytes'%i)
        for name,data in zip(names,(raw,png,mb),strict=True):(args.private/name).write_bytes(data)
        w,h,n,fmt=(src[k] for k in ('width','height','mip_count','format'))
        cfg['items'].append(dict(label=consumer.LABELS[i],format=fmt,srgb=True,width=w,height=h,mips=n,
            raw_file=names[0],raw_sha256=base.digest(raw),png_file=names[1],png_sha256=base.digest(png),
            meta_file=names[2],meta_sha256=base.digest(mb),asset_path='Assets/GTSource/%d/'%i+path.name,
            guid=ptr[0],file_id=ptr[1],levels=consumer.reference(raw,w,h,n,fmt),
            source_sampler=sampler,material_link_enabled=False))
        for file,limit in ((path,128*1024**2),(meta,256*1024)):
            rel,digest=protected_file(args.project,file,limit)
            need(rel not in cfg['protected'],'protected_duplicate')
            cfg['protected'][rel]=digest
    lower=consumer.validate_population(cfg['items'])
    verify_protected(args.project,cfg['protected'])
    actual.verify_staged(args.destination,p[5]);actual.verify_original(args.source,p[5])
    need(not (args.unity_project/'Assets/GTSource').exists(),'private_source_not_withheld')
    base.dump(args.private/'input.json',cfg)
    out.update(status=STAGE,phase='complete',source_chains=6,source_lower_levels=45,
               source_lower_bytes=82080,expected_lower_texels=lower,source_top_admission_equal=6,
               protected_export_files=12,source_unchanged=True,same_instance_trace_proven=True,
               verified_serialized_owners=33,verified_serialized_bytes=344782252,verified_additional_chunks=3,
               stream_providers_admitted=0,original_assets_withheld_until_private_guard=True,
               actual_export=True,unity=False)

def snapshot_proof(private,t):
    label=t.get('label')
    if label=='calibration':return base.snapshot_proof(private,t)
    need(label in consumer.LABELS,'native_snapshot_label')
    p=private/f'saved-{label}.asset.bytes';m=private/f'saved-{label}.meta.bytes'
    raw=safe_bytes(p,64*1024**2);meta=safe_bytes(m,256*1024);body=meta.decode('utf-8-sig')
    return dict(saved_asset_snapshot_sha_match=base.digest(raw)==t.get('saved_asset_sha256'),
        saved_meta_snapshot_sha_match=base.digest(meta)==t.get('saved_meta_sha256'),
        saved_native_meta_guid_match=re.findall(r'(?m)^guid: ([0-9a-f]{32})\r?$',body)==[t.get('guid')],
        saved_native_meta_schema_match=len(re.findall(r'(?m)^NativeFormatImporter:[ \t]*\r?$',body))==1
            and re.search(r'(?m)^TextureImporter:',body) is None,
        saved_native_meta_main_id_match=re.findall(r'(?m)^  mainObjectFileID: ([0-9]+)\r?$',body)==[str(t.get('file_id'))])

def verify_private_chain(private,x):
    raw=safe_bytes(private/x['raw_file'],64*1024**2)
    need(base.digest(raw)==x['raw_sha256'] and consumer.reference(raw,x['width'],x['height'],x['mips'],x['format'])==x['levels'],
         'private_chain_oracle_drift')
    for key in ('png','meta'):
        data=safe_bytes(private/x[key+'_file'],128*1024**2 if key=='png' else 256*1024)
        need(base.digest(data)==x[key+'_sha256'],'private_export_bytes_drift')

def verify_restored(project,x):
    p=project/x['asset_path'];m=p.with_name(p.name+'.meta')
    need(p.resolve().is_relative_to((project/'Assets/GTSource').resolve())
         and base.digest(safe_bytes(p,128*1024**2))==x['png_sha256']
         and base.digest(safe_bytes(m,256*1024))==x['meta_sha256']
         and not p.with_suffix('.asset').exists() and not p.with_suffix('.asset.meta').exists(),
         'png_meta_rollback')

def verify(args,out):
    out.update(phase='editor_receipt',unity_step_exit=args.exit_code)
    state=base.private_receipt_state(args.private,args.run_id);out.update(state)
    need(state['receipt_readiness']=='ready_for_receipt_validation','editor_receipt')
    cfg=json.loads(safe_bytes(args.private/'input.json',32*1024**2))
    r=json.loads(safe_bytes(args.private/'receipt.json',128*1024**2))
    if r.get('phase') in ('start','environment','guard','calibration','authored_lifecycle','stage','compare','native_transaction','complete'):
        out['editor_phase']=r['phase']
    if r.get('failure_category') in ('InvalidOperationException','ArgumentException','IOException','UnityException','NullReferenceException','FileNotFoundException'):
        out['editor_failure_category']=r['failure_category']
    out['native_transaction_phase_counts']=dict(Counter(t['phase'] for t in r.get('transactions',[])
        if t.get('phase') in ('start','verify_png_identity','delete_png','verify_png_files_absent',
            'verify_png_existing_guid_absent','verify_png_object_absent','verify_deleted_guid_lookup',
            'create_native','save_native','unload_generated_native','rebind_native_guid','refresh_rebound_native',
            'read_saved_native','imported_geometry_unproven','complete')))
    out['phase']='verify_source_and_export_unchanged'
    p=actual.plan()
    actual.verify_staged(args.destination,p[5]);actual.verify_original(args.source,p[5])
    verify_protected(args.project,cfg['protected'])
    out.update(source_unchanged=True,protected_export_bytes_unchanged=True)
    need(args.exit_code==0 and cfg['run_id']==r['run_id']==args.run_id and r['status']=='OBSERVED'
         and r['backend']=='Vulkan' and r['unity_version']=='2021.3.45f2'
         and r['color_space']=='Linear' and r['private_guard'] is True,'editor_receipt')
    out['phase']='calibration'
    need(len(cfg['calibration'])==len(r['calibration'])==3,'calibration_population')
    cal=0
    for x,y in zip(cfg['calibration'],r['calibration'],strict=True):
        n,bad=base.check_native(x,y);need(bad==0,'calibration_oracle');cal+=n
    need(cal==277,'calibration_texels')
    r['authored_transaction']['snapshot_proof']=snapshot_proof(args.private,r['authored_transaction'])
    base.verify_authored_lifecycle(cfg,r)
    out.update(calibration_texels=cal,authored_lifecycle_verified=True,unity=True,backend='Vulkan',software_gpu_diagnostic=True)
    out['phase']='verify_six_chains'
    expected=consumer.validate_population(cfg['items'])
    need([x['label'] for x in r['items']]==[x['label'] for x in r['transactions']]==list(consumer.LABELS)
         and not (args.unity_project/'Assets/GTLink').exists(),'editor_texture_only_scope')
    rows=[]
    for x,b,t in zip(cfg['items'],r['items'],r['transactions'],strict=True):
        verify_private_chain(args.private,x)
        verify_restored(args.unity_project,x)
        if t['phase']=='complete':
            t['snapshot_proof']=snapshot_proof(args.private,t)
        rows.append(consumer.verify_row(x,b,t))
    out.update(consumer.aggregate(rows,expected),phase='complete',original_png_meta_bytes_unchanged=True,
               actual_export=True,same_instance_trace_proven=True,source_unchanged=True,
               original_material_shader_or_terrain_imported=False,verified_serialized_owners=33,
               verified_serialized_bytes=344782252,verified_additional_chunks=3,stream_providers_admitted=0,
               unity=True,backend='Vulkan')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('stage','verify'))
    for k in ('source','destination','project','trace','w1','b02','detail-schema','unity-project','private','report'):
        parser.add_argument('--'+k,type=Path)
    parser.add_argument('--run-id',required=True)
    parser.add_argument('--exit-code',type=int,default=1)
    args=parser.parse_args()
    out=dict(status='INCONCLUSIVE_SCOPED_DETAIL_MIP_'+args.mode.upper(),phase='start',**FALSE)
    try:
        need(re.fullmatch(r'[0-9]+-[0-9]+-[0-9a-f]{40}',args.run_id) is not None,'run_id')
        (stage if args.mode=='stage' else verify)(args,out)
    except Exception as exc:
        # Fixed diagnostic phase only; never an exception message or a path.
        out['failure_category']=type(exc).__name__ if type(exc).__name__ in (
            'Failure','ValueError','KeyError','TypeError','OSError','FileNotFoundError','PermissionError','AssertionError','RuntimeError') else 'other'
    args.report.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('GT_DETAIL_MIP_'+args.mode.upper()+' '+json.dumps(out,sort_keys=True,separators=(',',':')))
    return 0 if out['status'] in (STAGE,consumer.STATUS) else 2
if __name__=='__main__':
    raise SystemExit(main())
