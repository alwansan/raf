"""Source-bound ForwardBase keyword diagnostic, not original shader installation.

Select the highest-weight native Material from the same SHA-pinned bounded
source graph. Probe only the original pass keyword universe using an authored
marker and actual camera draws; no synthetic selector, DXBC translation,
production change or device acceptance. All source names stay private.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

SCENARIOS = ("baseline", "lightmap", "directional", "restored", "fog", "final")
HISTORY = Path("clients/GT/evidence/20261113_original_921_routes_layout_parameters.json")
HISTORY_BLOB = "91c2bf852287739623ca50bfb717bb4e599840e6"
STATUS = "OBSERVED_SOURCE_ROUTE_CAMERA_CONTEXT"

def need(ok, code):
    if not ok:
        raise ValueError(code)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def masks(row):
    names = sorted(x["name"] for x in row["keyword_universe"])
    need(len(names) == len(set(names)) == 5 and all(
        re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", n) for n in names),
        "original_keyword_universe")
    def encode(bits):
        need(len(bits) == len(set(bits)) and set(bits) <= set(names), "route_bits")
        return sum(1 << names.index(n) for n in bits)
    paired = sorted(encode(x["enabled"]) for x in row["routes"])
    orphan = sorted(encode(x) for x in row["unmatched_vertex_keywords"])
    need(len(set(paired)) == len(paired) == 8 and
         len(set(orphan)) == len(orphan) == 8 and
         not set(paired) & set(orphan), "original_route_population")
    return names, paired, orphan

def marker(names):
    need(len(names) == len(set(names)) == 5 and all(
        re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", n) for n in names),
        "marker_keyword_names")
    def function(name, keys):
        body = ["float " + name + "() { float x=0;"]
        for i, key in enumerate(keys):
            body += ["#if defined(" + key + ")", "x += " + str(1 << i) + ".0;", "#endif"]
        return "\n".join(body + ["return x; }"])
    # Built-in pragmas deliberately do not force every source set to exist.
    # A missing or additional source bit is classified, never mapped to route 0.
    return """Shader "Hidden/GTSourceRouteCameraMarker" {
SubShader { Pass {
Tags { "LightMode" = "ForwardBase" }
Cull Off ZWrite On ZTest LEqual Blend Off
CGPROGRAM
#pragma target 4.5
#pragma vertex vert
#pragma fragment frag
#pragma multi_compile_fwdbase
#pragma multi_compile_fog
#pragma multi_compile_instancing
#include "UnityCG.cginc"
""" + function("GTSourceMask", names) + "\n" + function("GTControlMask", [
        "LIGHTMAP_ON", "DIRLIGHTMAP_COMBINED", "FOG_LINEAR"]) + """
struct Input { float4 vertex:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
struct Output { float4 pos:SV_POSITION; nointerpolation float mask:TEXCOORD0; };
Output vert(Input v) {
    UNITY_SETUP_INSTANCE_ID(v);
    Output o; o.pos=UnityObjectToClipPos(v.vertex); o.mask=GTSourceMask(); return o;
}
float4 frag(Output i):SV_Target { return float4(i.mask,GTSourceMask(),GTControlMask(),1.0); }
ENDCG
} } Fallback Off }
"""

def stage(a, marker_factory=marker):
    from scripts import t3_original_renderer_shader_impact as scenes
    from scripts import t3_original_top_shader_dxbc_feasibility as top
    from scripts.gt_original_921_all_variants import authenticated_shader_reader, enumerate_all
    from scripts.gt_original_921_keyword_routes import keyword_routes
    from scripts.w1_recover_graphics_programs import decoded_platforms, records
    from scripts.w1_recover_depth_passes import linked_program, stage_variants, variant_key
    from tools.gt_top_original_renderer import probe
    raw = HISTORY.read_bytes()
    need(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == HISTORY_BLOB,
         "historical_receipt_pin")
    historical = json.loads(raw)["source_keyword_route_coverage"]
    use = {}
    source_report = scenes.load_original(a.original, a.manifest, private_slot_counts=use)
    shader = top.selected_high_use(use, source_report)
    candidates, counts = probe.source_candidates(a.original, shader, source_only=True)
    freq = Counter(v[0] for v in candidates)
    need(len(candidates) == 855 and len(freq) == 41 and max(freq.values()) == 118,
         "original_cohort_population")
    selected = min(candidates, key=lambda v: (-freq[v[0]], v[0], v[1]))
    tree = authenticated_shader_reader(a.original)(shader)
    tables = [records(parts) for platform, parts in decoded_platforms(tree) if platform == 4]
    need(len(tables) == 1, "original_platform")
    pairs, orphans, passes, unique = enumerate_all(tree["m_ParsedForm"], tables[0],
        variants=stage_variants, permutation=variant_key, linker=linked_program)
    packet, stats = keyword_routes(tree["m_ParsedForm"], pairs, orphans, passes)
    need((len(packet), len(pairs), len(orphans), len(unique)) == (4, 33, 8, 58),
         "original_program_population")
    for key in ("source_exact_keyword_routes_by_pass", "source_keyword_universe_size_by_pass",
                "source_unmatched_vertex_keyword_sets_by_pass"):
        need(stats[key] == historical[key], "original_historical_route_shape")
    pass0 = [p for p in passes if p["subshader"] == 0 and p["pass"] == 0]
    need(len(pass0) == 1, "source_pass_identity")
    tags = pass0[0]["original_state"]["m_Tags"]["tags"]
    lm = [v for k, v in tags if k.casefold() == "lightmode"]
    need(len(lm) == 1 and lm[0].casefold() == "forwardbase", "source_pass_lightmode")
    row = [p for p in packet if p["subshader"] == 0 and p["pass"] == 0]
    need(len(row) == 1, "source_route_identity")
    names, paired, orphan = masks(row[0])
    need(all(not (set(names) & probe.keywords(v[3])) for v in candidates),
         "saved_projection_not_empty")
    need(not (set(names) & probe.keywords(selected[3])), "selected_saved_projection")
    need(not a.private.exists() and not a.unity_project.exists(), "fresh_stage")
    a.private.mkdir(mode=0o700)
    shader_bytes = marker_factory(names).encode()
    (a.private / "marker.shader.bytes").write_bytes(shader_bytes)
    cfg = dict(run_id=a.run_id, shader_sha=sha(shader_bytes), paired=paired, orphan=orphan,
               source_keyword_count=5, sample_renderer_weight=118, cohort_materials=41,
               cohort_renderers=855, saved_projection_count=0)
    (a.private / "expected.json").write_text(json.dumps(cfg))
    root = a.unity_project
    files = {
        "Assets/Editor/SelectedArrayUnity.cs": (Path(__file__).parent / "SelectedArrayUnity.cs").read_bytes(),
        "Packages/manifest.json": b'{"dependencies":{}}\n',
        "ProjectSettings/ProjectVersion.txt": b"m_EditorVersion: 2021.3.45f2\n",
        "ProjectSettings/ProjectSettings.asset": b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTSourceRouteCamera\n  m_ActiveColorSpace: 1\n"}
    for rel, data in files.items():
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    print("GT_TOP_ENGINE_CONTEXT_STAGE " + json.dumps(dict(status="PREPARED_ONLY",
        cohort_materials=41, cohort_renderers=855, selected_renderer_weight=118,
        source_pass_pairs=8, source_pass_vertex_only=8, source_keyword_count=5,
        source_saved_projection_count=0, no_retranslation=True, no_export_replay=True,
        authored_marker_only=True)))

def classify(mask, paired, orphan):
    need(type(mask) is int and 0 <= mask < 32, "actual_source_mask_range")
    return "paired" if mask in paired else "vertex_only" if mask in orphan else "unmapped"

def summarize(cfg, rows):
    need(cfg["source_keyword_count"] == 5 and cfg["sample_renderer_weight"] == 118 and
         cfg["saved_projection_count"] == 0 and cfg["cohort_materials"] == 41 and
         cfg["cohort_renderers"] == 855, "source_sample_identity")
    paired, orphan = cfg["paired"], cfg["orphan"]
    need(len(set(paired)) == len(paired) == 8 and len(set(orphan)) == len(orphan) == 8
         and not set(paired) & set(orphan) and all(type(x) is int and 0 <= x < 32
         for x in paired + orphan), "source_masks_invalid")
    need([r["name"] for r in rows] == list(SCENARIOS), "scenario_order")
    for r in rows:
        need(r["calibrated_pixels"] == 16 and r["unchanged_material_keywords"] is True and
             type(r["vertex"]) is int and r["vertex"] == r["fragment"] and
             type(r["control"]) is int and 0 <= r["control"] < 8, "camera_marker_invalid")
    # Independent lightmap/fog macros are calibration observations, not source
    # route guesses. A renderer setting alone is never accepted as selection.
    base = rows[0]
    baseline_restored = all((rows[i]["vertex"], rows[i]["control"]) ==
                           (base["vertex"], base["control"]) for i in (3, 5))
    control_changes = [
        not (base["control"] & 1) and bool(rows[1]["control"] & 1),
        (rows[2]["control"] & 3) == 3 and not (rows[1]["control"] & 2),
        not (base["control"] & 4) and bool(rows[4]["control"] & 4),
    ]
    observations = []
    for r in rows:
        observations.append(dict(scenario=r["name"], classification=classify(r["vertex"], paired, orphan),
            source_bits_enabled=r["vertex"].bit_count(), source_bits_changed_from_baseline=(r["vertex"] ^ base["vertex"]).bit_count(),
            lightmap_macro=bool(r["control"] & 1), directional_lightmap_macro=bool(r["control"] & 2),
            linear_fog_macro=bool(r["control"] & 4)))
    changed_pairs = sum(positive and r["vertex"] != base["vertex"] and
                        classify(r["vertex"], paired, orphan) == "paired"
                        for positive, r in zip(control_changes, (rows[1], rows[2], rows[4])))
    accepted = baseline_restored and classify(base["vertex"], paired, orphan) == "paired" and changed_pairs > 0
    return dict(status=STATUS if accepted else "INCONCLUSIVE_SOURCE_ROUTE_CAMERA_CONTEXT",
                observations=observations, baseline_restored=baseline_restored,
                independent_control_changes=sum(control_changes), changed_paired_contexts=changed_pairs,
                unchanged_material_keywords=True, authored_camera_marker_only=True,
                original_game_shader_executed=False, runtime_keyword_selection_verified=False,
                white_mesh_repair_verified=False, android_device=False, production=False, XAPK=False)

def verify(a):
    result = dict(status="INCONCLUSIVE", original_game_shader_executed=False,
                  runtime_keyword_selection_verified=False, white_mesh_repair_verified=False,
                  android_device=False, production=False, XAPK=False)
    try:
        cfg = json.loads((a.private / "expected.json").read_text())
        need(cfg["run_id"] == a.run_id and
             sha((a.private / "marker.shader.bytes").read_bytes()) == cfg["shader_sha"], "stage_identity")
        need((a.private / "editor-output-private").read_text().strip() == a.run_id and
             (a.private / "editor.log").is_file(), "private_log_guard")
        raw = json.loads((a.private / "receipt.json").read_text())
        need(raw["run_id"] == a.run_id and raw["status"] == "OBSERVED" and a.exit_code == 0 and
             raw["backend"] == "Vulkan" and raw["version"] == "2021.3.45f2" and
             raw["shader_errors"] == 0 and raw["private_log_guard"] is True, "editor_receipt")
        result = summarize(cfg, raw["rows"])
    except Exception as exc:
        result["failure_type"] = type(exc).__name__
    a.out.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print("GT_TOP_ENGINE_CONTEXT_RESULT " + json.dumps(result, sort_keys=True))
    return 0 if result["status"] == STATUS else 2

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("stage", "verify"))
    for key in ("original", "manifest", "unity-project", "private", "out"):
        p.add_argument("--" + key, type=Path)
    p.add_argument("--run-id", required=True)
    p.add_argument("--exit-code", type=int, default=2)
    a = p.parse_args()
    if a.mode == "verify":
        return verify(a)
    try:
        stage(a)
        return 0
    except Exception as exc:
        print("GT_TOP_ENGINE_CONTEXT_STAGE " + json.dumps(dict(status="INCONCLUSIVE", failure_type=type(exc).__name__)))
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
