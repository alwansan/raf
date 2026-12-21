"""Install the last five shader owners only on the authenticated post55 export."""
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from scripts import gt_install_water_sky as prior
from scripts import gt_landscape_join as join
from scripts import gt_grass_direct as grass
from scripts import gt_surface_terrain as terrain
from scripts import gt_surface41 as surface
from scripts import gt_resource_register_contract as contract

need=prior.need
# Unity Android Vulkan 50477843564 (four distinct source objects).
PINS={
    718:"bcccfeab8bb3b4efd01bf301c931a2aa3dc64a01e1f5cb57273fdb5000a4c6c4",
    724:"a915b901744c5e1c45fb35c01317032305a6f771b14d257b317721c709bdb7ed",
    576:"09f92353bc0d3682eef47c467663dc5cfe56292eb70f2bfa529717014e9e41b0",
    939:"540a50944d897c59982a689ca1d7d5adf0bae7d6513ea79df8c214b3cdda4139",
}


def _terrain_owner(data,number):
    # Each worker has its own sampler bindings and a private compiler directory.
    owner,_,_,_,counts=terrain.TARGETS[number]
    original=contract.texture_sampler_bindings
    try:
        contract.texture_sampler_bindings=terrain.terrain_bindings
        with tempfile.TemporaryDirectory(prefix="terrain-replay-") as tmp:
            code,name,keys=surface.recover(data,number,Path(tmp),{},{number:terrain.TARGETS[number]})
            raw=code.encode()
            need(tuple(map(len,keys))==counts and prior.sha(raw)==PINS[number],"terrain_android_drift")
            return ("sharedassets%d.assets"%owner,number),(name,raw)
    finally:
        contract.texture_sampler_bindings=original


def replay(data,*,workers=1):
    need(PINS.keys()==terrain.TARGETS.keys(),"terrain_scope")
    need(workers in (1,2),"terrain_worker_limit")
    result={("resources.assets",854):("Grass",grass.replay(data))}
    if workers==1:
        result.update(_terrain_owner(data,n) for n in PINS)
    else:
        from concurrent.futures import ProcessPoolExecutor
        from itertools import repeat
        with ProcessPoolExecutor(max_workers=workers) as pool:
            result.update(pool.map(_terrain_owner,repeat(data),PINS))
    need(len(result)==5 and len({prior.sha(raw) for _,raw in result.values()})==5,"landscape_alias")
    print("LANDSCAPE_SOURCE_REPLAY shaders=5 routes=461",flush=True)
    return result


def verify(project,protected):
    result=prior.audit(project,rank_dummy_targets=True)
    counts=result["counts"]
    need(not result["dummy_shader_material_counts_by_name_digest"] and
         not result["linked_dummy_Shader_program_risk_present"],"linked_dummy_remaining")
    need([counts[k] for k in ("material_documents","material_docs_using_Unity_builtin_Shader",
          "material_docs_using_local_custom_Shader","material_docs_with_unknown_or_broken_Shader",
          "material_docs_using_dummy_Shader","material_docs_using_non_dummy_Shader",
          "distinct_dummy_Shader_targets_referenced")]==[1536,750,786,0,0,786,0],"post60_counts")
    prior.verify_protected(project,protected)
    return result


def plan(project,trace,before,candidates):
    # Do not use the name as a primary key: three MicroSplat objects share it.
    weights=Counter((owner,shader) for owner,_,shader,*_ in join.ROWS)
    need(candidates.keys()==weights.keys(),"landscape_owner_scope")
    expected=Counter()
    writes=[]
    from scripts.gt_install_original_particle108 import shader_meta_index
    batch_index = shader_meta_index(project/"Assets")
    for key,(name,raw) in candidates.items():
        path,_=prior.traced_shader(project/"Assets",trace,key, batch_index=batch_index)
        old=prior.read_bounded(path,prior.MAX_SHADER)
        need(0<len(raw)<=prior.MAX_SHADER and b"DummyShaderTextExporter" not in raw and
             b"DummyShaderTextExporter" in old and
             prior.exported_shader_identity(old.decode("utf-8-sig"))==name==
             prior.exported_shader_identity(raw.decode("utf-8-sig")),"landscape_identity")
        expected[prior.sha(name.encode())]+=weights[key]
        writes.append((path,old,raw))
    need(dict(expected)==before["dummy_shader_material_counts_by_name_digest"] and
         len({path for path,_,_ in writes})==5,"landscape_identity_population")
    return writes


def install(root):
    root=prior.check_safe_ancestors(root)
    project=root/"project/ExportedProject"
    def read(name,limit):
        return json.loads(prior.read_bounded(root/name,limit))
    before=read("gt-lit-postrestore-safe.json",65536)
    need(before==prior.audit(project,rank_dummy_targets=True),"post55_drift")
    join.verify(root)
    trace=read("private-export-lineage.json",40_000_000)
    protected=read("gt-full-smoke-private-unchanged-material-meta.json",80_000_000)
    candidates=replay(root/"gt-native-remaining-original/Raft_Data",workers=2)
    writes=plan(project,trace,before,candidates)
    result=prior.commit(writes,lambda:verify(project,protected))
    (root/"gt-landscape-postrestore-safe.json").write_text(json.dumps(result,sort_keys=True))
    print("LANDSCAPE_SAME_EXPORT_INSTALLED",json.dumps(result["counts"],sort_keys=True))


if __name__=="__main__":
    install(Path(sys.argv[1]))
