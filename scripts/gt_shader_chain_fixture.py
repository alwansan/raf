"""Exercise production transactions on a synthetic export, without Unity or game files."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from scripts import gt_install_water_sky as water, gt_install_effects as effects
from scripts import gt_install_surfaces as surfaces, gt_install_lit as lit
from scripts import gt_install_landscape as land
from scripts import raft_sky_variants as sky
from scripts.t3_audit_exported_material_programs import ENGINE


def check(root):
    project=root/"project/ExportedProject"
    assets=project/"Assets"
    assets.mkdir(parents=True)
    refs=[]
    rows=[]
    stages=[]
    identities={}
    pins={}
    for batch,expected in ((water,92),(effects,79),(surfaces,49),(lit,7),(land,0)):
        if batch is land:
            weights=land.Counter((owner,n) for owner,_,n,*_ in land.join.ROWS)
        else:
            weights={("globalgamemanagers.assets" if n==15 else "resources.assets",n):
                     getattr(batch,"WEIGHTS",{}).get(n,1) for n in batch.PINS}
        candidates={}
        for (owner,n),count in weights.items():
            name="Terrain" if n in (718,576,939) else "Fixture"+str(n)
            guid=water.sha(str(n).encode())[:32]
            refs.extend([(4800000,guid,3)]*count)
            head='Shader "'+name+'" {\n'
            (assets/f"{n}.shader").write_text(head+"//DummyShaderTextExporter\n}\n")
            (assets/f"{n}.shader.meta").write_text("guid: "+guid+"\n")
            rows.append(dict(class_id=48,source=dict(owner=owner,path_id=n),
                             export=dict(file_id=4800000,guid=guid,type=3)))
            raw=(head+"// "+str(n)+"\nSubShader { Pass {} }\n}\n").encode()
            if batch is land and n in land.BASES:
                hidden=land.BASES[n][0]
                target="Hidden/MicroSplat/Test"+str(hidden)
                identities[n]=(name,target)
                raw=raw[:-2]+('Fallback "'+target+'"\n}\n').encode()
                pins[n]=water.sha(raw)
                hg=water.sha(str(hidden).encode())[:32]
                (assets/f"{hidden}.shader").write_text('Shader "'+target+'" {\n//DummyShaderTextExporter\n}\n')
                (assets/f"{hidden}.shader.meta").write_text("guid: "+hg+"\n")
                rows.append(dict(class_id=48,source=dict(owner=owner,path_id=hidden),
                                 export=dict(file_id=4800000,guid=hg,type=3)))
            if batch is water: candidates[n]=raw
            else: candidates[owner,n]=(name,raw)
        stages.append((batch,candidates,expected))
    assert len(refs)==98
    sky_candidates={}
    for n in sky.PINS:
        name="Azure[Sky]/Fixture"+str(n)
        guid=water.sha(name.encode())[:32]
        head='Shader "'+name+'" {\n'
        (assets/f"sky{n}.shader").write_text(head+"//DummyShaderTextExporter\n}\n")
        (assets/f"sky{n}.shader.meta").write_text("guid: "+guid+"\n")
        rows.append(dict(class_id=48,source=dict(owner="globalgamemanagers.assets",path_id=n),
                         export=dict(file_id=4800000,guid=guid,type=3)))
        sky_candidates[n]=(name,(head+"SubShader { Pass {} }\n}\n").encode())
    guid="a"*32
    (assets/"other.shader").write_text('Shader "Other" {\nSubShader { Pass {} }\n}\n')
    (assets/"other.shader.meta").write_text("guid: "+guid+"\n")
    refs.extend([(4800000,guid,3)]*688+[(46,next(g for g in ENGINE if g!="0"*32),0)]*750)
    material="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
    for i,(fid,g,kind) in enumerate(refs):
        material+="--- !u!21 &%d\nMaterial:\n  m_Shader: {fileID: %d, guid: %s, type: %d}\n"%(2100000+i,fid,g,kind)
    (assets/"sample.mat").write_text(material)
    def save(name,data):
        (root/name).write_text(json.dumps(data))
    save("private-export-lineage.json",dict(objects=rows,export_instance="b"*32,schema_version=1))
    save("gt-full-smoke-private-unchanged-material-meta.json",
         {x.name:water.sha(x.read_bytes()) for x in assets.iterdir() if x.suffix in {".meta",".mat"}})
    save("gt-twentythree-shader-postrestore-quality.json",water.audit(project,rank_dummy_targets=True))
    # Only original translations and external texture joins are out of scope.
    with patch.object(land.join,"verify") as join, patch.object(land,"PINS",pins), \
         patch.object(land,"base_identity",side_effect=lambda data,n:identities[n]):
        for batch,candidates,expected in stages:
            with patch.object(batch,"replay",return_value=candidates):
                batch.install(root)
            counts=water.audit(project,rank_dummy_targets=True)["counts"]
            assert counts["material_documents"]==1536 and counts["material_docs_using_dummy_Shader"]==expected
        join.assert_called_once_with(root)
    with patch.object(sky,"replay",return_value=sky_candidates):
        with patch.object(land,"verify",side_effect=ValueError("rollback_probe")):
            try:
                sky.install(root)
            except ValueError as exc:
                assert str(exc)=="rollback_probe"
            else:
                raise AssertionError("verification bypassed")
        assert all("DummyShaderTextExporter" in (assets/f"sky{n}.shader").read_text() for n in sky.PINS)
        sky.install(root)
        assert all((assets/f"sky{n}.shader").read_bytes()==raw for n,(_,raw) in sky_candidates.items())
    for n,(_,target) in identities.items():
        hidden=land.BASES[n][0]
        assert 'Dependency "BaseMapShader" = "'+target+'"' in (assets/f"{n}.shader").read_text()
        child=(assets/f"{hidden}.shader").read_text()
        assert 'Fallback' not in child and '// '+str(n)+'\n' in child
    print("SYNTHETIC_RECEIPT_CHAIN_PASS materials=1536 remaining=98,92,79,49,7,0")


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="shader-chain-") as tmp:
        check(Path(tmp))
