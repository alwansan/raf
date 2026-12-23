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


# Independent timing experiment only; no native player or original payloads.
def mesh_range_trial():
    import os
    from hashlib import sha256
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from time import perf_counter
    from unittest.mock import patch
    from scripts import raft_mesh_ranges as ranges
    from scripts.gt_particle108_source_pixel_parity import verified_range

    def reject(call):
        try:
            call()
        except ValueError:
            return
        raise AssertionError("mesh range control accepted")

    with TemporaryDirectory() as folder:
        path = Path(folder) / "test.resS"
        block = ranges.BLOCK
        data = os.urandom(32 * block + 127)
        path.write_bytes(data)
        pin = (len(data), sha256(data).hexdigest())
        reads = [(0, 1), (block - 4, 9), (block, 2 * block), (len(data)-8, 8)]
        reads += [((i * 81917) % (len(data)-65000), 65000) for i in range(92)]
        start = perf_counter()
        baseline = [verified_range(path, pin, a, b) for a, b in reads]
        old_ms = round(1000 * (perf_counter() - start))
        cache = ranges.MeshRanges()
        start = perf_counter()
        actual = [cache.read(path, pin, a, b) for a, b in reads]
        cache.finish()
        new_ms = round(1000 * (perf_counter() - start))
        assert baseline == actual and cache.bytes_read * 8 < len(data) * len(reads)
        measured = cache.bytes_read
        from scripts.gt_verify_original_mesh_export import source_geometry
        a, b = block-5, 12
        tree = dict(m_VertexData=dict(m_DataSize=b"", m_VertexCount=1, m_Channels=[]),
                    m_IndexBuffer=b"", m_IndexFormat=0, m_SubMeshes=[], m_BindPose=[],
                    m_StreamData=dict(path=path.name, offset=a, size=b),
                    m_CompressedMesh=dict(m_UVInfo=0), m_BoneNameHashes=[],
                    m_VariableBoneCountWeights=dict(m_Data=[]))
        records = {"Raft_Data/"+path.name: (None, *pin)}
        seen = set()
        original = source_geometry(tree, path.parent, records, set())
        assert original == source_geometry(tree, path.parent, records, seen, ranges=cache)
        assert seen == {path.name}
        tree["m_VertexData"]["m_DataSize"] = b"conflict"
        reject(lambda: source_geometry(tree, path.parent, records, seen, ranges=cache))
        cache.finish()
        print("RAFT_MESH_GEOMETRY_PASS boundary=match conflict=reject")
        wrong = (len(data), "0"*64)
        reject(lambda: cache.read(path, wrong, 0, 1))
        reject(lambda: ranges.MeshRanges().read(path, wrong, 0, 1))
        for a, b in [(-1, 1), (0, 0), (len(data), 1), (True, 5), (0, False)]:
            reject(lambda: cache.read(path, pin, a, b))
        link = path.with_name("alias")
        link.symlink_to(path)
        reject(lambda: cache.read(link, pin, 0, 1))
        link.unlink()
        # Simulate unchanged metadata and corrupt a byte outside the requested
        # slice but inside its authenticated block.
        with patch.object(ranges, "stamp", return_value=cache.entries[path][1]):
            with path.open("r+b") as f:
                f.seek(800)
                f.write(bytes([data[800] ^ 1]))
            reject(lambda: cache.read(path, pin, 0, 1))
            reject(cache.finish)
        reject(lambda: cache.read(path, pin, block, 1))
        path.unlink()
        path.write_bytes(data)
        reject(lambda: cache.read(path, pin, 0, 1))
        link.hardlink_to(path)
        reject(lambda: ranges.MeshRanges().read(path, pin, 0, 1))
        print("RAFT_MESH_RANGE_PASS ranges=%d baseline_bytes=%d indexed_bytes=%d baseline_ms=%d indexed_ms=%d controls=13" %
              (len(reads), len(data)*len(reads), measured, old_ms, new_ms))


mesh_range_trial()

def private_import_contract():
    import yaml
    import shlex
    cfg = yaml.safe_load(Path(".github/workflows/raft-unity-editor-android-import.yml").read_text())
    steps = [step for job in cfg["jobs"].values() for step in job.get("steps", [])]
    build, = [step for step in steps if step.get("name") == "Unity Editor 2021.3.45f2 Android import and compile"]
    options = build["with"]["customParameters"]
    selector = "${{ inputs.build_lane == 'experiment' && !inputs.publish_early_test && '-setDefaultPlatformTextureFormat astc' || '' }}"
    assert options.count(selector) == 1
    expected = "-job-worker-count 1 -raftPackageLayout split -raftTextureProfile fidelity".split()
    assert shlex.split(options.replace(selector, "")) == expected
    early = "-setDefaultPlatformTextureFormat astc"
    assert shlex.split(options.replace(selector, early)) == expected + early.split()
    fixture = yaml.safe_load(Path(".github/workflows/raft-water-planar-format.yml").read_text())
    probe, = [s for s in fixture["jobs"]["validate"]["steps"] if s.get("uses") == "game-ci/unity-builder@v4"]
    assert probe["with"]["customParameters"].endswith(" " + early)
    native = Path("android-port/Editor/AndroidNativeBuild.cs").read_text()
    assert "EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC;" in native
    mesh, = [s for s in steps if "python3 -m scripts.gt_verify_original_mesh_export " in s.get("run","")]
    assert steps.index(mesh) < steps.index(build)
    assert "mesh_options+=(--indexed-streams)" in mesh["run"]
    assert "scripts.b04_restore_original_color_settings" in str(steps[:steps.index(build)])
    print("RAFT_PRIVATE_IMPORT_PASS early=astc final=astc mesh=indexed public=unchanged")


private_import_contract()
