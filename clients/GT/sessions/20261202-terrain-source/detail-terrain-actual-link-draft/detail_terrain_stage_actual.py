"""Draft actual stage adapter for disposable terrain/native texture integration.
Retains exact source admission and same-instance CPU proof; no original files
are edited. The private bundle is withheld from Unity Assets.
"""
import argparse
from collections import defaultdict
import contextlib
import os
import json
from pathlib import Path
import detail_actual_adapter as actual
import detail_pixel_parity as pixel
from detail_export_identity import join,output_kind
from detail_ordered_comparator import documents,require
from detail_yaml_adapter import helper,strict_meta,safe_bytes
from detail_pointer_transaction import plan_cohort,apply_checked
from detail_consumer_inventory import inventory
from detail_outside_census_join import classify_cohort
from detail_preload_order import compare_cohort, FIELD, MAX_ENTRIES
from detail_mip_actual import capture_chains,history as mip_history
import terrain_stage_contract as stage_contract

ROOT=actual.ROOT
STATUS='PREPARED_AUTHENTICATED_PRIVATE_TERRAIN_LINK_BUNDLE'
FLAGS=dict(production_integration=False,device=False,unity=False,XAPK=False,
           original_terrain_texture_links_loaded=False,full_dependency_closure_proven=False,
           external_provider_identity_independently_proven=False,
           all_mip_export_parity_verified=False,original_identifiers_published=False)

def history():
    p=actual.dep.c.pinned_json(ROOT/'terrain-detail-lower-mip-unity-actual-46990989958.json',
                              '13ffd817527131551895aacd2ca380bb2a4750c4')
    q=p['observed']
    require(p['run']==46990989958 and p['conclusion']=='success'
            and q['saved_native_chains_verified']==q['png_gpu_rollbacks_verified']==6
            and q['lower_texels_compared']==81918 and q['lower_levels_compared']==45
            and q['lower_levels_different']==44 and q['lower_texels_different']==39872
            and q['native_oracle_mismatch_channels']==0 and q['original_terrain_texture_links_loaded'] is False)
    f=actual.dep.c.pinned_json(ROOT/'terrain-detail-native-link-fixture-actual-46992315146.json',
                              '26defe2da886ed92708160fa3c6cf064d00474db')
    require(f['run']==46992315146 and f['conclusion']=='success' and f['controls_passed']==30
            and f['original_source_read'] is False and f['unity'] is False)

def preload_history():
    r=actual.dep.c.pinned_json(ROOT/'terrain-detail-preload-public-schema-actual-47001131708.json',
                              'e00d7800c0cfc9e8dc1149ca4c569d4ea8823844')
    q=r['observed'];part=r['partition']
    pointer_type='pointer:AssetRipper.SourceGenerated.Classes.ClassID_28.ITexture2D'
    require(r['run']==47001131708 and r['conclusion']=='success' and r['controls_passed']==21
            and r['original_source_read'] is False and q['version']=='2021.3.45f2'
            and q['native_class']==156 and q['editor_element_version']==q['release_element_version']==1
            and q['editor']==q['release']=={'$':pointer_type}
            and part['public_list']=='m_DetailDatabase.'+FIELD
            and part['shared_single_texture_pointer_candidate'] is True
            and part['original_outside_field_identity_proven'] is False)
    prior=actual.dep.c.pinned_json(ROOT/'terrain-detail-outside-actual-46999651403.json',
                                  '44477ffd4930a3ce5ddddecc4c3c0dce69598d07')
    x=prior['observed'];c=x['outside_classification']
    require(prior['run']==46999651403 and prior['conclusion']=='success'
            and c['selected_lexical_offsets_rejoined']==c['outside_lexical_offsets_rejoined']==145
            and c['outside_categories']['detail_database_other_field']==145
            and c['same_document_target_pairs']==145 and c['documents_with_equal_nonempty_target_multisets']==27
            and x['patch_applied_to_disk'] is False)


def read_original_preload(destination,p,expected,textures):
    # Same already authenticated 32 terrain owners; only the fixed list field.
    # No additional source owners, stream data, guessed pointer or name joins.
    import UnityPy
    counts,rows,catalog=p[:3]
    result={};total=0
    with open(os.devnull,'w') as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        for owner in rows:
            env=UnityPy.load(str(destination/'Raft_Data'/owner))
            require(env.file.unity_version==actual.detail.VERSION
                    and isinstance(env.file.objects,dict) and len(env.file.objects)<=actual.dep.scene.MAX_OBJECTS)
            seen=0
            for ident,obj in env.file.objects.items():
                kind=actual.dep.scene.kind(obj)
                if kind[0]!=actual.dep.TARGET[0] and kind[1]!=actual.dep.TARGET[1]:continue
                require(actual.dep.prior.native_id(obj,ident,actual.dep.TARGET))
                key=(owner,ident)
                require(key in expected and key not in result)
                data=obj.read_typetree(check_read=True)
                db=data['m_DetailDatabase']
                require(isinstance(db,dict) and FIELD in db)
                values=db[FIELD]
                require(type(values) in (list,tuple) and len(values)<=4096)
                items=[]
                for raw in values:
                    state,target=actual.detail.pointer_observation(
                        {'value':raw},'value',
                        lambda x,k:actual.dep.prior.pointer(env,owner,x,k,catalog),catalog,owner)
                    require(state in actual.detail.CANDIDATES and target in textures)
                    items.append(target)
                result[key]=tuple(items)
                total+=len(items);require(total<=MAX_ENTRIES)
                seen+=1
            require(seen==counts[owner])
            del env
    require(set(result)==set(expected))
    return result


def admitted_history():
    r=actual.dep.c.pinned_json(ROOT/'terrain-detail-binary-link-probe-actual-47008187157.json',
                              'e01169bdc72414bc3ad7de2f49092da1a3b8b4a4')
    q=r['observed'];require(r['run']==47008187157 and r['conclusion']=='success'
        and q['public_link_aba_proven'] is True and q['binary_ordered_links_proven'] is True
        and q['direct_native_links']==1 and q['public_setter_used'] is True
        and q['guid_encoding_calibrated']=='swap_nibbles'
        and [x['prototype_external_types'] for x in q['binary_observations']]==[[3,3],[2,3],[3,3]]
        and all(x['preload_state']=='empty' for x in q['binary_observations'])
        and q['original_source_read'] is False)
    r=actual.dep.c.pinned_json(ROOT/'terrain-detail-preload-order-actual-47002579292.json',
                              'b3ff445adad3587f60961ad97e93bd603ec1c620')
    q=r['observed']['preload'];require(r['run']==47002579292 and r['conclusion']=='success'
        and q['terrain_documents']==33 and q['ordered_preload_rows']==196
        and q['exact_type_tokens']==290 and q['byte_exact_inverse'] is True
        and q['patch_applied_to_disk'] is False)

def run(a,out):
    history();preload_history();mip_history();admitted_history()
    retained=actual.dep.c.pinned_json(ROOT/'terrain-detail-native-link-inventory-actual-46995355565.json',
                                      '2e2a516de4c523f6f828d4f0c5b29628e0a884ca')
    require(retained['run']==46995355565 and retained['conclusion']=='success'
            and retained['observed']['planned']['selected_detail_links']==145
            and retained['observed']['inventory']['other_pointer_candidates']==145
            and retained['observed']['patch_applied_to_disk'] is False)
    out['phase']='source_authentication'
    p=actual.plan();actual.verify_original(a.source,p[5]);actual.verify_staged(a.destination,p[5])
    require(actual.version_contract(a.detail_schema)==2)
    enums=pixel.enum_contract(json.loads(safe_bytes(a.detail_schema,128*1024)))
    out['phase']='exact_source_and_trace'
    docs,targets,records,pixels=actual.rehydrate(a.destination,a.source,p)
    original,n=documents(docs)
    require(len(original)==33 and n==196 and len(targets)==13)
    tr,w1,b02=[helper.read_trace(x) for x in (a.trace,a.w1,a.b02)]
    terrain,textures=join(tr,w1,b02,set(original),set(targets),helper)
    require(set(terrain)==set(original) and set(textures)==set(targets)==set(records)==set(pixels))
    selected={key for key,r in records.items() if r[2]['m_MipCount']>1}
    require(len(selected)==6 and sum(records[k][2]['m_MipCount']-1 for k in selected)==45)
    require(all(pixels[k]['format']==12 and pixel.route(pixels[k],enums)=='raw_rgba'
                and pixels[k]['color']==enums['srgb'] for k in selected))
    out['phase']='exact_export_member_admission'
    meta_owners={};meta_before={}
    for key,ptr in textures.items():
        require(output_kind(a.project,ptr,helper,strict_meta)=='png_texture_importer')
        if key in selected:
            f=helper.file_for_guid(a.project,ptr[0],{'.png'})
            m=f.with_name(f.name+'.meta')
            meta_owners[m.relative_to(a.project).as_posix()]=ptr[0]
            meta_before[m]=safe_bytes(m,1024**2)
    require(len(meta_owners)==6)
    files={};members=defaultdict(set)
    for key,ptr in terrain.items():
        f=helper.file_for_guid(a.project,ptr[0],{'.asset'})
        require(strict_meta(f).get('guid')==ptr[0])
        helper.doc_body(f,156,ptr[1],'TerrainData')
        members[f].add(key)
        m=f.with_name(f.name+'.meta')
        if m not in meta_before:meta_before[m]=safe_bytes(m,1024**2)
    for f,keys in members.items():
        files[f.relative_to(a.project).as_posix()]=(safe_bytes(f,128*1024**2),keys)
    out.update(actual_export=True,source_and_member_admission_completed=True,phase='exact_type_token_plan')
    out['planner_diagnostics']={}
    plans,converted,q=plan_cohort(files,docs,terrain,textures,selected,version=2,diagnostic=out['planner_diagnostics'])
    require(q['terrain_documents']==33 and q['ordered_entries']==196 and q['selected_native_targets']==6)
    require(q['selected_detail_links']==sum(targets[k][0] for k in selected))
    require(all(converted[k]==(textures[k][0],textures[k][1],2) for k in selected))
    out['planned']=q
    out['phase']='bounded_export_consumer_inventory'
    selected_ptrs={textures[k][0]:textures[k][1:] for k in selected}
    scan=inventory(a.project,selected_ptrs,meta_owners,plans)
    out['inventory']=scan
    require(scan['selected_meta_owners_exact'] and scan['detail_offsets_rejoined']==q['selected_detail_links'])
    require(scan['structurally_planned_detail_links']==q['selected_detail_links'])
    out['phase']='outside_exact_offset_classification'
    require(q['selected_detail_links']==145 and q['unchanged_detail_links']==51
            and q['outside_selected_reference_count_in_class156']==145)
    outside=classify_cohort(plans,selected_ptrs,scan,q)
    require(outside['terrain_documents']==33 and outside['outside_lexical_offsets_rejoined']==145
            and outside['selected_lexical_offsets_rejoined']==145)
    out['outside_classification']=outside
    out['phase']='original_preload_list_read'
    source_preload=read_original_preload(a.destination,p,original,textures)
    out['source_preload_documents']=len(source_preload)
    out['source_preload_rows']=sum(map(len,source_preload.values()))
    out['phase']='ordered_preload_and_dual_token_plan'
    dual,preload=compare_cohort(files,plans,source_preload,original,terrain,textures,selected)
    require(preload['terrain_documents']==33 and preload['selected_preload_links']==145
            and preload['selected_prototype_links']==145 and preload['exact_type_tokens']==290)
    out['preload']=preload
    for rel,plan in dual.items():
        before=safe_bytes(a.project/rel,128*1024**2)
        require(before==plan['before'] and apply_checked(apply_checked(before,plan),plan,True)==before)
    # Every patch is still in memory. Prove A->B->A without writing to export.
    for rel,plan in plans.items():
        f=a.project/rel
        before=safe_bytes(f,128*1024**2)
        require(before==plan['before'] and apply_checked(apply_checked(before,plan),plan,True)==before)
    require(all(safe_bytes(f,1024**2)==b for f,b in meta_before.items()))
    actual.verify_staged(a.destination,p[5]);actual.verify_original(a.source,p[5])
    # New source/export instance admission for all 13 staged PNGs, including
    # the seven unselected consumers. The original exporter is read-only.
    out['phase']='private_stage_texture_admission'
    texture_bytes={};protected={}
    def retain(path,limit):
        require(path.resolve().is_relative_to(a.project.resolve()))
        raw=safe_bytes(path,limit)
        rel=path.relative_to(a.project).as_posix()
        require(rel not in protected);protected[rel]=stage_contract.digest(raw)
        return raw
    for key,ptr in textures.items():
        f=helper.file_for_guid(a.project,ptr[0],{'.png'})
        meta=strict_meta(f)
        require(meta['guid']==ptr[0] and all(x=='equal' for x in pixel.importer_states(pixels[key],meta,enums).values()))
        _,expected=pixel.expected_image(pixels[key],enums)
        require(pixel.compare_images(expected,pixel.read_png(f))[0]=='rgba8_equal')
        texture_bytes[key]=(retain(f,128*1024**2),retain(f.with_name(f.name+'.meta'),1024**2))
    out['phase']='private_stage_exact_source_chains'
    raw_chains=capture_chains(a,p,records,pixels,selected,enums)
    chains={}
    for k,(raw,sampler) in raw_chains.items():
        s=pixels[k]
        chains[k]=(raw,sampler,s['width'],s['height'],s['mip_count'],s['format'],True)
    out['phase']='private_stage_exact_terrain_files'
    for rel,plan in dual.items():
        f=a.project/rel
        require(retain(f,128*1024**2)==plan['before'])
        plan['terrain_meta']=retain(f.with_name(f.name+'.meta'),1024**2)
    require(len(protected)==92)
    out['phase']='private_bundle'
    out['private_stage']=stage_contract.stage(a.private,a.run_id,files,dual,original,source_preload,
                                           terrain,textures,selected,texture_bytes,chains)
    # Private protected map is never published; future independent verifier
    # must rehash the same ordinary export after the editor transaction.
    require(not (a.private/'protected.json').exists())
    (a.private/'protected.json').write_text(json.dumps(protected,sort_keys=True)+'\n')
    require(all(stage_contract.digest(safe_bytes(a.project/rel,128*1024**2))==sha
                for rel,sha in protected.items()))
    actual.verify_staged(a.destination,p[5]);actual.verify_original(a.source,p[5])
    out.update(status=STATUS,phase='complete',actual_export=True,source_unchanged=True,
               original_export_files_unchanged=True,exact_plan_and_inverse_observed=True,
               physical_export_files_checked=len(plans),protected_meta_files_checked=len(meta_before),
               verified_serialized_owners=33,verified_serialized_bytes=344782252,
               verified_additional_chunks=3,stream_providers_admitted=0,
               selected_source_lower_levels=45,selected_source_chains=6,
               full_exported_reference_closure_proven=False,patch_applied_to_disk=False)

def main():
    parser=argparse.ArgumentParser()
    for k in ('source','destination','project','trace','w1','b02','detail-schema','report'):
        parser.add_argument('--'+k,required=True,type=Path)
    parser.add_argument('--private',required=True,type=Path)
    parser.add_argument('--run-id',required=True)
    a=parser.parse_args()
    out=dict(status='INCONCLUSIVE_AUTHENTICATED_PRIVATE_TERRAIN_LINK_BUNDLE',phase='start',
             actual_export=False,**FLAGS)
    try:run(a,out)
    except Exception as exc:
        out['failure_category']=type(exc).__name__ if type(exc).__name__ in (
            'ValueError','KeyError','TypeError','Rejected','ParityError','FileNotFoundError',
            'OSError','RuntimeError','AssertionError','UnicodeDecodeError') else 'other'
    a.report.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('GT_TERRAIN_LINK_PRIVATE_STAGE '+json.dumps(out,sort_keys=True,separators=(',',':')))
    return 0 if out['status']==STATUS else 2
if __name__=='__main__':
    raise SystemExit(main())
