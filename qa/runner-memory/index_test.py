from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from scripts import gt_install_original_particle108 as mod

with TemporaryDirectory() as tmp:
    assets=Path(tmp)
    rows=[]
    for i in range(1,25):
        guid=f'{i:032x}'
        (assets/f'{i}.shader.meta').write_text('guid: '+guid+'\n')
        rows.append(dict(class_id=48,source=dict(owner='resources.assets',path_id=i),
                         export=dict(file_id=4800000,guid=guid,type=3)))
    trace=dict(schema_version=1,export_instance='a'*32,objects=rows)
    keys=[('resources.assets',i) for i in range(1,25)]
    with patch.object(mod,'read_bounded',wraps=mod.read_bounded) as read:
        original=[mod.traced_shader(assets,trace,k) for k in keys]
        assert read.call_count==576
        read.reset_mock()
        index=mod.shader_meta_index(assets)
        assert original==[mod.traced_shader(assets,trace,k,batch_index=index) for k in keys]
        assert read.call_count==24
    (assets/'alias.mat.meta').write_bytes((assets/'1.shader.meta').read_bytes())
    try: mod.traced_shader(assets,trace,keys[0],batch_index=mod.shader_meta_index(assets))
    except ValueError: pass
    else: raise AssertionError('duplicate GUID')
    (assets/'unsafe').symlink_to(assets/'1.shader.meta')
    try: mod.shader_meta_index(assets)
    except ValueError: pass
    else: raise AssertionError('symlink')
    print('RAFT_INDEX_PASS old_reads=576 new_reads=24 aliases=reject symlinks=reject')
