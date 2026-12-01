#!/usr/bin/env python3
"""Source-free contract controls on SHA-verified B46 provenance functions.
No game input, Unity, Vulkan, asset install or source authentication is simulated
as actual. The source reader, exported Material list and payload decoder are
explicit authored stubs; the selected production functions execute unchanged.
Run from a repository checkout: python controls.py --repo .
Optional --excerpts DIR accepts individually SHA-verified function excerpts.
"""
import argparse, ast, hashlib, math, re, tempfile, unittest
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace as NS

SPECS = {
    'audit.py': ('tools/gt_rank2_b46_provenance/audit.py',
                 'e5123e3b215498fa7acd07b5d87445bafdd15620', {
        'need':'8a82f94bdebe6b810a2d767a14b301784fcc300f',
        'row_source':'c1115459d032871e346d38ac5a7607d2e183b15b',
        'row_pointer':'42979b080b19b21f6e81e3fe5f7b4fea78a4e73a',
        'category':'74e2c3ffada1ca14f6abc80eaf0a4b1a207a4661',
        'prove_slot':'03068e4862ab103d6c8b57525131928193481686',
        'classify':'8262d71d50e2575ade107143e9667562c80d82d4',
        'candidate_probe':'bd72078d7fe59b910d525f44cd1c4abf9a69e33a'}),
    'b05.py': ('scripts/b05_verify_material_texenv_bindings.py',
               '730550c9851e3ce974ee97037c489eba1e7347d5', {
        '_original_pointer':'718bb28222e866bff4059ccd71bd50193dad2e3b',
        '_export_pointer':'40d03b9ef2ff94613574c163729ed5a44eafcbce',
        '_uv_transform':'43f73d6c5104ed5378b378cd699f83affff1a2be',
        'normalize_texenvs':'6d9dee126cd7e2d2a8dcd95eea95514094f27825'}),
}

def functions(root, filename, excerpts=False):
    rel, blob, expected = SPECS[filename]
    path = root / (filename if excerpts else rel)
    raw = path.read_bytes()
    if not excerpts:
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == blob, rel
    s = raw.decode('utf-8'); found = {}
    for node in ast.parse(s).body:
        if isinstance(node, ast.FunctionDef) and node.name in expected:
            assert node.name not in found
            part = ast.get_source_segment(s,node)+'\n'
            assert hashlib.sha1(part.encode()).hexdigest() == expected[node.name], node.name
            found[node.name] = part
    assert set(found) == set(expected)
    return '\n'.join(found.values())

G,H,M='a'*32,'b'*32,'c'*32
P=(2800000,G,2)
OWNER='authored.assets'; TARGET=('authored-texture.assets',7)
MAT=(2100000,M)
UV=(1.0,1.0,0.0,0.0)

def trace(key=TARGET, ex=True, cls=28):
    return dict(source=dict(owner=key[0],path_id=key[1]),export=dict(file_id=P[0],guid=P[1],type=P[2]),exportable=ex,class_id=cls)

def source_slot(name='_Tex',file=1,pid=7,scale=1):
    return (name,dict(m_Texture=dict(m_FileID=file,m_PathID=pid),m_Scale=dict(x=scale,y=1),m_Offset=dict(x=0,y=0)))

class Obj:
    def __init__(self, tree): self.tree=tree
    def read_typetree(self,**kwargs): return self.tree

class Source:
    def __init__(self, entries=None, resolved=TARGET, textures=None):
        self.entries=entries if entries is not None else [source_slot()]
        self.resolved=resolved; self.textures=textures or {}; self.records={}
    def obj(self,key,cls):
        if key==(OWNER,99) and cls=='Material':
            return Obj(dict(m_SavedProperties=dict(m_TexEnvs=self.entries)))
        if cls=='Texture2D' and key in self.textures:return Obj(self.textures[key])
        raise ValueError('authored unavailable owner/object')
    def resolve(self,owner,ptr):
        assert owner==OWNER and ptr==dict(m_FileID=1,m_PathID=7)
        return self.resolved

class Controls(unittest.TestCase):
    def setUp(self):
        self.row=trace();self.materials={MAT:[dict(source=dict(owner=OWNER,path_id=99))]}
        self.doc=(*MAT,[('_Tex',(P,UV))])
    def join(self, src=None, doc=None, mats=None, row=None, ptr=P):
        return env['prove_slot'](src or Source(), self.materials if mats is None else mats,
                                 self.doc if doc is None else doc,0,row or self.row,ptr)
    def test_exact_source_join(self):self.assertTrue(self.join())
    def test_property_rename(self):self.assertFalse(self.join(doc=(*MAT,[('_Other',(P,UV))])))
    def test_wrong_owner_same_pathid(self):self.assertFalse(self.join(src=Source(resolved=('wrong.assets',7))))
    def test_wrong_pathid_same_owner(self):self.assertFalse(self.join(src=Source(resolved=(TARGET[0],8))))
    def test_wrong_typed_export_pointer(self):self.assertFalse(self.join(ptr=(2800000,G,3)))
    def test_uv_drift(self):self.assertFalse(self.join(doc=(*MAT,[('_Tex',(P,(2,1,0,0)))])))
    def test_uv_missing(self):self.assertFalse(self.join(doc=(*MAT,[('_Tex',(P,None))])))
    def test_ambiguous_material(self):self.assertFalse(self.join(mats={MAT:self.materials[MAT]*2}))
    def test_null_source(self):self.assertFalse(self.join(src=Source(entries=[source_slot(file=0,pid=0)])))
    def test_duplicate_original_property(self):
        with self.assertRaises(ValueError):self.join(src=Source(entries=[source_slot(),source_slot()]))
    def test_all_consumers_required(self):
        missing=Counter({('Assets/a.mat',0,0,*P):1,('Assets/b.mat',0,0,*P):1})
        docs={'Assets/a.mat':[self.doc],'Assets/b.mat':[self.doc]}
        env['material_slots']=lambda project,rel:docs[rel]
        classify=env['classify'];by_ptr={P:[self.row]};by_guid={G:[self.row]}
        report,candidates=classify(missing,by_ptr,by_guid,self.materials,None,Source())
        self.assertEqual(report['source_slot_exact_by_class'],{'exportable_texture2d':2})
        self.assertEqual(candidates,[('exportable_texture2d',TARGET,2)])
        docs['Assets/b.mat']=[(*MAT,[('_Other',(P,UV))])]
        report,candidates=classify(missing,by_ptr,by_guid,self.materials,None,Source())
        self.assertEqual(report['source_slot_exact_by_class'],{'exportable_texture2d':1})
        self.assertFalse(candidates)
    def test_ambiguous_target_not_candidate(self):
        missing=Counter({('Assets/a.mat',0,0,*P):1})
        env['material_slots']=lambda project,rel:[self.doc]
        report,candidates=env['classify'](missing,{P:[self.row,trace(key=('other.assets',7))]},
                                         {G:[self.row]},self.materials,None,Source())
        self.assertEqual(report['target_classes'],{'ambiguous_exact_trace':1});self.assertFalse(candidates)
    def test_payload_selection_contract(self):
        # This exercises orchestration only, never source SHA or real BC decoding.
        second=('authored-texture.assets',8); oversized=('authored-texture.assets',9)
        def tree(n):return dict(m_CompleteImageSize=n)
        src=Source(textures={TARGET:tree(16),second:tree(8),oversized:tree(32*1024**2+1)})
        def adapter(tree,obj):
            n=tree['m_CompleteImageSize'];return NS(m_TextureDimension=2,m_ImageCount=1,
                m_Width=n,m_Height=4,m_MipCount=1,m_TextureFormat=12,image_data=b'x'*min(n,16)),None
        calls=[]
        def payload(a,s,k,acquire=False):
            calls.append((k,acquire));return tree(8),None,b'x'*8,'inline'
        env['closure']=NS(source_adapter=adapter,payload=payload,source_mip_observation=lambda t,r:{'status':'OBSERVED_BC_CHAIN'})
        env['mip']=NS(layout=lambda w,h,m,f:[(0,w,h,w)])
        candidates=[('exportable_texture2d',k,1) for k in (TARGET,second,oversized)]
        r=env['candidate_probe'](NS(original=Path('.')),src,candidates)
        self.assertEqual(calls,[(second,False)])
        self.assertEqual(r['eligible_bounded_source_payload_candidates'],2)
        self.assertEqual(r['unavailable_or_unsupported_candidates'],1)
        self.assertEqual(r['authenticated_candidate_payloads'],1) # authored stub only
        # Negative: a failing source decoder must leave candidate unproved.
        env['closure'].source_mip_observation=lambda t,r:{'status':'UNSUPPORTED'}
        calls.clear();r=env['candidate_probe'](NS(original=Path('.')),src,candidates)
        self.assertEqual(calls,[(second,False)])
        self.assertEqual(r['authenticated_candidate_payloads'],0)
        self.assertIsNone(r['first_recoverable_source_class'])
        self.assertTrue(r['candidate_payload_inconclusive'])
    def test_missing_provider_no_acquisition(self):
        src=Source(textures={TARGET:dict(m_CompleteImageSize=16)})
        env['closure']=NS(source_adapter=lambda t,o:(NS(m_TextureDimension=2,m_ImageCount=1,
            m_Width=4,m_Height=4,m_MipCount=1,m_TextureFormat=12,image_data=b'',
            m_StreamData=NS(size=16,offset=0)),'absent.resS'),payload=lambda *a,**kw:self.fail('must not acquire'))
        env['mip']=NS(layout=lambda *a:[(0,4,4,16)])
        env['prestage']=NS(exact_rel=lambda s:'Raft_Data/'+s)
        with tempfile.TemporaryDirectory() as td:
            r=env['candidate_probe'](NS(original=Path(td)),src,[('exportable_texture2d',TARGET,1)])
        self.assertEqual(r['eligible_bounded_source_payload_candidates'],0)
        self.assertEqual(r['authenticated_candidate_payloads'],0)

if __name__=='__main__':
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--repo',type=Path);g.add_argument('--excerpts',type=Path);a=p.parse_args()
    root=a.repo or a.excerpts
    b05env=dict(re=re,math=math,HEX32=re.compile(r'[0-9a-fA-F]{32}\Z'))
    exec(compile(functions(root,'b05.py',bool(a.excerpts)),'verified_b05.py','exec'),b05env)
    env=dict(Counter=Counter,defaultdict=defaultdict,re=re,hashlib=hashlib,b05=NS(**b05env),
             MAX_PAYLOAD=32*1024**2,MAX_PROVIDER=256*1024**2)
    exec(compile(functions(root,'audit.py',bool(a.excerpts)),'verified_audit.py','exec'),env)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    print('GT_B46_SOURCE_JOIN_CONTROLS tests=%d failures=%d errors=%d verified_excerpts=11 source_authenticated=false unity=false' % (result.testsRun,len(result.failures),len(result.errors)))
    raise SystemExit(0 if result.wasSuccessful() else 2)
