"""Private Android serialization audit; only aggregate evidence leaves the runner."""
import os, sys, tempfile
from pathlib import Path
from collections import Counter
import UnityPy
from scripts import water_detail_trial as trial

checks=trial.DEPTH_BATCH
assert len(checks)==24
def stage():
    assets=Path('tiny/Assets')
    root=assets/'Water'
    root.mkdir()
    trace=dict(schema_version=1,export_instance='a'*32,objects=[])
    for key,(name,_,_) in checks.items():
        guid=f'{key:032x}'
        trace['objects'].append(dict(class_id=48,source=dict(owner=trial.owner_for(key),path_id=key),
            export=dict(file_id=4800000,guid=guid,type=3)))
        path=root/f'D{key}.shader'
        path.write_text('Shader "'+name+'" { } // DummyShaderTextExporter\n')
        path.with_suffix('.shader.meta').write_text('fileFormatVersion: 2\nguid: '+guid+'\n')
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as work:
        candidates=trial.recover(Path('owners/resources.assets'),Path(work),depth_batch=True)
        trial.install(assets,trace,candidates,depth_batch=True)

def inspect():
    env=UnityPy.load('tiny/PrivateWater/water24')
    mapping={v[0]:k for k,v in checks.items()}
    links={}
    materials={}
    grabs=[]
    bad=[]
    count=0
    for obj in env.objects:
        if obj.type.name not in ('Shader','Material'):continue
        t=obj.read_typetree()
        if obj.type.name=='Material':
            ref=t['m_Shader']
            assert ref['m_FileID']==0 and t['m_Name'] not in materials
            materials[t['m_Name']]=ref['m_PathID']
            continue
        parsed=t['m_ParsedForm']
        key=mapping[parsed['m_Name']]
        assert key not in links
        links[key]=obj.path_id
        subs=parsed['m_SubShaders']
        passes=[p for sub in subs for p in sub['m_Passes']]
        active=[p for p in passes if p['m_Type']==0]
        grabs.extend((key,p['m_TextureName']) for p in passes if p['m_Type']==2)
        live=sum(p['m_ProgramMask']==6 and any(p['progVertex']['m_PlayerSubPrograms']) for p in active)
        count+=live
        if (list(t['platforms'])!=[18] or not t['compressedBlob'] or
            live!=len(active) or live!=checks[key][1] or
            (key in (862,893) and len(subs[0]['m_Passes'])!=(2 if key==862 else 1))):
            bad.append(key)
        print('RAFT_PACKED_SHADER',key,len(active),live,checks[key][1])
    assert set(links)==set(checks)
    assert materials=={'D'+str(k):v for k,v in links.items()}
    print('RAFT_PACKED_TOTAL',len(links),len(materials),count,len(grabs),len(bad))
    assert Counter(grabs)==Counter([(2408,'_RefractionTex')]*2+[(2428,'_RefractionTex2')])
    assert not bad and count==52
    print('RAFT_PACKED_PASS vulkan')

if sys.argv[1]=='stage':stage()
elif sys.argv[1]=='inspect':inspect()
else:raise ValueError('invalid audit mode')
