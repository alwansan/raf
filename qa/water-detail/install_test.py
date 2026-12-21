"""Exercise the trial installer with actual recovered bytes and disposable identities."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
from scripts import water_detail_trial as trial

with TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as folder:
    root = Path(folder)
    assets = root / 'Assets'
    assets.mkdir()
    candidates = trial.recover(Path('owners/resources.assets'), root, batch=True)
    trace = dict(schema_version=1, export_instance='a'*32, objects=[])
    for key,(name,_,_) in trial.BATCH.items():
        guid = f'{key:032x}'
        trace['objects'].append(dict(class_id=48, source=dict(owner=trial.owner_for(key),path_id=key),
                                     export=dict(file_id=4800000,guid=guid,type=3)))
        path = assets / f'{key}.shader'
        path.write_text('Shader "'+name+'" { } // DummyShaderTextExporter\n')
        path.with_suffix('.shader.meta').write_text('fileFormatVersion: 2\nguid: '+guid+'\n')
    (assets / 'Keep.mat').write_text('m_Shader: {fileID: 4800000, guid: %032x, type: 3}' % 2408)
    (assets / 'Keep.unity').write_text('scene sentinel')
    def snapshot():
        return {p.name:p.read_bytes() for p in assets.iterdir()}
    original = snapshot()
    def reject(data):
        try:
            trial.install(assets,trace,data,batch=True)
        except (ValueError,OSError):
            assert snapshot()==original
            return
        raise AssertionError('invalid trial accepted')
    assert len(candidates)==22
    reject(dict(candidates,extra=b''))
    reject({**candidates,2408:candidates[2428]})
    for key,texture,count in [(2408,b'_RefractionTex',2),(2428,b'_RefractionTex2',1)]:
        assert candidates[key].count(b'GrabPass { "'+texture+b'" }')==count
        assert all((b'_GlobalDisplacementMap'+suffix) in candidates[key] for suffix in (b'',b'1',b'2',b'3'))
    
    reject({**candidates,869:candidates[869]+b' '})
    trace['objects'].append(trace['objects'][0])
    reject(candidates)
    trace['objects'].pop()
    write=trial._atomic_replace_bytes
    def fail_second(path,data,prefix):
        if path.name=='2428.shader' and prefix=='.water-trial-':
            raise OSError('synthetic mid-batch failure')
        write(path,data,prefix)
    with patch.object(trial,'_atomic_replace_bytes',fail_second):
        reject(candidates)
    trial.install(assets,trace,candidates,batch=True)
    expected=dict(original)
    expected.update({f'{key}.shader':v for key,v in candidates.items()})
    assert snapshot()==expected
    print('RAFT_WATER_INSTALL_TEST_PASS corrupt_and_alias_rejected=true rollback=true')
