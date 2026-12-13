#!/usr/bin/env python3
"""Independent rank-two original D3D11 stage recovery; source-only, no Unity.
Reuse the admitted rank-one helpers without changing their pinned contracts.
The historical post-restorer ranking is not a fresh current population count.
"""
import argparse,contextlib,gc,json,shutil
from collections import Counter
from pathlib import Path
from scripts import gt_p05_top_weighted_residual_translation as first
from scripts.gt_p05_top_weighted_residual_translation import (
    fan,census,dep,SCENES,SIX_SCENES,RENDERER_CLASSES,need,admission,source_weights,
    classify,shape,pc,translate,FLAGS,select_target,dedup_programs)
RANK=2
PASSES=4
SLOTS=74
RAW=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-raw-install-actual-49092055701.json")
PROPS=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-property-join-actual-49093056883.json")

def previous():
    q=first.previous()
    raw=json.loads(RAW.read_text());props=json.loads(PROPS.read_text())
    need(raw["run"]==49092055701 and raw["conclusion"]=="success" and raw["independent_aggregate_pass"] and raw["cleanup_pass"] and raw["observed"]["original_guid_preserved"] and raw["observed"]["raw_dummy_after"]==783 and raw["observed"]["rollback_entire_asset_inventory_exact"],"rank1_proof")
    need(props["run"]==49093056883 and props["conclusion"]=="success" and props["independent_aggregate_pass"] and props["cleanup_pass"] and props["observed"]["material_declared_partition"]["matched"]==27,"rank1_proof")
    p=q["anonymous_priority"][RANK-1]
    need((p["scene_slots"],p["all_owner_slots"],p["source_material_documents"],p["source_passes"],p["source_stage_slots"],p["historical_material_documents"])==(1772,1772,5,PASSES,SLOTS,5) and p["state"]=="unique_name_weight_and_raw_shape_candidate" and p["original_name_candidates"]==p["anonymous_raw_shape_matches"]==1 and q["anonymous_priority"][0]["scene_slots"]>p["scene_slots"]>q["anonymous_priority"][2]["scene_slots"],"rank2_scope")
    return q

def selftest():
    first.selftest();previous()
    assert (RANK,PASSES,SLOTS)==(2,4,74)
    print("GT_P05_SECOND_RESIDUAL_TRANSLATION_CONTROLS_PASS")

def translate_tree(tree,private):
    report,unique=census.inventory_shader(tree)
    need(report["status"]=="all_serialized_slots_linked","source_linkage")
    obs=report["observation"]
    subs,passes=pc.pass_slots(tree)
    tables=[pc.records(parts) for platform,parts in pc.decoded_platforms(tree) if platform==4]
    need(len(tables)==1 and len(passes)==PASSES and sum(map(len,passes))==SLOTS,"source_topology")
    items=[];per_pass=[]
    for row in passes:
        stages=Counter()
        for _,st,_,_,meta in row:
            code,_=pc.linked_program(meta,tables[0],st)
            items.append((st,code));stages[str(st)]+=1
        per_pass.append(dict(stages))
    programs,occ=dedup_programs(items)
    need(set(programs)==unique and sum(occ.values())==SLOTS and len(programs)<=SLOTS,"independent_dedup")
    need(all(shutil.which(x) for x in ("vkd3d-compiler","spirv-val","spirv-cross","glslangValidator")),"translation_tools")
    private.mkdir(mode=0o700)
    results={str(st):dict(distinct=0,attempted=0,unsupported_stage=0,vulkan11_valid=0,hlsl_recovered=0,roundtrip_vulkan11_valid=0) for st in sorted(occ)}
    for i,((st,_),code) in enumerate(programs.items()):
        d=results[str(st)];d["distinct"]+=1
        if st not in (0,1):d["unsupported_stage"]+=1;continue
        folder=private/("program-%03d"%i);folder.mkdir(mode=0o700)
        result=translate(code,st,folder);d["attempted"]+=1
        need(all(type(result.get(k)) is bool for k in FLAGS),"translation_result")
        need(not result["hlsl_recovered"] or result["vulkan11_valid"],"translation_order")
        need(not result["roundtrip_vulkan11_valid"] or result["hlsl_recovered"],"translation_order")
        for k in FLAGS:d[k]+=int(result[k])
    return dict(source_subshaders=subs,source_passes=len(passes),source_stage_slots=SLOTS,source_stage_slots_by_pass=per_pass,
        source_stage_occurrences={str(k):v for k,v in occ.items()},source_unique_programs=len(programs),
        source_variant_pair_states=obs["route_states"],translation_by_stage=results,
        all_original_stages_roundtrip_valid=sum(x["roundtrip_vulkan11_valid"] for x in results.values())==len(programs),numeric_or_visual_equivalence=False)

def actual(a):
    import UnityPy
    prior,raw,groups=admission()
    replay={"status":"INCONCLUSIVE","phase":"admission"};dep.actual(a,replay)
    need(replay==census.admission(),"source_graph_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    rows={};metas={};tables={};types={};materials={};arrays=set();renderers={};extra_materials=set();other_renderer_headers=Counter()
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    need(len(owners)==85 and SCENES<=set(dep.OWNERS) and set(SIX_SCENES)<=SCENES,"scene_scope")
    for o in owners:
        path=root/o;need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[o]=[r.path for r in env.file.externals]
        if o in dep.SUPPLEMENTAL:types[o]={pid:obj.type.name for pid,obj in env.file.objects.items()}
        for pid,obj in env.file.objects.items():
            k=(o,pid);kind=obj.type.name
            if kind=="Shader":
                t=obj.read_typetree();metas[k]=dep.shader_meta(t);rows[k],_=census.inventory_shader(t)
            elif kind=="Material":
                if o in dep.OWNERS:
                    t=obj.read_typetree(check_read=False);materials[k]=(dep.typed_pointer(t["m_Shader"]),dep.normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
                else:extra_materials.add(k)
            elif kind=="Texture2DArray" and o in dep.OWNERS:arrays.add(k)
            elif o in dep.OWNERS and kind in RENDERER_CLASSES:
                try:t=obj.read_typetree(check_read=False)
                except Exception:renderers[k]=(kind,None,"typetree_unreadable");continue
                v=t.get("m_Materials") if type(t) is dict else None
                if type(v) is not list:renderers[k]=(kind,None,"material_array_schema_unknown");continue
                need(len(v)<=4096,"renderer_slot_budget")
                renderers[k]=(kind,v,"decoded_nonempty" if v else "decoded_empty")
            elif o in dep.OWNERS and kind.endswith("Renderer"):
                # Outside the established six-class witness; no scope promotion.
                other_renderer_headers["scene" if o in SCENES else "non_scene"]+=1
        del env;gc.collect()
    known=set(rows);need((len(known),len(materials),len(arrays))==(225,1556,9),"source_population")
    edges={k:{v for p in metas[k]["ptrs"] if (v:=census.source_target(k[0],p,tables,types,known)) is not None} for k in known}
    need(sum(map(len,edges.values()))==116,"graph_scope")
    shader_of={};weights=Counter();aw=Counter()
    for k,(ptr,texenv) in materials.items():
        sh=census.source_target(k[0],ptr,tables,types,known);shader_of[k]=sh
        if sh is not None:weights[sh]+=1
        n=sum(dep.resolve(k[0],p,tables)[0] in arrays for p,_ in texenv.values())
        if n:need(sh is not None,"array_root_missing");aw[sh]+=n
    need(sum(weights.values())==1542 and len(shader_of)==1556 and sum(aw.values())==28,"material_population")
    need(fan.join(renderers,tables,materials,extra_materials,shader_of,rows,edges)==prior["scopes"],"source_fanout_replay")
    names={k:v["name"] for k,v in metas.items()}
    source=source_weights(renderers,tables,materials,extra_materials,shader_of,rows)
    result=classify(groups,names,source,raw["anonymous_raw_dummy_shader_priority"])
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    replayed=dict(status="OBSERVED_P05_HISTORICAL_POST23_WEIGHTED_RESIDUAL_CANDIDATES",historical_run=43929698985,historical_artifact=14264742322,
        historical_dummy_materials=98,historical_dummy_guids=37,historical_name_digest_groups=35,historical_member_sha_verified=True,source_graph_replay_exact=True,source_fanout_replay_exact=True,
        original_source_unchanged=True,original_shader_objects=225,source_only=True,**result,current_postrestorer_recount_verified=False,
        same_export_residual_guid_identity_verified=False,name_digest_or_anonymous_shape_promoted=False,shader_program_android_equivalence_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
    need(replayed==previous(),"exact_priority_replay")
    target=select_target(result["anonymous_priority"][RANK-1],groups,names,source,raw["anonymous_raw_dummy_shader_priority"])
    first=select_target(result["anonymous_priority"][0],groups,names,source,raw["anonymous_raw_dummy_shader_priority"])
    need(target!=first,"distinct_rank_target")
    need(sum(v==target for v in shader_of.values())==5,"selected_material_population")
    path=root/target[0]
    env=UnityPy.load(str(path))
    obj=env.file.objects.get(target[1])
    need(obj is not None and obj.type.name=="Shader","candidate_object")
    t=obj.read_typetree()
    need(dep.shader_meta(t)==metas[target],"candidate_metadata")
    translated=translate_tree(t,a.work/"private-translation")
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_SECOND_WEIGHTED_RESIDUAL_PRIVATE_TRANSLATION",prior_run=49078007504,rank=RANK,distinct_from_first_target=True,
        exact_priority_replay=True,private_source_candidate_unique=True,source_candidate=result["anonymous_priority"][RANK-1],
        **translated,original_source_unchanged=True,source_only=True,
        same_export_residual_guid_identity_verified=False,current_postrestorer_recount_verified=False,
        unity_executed=False,production=False,game=False,device=False,XAPK=False,
        original_identifiers_published=False,original_payloads_published=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-second-residual-translation-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_RESIDUAL_TRANSLATION_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"prior_receipt","prior_scope","prior_top","candidate_state","candidate_ambiguous","program_extent","program_hash_collision","source_linkage","source_topology","independent_dedup","translation_tools","translation_result","translation_order","exact_priority_replay","candidate_object","candidate_metadata","distinct_rank_target","selected_material_population","rank2_scope","rank1_proof","raw_scope","historical_provenance","historical_member_digest","historical_scope","historical_summary","historical_name_groups","source_weight_replay","group_partition","source_graph_replay","source_fanout_replay","source_mutation","paths"}
        print("GT_P05_SECOND_RESIDUAL_TRANSLATION_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
