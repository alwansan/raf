"""Independent safe-archive reconciliation; no original assets or GPU execution."""
import copy
import hashlib
import json
import sys
import zipfile
from pathlib import Path

PINS = {
    16637464335: (2201, 'fb309ef0726846744c0502e2884551c78ff7055cec48480f9b1641ce06e89506'),
    16638918254: (3064, '6c687b54411a1e7fd77c7d88ca4477a6d3ec7f38d45dd3539805a762ed17e53a'),
    16640275266: (2902, 'fc455c7a39acc25d6ea796c03cefa99505ebe99a298c5043aa5a0f3e777a042b'),
    16640615721: (3160, '9ce20712216c34ad1efcc4bd06b27aca5668499f14189f2ed0b8ca9cba6da88b'),
    16641120834: (3579, '15236f96647d864ec33cf40c1a930db32357921cae36df2b10b1085abc0d1ac5'),
}
def need(ok, label):
    if not ok:
        raise ValueError(label)

def pairs(rows):
    d = dict(rows)
    need(len(d) == len(rows), 'duplicate JSON key')
    return d

def bad_constant(s):
    raise ValueError('nonfinite JSON')

def read_archive(folder, aid):
    p = folder / f'github-actions-artifact-{aid}.zip'
    b = p.read_bytes()
    need((len(b), hashlib.sha256(b).hexdigest()) == PINS[aid], 'archive pin')
    with zipfile.ZipFile(p) as z:
        info = z.infolist()
        need(len(info) == (3 if aid == 16637464335 else 4), 'archive count')
        need(len({i.filename for i in info}) == len(info), 'duplicate member')
        need(all(i.filename == Path(i.filename).name and i.filename.endswith('.json') and 0 < i.file_size <= 16384 for i in info), 'member shape')
        need(z.testzip() is None, 'CRC')
        return {i.filename: z.read(i) for i in info}

def load(b):
    return json.loads(b, object_pairs_hook=pairs, parse_constant=bad_constant)

def validate(r, g, e, q):
    # Older reports must be exactly replayed, not conflated with the new arm.
    p = dict(q)
    d = p.pop('zero_source_structural_arm')
    need(p.pop('populated_only_prior_exact') is True, 'prior replay')
    p['status'] = g['status']
    need(p == g, 'populated projection')
    h = dict(e)
    old = h.pop('zero_source_structural_arm')
    need(h.pop('populated_only_prior_exact') is True, 'old replay')
    h['status'] = g['status']
    need(h == g, 'old projection')
    need(old['safe_reason'] == 'zero_native_inline' and old['remaining_failed_slots'] == 20 and old['source_pixel_bytes'] == 0, 'old blocker')
    need(r['pixel_modes'] == {'exact': 230, 'rgb_and_alpha': 53} and r['dual_decoder_counts'] == {'exact': 283}, 'Texture2D parity')
    need(r['format_usage_importer_pixel_groups'] == {'10|0|0|exact|dual_exact':172,'12|0|0|exact|dual_exact':55,'12|3|1|rgb_and_alpha|dual_exact':53,'12|6|0|exact|dual_exact':3}, 'pixel groups')
    need(r['original_other_class_slots'] == 4 and r['other_class_target_states'] == {'187|.png|4|canonical_class_fileid|reference_target_not_verified_texture':4}, 'old class partition')
    need((q['baseline_bad_targets'],q['baseline_bad_slots'],q['resolved_targets'],q['resolved_slots'],d['structurally_resolved_slots'],d['remaining_failed_targets'],d['remaining_failed_slots']) == (5,24,4,4,20,0,0), 'target partition')
    need((d['source_width'],d['source_height'],d['source_logical_layers'],d['source_declared_mips'],d['source_format_enum']) == (1024,1024,2,11,100), 'BC3 layout')
    extent = 2 * sum(16 * ((max(1, 1024 >> i)+3)//4)**2 for i in range(11))
    need(extent == 2796256 and all(d[k] == extent for k in ('source_expected_if_populated_bytes','native_declared_size','native_inline_length','typetree_declared_size','source_pixel_bytes')), 'inline extent')
    need(d['typetree_inline_fields'] == {'image data': {'kind':'bytes','length':extent}} and d['source_stream_bytes'] == d['native_stream_bytes'] == 0, 'inline field')
    need(d['storage_class'] == 'complete_inline_vector' and d['admission'] == 'source_proven_complete_inline_pixels' and d['native_empty_verified'] is False, 'inline classification')
    need(all(d[k] is True for k in ('complete_typetree_read','inline_vector_agreement','geometry_verified','source_pixel_equivalence_verified','structural_meta_edited','existing_png_unchanged','all_non_meta_files_exact','material_pointers_unchanged','b46_structural_pass')), 'inline gates')
    need(d['source_layers_with_pixel_proof'] == 2 and d['source_consumer_shape'] == old['source_consumer_shape'] == {'distinct_materials':20,'distinct_source_shaders':1,'materials_with_source_shader':20,'materials_with_unresolved_shader':0}, 'layer and consumer scope')
    f = d['full_guard_summary']
    need(d['b46_after'] == 'pass' and f['export_texture_guid_target_integrity_verified'] is True and f['resolved_local_texture_refs'] == 2121 and f['builtin_unverified_refs'] == 9 and f['texture_slots'] == 4263 and f['texture_slots'] == f['resolved_local_texture_refs'] + f['null_slots'] + f['builtin_unverified_refs'] + f['local_embedded_texture_refs'], 'guard partition')
    need(q['exact_full_rollback'] is True and q['source_images_unchanged'] is True and q['edited_meta_files'] == 4, 'transaction rollback')
    need(all(q[k] is False for k in ('game','device','production','unity_executed','white_mesh_repair_verified','XAPK','guard_relaxed','asset_install_performed')) and d['runtime_initialization_verified'] is False and all(f[k] is False for k in ('ready_for_build','device_render_verified','source_export_equivalence_verified','texture_pixel_color_verified')), 'nonclaims')
    return extent

def main(folder):
    a = {i:read_archive(folder,i) for i in PINS}
    base = a[16637464335]
    need(all(all(a[i].get(k)==v for k,v in base.items()) for i in PINS if i != 16637464335), 'common member bytes')
    r,g,e,q = [load(a[i][n]) for i,n in [(16638918254,'gt-b46-residual-safe.json'),(16640275266,'gt-b46-array-grid-safe.json'),(16640615721,'gt-b46-empty-array-safe.json'),(16641120834,'gt-b46-inline-storage-safe.json')]]
    for files in a.values():
        for b in files.values(): load(b)
    extent = validate(r,g,e,q)
    d = q['zero_source_structural_arm']
    for key,bad in [('native_inline_length',extent-1),('source_stream_bytes',1),('remaining_failed_slots',1),('native_empty_verified',True),('source_layers_with_pixel_proof',1),('runtime_initialization_verified',True)]:
        t=copy.deepcopy(q);t['zero_source_structural_arm'][key]=bad
        try: validate(r,g,e,t)
        except ValueError: pass
        else: raise ValueError('negative accepted: '+key)
    t=copy.deepcopy(q);t['zero_source_structural_arm']['full_guard_summary']['ready_for_build']=True
    try: validate(r,g,e,t)
    except ValueError: pass
    else: raise ValueError('negative accepted: ready_for_build')
    print(json.dumps({'archives':5,'common_members_per_archive':3,'common_byte_matches':12,'archive_json_members':sum(map(len,a.values())),'negative_controls':7,'inline_extent':extent,'new_report_bytes':len(a[16641120834]['gt-b46-inline-storage-safe.json']),'new_report_sha256':hashlib.sha256(a[16641120834]['gt-b46-inline-storage-safe.json']).hexdigest(),'new_canonical_sha256':hashlib.sha256(json.dumps(q,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'status':'PASS'},sort_keys=True))

if __name__ == '__main__':
    main(Path(sys.argv[1]))
