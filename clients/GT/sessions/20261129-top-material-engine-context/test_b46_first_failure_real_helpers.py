#!/usr/bin/env python3
"""Authored-only differential test of B46 observation with exact descriptor helpers.
Use --repo on the checkout containing the saved patch (no repository imports).
Alternatively --excerpts reads eight separately verified code excerpts.
No asset acquisition, original file reads, or BC decoding is permitted.
"""
import argparse
import ast
from collections import Counter
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
from types import SimpleNamespace as NS
import unittest

AUDIT = 'tools/gt_rank2_b46_provenance/audit.py'
PATCH = 'clients/GT/sessions/20261129-top-material-engine-context/b46-first-failure-observation.patch'
SPECS = {
    'audit': (AUDIT, 'e5123e3b215498fa7acd07b5d87445bafdd15620', ['MAX_PAYLOAD','MAX_PROVIDER','need','candidate_probe']),
    'adapter': ('tools/gt_distinct_rank_texture_closure/audit.py','7e9489d723ebf12966ee22f0a4580551498efb90',['source_adapter']),
    'prestage': ('tools/gt_top_resource_closure/prestage.py','56961dbb6cc07a02e012ec5f4e05c6a169f674b1',['need','stream_name','exact_rel']),
    'mip': ('tools/gt_top_engine_cohort_payload/mip_census.py','3f7294e303457685a84050ffffcd7b2a2a9d64bc',['MAX_CAPTURE','FORMATS','CensusError','need','layout']),
    'pixels': ('scripts/gt_particle108_source_pixel_parity.py','7cc1c8069cb76038ea40c7222719fcb2f8bc9537',['MAX_PAYLOAD']),
    'active': ('tools/gt_active_dummy_graphs/audit.py','c6e15c24504d1f961f2764f4161f52fa46e8e2da',['need']),
    'prior': ('tools/gt_top_resource_closure/probe.py','7c6930b6cfd6560f89def401652edd1d6a33ae33',['Blocked']),
}
EXCERPTS = {
    'audit':'461783db730f07b617e0c29766a7e252029c734c',
    'fixed':'e45d8d3b80d02b0b9e1b97348043bc19e2de7bbe',
    'adapter':'c940a9876122ff9042e6d4f5dc706402c2b1922f',
    'prestage':'27f846ddf26ae534006a913c6d96367ae0682f20',
    'mip':'7021e0d63f8daa34aaef45f38efb4a38b01b27e8',
    'pixels':'fc75f59a113f8ea804ecfe44adf005eb056ecc5c',
    'active':'512811f52f1ffd486f95e83d510e944edf7d9107',
    'prior':'3dd9255545dbdfaa305c59005d95143292d105ce',
}
FIELD='candidate_rejection_first_failure_counts'
CATS=('source_owner_or_object_lookup','texture_typetree_read','inline_or_stream_descriptor','candidate_shape','codec_or_mip_descriptor','declared_layout_length','stream_manifest_record','stream_local_availability','stream_provider_cap','stream_storage_or_extent','inline_length','other_pre_admission_exception')
PRIVATE='AUTHORED_PRIVATE_MARKER_92751'
IDENT=927519275192751
MAX=32*1024**2
CAP=256*1024**2


def require(ok,reason):
    if not ok:raise AssertionError(reason)


def blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def read_exact(path,sha):
    data=path.read_bytes()
    require(blob(data)==sha,'git_blob_drift')
    return data


def extract(raw,names):
    text=raw.decode();lines=text.splitlines();nodes={}
    for node in ast.parse(text).body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)):nodes[node.name]=node
        elif isinstance(node,ast.Assign):
            for t in node.targets:
                if isinstance(t,ast.Name):nodes[t.id]=node
    return '\n'.join('\n'.join(lines[nodes[n].lineno-1:nodes[n].end_lineno])+'\n' for n in names).encode()


def prepare(repo):
    result={};original=None
    for name,(path,sha,names) in SPECS.items():
        raw=read_exact(repo/path,sha)
        result[name]=extract(raw,names)
        if name=='audit':original=raw
    patch=read_exact(repo/PATCH,'cda0cc76bcaa3e156a36fe86470170543d56fac5')
    with tempfile.TemporaryDirectory(prefix='b46-authored-patch-') as td:
        root=Path(td);p=root/AUDIT;p.parent.mkdir(parents=True);p.write_bytes(original)
        f=root/'test.patch';f.write_bytes(patch)
        subprocess.run(['git','apply','--check',str(f)],cwd=root,check=True,capture_output=True)
        subprocess.run(['git','apply',str(f)],cwd=root,check=True,capture_output=True)
        fixed=read_exact(p,'9c07905e3de6b8bbbe12fb72a09ee13c569166df')
        result['fixed']=extract(fixed,['MAX_PAYLOAD','MAX_PROVIDER','need','CANDIDATE_REJECTION_CATEGORIES','candidate_probe'])
    return result


def load(raw):
    require(set(raw)==set(EXCERPTS),'excerpt_population')
    for k,sha in EXCERPTS.items():require(blob(raw[k])==sha,'excerpt_blob_drift_'+k)
    def run(key,**env):
        exec(compile(raw[key],key+'.py','exec'),env)
        return NS(**{k:v for k,v in env.items() if k!='__builtins__'})
    prior=run('prior');active=run('active');pixels=run('pixels')
    prestage=run('prestage',prior=prior,re=re)
    mip=run('mip');adapter=run('adapter',need=active.need,pixels=pixels,prestage=prestage,SimpleNamespace=NS)
    return run,prestage,mip,adapter


class PrivateFailure(Exception):
    formatted=0
    def __str__(self):
        type(self).formatted+=1;return PRIVATE
    def __repr__(self):
        type(self).formatted+=1;return PRIVATE


class Forbidden(BaseException):pass


def inline(**overrides):
    row={'image data':bytes(16),'m_Width':4,'m_Height':4,'m_TextureDimension':2,'m_ImageCount':1,
         'm_MipCount':1,'m_TextureFormat':12,'m_CompleteImageSize':16,'m_MipsStripped':0}
    row.update(overrides);return row


def streamed(name,*,size=16,offset=0,**overrides):
    row=inline(**{'image data':b'', 'm_StreamData':dict(path=name,offset=offset,size=size)})
    row.update(overrides);return row


class Source:
    def __init__(self,rows,records):self.rows=rows;self.records=records;self.events=[]
    def obj(self,key,cls):
        self.events.append(('obj',key,cls));require(cls=='Texture2D','type')
        row=self.rows[key[1]-IDENT]
        if row is None:raise PrivateFailure(PRIVATE)
        def read(*,check_read):
            self.events.append(('typetree',key,check_read));require(check_read is False,'read mode')
            if row is False:raise PrivateFailure(PRIVATE)
            return row
        return NS(read_typetree=read)


class BrokenPath:
    def __truediv__(self,other):raise PrivateFailure(PRIVATE)


class Controls(unittest.TestCase):
    helpers=None;comparisons=0;accepted=0;rejected=0;attempts=0;counts=Counter()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='b46-authored-files-');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);d=self.root/'Raft_Data';d.mkdir()
        for name in ['tiny.resS','cap.resS','over.resS','short.resS']:(d/name).write_bytes(bytes(16))
        (d/'link.resS').symlink_to(d/'tiny.resS');(d/'dir.resS').mkdir()
        self.records={'Raft_Data/'+name:('authored',n) for name,n in [('tiny.resS',16),('cap.resS',CAP),('over.resS',CAP+1),('short.resS',15),('link.resS',16),('dir.resS',16),('absent.resS',16)]}
    def compare(self,rows,expected,eligible=0,selected=None,broken=False):
        run,prestage,mip,adapter=self.helpers
        def arm(name,opt):
            src=Source(rows,self.records);calls=[]
            def no_payload(a,s,key,*,acquire):
                if acquire:raise Forbidden('acquisition')
                calls.append(key);raise PrivateFailure(PRIVATE)
            def no_decode(*args):raise Forbidden('decode')
            closure=NS(source_adapter=adapter.source_adapter,payload=no_payload,source_mip_observation=no_decode)
            mod=run(name,closure=closure,mip=mip,prestage=prestage,hashlib=hashlib)
            arg=NS(original=BrokenPath() if broken else self.root)
            candidates=[('exportable_texture2d',(PRIVATE,IDENT+i),i+2) for i in range(len(rows))]
            PrivateFailure.formatted=0;out=io.StringIO()
            with contextlib.redirect_stdout(out),contextlib.redirect_stderr(out):
                result=mod.candidate_probe(arg,src,candidates,**({} if opt is None else {'observe_rejections':opt}))
            self.assertEqual(PrivateFailure.formatted,0);self.assertEqual(out.getvalue(),'')
            encoded=json.dumps(result,sort_keys=True)
            for forbidden in (PRIVATE,str(IDENT),str(self.root),'PrivateFailure','invalid_resource_path'):
                self.assertNotIn(forbidden,encoded)
            return result,src.events,calls
        old=arm('audit',None);default=arm('fixed',None);new=arm('fixed',True)
        self.assertEqual(old,default)
        result=dict(new[0]);counts=result.pop(FIELD)
        self.assertEqual(old,(result,*new[1:]))
        self.assertEqual(counts,{k:expected.get(k,0) for k in CATS})
        self.assertEqual(sum(counts.values()),result['unavailable_or_unsupported_candidates'])
        self.assertEqual(result['eligible_bounded_source_payload_candidates'],eligible)
        self.assertEqual(eligible+sum(counts.values()),len(rows))
        self.assertEqual(result['authenticated_candidate_payloads'],0)
        self.assertEqual(new[2],[] if selected is None else [(PRIVATE,IDENT+selected)])
        self.assertEqual(bool(result.get('candidate_payload_inconclusive')),selected is not None)
        type(self).comparisons+=1;type(self).accepted+=eligible;type(self).rejected+=sum(counts.values());type(self).attempts+=len(new[2]);type(self).counts.update(counts)
    def test_actual_adapter_rejections(self):
        cases=[inline(**{'image data':None}),inline(**{'image data':[0,True]}),inline(**{'image data':[256]}),
               inline(m_StreamData=[]),streamed('../'+PRIVATE+'.resS'),streamed('/'+PRIVATE+'.resS'),
               streamed('archive:/a/../tiny.resS'),streamed('wrong.bin'),streamed('tiny.resS',size=-1),
               streamed('tiny.resS',size=True),streamed('tiny.resS',offset=-1),streamed('tiny.resS',size=0),inline(m_Width=True)]
        for row in cases:self.compare([row],{'inline_or_stream_descriptor':1})
    def test_actual_mip_arithmetic(self):
        _,_,mip,_=self.helpers
        self.assertEqual(mip.layout(5,3,3,10),[(5,3,0,16),(2,1,16,8),(1,1,24,8)])
        self.assertEqual(mip.layout(5,3,3,12),[(5,3,0,32),(2,1,32,16),(1,1,48,16)])
        for fmt,n in [(10,32),(12,64)]:
            r=inline(m_Width=5,m_Height=3,m_MipCount=3,m_TextureFormat=fmt,m_CompleteImageSize=n,**{'image data':bytes(n)})
            self.compare([r],{},1,0)
            r['m_CompleteImageSize']=n-1;self.compare([r],{'declared_layout_length':1})
        for r in [inline(m_TextureFormat=99),inline(m_Width=0),inline(m_Height=16385),inline(m_MipCount=4)]:self.compare([r],{'codec_or_mip_descriptor':1})
    def test_real_filesystem_and_stream_bounds(self):
        for name,cat in [('missing.resS','stream_manifest_record'),('absent.resS','stream_local_availability'),('link.resS','stream_local_availability'),('dir.resS','stream_local_availability'),('over.resS','stream_provider_cap'),('short.resS','stream_storage_or_extent')]:self.compare([streamed(name)],{cat:1})
        self.compare([streamed('tiny.resS',offset=1)],{'stream_storage_or_extent':1})
        self.compare([streamed('tiny.resS',size=15)],{'stream_storage_or_extent':1})
        self.compare([streamed('tiny.resS',**{'image data':b'\0'})],{'stream_storage_or_extent':1})
        self.compare([streamed('archive:/authored/tiny.resS')],{},1,0)
        self.compare([streamed('cap.resS',offset=CAP-16)],{},1,0)
        self.compare([streamed('cap.resS',offset=CAP-15)],{'stream_storage_or_extent':1})
    def test_shape_cap_and_inline(self):
        for r in [inline(m_CompleteImageSize=True),inline(m_CompleteImageSize=MAX+1),inline(m_TextureDimension=3),inline(m_ImageCount=2),inline(m_MipsStripped=1)]:self.compare([r],{'candidate_shape':1})
        self.compare([inline(**{'image data':bytes(15)})],{'inline_length':1})
        self.compare([streamed('cap.resS',size=MAX,m_Width=8192,m_Height=4096,m_CompleteImageSize=MAX)],{},1,0)
    def test_first_failure_and_privacy(self):
        rows=[None,False,streamed('../'+PRIVATE+'.resS',m_TextureFormat=99),inline(m_CompleteImageSize=0,m_TextureFormat=99),inline(m_TextureFormat=99,m_CompleteImageSize=15),inline(m_CompleteImageSize=15,**{'image data':b''}),streamed('missing.resS',size=1),streamed('link.resS',size=1),streamed('over.resS',size=1),streamed('tiny.resS',size=1),inline(**{'image data':b''})]
        self.compare(rows,{k:1 for k in CATS if k!='other_pre_admission_exception'})
        self.compare([streamed('tiny.resS')],{'other_pre_admission_exception':1},broken=True)
    def test_exact_selection_and_no_real_decode(self):
        self.compare([streamed('tiny.resS'),inline(),inline(m_TextureFormat=10,m_CompleteImageSize=8,**{'image data':bytes(8)}),inline(m_TextureFormat=10,m_CompleteImageSize=8,**{'image data':bytes(8)})],{},4,2)
        self.compare([],{},0,None)


if __name__=='__main__':
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--repo',type=Path);g.add_argument('--excerpts',type=Path);a=p.parse_args()
    raw=prepare(a.repo) if a.repo else {k:(a.excerpts/(k+'.py')).read_bytes() for k in EXCERPTS}
    Controls.helpers=load(raw)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    print(json.dumps(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),authored_comparisons=Controls.comparisons,authored_eligible=Controls.accepted,authored_rejected=Controls.rejected,authored_rejection_counts=dict(Controls.counts),blocked_mock_payload_attempts=Controls.attempts,real_descriptor_helpers=True,real_mip_layout=True,actual_authored_file_and_symlink_metadata=True,exact_excerpt_blobs_verified=len(EXCERPTS),full_checkout_mode=a.repo is not None,original_module_imported=False,real_payload_acquired=False,real_bc_decode=False,original_283_measured=False,original_b46_executed=False),sort_keys=True))
    raise SystemExit(0 if result.wasSuccessful() else 1)
