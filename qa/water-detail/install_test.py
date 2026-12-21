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
    candidates = trial.recover(Path('owners/resources.assets'), root)
    trace = dict(schema_version=1, export_instance='a'*32, objects=[])
    for key,(name,_,_) in trial.CHECKS.items():
        guid = f'{key:032x}'
        trace['objects'].append(dict(class_id=48, source=dict(owner='resources.assets',path_id=key),
                                     export=dict(file_id=4800000,guid=guid,type=3)))
        path = assets / f'{key}.shader'
        path.write_text('Shader "'+name+'" { } // DummyShaderTextExporter\n')
        path.with_suffix('.shader.meta').write_text('fileFormatVersion: 2\nguid: '+guid+'\n')
    def snapshot():
        return {p.name:p.read_bytes() for p in assets.iterdir()}
    original = snapshot()
    def reject(data):
        try:
            trial.install(assets,trace,data)
        except (ValueError,OSError):
            assert snapshot()==original
            return
        raise AssertionError('invalid trial accepted')
    reject(dict(candidates,extra=b''))
    reject({**candidates,869:candidates[869]+b' '})
    trace['objects'].append(trace['objects'][0])
    reject(candidates)
    trace['objects'].pop()
    write=trial._atomic_replace_bytes
    def fail_second(path,data,prefix):
        if path.name=='869.shader' and prefix=='.water-trial-':
            raise OSError('synthetic second-write failure')
        write(path,data,prefix)
    with patch.object(trial,'_atomic_replace_bytes',fail_second):
        reject(candidates)
    trial.install(assets,trace,candidates)
    expected=dict(original)
    expected.update({f'{key}.shader':v for key,v in candidates.items()})
    assert snapshot()==expected
    print('RAFT_WATER_INSTALL_TEST_PASS corrupt_and_alias_rejected=true rollback=true')
