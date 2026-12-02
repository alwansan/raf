"""Bounded ordered detail source -> ordinary same-instance export comparison.

Never persist private normalized identities, source bytes, digests, or traces.
Exact source/staged scope is independently verified before/after export.
The source external reference resolver is a basename candidate join, not an
independent proof of provider GUID identity. Only fixed aggregates are public.
"""
import argparse
import contextlib
import hashlib
import json
import os
import shutil
from collections import Counter
from pathlib import Path
from tools.gt_terrain_data_dependencies import audit as dep
from tools.gt_terrain_detail_scope import audit as detail
from tools.gt_terrain_detail_texture_provider import audit as provider
from tools.gt_terrain_detail_mip_layout import audit as mip_audit, layout
from tools.gt_terrain_detail_inline_snapshot import snapshot as snap
from tools.gt_terrain_alpha_export import audit as alpha_export
from tools.gt_terrain_alpha_payload import audit as native_payload
from detail_ordered_comparator import documents, entry, require
from detail_export_identity import candidate, join, output_kind
from detail_yaml_adapter import audit as yaml_compare, strict_meta, safe_bytes

ROOT = Path('clients/GT/sessions/20261202-terrain-source')
TOTAL = 344782252
STAGE = 'PASS_BOUNDED_DETAIL_EXPORT_STAGE'
PASS = 'OBSERVED_SCOPED_DETAIL_ORDINARY_EXPORT'
PARTIAL = 'PARTIAL_SCOPED_DETAIL_ORDINARY_EXPORT'
FLAGS = dict(production_integration=False, unity=False, device=False, XAPK=False,
             detail_payload_verified=False, texture_payload_verified=False,
             full_dependency_closure_proven=False, external_provider_identity_independently_proven=False,
             all_mip_export_parity_verified=False)


def plan():
    counts, rows, catalog, lists, prior, extra, header, storage, snapshot = mip_audit.plan(dep, detail, provider)
    retained = dep.c.pinned_json(ROOT / 'terrain-detail-texture-mip-layout-actual-46969779416.json',
                                 '14924c958e2f9a5e12f21a2b86d55f06657900bb')
    q = retained['observed']
    require(retained['run']==46969779416 and retained['conclusion']=='success'
            and q['status']==layout.PASS and q['conversion_candidate_routes']=={'bc3_color_srgb':6,'unproven':7}
            and q['interpreted_levels']==58 and q['interpreted_payload_bytes']==1179808
            and q['verified_serialized_owners']==33 and q['verified_serialized_bytes']==TOTAL
            and q['stream_providers_admitted']==0 and q['actual_export'] is False)
    pins = {**rows, provider.OWNER: extra}
    require(len(pins)==33 and sum(p['bytes'] for p in pins.values())==TOTAL
            and len(extra['parts'])==3 and sum(counts.values())==33)
    return counts, rows, catalog, lists, prior, pins, header, storage, snapshot, q


def verify_original(source, pins):
    dep.r.authenticate_manifest(source)
    root = dep.scene.safe(source/'Raft/Raft_Data', True)
    require({p.name for p in root.iterdir()} == set(pins))
    require({p.name for p in (root/provider.OWNER).iterdir()} ==
            {p['name'] for p in pins[provider.OWNER]['parts']})
    for name,pin in pins.items():
        dep.r.verify_payload(source, {'provider':name,'pin':pin})


def verify_staged(dest, pins):
    root=dep.scene.safe(dest/'Raft_Data', True)
    require({p.name for p in root.iterdir()}==set(pins))
    for name,pin in pins.items():
        path=root/name
        dep.safe(path)
        require(path.is_file() and dep.fingerprint(path)==(pin['bytes'],pin['sha256']))


def normalize(row, observed, owner):
    shape,pointers,_=observed
    require(pointers['prototype']==('exact_null',None))
    state,target=pointers['prototypeTexture']
    require(state in ('local_candidate','external_candidate') and target is not None)
    require((state=='local_candidate')==(target[0]==owner))
    require(set(row)==detail.TOP)
    copy={**row,'prototype':None,'prototypeTexture':target}
    entry(copy)  # strict float32, integers, color keys, typed target
    return copy


def inspect_owner(env, owner, catalog):
    table=env.file.objects
    require(isinstance(table,dict) and len(table)<=dep.scene.MAX_OBJECTS
            and env.file.unity_version==detail.VERSION)
    headers={t:set() for t in detail.TARGETS.values()}
    disagreements=0
    lists=Counter()
    flat=[]
    docs=[]
    for ident,obj in table.items():
        kind=dep.scene.kind(obj)
        for t in headers:
            if kind[0]==t[0] or kind[1]==t[1]:
                if dep.prior.native_id(obj,ident,t):
                    headers[t].add(ident)
                else:
                    disagreements+=1
        if kind[0]!=dep.TARGET[0] and kind[1]!=dep.TARGET[1]:
            continue
        require(dep.prior.native_id(obj,ident,dep.TARGET))
        data=obj.read_typetree(check_read=True)
        require(isinstance(data,dict) and isinstance(data.get('m_DetailDatabase'),dict))
        values=data['m_DetailDatabase'].get('m_DetailPrototypes')
        require(type(values) in (list,tuple) and len(values)<=detail.MAX_PER_TERRAIN
                and len(flat)+len(values)<=detail.MAX_ENTRIES)
        lists['array_nonempty' if values else 'array_empty']+=1
        rows=[]
        for row in values:
            obs=detail.observe_entry(row,lambda x,k: dep.prior.pointer(env,owner,x,k,catalog),catalog,owner)
            flat.append(obs)
            rows.append(normalize(row,obs,owner))
        docs.append(((owner,ident),rows))
    return {'terrain_count':len(docs),'lists':dict(lists),'entries':flat,
            'headers':headers,'header_disagreements':disagreements},docs


def rehydrate(dest, source, plan_data):
    import UnityPy
    counts,rows,catalog,lists,prior,pins,header,storage,snapshot,retained=plan_data
    private,docs,records,layouts,obs,route_fields={ },[],{},{},{},{}
    pixel_inputs={}
    from detail_pixel_parity import source_input
    manifest=mip_audit.manifest_sizes(source)
    with open(os.devnull,'w') as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        def read(name, f):
            env=UnityPy.load(str(dest/'Raft_Data'/name))
            require(env.file.unity_version==detail.VERSION and isinstance(env.file.objects,dict)
                    and len(env.file.objects)<=dep.scene.MAX_OBJECTS)
            result=f(env)
            del env
            return result
        for name in rows:
            private[name],d=read(name,lambda env:inspect_owner(env,name,catalog))
            docs.extend(d)
            require(private[name]['terrain_count']==counts[name] and private[name]['lists']==lists[name])
        require(detail.summarize(private,counts,lists,catalog)==prior)
        normalized,n=documents(docs)
        require(len(normalized)==33 and n==196 and sum(not x for x in normalized.values())==6)
        headers={k:v['headers'][('Texture2D',28)] for k,v in private.items()}
        def extra(env):
            h=provider.header_report(provider.pending_targets(private),env.file.objects,dep.prior.native_id)
            require(all(header[k]==v for k,v in h.items()))
            require(not any(dep.scene.kind(o)==dep.TARGET for o in env.file.objects.values()))
            return mip_audit.collect(private,provider.OWNER,headers,dep.prior.native_id,env.file.objects)
        weights=read(provider.OWNER,extra)
        require(weights==Counter(row[2] for v in normalized.values() for row in v))
        def textures(env,name):
            for key in weights:
                if key[0]!=name:continue
                obj=env.file.objects.get(key[1])
                require(obj is not None and dep.prior.native_id(obj,key[1],('Texture2D',28)))
                data=obj.read_typetree(check_read=True)
                state=mip_audit.descriptor(data,manifest)
                require(state==('inline_only',None))
                rec=snap.snapshot(data)
                chain=layout.observe(data,rec,mip_audit.mip.layout)
                obs[key],records[key],layouts[key]=state,rec,chain
                route_fields[key]={k:data[k] for k in ('m_TextureFormat','m_LightmapFormat','m_ColorSpace') if k in data}
                require(candidate(route_fields[key])[0]==chain[2])
                platform=getattr(getattr(env.file,'target_platform',None),'name',None)
                if platform is None:
                    platform=getattr(getattr(obj,'platform',None),'name',None)
                pixel_inputs[key]=source_input(data,rec,chain,platform)
        for name in sorted({k[0] for k in weights}):
            read(name,lambda env:textures(env,name))
    common=dict(source_commit=detail.PIN,verified_serialized_owners=33,verified_serialized_bytes=TOTAL,
                verified_additional_chunks=3,prior_census_reproduced=True,
                prior_candidate_header_report_reproduced=True,source_unchanged=True,stream_providers_admitted=0)
    require({**mip_audit.summarize(weights,obs,manifest),**common}==storage)
    require({**snap.summarize(weights,records),**common,'prior_descriptor_report_reproduced':True}==snapshot)
    require({**layout.summarize(weights,records,layouts),**common,'prior_descriptor_report_reproduced':True,
             'prior_snapshot_report_reproduced':True}==retained)
    return docs,{key:(weight,route_fields[key]) for key,weight in weights.items()},records,pixel_inputs


def stage(args):
    p=plan()
    pins=p[5]
    verify_original(args.source,pins)
    require(not args.destination.exists() and shutil.disk_usage(args.destination.parent).free>=TOTAL+6*1024**3)
    result=dep.stage(args.source,args.destination,{'Raft_Data/'+k:(v['bytes'],v['sha256']) for k,v in pins.items()})
    require(result['verified_bytes']==TOTAL and len(result['owners'])==33 and result['lfs_used'] is False)
    verify_staged(args.destination,pins)
    verify_original(args.source,pins)
    require(shutil.disk_usage(args.destination.parent).free>=6*1024**3)
    return dict(status=STAGE,verified_serialized_owners=33,verified_serialized_bytes=TOTAL,
                verified_additional_chunks=3,stream_providers_admitted=0,actual_export=False,**FLAGS)


def native_comparison(project, targets, records, texture_map):
    from tools.gt_ambient_level38_same_export import audit as helper
    states=Counter()
    fields=Counter()
    weighted=Counter()
    for key,(weight,_) in targets.items():
        state='missing_trace'
        if key in texture_map:
            try:
                ptr=texture_map[key]
                kind=output_kind(project,ptr,helper,strict_meta)
                if kind=='native_texture_document':
                    path=helper.file_for_guid(project,ptr[0],{'.asset'})
                    require(strict_meta(path).get('guid')==ptr[0])
                    raw=safe_bytes(path,128*1024**2)
                    nodes=native_payload.native_fields(path,28,ptr[1],'Texture2D')
                    require(safe_bytes(path,128*1024**2)==raw)
                    state=native_payload.compare_bytes(records[key],nodes)
                    for field in snap.FIELDS:
                        fields[native_payload.compare_int(records[key],nodes,field)]+=1
                elif kind=='png_texture_importer':
                    state='png_pixel_parity_not_admitted'
                else:
                    state='output_representation_unproven'
            except Exception:
                state='native_representation_unproven'
        states[state]+=1
        weighted[state]+=weight
    require(sum(states.values())==13 and sum(weighted.values())==196)
    return dict(native_or_image_comparison_states=dict(states),weighted_comparison_states=dict(weighted),
                native_descriptor_field_states=dict(fields),native_mip_order_independently_proven=False)


def version_contract(path):
    # The file is generated by the pinned, source-free public probe before
    # original checkout; validate its full field schema against retained proof.
    raw=safe_bytes(path,128*1024)
    q=json.loads(raw)
    prior=dep.c.pinned_json(ROOT/'terrain-detail-public-schema-actual-46946342496.json',
                            'd1f40ae2aa3bf1a692d0bbcd78aef35510fe6746')['observed']
    require(q['status']==prior['status'] and q['version']==detail.VERSION
            and q['native_class']==156 and q['public_synthetic_only'] is True
            and q['original_source_read'] is False
            and q['editor_sample_count']==q['release_sample_count']==1
            and q['editor']==prior['editor'] and q['release']==prior['release'])
    v=q['editor_serialized_version']
    require(type(v) is int and 0<v<=65535
            and type(q['release_serialized_version']) is int
            and q['release_serialized_version']==v)
    return v


def compare(args):
    from tools.gt_ambient_level38_same_export import audit as helper
    p=plan()
    verify_original(args.source,p[5]);verify_staged(args.destination,p[5])
    docs,targets,records,pixel_inputs=rehydrate(args.destination,args.source,p)
    tr,w1,b02=[helper.read_trace(x) for x in (args.trace,args.w1,args.b02)]
    version=version_contract(args.detail_schema)
    q=yaml_compare(docs,targets,tr,w1,b02,args.project,serialized_version=version)
    from detail_pixel_parity import enum_contract,audit as pixel_audit
    enums=enum_contract(json.loads(safe_bytes(args.detail_schema,128*1024)))
    original,_=documents(docs)
    tex={}
    try:
        _,tex=join(tr,w1,b02,set(original),set(targets),helper)
        native=native_comparison(args.project,targets,records,tex)
    except Exception:
        native=dict(native_or_image_comparison_states={'trace_mapping_unproven':13},
                    weighted_comparison_states={'trace_mapping_unproven':196},native_descriptor_field_states={},
                    native_mip_order_independently_proven=False)
    from detail_rejection_diagnosis import diagnose
    diagnostics=diagnose(docs,targets,tr,w1,b02,args.project,serialized_version=version)
    pixel_result=pixel_audit(args.project,targets,pixel_inputs,tex,enums)
    verify_original(args.source,p[5]);verify_staged(args.destination,p[5])
    ordered_ok=q['status']=='SCOPED_NORMALIZED_FIXTURE_EQUAL'
    ok=ordered_ok and pixel_result['status']=='PASS_SCOPED_TOP_MIP_PNG_AND_IMPORTER'
    # Even a complete normalized join is not complete texture payload recovery.
    return dict(status=PASS if ok else PARTIAL,actual_export=True,source_unchanged=True,
                verified_serialized_owners=33,verified_serialized_bytes=TOTAL,verified_additional_chunks=3,
                source_documents=33,source_empty_documents=6,source_entries=196,source_targets=13,
                stream_providers_admitted=0,retained_layout_reproduced=True,
                ordered_detail_candidate_values_equal=ordered_ok,comparison=q,native_comparison=native,
                pixel_and_importer_comparison=pixel_result,
                rejection_diagnostics=diagnostics,public_detail_serialized_version=version,
                serialized_version_projection_admitted=ordered_ok,
                **FLAGS)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('stage','compare'))
    for k in ('source','destination','project','trace','w1','b02','report','detail-schema'):
        parser.add_argument('--'+k,type=Path)
    args=parser.parse_args()
    try:
        q=stage(args) if args.mode=='stage' else compare(args)
    except Exception:
        q=dict(status='INCONCLUSIVE_DETAIL_ORDINARY_EXPORT',phase=args.mode,**FLAGS)
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+'\n')
    print('GT_DETAIL_ORDINARY_EXPORT '+json.dumps(q,sort_keys=True,separators=(',',':')))
    return 0 if q['status'] in (STAGE,PASS) else 2


if __name__=='__main__':
    raise SystemExit(main())
