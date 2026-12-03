"""Validate only fixed synthetic editor counters. Never publish raw logs."""
import json,sys
from pathlib import Path

PHASES=frozenset(('start','environment','guard','author_pngs','authored_preload_field',
    'baseline_A','exact_type_plan','remove_selected_png','create_native','rebind_native',
    'candidate_B','rollback_A_prime','complete'))
ERRORS=frozenset(('','InvalidOperationException','ArgumentException','IOException',
    'UnityException','NullReferenceException','FileNotFoundException','DecoderFallbackException'))
REQUIRED_TRUE=('private_guard','synthetic_only','unity','public_and_serialized_prototype_agree',
    'preload_field_observed','exact_two_tokens','exact_inverse','selected_native_storage_exact',
    'rollback_attempted','rollback_bytes_exact','selected_native_guid_unique','unselected_png_bytes_exact')
REQUIRED_FALSE=('original_source_read','original_terrain_links_loaded','production_integration','device','XAPK')
COUNTS=('baseline_links','candidate_links','restored_links')

def validate(r,run,exit_ok):
    if type(r) is not dict or r.get('run_id')!=run:
        raise ValueError('receipt_identity')
    q={k:r.get(k) is True for k in REQUIRED_TRUE}
    q.update({k:False for k in REQUIRED_FALSE})
    for k in COUNTS:
        v=r.get(k)
        q[k]=v if type(v) is int and 0<=v<=4 else None
    phase=r.get('phase')
    failure=r.get('failure_category')
    q.update(editor_phase=phase if phase in PHASES else 'unknown',
             editor_failure_category=failure if failure in ERRORS else 'other',
             version_exact=r.get('unity_version')=='2021.3.45f2',
             backend_vulkan=r.get('backend')=='Vulkan',
             original_false_flags_exact=all(r.get(k) is False for k in REQUIRED_FALSE))
    passed=(exit_ok is True and r.get('status')=='OBSERVED_SYNTHETIC_TERRAIN_LINK_ABA'
            and q['editor_phase']=='complete' and q['editor_failure_category']==''
            and q['version_exact'] and q['backend_vulkan'] and q['original_false_flags_exact']
            and all(q[k] for k in REQUIRED_TRUE) and all(q[k]==4 for k in COUNTS))
    q['status']='PASS_SYNTHETIC_TERRAIN_LINK_ABA' if passed else 'INCONCLUSIVE_SYNTHETIC_TERRAIN_LINK_ABA'
    return q

def main():
    root=Path(sys.argv[1]);run=sys.argv[2];exit_ok=sys.argv[3]=='success'
    out={'status':'INCONCLUSIVE_SYNTHETIC_TERRAIN_LINK_ABA','editor_phase':'receipt_unavailable',
         'original_source_read':False,'production_integration':False,'device':False,'XAPK':False}
    try:
        guard=root/'editor-output-private';receipt=root/'receipt.json'
        if not guard.is_file() or guard.is_symlink() or guard.stat().st_size>512 or guard.read_text().strip()!=run:
            raise ValueError('private_guard')
        if not receipt.is_file() or receipt.is_symlink() or not 0<receipt.stat().st_size<=16384:
            raise ValueError('receipt_unavailable')
        out=validate(json.loads(receipt.read_text()),run,exit_ok)
    except Exception:
        pass
    print('GT_TERRAIN_LINK_SYNTHETIC_ACTUAL '+json.dumps(out,sort_keys=True))
    return 0 if out['status']=='PASS_SYNTHETIC_TERRAIN_LINK_ABA' else 2

if __name__=='__main__':
    raise SystemExit(main())
