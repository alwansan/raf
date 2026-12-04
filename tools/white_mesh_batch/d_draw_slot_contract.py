"""Fail-closed, source-free contract for a future D original-renderer draw.

The caller must first authenticate source/export identity, all ordered material
edges, all mesh fields and the dependency receipts. This helper is NOT that
authentication, an editor draw, or a claim of pixel attribution to a submesh.
Only a whole-renderer shader-only A/B/A diagnostic is admitted. Unsupported
slot/submesh layouts must be reported, never normalized or reassigned.
"""
import re

HEX = re.compile(r"[0-9a-f]{64}\Z")
MAX_SLOTS = 64

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def integer(x):
    return type(x) is int

def plan(source_edges, exported_source_edges, target_slot, source_ranges,
         export_ranges, index_format, index_bytes, vertex_count):
    # exported_source_edges are resolved through authenticated W1/renderer
    # joins, NOT filenames, GUID similarity, names, or ordinal guessing.
    need(type(source_edges) in (tuple, list) and
         type(exported_source_edges) in (tuple, list) and
         1 <= len(source_edges) == len(exported_source_edges) <= MAX_SLOTS,
         "draw_ordered_edges")
    # Validate both sides before equality: bool/int equality in Python must
    # never let a malformed exported identity through. Canonicalize only
    # sequence representation, not owner names, IDs or slot order.
    def exact_edges(edges):
        need(all(type(k) in (tuple, list) and len(k) == 2 and
                 type(k[0]) is str and k[0] and integer(k[1]) and k[1] != 0
                 for k in edges), "draw_null_or_untyped_edge")
        return tuple(tuple(k) for k in edges)
    source_edges, exported_source_edges = exact_edges(source_edges), exact_edges(exported_source_edges)
    need(source_edges == exported_source_edges, "draw_ordered_edges")
    need(integer(target_slot) and 0 <= target_slot < len(source_edges) and
         source_edges.count(source_edges[target_slot]) == 1,
         "draw_target_slot_not_unique")
    need(type(source_ranges) in (tuple, list) and
         type(export_ranges) in (tuple, list) and
         len(source_ranges) == len(export_ranges) == len(source_edges),
         "draw_slot_submesh_count")
    need(integer(index_format) and index_format in (0, 1) and
         integer(index_bytes) and index_bytes > 0 and
         integer(vertex_count) and vertex_count > 0, "draw_mesh_descriptor")
    width = (2, 4)[index_format]
    need(index_bytes % width == 0, "draw_index_extent")
    intervals = []
    for s, e in zip(source_ranges, export_ranges, strict=True):
        need(type(s) in (list, tuple) and type(e) in (list, tuple) and
             len(s) == len(e) == 6 and
             all(integer(x) for x in (*s, *e)) and tuple(s) == tuple(e),
             "draw_submesh_descriptor_drift")
        first, count, topology, base, first_vertex, vertices = s
        # Restrict this diagnostic to original nonempty triangle submeshes.
        need(topology == 0 and count > 0 and count % 3 == 0 and
             first >= 0 and first % width == 0 and
             first + count * width <= index_bytes and
             0 <= base < vertex_count and
             0 <= first_vertex < vertex_count and vertices > 0 and
             first_vertex + vertices <= vertex_count, "draw_submesh_extent")
        intervals.append((first, first + count * width))
    ordered = sorted(intervals)
    need(all(a[1] <= b[0] for a, b in zip(ordered, ordered[1:])),
         "draw_overlapping_index_ranges")
    # These ordinal descriptors are private stage inputs; do not publish
    # them as original game data or use them to alter the real graph.
    return {"target_slot": target_slot, "slot_count": len(source_edges),
            "submesh_ranges": [list(x) for x in source_ranges],
            "index_format": index_format,
            "scope": "WHOLE_RENDERER_ONLY"}

def verify_phase_contract(plan_row, states, closed_slots):
    """Check private snapshots; dependency closure is a caller-side proof.

    Every state includes ordered material SHA256, ordered material-meta SHA256,
    ordered shader SHA256 and ordered shader-meta SHA256. The target shader
    alone changes in B; original graph identity is independently checked by
    the editor. No claim that SHA snapshots alone prove GPU behavior.
    """
    n, target = plan_row["slot_count"], plan_row["target_slot"]
    need(plan_row["scope"] == "WHOLE_RENDERER_ONLY" and
         type(n) is int and 1 <= n <= MAX_SLOTS and
         type(target) is int and 0 <= target < n, "draw_plan_scope")
    need(type(closed_slots) in (set, frozenset) and
         all(type(x) is int for x in closed_slots) and
         closed_slots == set(range(n)), "draw_dependency_closure_required")
    need(type(states) is list and len(states) == 3 and
         [s.get("state") for s in states] == ["A", "B", "A2"],
         "draw_phase_population")
    fields = ("material_sha", "material_meta_sha", "shader_sha", "shader_meta_sha")
    for s in states:
        need(all(type(s.get(f)) is list and len(s[f]) == n and
                 all(type(x) is str and HEX.fullmatch(x) for x in s[f])
                 for f in fields), "draw_phase_schema")
    a, b, a2 = states
    need(all(a[f] == a2[f] for f in fields), "draw_phase_rollback")
    need(all(a[f] == b[f] for f in fields if f != "shader_sha"),
         "draw_nonshader_drift")
    need(sum(x == a["shader_meta_sha"][target] for x in a["shader_meta_sha"]) == 1,
         "draw_target_shader_shared_with_other_slot")
    need([i for i in range(n) if a["shader_sha"][i] != b["shader_sha"][i]] == [target],
         "draw_shader_only_delta")
    return {"slot_count": n, "non_target_slots": n - 1,
            "ordered_dependency_snapshots_exact": True,
            "target_only_shader_byte_delta": True,
            "rollback_exact": True, "pixel_attribution_verified": False,
            "gameplay_verified": False}
