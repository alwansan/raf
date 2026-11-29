"""Join exact managed activation call shapes to authenticated emitter scene receivers.
A serialized pointer and a callsite are not execution or natural activation proof.
No original assembly execution; only anonymous aggregate counts leave the runner.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from tools.gt_particle108_native_route import camera_caller_join as camera, emitter, emitter_scene_context as ctx

need = ctx.need
GO = "UnityEngine.GameObject"
PS = "UnityEngine.ParticleSystem"
TF = "UnityEngine.Transform"
ACTIONS = {"setactive_true", "play_noarg", "play_bool_true", "play_bool_false"}
ORIGINS = {"same_this_gameobject", "same_this_serialized_field", "same_this_serialized_component_gameobject"}

def exact_pointer(value, expected, kind):
    if type(value) is not dict or set(value) != {"m_FileID", "m_PathID"} or any(type(v) is not int for v in value.values()):
        return "unproven", None
    if value["m_PathID"] == 0:
        return "null", None
    if value["m_FileID"] != 0:
        return "external", None
    pid = value["m_PathID"]
    if kind(pid) != expected:
        return "wrong_class", None
    return "exact_local", pid

def classify_setactive(pid, chains, inactive, unknown):
    hits = {e for e, chain in chains.items() if pid in chain}
    if not hits:
        return "other_gameobject", set(), set()
    blocked = {e for e in hits if pid in inactive[e]}
    sole = {e for e in blocked if inactive[e] == {pid} and not unknown[e]}
    return ("inactive_chain_member" if blocked else "chain_member_not_inactive"), blocked, sole

def validate_private(data):
    need(data["status"] == "PRIVATE_EXACT_ACTIVATION_CALLS" and
         data["source_methods_with_body"] == 19118 and data["source_instructions"] == 491490, "source_il_scope")
    counts, shapes, rows = data["typed_calls"], data["receiver_shapes"], data["rows"]
    need(type(counts) is dict and type(shapes) is dict and type(rows) is list, "private_population")
    known_actions = ACTIONS | {"setactive_false", "setactive_unknown", "play_bool_unknown"}
    need(set(counts) <= known_actions and set(shapes) <= ORIGINS | {"unproven_or_nonactivating"} and
         all(type(n) is int and 0 <= n <= 491490 for n in [*counts.values(), *shapes.values()]) and
         sum(counts.values()) == sum(shapes.values()) and
         len(rows) == sum(shapes.get(k, 0) for k in ORIGINS), "private_conservation")
    action_counts, origin_counts = Counter(), Counter()
    for r in rows:
        need(type(r) is dict and set(r) == {"ns", "name", "action", "origin", "field", "target_type"} and
             type(r["ns"]) is str and len(r["ns"]) <= 512 and type(r["name"]) is str and 0 < len(r["name"]) <= 256 and
             r["action"] in ACTIONS and r["origin"] in ORIGINS, "private_row")
        origin, target, action = r["origin"], r["target_type"], r["action"]
        if origin == "same_this_gameobject":
            need(r["field"] is None and target == GO and action == "setactive_true", "same_this_shape")
        else:
            need(type(r["field"]) is str and 0 < len(r["field"]) <= 256, "field_shape")
            if origin == "same_this_serialized_component_gameobject":
                need(target in (TF, PS) and action == "setactive_true", "component_shape")
            else:
                need(target == (GO if action == "setactive_true" else PS), "direct_shape")
        action_counts[action] += 1
        origin_counts[origin] += 1
    need(all(n <= counts.get(k, 0) for k, n in action_counts.items()) and
         all(n == shapes.get(k, 0) for k, n in origin_counts.items()), "row_conservation")
    return rows

def inspect(original, manifest_path, private):
    import UnityPy
    from scripts.w1_stage_zip2_owners import fingerprint
    from scripts.b21_scene_lightmap_links import PIN, verify_source
    from scripts.t2_foam_original_manifest_pptr import parse_original_manifest
    from scripts.t2_original_monoscript_managed_class_bridge import unique_original_source_rows, normalized_script_record
    from scripts.t2_original_monoscript_target_join import match_private_external_to_original_manifest
    from scripts.t2_original_opaque_monoscript_head import script_header_ptr

    rows = validate_private(private)
    manifest = parse_original_manifest(manifest_path)
    mono, dll = unique_original_source_rows(manifest)
    for p in (mono, dll):
        need(fingerprint(original/p["path"]) == (p["bytes"], p["sha256"]), "source_owner_fingerprint")
    script_file = UnityPy.load(str(original/mono["path"])).file
    targets = {}
    for obj in script_file.objects.values():
        if obj.type.name == "MonoScript":
            try:
                targets[obj.path_id] = normalized_script_record(obj.read_typetree(check_read=False))
            except Exception:
                targets[obj.path_id] = None
    need(len(targets) >= 473, "mono_target_population")

    selected = {}
    receipt = emitter.census(original, manifest_path, private_rows=selected)
    need(receipt["status"] == emitter.STATUS and len(selected) == 12, "selected_emitter_scope")
    owners = {k[0] for k in selected}
    need(len(owners) == 1, "selected_scene_scope")
    owner = next(iter(owners))
    p = original/"Raft_Data"/owner
    verify_source(p, PIN[owner])
    scene = UnityPy.load(str(p)).file
    objs = scene.objects
    externals = [x.path for x in scene.externals]
    cache = {}
    def kind(pid):
        x = objs.get(pid)
        return x.type.name if x is not None else None
    def read(pid, cls):
        need(kind(pid) == cls, "scene_class")
        if pid not in cache:
            cache[pid] = objs[pid].read_typetree(check_read=False)
        return cache[pid]

    chains, inactive, unknown = {}, {}, {}
    selected_ps = {}
    for key, row in selected.items():
        gid = row["go_key"][1]
        ps = row["particle_key"][1]
        need(row["go_key"][0] == owner and row["particle_key"][0] == owner and kind(ps) == "ParticleSystem", "emitter_owner")
        need(ctx.hierarchy(gid, read, kind)[0] == 0, "prior_inactive_hierarchy")
        chain = camera.ancestors_of(gid, read, kind)
        chains[key] = chain
        inactive[key] = {g for g in chain if ctx.bit(read(g,"GameObject").get("m_IsActive")) == 0}
        unknown[key] = {g for g in chain if ctx.bit(read(g,"GameObject").get("m_IsActive")) is None}
        need(inactive[key], "prior_inactive_member")
        selected_ps.setdefault(ps, set()).add(key)

    relevant = {(r["ns"], r["name"]) for r in rows}
    components = defaultdict(list)
    mono_counts = Counter()
    for obj in objs.values():
        if obj.type.name != "MonoBehaviour":
            continue
        mono_counts["total"] += 1
        try:
            h = obj.parse_monobehaviour_head()
            go = getattr(h, "m_GameObject", None)
            fid, gid = getattr(go, "m_FileID", None), getattr(go, "m_PathID", None)
            need(type(fid) is int and fid == 0 and type(gid) is int and gid != 0 and
                 obj.path_id in ctx.members(read(gid,"GameObject")), "component_reciprocal")
        except Exception:
            mono_counts["owner_unresolved"] += 1
            continue
        try:
            fid, pid = script_header_ptr(h)
            need(0 < fid <= len(externals) and pid > 0, "script_pointer")
            category, row = match_private_external_to_original_manifest(externals[fid-1], manifest)
            need(category == "unique" and row["path"] == mono["path"], "script_owner")
            record = targets.get(pid)
            need(record is not None, "script_metadata")
        except Exception:
            mono_counts["script_unresolved"] += 1
            continue
        if record[0] not in ("Assembly-CSharp","Assembly-CSharp.dll"):
            mono_counts["other_assembly"] += 1
            continue
        mono_counts["assembly_csharp"] += 1
        key = (record[1],record[2])
        if key in relevant:
            components[key].append((obj,h,gid,fid,pid))
    need(mono_counts["total"] == sum(mono_counts[k] for k in ("owner_unresolved","script_unresolved","other_assembly","assembly_csharp")), "mono_conservation")

    row_counts, pair_counts, candidate_callers = Counter(), Counter(), Counter()
    blockers, sole_blockers, active_caller_sole, plays = set(), set(), set(), set()
    for r in rows:
        key = (r["ns"],r["name"])
        matches = components.get(key, [])
        row_counts["scene_type_matched" if matches else "scene_type_unobserved"] += 1
        for obj,h,gid,fid,pid in matches:
            pair_counts["total"] += 1
            if r["origin"] == "same_this_gameobject":
                target = gid
            else:
                try:
                    t = obj.read_typetree(check_read=True)
                    need(t["m_Script"] == {"m_FileID":fid,"m_PathID":pid} and ctx.local(t["m_GameObject"]) == gid, "tree_header_identity")
                except Exception:
                    pair_counts["custom_tree_unavailable"] += 1
                    continue
                if r["field"] not in t:
                    pair_counts["serialized_field_unavailable"] += 1
                    continue
                expected = {GO:"GameObject", PS:"ParticleSystem", TF:"Transform"}[r["target_type"]]
                category,target = exact_pointer(t[r["field"]], expected, kind)
                if category != "exact_local":
                    pair_counts["field_"+category] += 1
                    continue
                if r["origin"] == "same_this_serialized_component_gameobject":
                    try:
                        comp = target
                        target = ctx.local(read(comp,expected)["m_GameObject"])
                        need(comp in ctx.members(read(target,"GameObject")), "target_component_backlink")
                    except Exception:
                        pair_counts["component_target_unproven"] += 1
                        continue
            if r["action"] == "setactive_true":
                category, hit, sole = classify_setactive(target, chains, inactive, unknown)
                pair_counts[category] += 1
                blockers.update(hit)
                sole_blockers.update(sole)
                if hit:
                    try:
                        active = ctx.hierarchy(gid,read,kind)[0]
                        enabled = ctx.bit(getattr(h,"m_Enabled",None))
                    except Exception:
                        active = enabled = None
                    caller_state = "inactive_or_disabled" if 0 in (active,enabled) else "active_and_enabled" if active == enabled == 1 else "unknown"
                    candidate_callers[caller_state] += 1
                    if caller_state == "active_and_enabled":
                        active_caller_sole.update(sole)
            else:
                hit = selected_ps.get(target,set())
                pair_counts["selected_particle_play" if hit else "other_particle_play"] += 1
                plays.update(hit)
    need(row_counts["scene_type_matched"] + row_counts["scene_type_unobserved"] == len(rows), "row_scope_conservation")
    need(pair_counts["total"] == sum(v for k,v in pair_counts.items() if k!="total"), "pair_conservation")
    return dict(status="OBSERVED_PARTICLE108_STATIC_ACTIVATION_RECEIVER_JOIN",
        typed_calls=private["typed_calls"],receiver_shapes=private["receiver_shapes"],source_mono_counts=dict(mono_counts),
        callsite_type_counts=dict(row_counts),callsite_component_pair_counts=dict(pair_counts),
        candidate_caller_serialized_state=dict(candidate_callers),
        selected_emitters=12,selected_inactive_hierarchies=12,
        inactive_member_counts_per_emitter=dict(Counter(str(len(v)) for v in inactive.values())),
        selected_emitters_with_static_setactive_blocker_receiver=len(blockers),
        selected_emitters_with_static_sole_blocker_receiver=len(sole_blockers),
        selected_emitters_with_static_sole_blocker_receiver_and_saved_active_enabled_caller=len(active_caller_sole),
        selected_emitters_with_static_play_receiver=len(plays),
        original_natural_activation_verified=False,actual_game_quality_verified=False,
        original_runtime_depth_bound=False,runtime_keyword_selection_verified=False,
        black_fire_restored=False,android_device=False,production=False,XAPK=False,private_payload_published=False)

def main():
    p=argparse.ArgumentParser()
    for key in ("original","manifest","private","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    try:
        need(not a.out.exists() and not a.out.resolve().is_relative_to(a.original.resolve()), "safe_output")
        result=inspect(a.original,a.manifest,json.loads(a.private.read_text()))
        a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
        print("GT_PARTICLE108_ACTIVATION_RECEIVER_JOIN "+json.dumps(result,sort_keys=True))
        return 0
    except Exception as e:
        print("GT_PARTICLE108_ACTIVATION_RECEIVER_JOIN_FAILURE "+type(e).__name__)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
