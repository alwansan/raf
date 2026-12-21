"""Second batch after post29. Only admit byte-identical Vulkan-tested effects."""
import json
import sys
import tempfile
from pathlib import Path

from scripts import gt_install_water_sky as prior
from scripts import gt_fog_graph_routes as fog
from scripts import gt_particle_source_pairs as particles

need = prior.need
PINS = {
    # Android shader bundle hashes refer to the tested source text, not the ZIP.
    # Runs 50471563901 (fog and graph), 50472842783 (particle and explosion).
    727: "c2565b822d5bb325a2364a265946cc9a565ccba9c022d2796654b6d1f8445f7f",
    12: "77ae7bf4baba5d5e936b5d227ca8cb154943e684293887b387ec1a3641c1824b",
    720: "955bc4842142417ed0d65d8d01b6506e6db29f72af5a921fe203a42314ebb87a",
    726: "d508c63021f4c20cf8fba7d9e683122497883babddf0fe1316ff6949b4a31b9f",
    574: "569a2b0bc72e1120dc3798014ee31b6a7ae59ae17241610b35ebd604e54a3b46",
    2452: "f16cd6e2e95d78c61a6906b27b1d01e805c3992dc38dc75926c7e0dc19b47d9f",
}
WEIGHTS = {727:6, 12:1, 720:1, 726:1, 574:3, 2452:1}


def replay(data):
    result = {}
    need(PINS.keys() == WEIGHTS.keys(), "incomplete_effect_pins")
    with tempfile.TemporaryDirectory(prefix="verified-effects-") as tmp:
        for number, expected in PINS.items():
            private = Path(tmp)/str(number)
            private.mkdir()
            if number in particles.TARGETS:
                owner = particles.TARGETS[number][0]
                code, name, keys = particles.recover(data, number, private, {})
                need([len(group) for group in keys] == {574:[4,5,4], 2452:[8,5]}[number], "effect_routes")
                raw = code.encode()
            else:
                owner = fog.TARGETS[number][0]
                name, raw = fog.build(data, number, private, {})
            need(prior.sha(raw) == expected and len(raw) <= prior.MAX_SHADER and
                 prior.exported_shader_identity(raw.decode()) == name and
                 b"DummyShaderTextExporter" not in raw, "effect_candidate_drift")
            result[owner,number] = (name,raw)
    print("EFFECTS_SOURCE_REPLAY",len(result),"material_weight",sum(WEIGHTS.values()))
    return result


def verify(project, wanted, protected):
    result = prior.audit(project, rank_dummy_targets=True)
    counts = result["counts"]
    need(result["dummy_shader_material_counts_by_name_digest"] == wanted, "effect_identity_delta")
    weight = sum(WEIGHTS.values())
    need([counts[k] for k in ("material_documents", "material_docs_using_Unity_builtin_Shader",
          "material_docs_using_local_custom_Shader", "material_docs_with_unknown_or_broken_Shader",
          "material_docs_using_dummy_Shader", "material_docs_using_non_dummy_Shader",
          "distinct_dummy_Shader_targets_referenced")] ==
          [1536,750,786,0,92-weight,694+weight,31-len(PINS)], "effect_counts")
    prior.verify_protected(project, protected)
    return result


def install(root):
    root = prior.check_safe_ancestors(root)
    project = root/"project/ExportedProject"
    trace = json.loads(prior.read_bounded(root/"private-export-lineage.json",40_000_000))
    protected = json.loads(prior.read_bounded(root/"gt-full-smoke-private-unchanged-material-meta.json",80_000_000))
    before = json.loads(prior.read_bounded(root/"gt-post29-water-sky-safe.json",65536))
    need(before == prior.audit(project,rank_dummy_targets=True), "post29_drift")
    wanted = dict(before["dummy_shader_material_counts_by_name_digest"])
    plan = []
    from scripts.gt_install_original_particle108 import shader_meta_index
    batch_index = shader_meta_index(project/"Assets")
    for key,(name,raw) in replay(root/"gt-native-remaining-original/Raft_Data").items():
        target,_ = prior.traced_shader(project/"Assets",trace,key, batch_index=batch_index)
        old = prior.read_bounded(target,prior.MAX_SHADER)
        need(b"DummyShaderTextExporter" in old and
             prior.exported_shader_identity(old.decode("utf-8-sig")) == name and
             wanted.pop(prior.sha(name.encode()),None) == WEIGHTS[key[1]], "effect_identity")
        plan.append((target,old,raw))
    need(len({row[0] for row in plan}) == len(PINS), "effect_alias")
    result = prior.commit(plan,lambda: verify(project,wanted,protected))
    (root/"gt-effects-postrestore-safe.json").write_text(json.dumps(result,sort_keys=True))
    print("EFFECTS_SAME_EXPORT_INSTALLED",json.dumps(result["counts"],sort_keys=True))


if __name__=="__main__":
    mode,path=sys.argv[1:]
    if mode=="replay": replay(Path(path))
    elif mode=="install": install(Path(path))
    else: raise SystemExit(2)
