#!/usr/bin/env python3
"""T3: real original 6-scene Renderer→Material→Shader48 use-frequency census.

Do not equate source Renderer slot counts with GPU draw calls, visibility or
post-vendor Dummy Shader GUIDs. This joins authentic original one-based PPtrs,
not names inferred from exported ShaderLab. No private asset names/IDs are
published; only source *owner basenames* already public in ZIP2 and counts.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path, PurePosixPath

from scripts.b03_original_renderer_materials import (
    RENDERER_CLASSES, analyze_scene, manifest_provider_basename_counts,
    pointer_shape, SourceError,
)
from scripts.b21_scene_lightmap_links import PIN as SCENE_PINS, verify_source
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.w1_stage_zip2_owners import fingerprint

MATERIAL_OWNERS=("resources.assets","sharedassets0.assets","sharedassets1.assets")
SHADER_OWNERS_SELECTED=(*MATERIAL_OWNERS,"sharedassets6.assets")
BUILTIN_NAMES=frozenset(("unity_builtin_extra","unity default resources","unity_default_resources"))
SCENE_RENDERERS=1495
SCENE_MATERIAL_SLOTS=1639
SCENE_NONNULL_SLOTS=1635
SCENE_NULL_SLOTS=4
MAX_SCOPE=200000
STATUS="AUTHENTIC_SIX_SCENE_RENDERER_SHADER_USE_FREQUENCY_VERIFIED"


def band(n:int):
    if type(n) is not int or n <= 0:
        raise ValueError("invalid_original_Shader_use_count")
    return "1" if n==1 else "2-4" if n<=4 else "5-16" if n<=16 else "17+"


def summarize(original_edges:list, materials:dict, typed_shaders:dict,
              *, expected_slots:int=SCENE_MATERIAL_SLOTS,
              expected_nonnull:int=SCENE_NONNULL_SLOTS,
              source_sha_authenticated:bool=False,
              private_slot_counts:dict|None=None,
              private_particle_slot_counts:dict|None=None,
              private_particle_materials:dict|None=None):
    """Pure original-source join: edge=(scene,pid,renderer-class,material-key|None)."""
    if (not isinstance(original_edges,list) or not isinstance(materials,dict)
        or not isinstance(typed_shaders,dict) or len(original_edges)!=expected_slots
        or expected_nonnull<0 or expected_nonnull>expected_slots):
        raise ValueError("incomplete_original_6_scene_material_scope")
    expected_owner_set=set(MATERIAL_OWNERS)
    shader_owner_set=set(SHADER_OWNERS_SELECTED)
    slot_by_shader=Counter()
    renderers_by_shader=defaultdict(set)
    materials_by_shader=defaultdict(set)
    distinct_renderers=set()
    count=Counter()
    used_materials=set()
    by_shader_owner=defaultdict(Counter)
    # Only Unity engine Renderer class labels/counts may leave the runner.
    # Shader identity and per-scene object IDs remain private in these maps.
    source_slots_by_class=Counter()
    source_renderers_by_class=defaultdict(set)
    typed_shader_slots_by_class=Counter()
    typed_shader_class_slots=defaultdict(Counter)
    typed_shader_class_renderers=defaultdict(lambda: defaultdict(set))
    particle_shader_materials=defaultdict(set)  # PRIVATE Material owner and PathID only
    for row in original_edges:
        if not isinstance(row,tuple) or len(row)!=4:
            raise ValueError("malformed_original_renderer_material_edge")
        scene,pid,kind,material=row
        if (scene not in SCENE_PINS or type(pid) is not int or pid<=0
            or kind not in RENDERER_CLASSES):
            raise ValueError("invalid_original_renderer_identity")
        renderer=(scene,pid)
        distinct_renderers.add(renderer)
        source_slots_by_class[kind]+=1
        source_renderers_by_class[kind].add(renderer)
        count["original_material_slots"]+=1
        if material is None:
            count["original_null_material_slots"]+=1
            continue
        if (not isinstance(material,tuple) or len(material)!=2
            or material[0] not in expected_owner_set
            or type(material[1]) is not int or material[1]<=0):
            raise ValueError("unverified_original_material_target_owner")
        count["original_nonnull_material_slots"]+=1
        if material not in materials:
            raise ValueError("original_material_target_missing_class21")
        used_materials.add(material)
        shader=materials[material]
        if shader is None:
            count["original_Material_with_null_Shader_slots"]+=1
            continue
        if (not isinstance(shader,tuple) or len(shader)!=2
            or type(shader[0]) is not str or not shader[0]
            or type(shader[1]) is not int or shader[1]<=0):
            raise ValueError("malformed_original_Material_Shader_pointer")
        if shader[0] in shader_owner_set:
            if shader not in typed_shaders:
                raise ValueError("original_Shader48_target_missing_or_wrong_type")
            shdata=typed_shaders[shader]
            if (not isinstance(shdata,dict)
                or type(shdata.get("subshaders")) is not int
                or type(shdata.get("passes")) is not int
                or shdata["subshaders"]<0 or shdata["passes"]<0):
                raise ValueError("malformed_original_typed_Shader48_parsed_structure")
            count["original_slots_to_verified_Shader48"]+=1
            typed_shader_slots_by_class[kind]+=1
            typed_shader_class_slots[shader][kind]+=1
            typed_shader_class_renderers[shader][kind].add(renderer)
            if kind=="ParticleSystemRenderer":
                particle_shader_materials[shader].add(material)
            count["original_slots_to_verified_multi_pass_Shader48"]+=int(shdata["passes"]>1)
        elif shader[0].lower() in BUILTIN_NAMES:
            count["original_slots_to_unstaged_Unity_engine_Shader"]+=1
        else:
            count["original_slots_to_unstaged_other_Shader"]+=1
        slot_by_shader[shader]+=1
        renderers_by_shader[shader].add(renderer)
        materials_by_shader[shader].add(material)
        by_shader_owner[shader[0]]["material_slots"]+=1
    if (count["original_material_slots"]!=expected_slots
        or count["original_nonnull_material_slots"]!=expected_nonnull
        or count["original_null_material_slots"]!=expected_slots-expected_nonnull):
        raise ValueError("original_B03_renderer_material_accounting_drift")
    # Keep private tuples only in memory; no per-target identity commitment,
    # hashes, original names, GUID or individual serialized IDs in report.
    freq=Counter(band(n) for n in slot_by_shader.values())
    uniq_renderer_freq=Counter(band(len(renderers_by_shader[k])) for k in slot_by_shader)
    typed_keys={key for key in slot_by_shader if key in typed_shaders}
    raw_sorted=sorted(slot_by_shader.values(), reverse=True)
    verified_sorted=sorted((slot_by_shader[k] for k in typed_keys),reverse=True)
    # Separate material-slot multiplicity from distinct Renderer object count.
    # A scene may use the SAME source Shader in multiple material slots on
    # ONE Renderer; neither quantity is a GPU draw-call count.
    high=verified_sorted[0] if verified_sorted else 0
    winners=[k for k in typed_keys if slot_by_shader[k]==high]
    high_unique=bool(high and len(winners)==1)
    highest_slots_by_class=(dict(sorted(typed_shader_class_slots[winners[0]].items()))
                            if high_unique else {})
    highest_renderers_by_class=(
        {kind:len(ids) for kind,ids in sorted(
            typed_shader_class_renderers[winners[0]].items())}
        if high_unique else {})
    # PRIVATE Shader48 keys are used only to group ParticleSystemRenderer source
    # slots. Public result has anonymous descending slot counts and, only
    # where the highest rank is unique, its global slot/pass totals.
    per_class_source_counts=defaultdict(Counter)
    for shader,classes in typed_shader_class_slots.items():
        for kind,n in classes.items():
            per_class_source_counts[kind][shader]=n
    particle_sources=per_class_source_counts["ParticleSystemRenderer"]
    particle_ranked=sorted(particle_sources.values(),reverse=True)
    particle_high=particle_ranked[0] if particle_ranked else 0
    particle_winners=[key for key in particle_sources
                      if particle_sources[key]==particle_high]
    particle_unique=bool(particle_high and len(particle_winners)==1)
    particle_top=particle_winners[0] if particle_unique else None
    particle_global_slots=slot_by_shader[particle_top] if particle_unique else None
    particle_other_slots=(particle_global_slots-particle_high
                          if particle_unique else None)
    particle_distinct=(len(typed_shader_class_renderers[particle_top]["ParticleSystemRenderer"])
                       if particle_unique else None)
    particle_passes=typed_shaders[particle_top]["passes"] if particle_unique else None
    if (sum(sum(d.values()) for d in per_class_source_counts.values())
            != count["original_slots_to_verified_Shader48"]
        or (particle_unique and (particle_distinct>particle_high
                                 or particle_other_slots<0))
        or (sum(particle_ranked)!=typed_shader_slots_by_class["ParticleSystemRenderer"])):
        raise ValueError("original_particle_Shader48_source_rank_accounting_mismatch")
    if (sum(source_slots_by_class.values())!=count["original_material_slots"]
        or sum(typed_shader_slots_by_class.values())!=count["original_slots_to_verified_Shader48"]
        or (high_unique and sum(highest_slots_by_class.values())!=high)
        or (high_unique and any(highest_renderers_by_class[k]>v
                                for k,v in highest_slots_by_class.items()))):
        raise ValueError("original_Renderer_class_slot_accounting_mismatch")
    by_owner={
      owner:{"renderer_material_slots":dict(stats)["material_slots"],
             "distinct_referenced_source_Shaders":sum(k[0]==owner for k in slot_by_shader),
             "typed_Shader48_targets_verified":sum(k[0]==owner for k in typed_keys)}
      for owner,stats in sorted(by_shader_owner.items())
    }
    if private_slot_counts is not None:
        if not isinstance(private_slot_counts,dict) or private_slot_counts:
            raise ValueError("private_original_shader_profile_outparam_not_empty")
        # PRIVATE IN-MEMORY ONLY. Never print/write/return this dictionary
        # from a CLI. Its (owner, original PathID) keys must remain in runner.
        private_slot_counts.update(slot_by_shader)
    if private_particle_slot_counts is not None:
        if (not isinstance(private_particle_slot_counts,dict)
            or private_particle_slot_counts):
            raise ValueError("private_original_particle_shader_map_outparam_not_empty")
        # Only a private, in-memory map with the original owner/pathID keys.
        # Caller must NEVER JSON-serialize or print this private mapping.
        private_particle_slot_counts.update(particle_sources)
    if private_particle_materials is not None:
        if (type(private_particle_materials) is not dict or private_particle_materials):
            raise ValueError("private_particle_original_materials_outparam_not_empty")
        if set(particle_shader_materials)!=set(particle_sources):
            raise ValueError("private_particle_original_materials_source_coverage_drift")
        private_particle_materials.update(particle_shader_materials)
    return {
        "schema_version":1,
        "experiment":"T3-authentic-original-six-scenes-Renderer-Material-Shader48-impact",
        "six_original_scenes_sha_verified":source_sha_authenticated,
        "original_material_target_owners_sha_verified":len(MATERIAL_OWNERS) if source_sha_authenticated else 0,
        "original_selected_shader_owners_sha_verified":len(SHADER_OWNERS_SELECTED) if source_sha_authenticated else 0,
        "original_renderer_material_slots":count["original_material_slots"],
        "original_nonnull_renderer_material_slots":count["original_nonnull_material_slots"],
        "original_null_renderer_material_slots":count["original_null_material_slots"],
        "original_renderer_objects_with_any_material_slots":len(distinct_renderers),
        "original_distinct_referenced_Material_objects":len(used_materials),
        "original_distinct_referenced_Shader_objects":len(slot_by_shader),
        "original_distinct_typed_Shader48_targets":len(typed_keys),
        "counts":{key:count[key] for key in (
            "original_Material_with_null_Shader_slots",
            "original_slots_to_verified_Shader48",
            "original_slots_to_verified_multi_pass_Shader48",
            "original_slots_to_unstaged_Unity_engine_Shader",
            "original_slots_to_unstaged_other_Shader")},
        "per_authenticated_source_shader_owner_counts":by_owner,
        "original_Shader_material_slot_use_frequency_bands":dict(sorted(freq.items())),
        "original_Shader_distinct_renderer_use_frequency_bands":dict(sorted(uniq_renderer_freq.items())),
        "original_renderer_material_slots_by_renderer_class":dict(sorted(source_slots_by_class.items())),
        "original_renderer_objects_with_slots_by_renderer_class":{
            k:len(v) for k,v in sorted(source_renderers_by_class.items())},
        "original_verified_Shader48_slots_by_renderer_class":dict(sorted(typed_shader_slots_by_class.items())),
        "original_highest_used_typed_Shader48_slot_use":high,
        "original_highest_used_typed_Shader48_unique":high_unique,
        "original_highest_used_typed_Shader48_slots_by_renderer_class":highest_slots_by_class,
        "original_highest_used_typed_Shader48_distinct_renderers_by_class":highest_renderers_by_class,
        # No private shader identity, scene renderer object IDs or names leave.
        "renderer_class_breakdown_is_original_source_only_not_Android_drawcalls":True,
        "original_particle_typed_Shader48_material_slots":sum(particle_ranked),
        "original_particle_distinct_typed_Shader48_source_targets":len(particle_sources),
        "original_particle_Shader48_ranked_material_slot_use_no_identity":particle_ranked,
        "original_particle_highest_Shader48_unique":particle_unique,
        "original_particle_highest_Shader48_particle_class_slots":particle_high,
        "original_particle_highest_Shader48_global_renderer_slots":particle_global_slots,
        "original_particle_highest_Shader48_nonparticle_renderer_slots":particle_other_slots,
        "original_particle_highest_Shader48_distinct_particle_renderers":particle_distinct,
        "original_particle_highest_Shader48_original_pass_count":particle_passes,
        "particle_Shader_rank_is_not_Blend_state_or_Android_emission_evidence":True,
        "top_ten_original_shader_slot_counts_no_identity":raw_sorted[:10],
        "top_ten_typed_Shader48_slot_counts_no_identity":verified_sorted[:10],
        "source_shader_target_names_guids_ids_hashes_disclosed":False,
        "postvendor_dummy_marker_or_same_export_Shader_identity_checked":False,
        "unity_or_android_drawcalls_white_pixels_verified":False,
        "renderers_without_material_slots_not_counted_here":True,
        "status":STATUS if source_sha_authenticated else "SYNTHETIC_OR_UNAUTHENTICATED_SOURCE_ONLY",
    }


def load_original(source:Path, manifest:Path, *, private_slot_counts:dict|None=None,
                  private_particle_slot_counts:dict|None=None,
                  private_particle_materials:dict|None=None,
                  private_source_graph:dict|None=None):
    # Optional in-memory private edge/material/typed Shader48 map, never returned by CLI.
    if private_source_graph is not None and (type(private_source_graph) is not dict or private_source_graph):
        raise ValueError("private_original_source_graph_outparam_not_empty")
    import UnityPy
    root=source/"Raft_Data"
    if any(p.is_symlink() for p in (source,root,*source.parents)):
        raise ValueError("unsafe_original_source_root")
    seen=manifest_provider_basename_counts(manifest)
    for owner in SHADER_OWNERS_SELECTED:
        if seen.get(owner)!=1:
            raise ValueError("ambiguous_material_or_shader_original_manifest_owner")
        path=root/owner
        if path.is_symlink() or not path.is_file() or fingerprint(path)!=SHADER_OWNERS[owner]:
            raise ValueError("original_Material_or_Shader_owner_SHA_mismatch")
    original_edges=[]
    count=Counter()
    for name,pin in SCENE_PINS.items():
        path=root/name
        verify_source(path,pin)
        file=UnityPy.load(str(path)).file
        ext=[r.path for r in file.externals]
        objects=list(file.objects.values())
        b03=analyze_scene(objects,len(ext),ext,seen)
        bc=b03["counts"]
        count["renderers"]+=bc.get("original_renderer_objects",0)
        count["materials"]+=bc.get("original_material_slots",0)
        count["nonnull"]+=bc.get("external_target_unverified",0)
        count["null"]+=bc.get("null_material_slot",0)
        identity={o.path_id:o.type.name for o in objects}
        for obj in objects:
            if obj.type.name not in RENDERER_CLASSES:continue
            tree=obj.read_typetree(check_read=False)
            if not isinstance(tree,dict) or not isinstance(tree.get("m_Materials"),list):
                raise ValueError("original_renderer_type_tree_missing_materials")
            for ptr in tree["m_Materials"]:
                state,fid,pid=pointer_shape(ptr,identity,len(ext))
                if state=="null_material_slot":
                    target=None
                elif state=="external_target_unverified":
                    owner=PurePosixPath(ext[fid-1].replace("\\","/")).name
                    if owner not in MATERIAL_OWNERS or seen[owner]!=1:
                        raise ValueError("source_scene_material_owner_outside_three_pinned")
                    target=(owner,pid)
                else:
                    raise ValueError("unexpected_original_scene_material_pointer_kind")
                original_edges.append((name,obj.path_id,str(obj.type.name),target))
    if (count["renderers"],count["materials"],count["nonnull"],count["null"])!=(
         SCENE_RENDERERS,SCENE_MATERIAL_SLOTS,SCENE_NONNULL_SLOTS,SCENE_NULL_SLOTS):
        raise ValueError("original_B03_six_scene_source_counts_changed")
    used={row[3] for row in original_edges if row[3] is not None}
    by_owner=defaultdict(set)
    for owner,pid in used:by_owner[owner].add(pid)
    mats={}
    private_material_trees={}
    for owner in MATERIAL_OWNERS:
        file=UnityPy.load(str(root/owner)).file
        ext=[r.path for r in file.externals]
        selected=by_owner[owner]
        for obj in file.objects.values():
            if obj.path_id not in selected:continue
            if obj.type.name!="Material" or (owner,obj.path_id) in mats:
                raise ValueError("original_renderer_Material_target_not_class21")
            tree=obj.read_typetree()
            ptr=tree.get("m_Shader")
            if not isinstance(ptr,dict):
                raise ValueError("missing_original_Material_Shader_pointer")
            if (type(ptr.get("m_PathID")) is not int
                or ptr["m_PathID"]<0):
                raise ValueError("invalid_original_Shader_PathID")
            mats[(owner,obj.path_id)]=resolve_pointer(owner,ext,ptr)
            if private_source_graph is not None:
                private_material_trees[(owner,obj.path_id)]=tree
    if set(mats)!=used:
        raise ValueError("incomplete_original_material_source_dependency")
    needed={v for v in mats.values() if v is not None and v[0] in SHADER_OWNERS_SELECTED}
    by_shader_owner=defaultdict(set)
    for owner,pid in needed:by_shader_owner[owner].add(pid)
    typed={}
    for owner in SHADER_OWNERS_SELECTED:
        selected=by_shader_owner[owner]
        if not selected:continue
        file=UnityPy.load(str(root/owner)).file
        for obj in file.objects.values():
            if obj.path_id not in selected:continue
            if obj.type.name!="Shader" or (owner,obj.path_id) in typed:
                raise ValueError("original_Material_Shader_target_not_class48")
            tree=obj.read_typetree()
            parsed=tree.get("m_ParsedForm")
            if not isinstance(parsed,dict) or not isinstance(parsed.get("m_SubShaders"),list):
                raise ValueError("missing_original_shader_parsed_form")
            sub=parsed["m_SubShaders"]
            passes=0
            for row in sub:
                if not isinstance(row,dict) or not isinstance(row.get("m_Passes"),list):
                    raise ValueError("unexpected_original_Shader_subshader_pass_schema")
                passes+=len(row["m_Passes"])
            typed[(owner,obj.path_id)]={"passes":passes,"subshaders":len(sub)}
    if set(typed)!=needed:
        raise ValueError("incomplete_typed_original_Shader48_sources")
    result=summarize(original_edges,mats,typed,source_sha_authenticated=True,
                     private_slot_counts=private_slot_counts,
                     private_particle_slot_counts=private_particle_slot_counts,
                     private_particle_materials=private_particle_materials)
    if private_source_graph is not None:
        private_source_graph.update(edges=original_edges,materials=mats,typed=typed,material_trees=private_material_trees)
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("original","manifest","out"):
        p.add_argument("--"+flag,required=True,type=Path)
    a=p.parse_args(argv)
    if (a.out.exists() or a.out.is_symlink()
        or a.out.resolve().is_relative_to(a.original.resolve())):
        raise ValueError("unsafe_private_original_report_location")
    try:result=load_original(a.original,a.manifest)
    except Exception as exc:
        result={"schema_version":1,"experiment":"T3-authentic-original-six-scenes-Renderer-Material-Shader48-impact",
                "status":"INCONCLUSIVE","error_type":type(exc).__name__,
                "postvendor_dummy_marker_or_same_export_Shader_identity_checked":False,
                "unity_or_android_drawcalls_white_pixels_verified":False}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf8")
    print("T3_AUTHENTIC_ORIGINAL_SCENE_SHADER_USE "+json.dumps(result,sort_keys=True))
    return 0 if result["status"]==STATUS else 2

if __name__=="__main__":
    raise SystemExit(main())
