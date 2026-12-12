"""Opt-in private retention of UBO reflection across the WM02 route lifecycle.
No change to existing shader admission. Same trusted, quiescent runner only.
Never export the sidecar, names, coordinates, layouts or private hashes.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
try:
    from tools.white_mesh_batch import wm02_ubo_layout_boundary as boundary
    from tools.white_mesh_batch import wm02_ubo_semantic_provenance as semantics
    from tools.white_mesh_batch import wm02_ubo_matrix_storage_candidates as matrix_storage
except ModuleNotFoundError:
    # Standalone source-free controls, with the adjacent exact dependency.
    import wm02_ubo_layout_boundary as boundary
    import wm02_ubo_semantic_provenance as semantics
    import wm02_ubo_matrix_storage_candidates as matrix_storage

SIDECAR = 'ubo-boundary-private.json'
LIMIT = 32 * 1024**2
COUNTS = (8, 13, 8, 2)
STAGES = ('vert', 'frag')


def need(ok):
    if not ok:
        raise ValueError('wm02_ubo_boundary_join')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def packed(q):
    return json.dumps(q, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def read(p, limit):
    need(not p.is_symlink() and p.is_file() and 0 < p.stat().st_size <= limit)
    b = p.read_bytes(); need(0 < len(b) <= limit)
    return b


def parse(b):
    return json.loads(b, object_pairs_hook=boundary.unique_json)


def keys(rp):
    need(type(rp['schema']) is int and rp['schema'] == 1 and re.fullmatch(r'[0-9]+-[0-9]+', rp['run_id']))
    need(re.fullmatch(r'[0-9a-f]{64}', rp['sha256']) and len(rp['lanes']) == 4)
    out = set()
    for i, lane in enumerate(rp['lanes']):
        need(lane['ordinal'] == i and len(lane['variants']) == COUNTS[i])
        for v in lane['variants']:
            need(type(v['keywords']) is list); k = tuple(v['keywords'])
            need(all(type(n) is str and re.fullmatch(r'[_A-Za-z][_A-Za-z0-9]*', n) for n in k))
            need(k == tuple(sorted(set(k))) and (i, k) not in out)
            out.add((i, k))
    need(len(out) == 31)
    return out


def reflection_slice(ref, stage):
    need(type(ref) is dict and type(ref.get('types', {})) is dict)
    ep = ref['entryPoints']; need(type(ep) is list and len(ep) == 1 and ep[0]['mode'] == stage)
    q = dict(entryPoints=ep, types=ref.get('types', {}), ubos=ref.get('ubos', []))
    need(type(q['ubos']) is list and len(q['ubos']) <= 256 and len(packed(q)) <= 1024**2)
    # Do not require the narrow layout interpreter to support every other route.
    return q


def reflected(p, stage, reflect):
    raw = read(p, 2*1024**2)
    q = reflection_slice(reflect(p), stage)
    need(read(p, 2*1024**2) == raw)
    return dict(sha256=digest(raw), reflection=q)


def packet(root):
    raw = read(root/'input.json', 64*1024**2); rp = parse(raw)
    need(digest(read(root/'candidate.shader', 32*1024**2)) == rp['sha256'])
    keys(rp)
    return raw, rp


def save(root, raw, rp, records):
    need(packet(root) == (raw, rp))
    need(len(records) == 31 and {(r['pass'], tuple(r['keywords'])) for r in records} == keys(rp))
    body = dict(schema=1, run_id=rp['run_id'], packet_sha256=digest(raw), candidate_sha256=rp['sha256'], rows=records)
    payload = packed(body)
    need(len(payload) <= LIMIT-256)
    data = packed(dict(payload_sha256=digest(payload), payload=body))
    need(len(data) <= LIMIT)
    fd = os.open(root/SIDECAR, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(data)
    need(read(root/SIDECAR, LIMIT) == data)


def selected(root, rp, i, k):
    raw, current = packet(root); need(current == rp and (i, tuple(k)) in keys(rp))
    envelope = parse(read(root/SIDECAR, LIMIT)); body = envelope['payload']
    need(set(envelope) == {'payload_sha256', 'payload'} and digest(packed(body)) == envelope['payload_sha256'])
    need(body['schema'] == 1 and body['run_id'] == rp['run_id'] and body['packet_sha256'] == digest(raw) and body['candidate_sha256'] == rp['sha256'])
    rows = body['rows']; need(len(rows) == 31 and {(r['pass'], tuple(r['keywords'])) for r in rows} == keys(rp))
    row, = (r for r in rows if (r['pass'], tuple(r['keywords'])) == (i, tuple(k)))
    need(set(row['stages']) == set(STAGES))
    for s in STAGES:
        need(set(row['stages'][s]) in ({'named', 'combined'}, {'named', 'combined', 'source_provenance'}))
        for key in ('named', 'combined'):
            item = row['stages'][s][key]
            need(re.fullmatch(r'[0-9a-f]{64}', item['sha256']))
            reflection_slice(item['reflection'], s)
    return row['stages']


def compare_selected(root, rp, i, k, refs):
    need(len(refs) == 2)
    row = selected(root, rp, i, k); results = []
    for s, ref in zip(STAGES, refs, strict=True):
        try:
            q = boundary.audit(s, row[s]['named']['reflection'], row[s]['combined']['reflection'], reflection_slice(ref, s))
            result = dict(stage=s, measurement_complete=True, comparison=q)
            named, combined, actual = row[s]['named']['reflection'], row[s]['combined']['reflection'], reflection_slice(ref,s)
            result['matrix_storage_candidates'] = dict(
                named_to_combined=matrix_storage.census(s,named,combined),
                combined_to_unity=matrix_storage.census(s,combined,actual),
                named_to_unity=matrix_storage.census(s,named,actual))
            if 'source_provenance' in row[s]:
                try:
                    result['semantic_provenance'] = semantics.audit(row[s]['named']['reflection'], row[s]['combined']['reflection'], ref, row[s]['source_provenance'])
                    result['semantic_provenance_complete'] = True
                except (ValueError, KeyError, TypeError, IndexError, RecursionError, OverflowError):
                    result['semantic_provenance_complete'] = False
            results.append(result)
        except (ValueError, KeyError, TypeError, IndexError, RecursionError, OverflowError):
            results.append(dict(stage=s, measurement_complete=False, reason='unsupported_reflection_layout'))
    return dict(stages=results, measurement_complete=all(r['measurement_complete'] for r in results),
                same_run_route_join=True, actual_uniform_values_verified=False,
                black_root_cause_verified=False, white_mesh_repair_verified=False, game_runtime=False, XAPK=False)


def retain(parsed, pairs, orphans, tasks, pt, ot, results, dirs, temp, root, o, run):
    # Called only within the original admitted composition hook, before temp cleanup.
    from tools.white_mesh_batch import wm02_integrated_router as router
    from scripts.t3_spirv_interface_name_drift import read_reflection
    from scripts.gt_original_921_shaderlab import paired_uniform_layouts
    collect(router, read_reflection, parsed, pairs, orphans, tasks, pt, ot, results, dirs, temp, root, o, run, merge=paired_uniform_layouts)


def collect(router, read_reflection, parsed, pairs, orphans, tasks, pt, ot, results, dirs, temp, root, o, run, *, merge=None):
    raw, rp = packet(router.PRIVATE); need(rp['run_id'] == run)
    names, _, _ = router.prior.domains(parsed, pairs, orphans)
    need(len(pt) == len(pairs) == 31 and len(tasks) == len(results) == 70)
    records = []; size = 0; provenance_stages = 0
    for j, (pi, v, f) in enumerate(pt):
        source = pairs[j]; need(source['pass'] == pi)
        def full_key(x):
            return frozenset(names[n] for n in router.prior.route.keyword_key((x['player_bucket'], router.variant_key(x['original_variant_metadata'])), len(names)))
        full = full_key(source['vs']); need(full == full_key(source['fs']))
        lane = rp['lanes'][pi]; fixed = set(lane['fixed_names']); need(fixed <= full)
        k = tuple(sorted(full-fixed)); expected, = (x for x in lane['variants'] if tuple(x['keywords']) == k)
        stages = {}
        merged = merge([results[v], results[f]]) if merge is not None else None
        composed = None
        if merged is not None:
            try:
                hlsl = read(root/'combined'/f'pair-{j:04d}'/'combined.hlsl',16*1024**2).decode('utf-8')
                composed = semantics.composed_catalog(merged,hlsl)
            except (ValueError, KeyError, TypeError, IndexError, RecursionError, OverflowError, OSError):
                pass
        for s, n, old, model, stage in (('vert',v,source['vs'],'0',1), ('frag',f,source['fs'],'4',0)):
            task, result = tasks[n], results[n]
            need(task[:3] == (n,pi,stage) and task[4]['ident'] == old['program_ref'])
            need(task[3] == (pi,stage,old['player_bucket'],old['bucket_ordinal']))
            need(result['number'] == n and result['accepted'] is True and result['named_cb_offsets_exact'] is True)
            named = temp/f'bound-{n:04d}'/'varying-bound.spv'
            combined = root/'combined'/f'pair-{j:04d}'/(s+'.spv')
            need(packed(router.isolated.signature(combined)) == packed(expected['modules'][model]))
            stages[s] = dict(named=reflected(named,s,read_reflection),combined=reflected(combined,s,read_reflection))
            if merge is not None:
                try:
                    need(composed is not None)
                    provenance = dict(named=semantics.catalog(result['source_constant_buffer_layouts'],s),
                                      combined=composed)
                    provenance_stages += 1
                except (ValueError, KeyError, TypeError, IndexError, RecursionError, OverflowError):
                    provenance = None
                stages[s]['source_provenance'] = provenance
        row = {'pass':pi, 'keywords':list(k), 'stages':stages}
        size += len(packed(row)); need(size <= LIMIT-4096)
        records.append(row)
    save(router.PRIVATE, raw, rp, records)
    o.update(wm02_ubo_boundary_retained=True, wm02_ubo_boundary_routes=31, wm02_ubo_boundary_reflections=124)
    if merge is not None:o['wm02_ubo_semantic_provenance_stage_catalogs'] = provenance_stages


def audit_case2(*args, **kwargs):
    from tools.white_mesh_batch import wm02_case2_binding_inventory as inventory
    from tools.white_mesh_batch import wm02_case2_uniform_metadata as metadata
    from tools.white_mesh_batch import wm02_active_scene_bundle_aba as aba
    from tools.white_mesh_batch import wm02_case2_texture_default_census as defaults
    metadata.actual_history(); metadata.revised_history()
    def audit(refs, packet_, rp, parsed, entries, material, i, k):
        q = metadata.audit_selected_with_structure(refs, packet_, rp, parsed, entries, material, i, k)
        q['ubo_layout_boundary'] = compare_selected(aba.ROUTER_PRIVATE, rp, i, k, refs)
        return q
    return inventory.audit(*args, **kwargs, uniform_audit=audit, texture_default_audit=defaults.audit)


class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); shader = b'authored'; (self.root/'candidate.shader').write_bytes(shader)
        self.rp = dict(schema=1,run_id='1-1',sha256=digest(shader),lanes=[dict(ordinal=i,fixed_names=[],variants=[dict(keywords=['K'+str(j)]) for j in range(n)]) for i,n in enumerate(COUNTS)])
        self.raw = packed(self.rp); (self.root/'input.json').write_bytes(self.raw)
        self.records = []
        for i,k in sorted(keys(self.rp)):
            stages = {}
            for s in STAGES:
                ref = self.ref(s); stages[s] = {p:dict(sha256=digest(p.encode()),reflection=ref) for p in ('named','combined')}
            self.records.append({'pass':i,'keywords':list(k),'stages':stages})
    def ref(self,s):
        return dict(entryPoints=[dict(mode=s,name='main')],types={'T':dict(name='PrivateName',members=[dict(name='PrivateMember',type='vec4',offset=0)])},ubos=[dict(name='PrivateBlock',type='T',set=1,binding=0,block_size=16)])
    def seal(self):save(self.root,self.raw,self.rp,self.records)
    def test_success_and_no_private_names(self):
        self.seal(); q=compare_selected(self.root,self.rp,2,('K3',),[self.ref(s) for s in STAGES])
        self.assertTrue(q['measurement_complete']); self.assertNotIn('Private',str(q));self.assertFalse(q['actual_uniform_values_verified'])
    def test_distinct_stage_and_route(self):
        row=next(r for r in self.records if r['pass']==2 and r['keywords']==['K3'])
        row['stages']['frag']['combined']['reflection']=self.ref('frag');row['stages']['frag']['combined']['reflection']['ubos'][0]['binding']=9
        self.seal();q=compare_selected(self.root,self.rp,2,('K3',),[self.ref(s) for s in STAGES])
        self.assertEqual(q['stages'][1]['comparison']['named_to_combined']['counts']['same_coordinate_candidates'],0)
        self.assertEqual(q['stages'][0]['comparison']['named_to_combined']['counts']['same_coordinate_candidates'],1)
    def test_matrix_storage_not_strict_parity(self):
        row=next(r for r in self.records if r['pass']==2 and r['keywords']==['K3'])
        fixture=matrix_storage.Controls().ref
        for phase in ('named','combined'):
            row['stages']['vert'][phase]['reflection']=fixture()
        self.seal();q=compare_selected(self.root,self.rp,2,('K3',),[fixture(lowered=True),self.ref('frag')])
        self.assertTrue(q['measurement_complete'])
        stage=q['stages'][0]
        self.assertFalse(stage['comparison']['combined_to_unity']['layout_multiset_exact'])
        m=stage['matrix_storage_candidates']['combined_to_unity']
        self.assertEqual(m['counts']['within_exact_gt_common_fixture_shape_domain'],1)
        self.assertFalse(m['effective_binding_verified']);self.assertNotIn('Private',str(q))
    def test_wrong_run_or_packet(self):
        self.seal();self.rp['run_id']='2-1';(self.root/'input.json').write_bytes(packed(self.rp))
        with self.assertRaises(ValueError):selected(self.root,self.rp,0,('K0',))
    def test_changed_shader(self):
        self.seal();(self.root/'candidate.shader').write_bytes(b'changed')
        with self.assertRaises(ValueError):selected(self.root,self.rp,0,('K0',))
    def test_duplicate_or_missing_route(self):
        self.records[-1]=self.records[0]
        with self.assertRaises(ValueError):self.seal()
    def test_corrupt_sidecar(self):
        self.seal();p=self.root/SIDECAR;q=parse(p.read_bytes());q['payload']['rows'][0]['pass']=3;p.write_bytes(packed(q))
        with self.assertRaises(ValueError):selected(self.root,self.rp,0,('K0',))
    def test_no_overwrite(self):
        self.seal()
        with self.assertRaises(FileExistsError):self.seal()
    def test_unsupported_layout_not_success(self):
        self.seal();v=self.ref('vert');v['types']['T']['members'][0]['type']='double'
        q=compare_selected(self.root,self.rp,0,('K0',),[v,self.ref('frag')]);self.assertFalse(q['measurement_complete']);self.assertFalse(q['stages'][0]['measurement_complete']);self.assertTrue(q['stages'][1]['measurement_complete'])
    def test_wrong_stage(self):
        self.seal();q=compare_selected(self.root,self.rp,0,('K0',),[self.ref('frag'),self.ref('vert')]);self.assertFalse(q['measurement_complete'])
    def test_empty_reflection(self):
        self.assertEqual(reflection_slice(dict(entryPoints=[dict(mode='vert')]),'vert')['ubos'],[])
    def test_collect_actual_occurrence_join(self):
        from types import SimpleNamespace as N
        names=['K'+str(j) for j in range(13)]; pairs=[];tasks=[];results=[];pt=[]
        source=self.root/'source';source.mkdir(); combined=self.root/'compiled';combined.mkdir()
        for lane in self.rp['lanes']:
            pi=lane['ordinal']
            for variant in lane['variants']:
                j=len(pairs);idx=names.index(variant['keywords'][0]); row={'pass':pi}
                variant['modules']={}
                d=combined/'combined'/f'pair-{j:04d}';d.mkdir(parents=True)
                (d/'combined.hlsl').write_text('cbuffer PrivateBlock {\nfloat4 PrivateMember : packoffset(c0.x);\n};\n')
                stage_numbers=[]
                for s,model,st,label in (('vert','0',1,'vs'),('frag','4',0,'fs')):
                    n=len(tasks);stage_numbers.append(n);ident=(st,idx)
                    row[label]=dict(player_bucket=0,bucket_ordinal=n,program_ref=ident,original_variant_metadata=idx)
                    tasks.append((n,pi,st,(pi,st,0,n),dict(ident=ident),None));results.append(dict(number=n,accepted=True,named_cb_offsets_exact=True,source_constant_buffer_layouts=[dict(name='PrivateBlock',source_slot=2,variant_size_bytes=16,translated_register_span_bytes=16,members=[dict(name='PrivateMember',index=0)],structs=[],original_named_lanes=[{}]*4)]))
                    v=source/f'bound-{n:04d}';v.mkdir();(v/'varying-bound.spv').write_bytes(s.encode()+str(n).encode())
                    (d/(s+'.spv')).write_bytes(s.encode()+str(j).encode());variant['modules'][model]={'sig':digest((d/(s+'.spv')).read_bytes())}
                pairs.append(row);pt.append((pi,*stage_numbers))
        tasks.extend([None]*8);results.extend([None]*8)
        (self.root/'input.json').write_bytes(packed(self.rp))
        router=N(PRIVATE=self.root,prior=N(domains=lambda *x:(names,[],[]),route=N(keyword_key=lambda x,n:[x[1]])),variant_key=lambda x:x,isolated=N(signature=lambda p:{'sig':digest(p.read_bytes())}))
        reflect=lambda p:self.ref(p.read_bytes()[:4].decode())
        args=(router,reflect,{},pairs,[],tasks,pt,[],results,{},source,combined,{},'1-1')
        bad=list(tasks);bad[0]=tuple([0,0,0,*tasks[0][3:]])
        with self.assertRaises(ValueError):collect(*args[:5],bad,*args[6:])
        self.assertFalse((self.root/SIDECAR).exists())
        collect(*args,merge=lambda rs:[r['source_constant_buffer_layouts'] for r in rs]); self.assertEqual(args[-2]['wm02_ubo_boundary_reflections'],124)
        self.assertEqual(args[-2]['wm02_ubo_semantic_provenance_stage_catalogs'],62)
        q=compare_selected(self.root,self.rp,2,('K3',),[self.ref(s) for s in STAGES]);self.assertTrue(q['measurement_complete'])
        self.assertTrue(all(r['semantic_provenance_complete'] for r in q['stages']))
        self.assertTrue(all(r['semantic_provenance']['unity']=={'semantic_exact_name_offset':1} for r in q['stages']))
        self.assertNotIn('Private',str(q))
    def test_symlink(self):
        self.seal();p=self.root/SIDECAR;p.rename(self.root/'other');p.symlink_to('other')
        with self.assertRaises(ValueError):selected(self.root,self.rp,0,('K0',))


if __name__ == '__main__':
    unittest.main()
