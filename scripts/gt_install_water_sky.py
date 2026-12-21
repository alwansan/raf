"""Replay exact Android-tested source shaders; install on same-export GUIDs only."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

from scripts.b45_install_original_blur import _atomic_replace_bytes, check_safe_ancestors
from scripts.gt_install_original_particle108 import MAX_SHADER, read_bounded, traced_shader
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.t3_audit_exported_material_programs import audit
from tools.gt_water_single_routes import recover as water
from tools.gt_skybox_compiler_control import shared_scalar as sky

# Exact candidate bytes independently decoded in Actions 50469818544 and 50469023559.
PINS = {
    853: "784af2d8882080a5fb1f1a6e583ab8bb2be17fd67bad248bbe9f351676065998",
    855: "cdc2f1b968be23e554ecb3b6220ede2e5fe02dc532e2afe4e5ce3f9af8332374",
    865: "4e3839965687651e8107acda0c51b8ebe67da63819946c06204432ba416e9133",
    884: "636f3e453f644d1da9e4f7b1557a87946a9d186c18bd5752e09bba4e007ac708",
    887: "629fe71db7184a5d0a84356a11e2bacbd401fe3a25f57a6c5d40fcf127b6fe1f",
    15: "94110d7e2339869033b9e2d73733dfc20ad556b108f71c4caf52d3b20612c414",
}
need = water.need
sha = sky.c.hash_bytes


def sky_candidate(owner, private):
    with owner.open("rb") as stream:
        obj = water.SerializedFile(water.EndianBinaryReader(stream)).objects[15]
        need(obj.type.name == "Shader" and sha(obj.get_raw_data()) == water.wrapper.OBJECT_SHA,
             "sky_original_object")
        tree = obj.read_typetree()
    link = water.linkage
    layout, body, layouts, named, signatures = link.prepare(tree, private, {})
    reference = link.baseline(private, signatures)
    if not link.compile_body(body, private, "plain", layouts, named, reference, {}):
        vs, fs = link.split_body(body)
        aligned, _ = link.align_fragment(vs, fs, reference[3], reference[4])
        body = water.isolated.isolated_body(vs, aligned)
        need(link.compile_body(body, private, "aligned", layouts, named, reference, {}), "sky_join")
    original = water.wrapper.attach(layout, body).encode()
    need(sha(original) == sky.c.ORIGINAL_SHA, "sky_original_wrapper")
    control = sky.c.remove_dxc(original)
    need(sha(control) == sky.CONTROL, "sky_compiler_control")
    return sky.bind(control, sky.FIELD)


def replay(data):
    with tempfile.TemporaryDirectory(prefix="verified-water-sky-") as tmp:
        root = Path(tmp)
        (root/"Assets").mkdir()
        water.stage(data/"resources.assets", root)
        shaders = {i: read_bounded(root/("Assets/w%d.shader" % i), MAX_SHADER)
                   for i in water.TARGETS}
        private = root/"sky"
        private.mkdir()
        shaders[15] = sky_candidate(data/"globalgamemanagers.assets", private)
        need({i: sha(raw) for i, raw in shaders.items()} == PINS, "android_shader_digest_drift")
        print("WATER_SKY_ANDROID_CANDIDATE_REPLAY_MATCH", len(shaders))
        return shaders


def check_after(project, wanted, protected):
    result = audit(project, rank_dummy_targets=True)
    c = result["counts"]
    need(result["dummy_shader_material_counts_by_name_digest"] == wanted, "dummy_identity_delta")
    need([c[k] for k in ("material_documents", "material_docs_using_Unity_builtin_Shader",
          "material_docs_using_local_custom_Shader", "material_docs_with_unknown_or_broken_Shader",
          "material_docs_using_dummy_Shader", "material_docs_using_non_dummy_Shader",
          "distinct_dummy_Shader_targets_referenced")] == [1536,750,786,0,92,694,31], "post29_counts")
    verify_protected(project, protected)
    return result


def verify_protected(project, protected):
    assets = project/"Assets"
    current = {}
    for path in assets.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".meta",".mat",".asset",".prefab",".unity"}:
            with path.open("rb") as f:
                current[str(path.relative_to(assets))] = hashlib.file_digest(f,"sha256").hexdigest()
    need(current == protected, "protected_asset_drift")


def commit(plan, verify):
    changed = []
    try:
        for target, before, candidate in plan:
            need(read_bounded(target, MAX_SHADER) == before, "target_changed")
            _atomic_replace_bytes(target, candidate, ".water-sky-")
            changed.append((target, before))
            need(read_bounded(target, MAX_SHADER) == candidate, "write_failed")
        return verify()
    except BaseException:
        for target, before in reversed(changed):
            _atomic_replace_bytes(target, before, ".water-sky-rollback-")
        raise


def install(root):
    root = check_safe_ancestors(root)
    project = root/"project/ExportedProject"
    trace = json.loads(read_bounded(root/"private-export-lineage.json", 40_000_000))
    before = json.loads(read_bounded(root/"gt-twentythree-shader-postrestore-quality.json", 65536))
    need(audit(project, rank_dummy_targets=True) == before, "post23_drift")
    protected = json.loads(read_bounded(root/"gt-full-smoke-private-unchanged-material-meta.json", 80_000_000))
    wanted = dict(before["dummy_shader_material_counts_by_name_digest"])
    plan = []
    from scripts.gt_install_original_particle108 import shader_meta_index
    batch_index = shader_meta_index(project/"Assets")
    for number, raw in replay(root/"gt-native-remaining-original/Raft_Data").items():
        owner = "globalgamemanagers.assets" if number == 15 else "resources.assets"
        target, meta = traced_shader(project/"Assets", trace, (owner, number), batch_index=batch_index)
        old = read_bounded(target, MAX_SHADER)
        name = exported_shader_identity(raw.decode("utf-8-sig"))
        need(name and exported_shader_identity(old.decode("utf-8-sig")) == name and
             b"DummyShaderTextExporter" in old and b"DummyShaderTextExporter" not in raw and
             wanted.pop(sha(name.encode()), None) == 1, "shader_identity")
        plan.append((target, old, raw))
    need(len({row[0] for row in plan}) == 6, "target_alias")
    report = commit(plan, lambda: check_after(project, wanted, protected))
    (root/"gt-post29-water-sky-safe.json").write_text(json.dumps(report, sort_keys=True))
    print("WATER_SKY_SAME_EXPORT_INSTALLED", json.dumps(report["counts"], sort_keys=True))


if __name__ == "__main__":
    mode, path = sys.argv[1:]
    if mode == "replay":
        replay(Path(path))
    elif mode == "install":
        install(Path(path))
    else:
        raise SystemExit(2)
