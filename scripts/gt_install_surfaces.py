"""Replay Android-verified decal and forward surfaces from their original owners."""
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path
from scripts import gt_install_water_sky as prior
from scripts import gt_decal_source_pairs as decal
from scripts import gt_surface41 as surface
from scripts import gt_surface_sparse as sparse
from scripts import gt_surface_mixed as mixed

need=prior.need
# Runs 50475887709, 50476585417 and the individually verified 722 in 50476020777.
PINS={
    890:"f0dfd22f9476ebc1086d2d2c3c7f8ee5e8a8d049f95a10ef38a02547c74d63b6",
    719:"661783e58f65e81e6f999d179d5d855cf4c960b630bd5dee7f7de5c681742eb5",
    729:"60e8470a1c982f127a90ba21309cc380cb38500a19b12a13b4cdc1cd6b5c9741",
    695:"f3fd11201bd7b4bcea60afd0a399d65e1bdd26db49d47d06853d3e88b3bf594f",
    722:"ff8663638336242468a447dbdf1b718fab4307a2d9a4205cf98ba5fd9de78bf4",
}
WEIGHTS={890:23,719:4,729:1,695:1,722:1}


def _surface_owner(data, number):
    with tempfile.TemporaryDirectory(prefix="verified-surface-") as tmp:
        if number==890:
            owner="resources.assets"
            code,name,keys=decal.build(data,Path(tmp))
            counts=decal.COUNTS
        else:
            targets=sparse.TARGETS if number in sparse.TARGETS else mixed.TARGETS
            owner="sharedassets%d.assets"%targets[number][0]
            code,name,keys=surface.recover(data,number,Path(tmp),{},targets)
            counts=targets[number][4]
        raw=code.encode()
        need(tuple(map(len,keys))==counts and prior.sha(raw)==PINS[number] and
             len(raw)<=prior.MAX_SHADER and prior.exported_shader_identity(code)==name and
             b"DummyShaderTextExporter" not in raw,"surface_candidate_drift")
        return (owner,number),(name,raw)


def replay(data):
    need(PINS.keys()==WEIGHTS.keys(),"surface_pin_set")
    # Only immutable owner reads and private scratch files in workers.
    # Preserve pin order; no project writes until every digest matches.
    with ProcessPoolExecutor(max_workers=2) as pool:
        result=dict(pool.map(_surface_owner,repeat(data),PINS))
    need([n for _,n in result]==list(PINS),"surface_owner_order")
    print("SURFACE_SOURCE_REPLAY",len(result),"material_weight",sum(WEIGHTS.values()))
    return result


def verify(project, wanted, protected):
    result = prior.audit(project, rank_dummy_targets=True)
    counts = result["counts"]
    need(result["dummy_shader_material_counts_by_name_digest"] == wanted, "surface_identity_delta")
    weight = sum(WEIGHTS.values())
    need([counts[k] for k in ("material_documents", "material_docs_using_Unity_builtin_Shader",
          "material_docs_using_local_custom_Shader", "material_docs_with_unknown_or_broken_Shader",
          "material_docs_using_dummy_Shader", "material_docs_using_non_dummy_Shader",
          "distinct_dummy_Shader_targets_referenced")] ==
          [1536,750,786,0,79-weight,707+weight,25-len(PINS)], "surface_counts")
    prior.verify_protected(project, protected)
    return result


def install(root):
    root = prior.check_safe_ancestors(root)
    project = root/"project/ExportedProject"
    trace = json.loads(prior.read_bounded(root/"private-export-lineage.json",40_000_000))
    protected = json.loads(prior.read_bounded(root/"gt-full-smoke-private-unchanged-material-meta.json",80_000_000))
    before = json.loads(prior.read_bounded(root/"gt-effects-postrestore-safe.json",65536))
    need(before == prior.audit(project,rank_dummy_targets=True), "post35_drift")
    wanted = dict(before["dummy_shader_material_counts_by_name_digest"])
    plan = []
    from scripts.gt_install_original_particle108 import shader_meta_index
    batch_index = shader_meta_index(project/"Assets")
    for key,(name,raw) in replay(root/"gt-native-remaining-original/Raft_Data").items():
        target,_ = prior.traced_shader(project/"Assets",trace,key, batch_index=batch_index)
        old = prior.read_bounded(target,prior.MAX_SHADER)
        need(b"DummyShaderTextExporter" in old and
             prior.exported_shader_identity(old.decode("utf-8-sig")) == name and
             wanted.pop(prior.sha(name.encode()),None) == WEIGHTS[key[1]], "surface_identity")
        plan.append((target,old,raw))
    need(len({row[0] for row in plan}) == len(PINS), "surface_alias")
    result = prior.commit(plan,lambda: verify(project,wanted,protected))
    (root/"gt-surfaces-postrestore-safe.json").write_text(json.dumps(result,sort_keys=True))
    print("SURFACES_SAME_EXPORT_INSTALLED",json.dumps(result["counts"],sort_keys=True))


if __name__=="__main__":
    mode,path=sys.argv[1:]
    if mode=="replay": replay(Path(path))
    elif mode=="install": install(Path(path))
    else: raise SystemExit(2)
