"""Source-free admission helper for a future V2 array-to-export handoff.

Caller must independently authenticate source descriptors and bind trace to
its actual exporter instance. This helper does not authenticate originals,
modify assets, build an import contract, or prove GPU pixels.
"""
import copy
import hashlib
import json
import re
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path

SCHEMA = 'GT_PRIVATE_SOURCE_ARRAY_STORAGE_V2'
MAX_BYTES = 128 * 1024**2
KEYS = ('width', 'height', 'depth', 'source_mipmap_count', 'source_format_enum')
ACTUAL = ({'stream': 8, 'inline': 1}, {'stream': 50, 'inline': 2}, {'stream': 69906400, 'inline': 2796256})
PIN = 'a1a40711d308a5a88228d90b02fc8803e806e8e6c9d8dcc6637eaead3f4acee6'


def need(ok, label):
    if not ok:
        raise ValueError(label)


def positive(v, limit):
    return type(v) is int and 0 < v <= limit


def extent(r):
    w, h, d, m, f = (r[k] for k in KEYS)
    need(positive(w, 16384) and positive(h, 16384) and positive(d, 2048) and positive(m, 15) and m <= max(w, h).bit_length() and type(f) is int and f in (100, 101), 'shape')
    n = d * sum(16 * ((max(1, w >> i) + 3) // 4) * ((max(1, h >> i) + 3) // 4) for i in range(m))
    need(n <= MAX_BYTES, 'extent bound')
    return n


def read_report(path):
    raw = path.read_bytes()
    need(len(raw) == 696 and hashlib.sha256(raw).hexdigest() == PIN, 'archive pin')
    def pairs(items):
        d = dict(items)
        need(len(d) == len(items), 'duplicate JSON key')
        return d
    def invalid(_):
        raise ValueError('nonfinite JSON')
    with zipfile.ZipFile(path) as z:
        need(z.namelist() == ['gt-p03-storage-safe.json'] and z.getinfo(z.namelist()[0]).file_size <= 16384 and z.testzip() is None, 'archive structure')
        data = z.read(z.namelist()[0])
    r = json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)
    a, l, b = ACTUAL
    need((r['storage_arrays'], r['storage_layers'], r['storage_payload_bytes']) == ACTUAL, 'storage report')
    need(r['private_stage_arrays'] == sum(a.values()) == 9 and r['private_stage_bytes'] == sum(b.values()) == 72702656, 'stage population')
    c = r['decoder_counts']
    need(c['top_layers'] == sum(l.values()) == 52 and c['mips'] == 52*11 == 572 and c['lower_mips'] == c['mips']-52 == 520, 'mip population')
    need(r['subresources_by_storage'] == {k:v*11 for k,v in l.items()} and c['raw_orientation']+c['vertical_flip'] == c['mips'], 'mip partition')
    need(c['pixels'] == 72701252 and r['format_counts'] == {'100':5,'101':4} and r['source_slice_order'] == {'mip_major_exact':0,'slice_major_exact':9}, 'decode observations')
    need(r['authenticated_owners'] == 82 and r['authenticated_owner_bytes'] == 819595355 and r['selected_stream_providers'] == 3 and r['selected_stream_provider_bytes'] == 1415227312, 'source scope')
    need(all(r[k] is True for k in ('all_source_storage_authenticated','all_source_bc3_mip_decoder_parity','source_top_layer_decoder_parity')), 'source proof')
    need(all(r[k] is False for k in ('export_png_parity_verified_in_this_run','unity_import_verified','device_verified','game','production','XAPK','original_identifiers_published','original_payloads_published')), 'nonclaims')
    return {'report_sha256':hashlib.sha256(data).hexdigest(), 'canonical_sha256':hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':')).encode()).hexdigest(), 'storage_partition_verified':True}


def validate_handoff(stage, manifest, source, trace, meta, *, instance, authenticated_owners, expected=ACTUAL):
    """Return aggregate only; source is caller-authenticated (owner,pathID)->descriptor.

    meta is actual exporter GUID metadata, not guessed GUIDs; caller must
    independently establish the same export instance and verify physical files.
    A synthetic expected partition is accepted only for authored controls.
    """
    need(stage.is_dir() and not any(p.is_symlink() for p in (stage,*stage.parents)), 'stage root')
    need(type(manifest) is dict and manifest.get('schema') == SCHEMA and type(manifest.get('arrays')) is list, 'manifest schema')
    a,l,b = expected
    rows = manifest['arrays']
    need(len(rows) == len(source) == sum(a.values()), 'population')
    need(type(instance) is str and re.fullmatch('[a-fA-F0-9]{32}',instance) and trace.get('schema_version') == 1 and trace.get('export_instance') == instance and type(trace.get('objects')) is list, 'export instance')
    need(type(authenticated_owners) is set and {k[0] for k in source} <= authenticated_owners and (expected != ACTUAL or len(authenticated_owners)==82), 'authenticated owner scope')
    seen=set(); names=set(); targets={}; out_guids=set(); counts=Counter(); layers=Counter(); payloads=Counter()
    for r in rows:
        owner,pid = r['source_owner'],r['source_path_id']
        need(type(owner) is str and re.fullmatch('[A-Za-z0-9_.-]+',owner) and owner not in ('.','..') and positive(pid,2**63-1), 'identity')
        key=(owner,pid)
        need(key in source and key not in seen, 'source join')
        seen.add(key)
        s=source[key]; storage=r['storage']
        need(storage in ('stream','inline') and storage==s['storage'] and all(type(r[k]) is int and type(s[k]) is int and r[k]==s[k] for k in KEYS), 'source descriptor')
        n=extent(r)
        need(type(r['payload_bytes']) is int and r['payload_bytes']==s['byte_length']==n, 'payload extent')
        name=r['relative_payload']; digest=r['sha256']
        need(type(name) is str and re.fullmatch(r'array-[0-9]{2}\.bc3',name) and name not in names and type(digest) is str and re.fullmatch('[a-f0-9]{64}',digest), 'payload identity')
        names.add(name); p=stage/name
        need(p.is_file() and not p.is_symlink() and p.stat().st_size==n, 'payload file')
        with p.open('rb') as f:
            raw=f.read(n+1)
        need(len(raw)==n and hashlib.sha256(raw).hexdigest()==digest and digest==s['sha256'], 'payload digest')
        counts[storage]+=1; layers[storage]+=r['depth']; payloads[storage]+=n
    need(seen==set(source) and (dict(counts),dict(layers),dict(payloads))==expected and sum(payloads.values())<=MAX_BYTES, 'storage totals')
    for r in trace['objects']:
        if r.get('class_id')!=187: continue
        src=r['source']; ptr=r['export']; owner=src['owner'].replace('\\','/').rsplit('/',1)[-1]; pid=src['path_id']
        if owner not in authenticated_owners: continue
        need(positive(pid,2**63-1), 'trace path id')
        key=(owner,pid)
        need(key in seen and key not in targets, 'trace source join')
        guid=ptr['guid']
        need(type(guid) is str and re.fullmatch('[a-fA-F0-9]{32}',guid) and guid!='0'*32 and type(ptr['file_id']) is int and ptr['file_id']==18700000 and type(ptr['type']) is int and ptr['type'] in (2,3), 'typed pointer')
        guid=guid.lower()
        need(guid not in out_guids and guid in meta, 'target alias or missing')
        t=meta[guid]
        need(t.get('extension')=='.png' and t.get('TextureImporter') is True and t.get('textureShape_enum')=='4', 'target importer shape')
        targets[key]=guid; out_guids.add(guid)
    need(set(targets)==seen, 'complete export join')
    return {'arrays':len(seen),'layers':sum(layers.values()),'payload_bytes':sum(payloads.values()),'exact_typed_export_targets':len(targets),'caller_source_and_export_authentication_required':True,'export_pixels_verified':False,'unity_import_verified':False,'device_verified':False}


class Controls(unittest.TestCase):
    def test_authored_join_and_rejections(self):
        with tempfile.TemporaryDirectory() as td:
            stage=Path(td); rows=[]; source={}; trace={'schema_version':1,'export_instance':'f'*32,'objects':[]}; meta={}
            expected=({'stream':1,'inline':1},{'stream':1,'inline':2},{'stream':16,'inline':32})
            for i,storage,depth in [(0,'stream',1),(1,'inline',2)]:
                raw=bytes([i+1])*16*depth; name=f'array-{i:02d}.bc3'; (stage/name).write_bytes(raw)
                desc=dict(width=4,height=4,depth=depth,source_mipmap_count=1,source_format_enum=100,storage=storage,sha256=hashlib.sha256(raw).hexdigest())
                source[('fixture.assets',i+1)]=dict(desc,byte_length=len(raw))
                rows.append(dict(desc,source_owner='fixture.assets',source_path_id=i+1,relative_payload=name,payload_bytes=len(raw)))
                guid=f'{i+1:032x}'; trace['objects'].append(dict(class_id=187,source=dict(owner='fixture.assets',path_id=i+1),export=dict(guid=guid,file_id=18700000,type=3)))
                meta[guid]=dict(extension='.png',TextureImporter=True,textureShape_enum='4')
            m=dict(schema=SCHEMA,arrays=rows)
            def call(mm=m,ss=source,tt=trace,dd=meta,inst='f'*32):return validate_handoff(stage,mm,ss,tt,dd,instance=inst,authenticated_owners={'fixture.assets','empty.assets'},expected=expected)
            self.assertEqual(call()['layers'],3)
            for key,value in [('storage','stream'),('depth',1),('payload_bytes',0),('relative_payload','../escape'),('source_path_id',1),('sha256','0'*64),('source_format_enum',12)]:
                bad=copy.deepcopy(m);bad['arrays'][1][key]=value
                with self.subTest(key=key),self.assertRaises(ValueError):call(mm=bad)
            for key,value in [('file_id',2800000),('guid',trace['objects'][0]['export']['guid'])]:
                bad=copy.deepcopy(trace);bad['objects'][1]['export'][key]=value
                with self.subTest(key=key),self.assertRaises(ValueError):call(tt=bad)
            bad=copy.deepcopy(meta);bad[next(iter(bad))]['textureShape_enum']='1'
            with self.assertRaises(ValueError):call(dd=bad)
            with self.assertRaises(ValueError):call(inst='e'*32)
            bad=copy.deepcopy(trace);bad['objects'].pop()
            with self.assertRaises(ValueError):call(tt=bad)
            bad=copy.deepcopy(trace);bad['objects'].append(dict(class_id=187,source=dict(owner='empty.assets',path_id=1),export=dict(guid='a'*32,file_id=18700000,type=3)))
            with self.assertRaises(ValueError):call(tt=bad)
            (stage/rows[1]['relative_payload']).write_bytes(bytes(32))
            with self.assertRaises(ValueError):call()

if __name__=='__main__':
    import sys
    if len(sys.argv)==2 and sys.argv[1]!='--selftest':print(json.dumps(read_report(Path(sys.argv[1])),sort_keys=True))
    else:unittest.main(argv=[sys.argv[0]],verbosity=2)
