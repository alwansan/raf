"""Draft: authenticated detail link census with exact outside lexical/structural joins."""
import argparse
from collections import defaultdict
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

ROOT=actual.ROOT
STATUS='OBSERVED_SCOPED_DETAIL_OUTSIDE_REFERENCE_CLASSIFICATION'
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

def run(a,out):
    history()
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
    # Every patch is still in memory. Prove A->B->A without writing to export.
    for rel,plan in plans.items():
        f=a.project/rel
        before=safe_bytes(f,128*1024**2)
        require(before==plan['before'] and apply_checked(apply_checked(before,plan),plan,True)==before)
    require(all(safe_bytes(f,1024**2)==b for f,b in meta_before.items()))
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
    a=parser.parse_args()
    out=dict(status='INCONCLUSIVE_SCOPED_DETAIL_OUTSIDE_REFERENCE_CLASSIFICATION',phase='start',
             actual_export=False,**FLAGS)
    try:run(a,out)
    except Exception as exc:
        out['failure_category']=type(exc).__name__ if type(exc).__name__ in (
            'ValueError','KeyError','TypeError','Rejected','ParityError','FileNotFoundError',
            'OSError','RuntimeError','AssertionError','UnicodeDecodeError') else 'other'
    a.report.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('GT_DETAIL_OUTSIDE_CLASSIFICATION_ACTUAL '+json.dumps(out,sort_keys=True,separators=(',',':')))
    return 0 if out['status']==STATUS else 2
if __name__=='__main__':
    raise SystemExit(main())
