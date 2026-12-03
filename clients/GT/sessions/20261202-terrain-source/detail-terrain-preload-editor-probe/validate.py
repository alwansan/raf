"""Bounded aggregate-only Unity editor preload diagnosis."""
import json,sys
from pathlib import Path

PHASES=set(('start','environment','guard','author','baseline_properties','baseline_yaml',
 'author_exact_preload_only_change','import_probe','reserialize_probe','restore','complete'))
ERRORS=set(('','InvalidOperationException','ArgumentException','IOException','UnityException',
 'NullReferenceException','FileNotFoundException','DecoderFallbackException'))
KINDS=set(('unobserved','absent','not_array','array_size_unproven','empty_editable_array',
 'empty_readonly_array','object_reference_editable_array','object_reference_readonly_array','other_element_array'))
FIELDS=set(('unobserved','database_unavailable','shape_unproven','missing','empty','canonical'))
ROUTES=set(('unobserved','baseline_database_unavailable','baseline_preload_shape_unproven',
 'preload_order_not_retained','preload_dependency_not_observed','persisted_order_and_direct_dependency'))
TRUE=('private_guard','synthetic_only','unity','sentinel_absent_before','sentinel_absent_restored',
 'rollback_bytes_exact','all_three_texture_bytes_exact','terrain_identity_exact','texture_identities_exact')
FALSE=('original_source_read','original_terrain_links_loaded','production_integration','device','XAPK')
FLAGS=TRUE+('sentinel_present_after_import','sentinel_present_after_reserialize','probe_inserted_field',
 'probe_replaced_field','probe_exact_outside_bytes','direct_injected_order_equal','reserialized_order_equal',
 'rollback_attempted')
STRINGS={'database_property':{'unobserved','absent','present'},
 'prototype_property':KINDS,'preload_property':KINDS,'preload_relative_property':KINDS,
 'injected_property':KINDS,'authored_yaml_field':FIELDS,'reserialized_yaml_field':FIELDS,'route':ROUTES}
COUNTS=('authored_preload_rows','reserialized_preload_rows','public_before','public_after','public_restored')

def enum(v,allowed):
    return v if type(v) is str and v in allowed else 'unknown'

def validate(r,run,exit_ok):
    if type(r) is not dict or r.get('run_id')!=run:
        raise ValueError('receipt_identity')
    q={k:r.get(k) is True for k in FLAGS}
    q.update({k:False for k in FALSE})
    q.update({k:enum(r.get(k),v) for k,v in STRINGS.items()})
    q.update({k:r[k] if type(r.get(k)) is int and -1<=r[k]<=4096 else None for k in COUNTS})
    q.update(editor_phase=enum(r.get('phase'),PHASES),editor_failure_category=enum(r.get('failure_category'),ERRORS),
        version_exact=r.get('unity_version')=='2021.3.45f2',backend_vulkan=r.get('backend')=='Vulkan',
        original_false_flags_exact=all(r.get(k) is False for k in FALSE))
    base=(exit_ok is True and r.get('status')=='OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC'
      and q['editor_phase']=='complete' and q['editor_failure_category']=='' and q['version_exact']
      and q['backend_vulkan'] and q['original_false_flags_exact'] and all(q[k] for k in TRUE)
      and all(type(r.get(k)) is bool for k in FLAGS) and q['public_before']==q['public_restored']==2
      and all(q[k]!='unknown' for k in STRINGS) and all(q[k] is not None for k in COUNTS))
    route=q['route'];f=q['authored_yaml_field'];g=q['reserialized_yaml_field']
    count_ok=lambda shape,n: (1<=n<=4096 if shape=='canonical' else n==0 if shape=='empty' else n==-1) if type(n) is int else False
    base=base and count_ok(f,q['authored_preload_rows']) and count_ok(g,q['reserialized_preload_rows'])
    if route in ('baseline_database_unavailable','baseline_preload_shape_unproven'):
        correct=(f==('database_unavailable' if route=='baseline_database_unavailable' else 'shape_unproven')
          and g=='unobserved' and q['public_after']==0
          and not any(q[k] for k in FLAGS if k not in TRUE))
    else:
        admitted=f in ('missing','empty','canonical')
        attempted=(admitted and q['probe_inserted_field']==(f=='missing')
          and q['probe_replaced_field']==(f!='missing') and q['probe_exact_outside_bytes']
          and q['rollback_attempted'] and q['public_after']==2 and g not in ('unobserved','unknown'))
        order=q['reserialized_order_equal']
        deps=q['sentinel_present_after_import'] and q['sentinel_present_after_reserialize']
        expected='preload_order_not_retained' if not order else 'preload_dependency_not_observed' if not deps else 'persisted_order_and_direct_dependency'
        correct=(attempted and route==expected and (not order or (g=='canonical' and q['reserialized_preload_rows']==2))
          and (not q['direct_injected_order_equal'] or q['injected_property'] in
               ('object_reference_editable_array','object_reference_readonly_array')))
    complete=base and correct
    q['status']='OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC' if complete else 'INCONCLUSIVE_SYNTHETIC_PRELOAD_DIAGNOSTIC'
    q['editor_preload_persistence_supported']=bool(complete and route=='persisted_order_and_direct_dependency')
    q['actual_terrain_native_link_ABA_proven']=False
    q['runtime_preload_semantics_proven']=False
    return q

def main():
    root=Path(sys.argv[1]);run=sys.argv[2];exit_ok=sys.argv[3]=='success'
    out={'status':'INCONCLUSIVE_SYNTHETIC_PRELOAD_DIAGNOSTIC','editor_phase':'receipt_unavailable',
      'editor_preload_persistence_supported':False,'actual_terrain_native_link_ABA_proven':False,
      'runtime_preload_semantics_proven':False,'original_source_read':False,'production_integration':False,'device':False,'XAPK':False}
    try:
        guard=root/'editor-output-private';p=root/'receipt.json'
        if not guard.is_file() or guard.is_symlink() or guard.stat().st_size>512 or guard.read_text().strip()!=run:
            raise ValueError('private_guard')
        if not p.is_file() or p.is_symlink() or not 0<p.stat().st_size<=16384:
            raise ValueError('receipt_unavailable')
        out=validate(json.loads(p.read_text()),run,exit_ok)
    except Exception:
        pass
    print('GT_TERRAIN_PRELOAD_EDITOR_PROBE '+json.dumps(out,sort_keys=True))
    return 0 if out['status']=='OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC' else 2

if __name__=='__main__':
    raise SystemExit(main())
