#!/usr/bin/env python3
"""Rank-twenty-second authenticated original D3D11 stage translation and independent
serialized route/parameter audit in one private source-only run.
No new ShaderLab candidate, stage projection admission, Unity, or install.
"""
import argparse,contextlib,gc,hashlib,json,shutil
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_route_audit as audit
from scripts.gt_p05_top_weighted_residual_translation import (
    fan,census,dep,SCENES,SIX_SCENES,RENDERER_CLASSES,need,admission,source_weights,
    classify,shape,pc,translate,FLAGS,select_target,dedup_programs)
from scripts.w1_recover_depth_passes import variant_key
from scripts.gt_original_921_semantics import verify_varyings
from scripts.gt_keyword_candidate_plan import mode_of
from scripts.gt_p05_second_weighted_residual_route_audit import compare_orphan,metadata,raw_inventory

RANK=22
PASSES=4
SLOTS=70
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context/")
from scripts import gt_p05_twenty_first_weighted_residual_translation_routes as rank21
PROPERTY=BASE/"p05-twenty-first-weighted-residual-property-join-actual-49246558197.json"
NATIVE=BASE/"p05-twenty-first-native-exact-strip-actual-49244917851.json"

def previous():
    q=rank21.previous()
    p=rank21.receipt(PROPERTY,49246558197,"09246b2bc63fb26ff66353a29a76058027552ada")
    need(p["exact_prior_candidate_replay"] and p["exact_strip_configuration_replayed"] and p["strict_original_property_fragment_replayed"] and p["fixed_shadow_projection_replayed"] and p["prior_native_run"]==49244917851 and p["selected_source_materials"]==1 and p["source_scene_slots"]==0 and p["source_all_owner_slots"]==4 and p["material_declared_partition"]["matched"]==p["declared_properties"]==6 and p["stage_records"]==24,"rank21_property")
    rows=p["anonymous_material_observations"]
    need(len(rows)==1 and rows[0]["declared_texture_saved_bound"]==0 and rows[0]["declared_texture_saved_null"]==rows[0]["declared_texture_uv_finite"]==2 and rows[0]["saved_family_counts"]["texture"]==2 and rows[0]["saved_family_counts"]["texture_bound"]==0 and not p["source_texture_payload_or_runtime_binding_verified"],"rank21_null_texture")
    n=rank21.receipt(NATIVE,49244917851,"ca0314e41bf47896141f529c315974d09b080ea5")
    need(n["isolated_native_compile_repair_verified"] and n["both_excluded_masks_removed"] and n["native_observed"]["all_three_native_passes_module_parity"] and n["native_observed"]["equal_debug_stripped_module_sets"]==26 and not n["original_runtime_keyword_mapping_verified"],"rank21_native")
    row=q["anonymous_priority"][RANK-1];before=q["anonymous_priority"][RANK-2];after=q["anonymous_priority"][RANK]
    need((row["scene_slots"],row["all_owner_slots"],row["source_material_documents"],row["source_passes"],row["source_stage_slots"],row["historical_material_documents"],row["used_source_material_documents"])==(0,2,3,PASSES,SLOTS,3,2) and row["state"]=="unique_name_weight_and_raw_shape_candidate" and row["original_name_candidates"]==row["anonymous_raw_shape_matches"]==1 and row["source_program_state"]=="all_serialized_slots_linked","rank22_scope")
    need((before["scene_slots"],before["all_owner_slots"],before["source_passes"],before["source_stage_slots"])==(0,4,3,24) and (after["scene_slots"],after["all_owner_slots"],after["source_passes"],after["source_stage_slots"])==(0,0,4,2312),"rank_neighbors")
    return q

def selftest():
    audit.selftest();q=previous()
    need((RANK,PASSES,SLOTS)==(22,4,70) and q["anonymous_priority"][21]["source_stage_slots"]==70,"rank22_scope")
    need(route_partition([dict(exact_pairs=33,orphan_stages={"0":4})],70)==(33,4),"partition_fixture")
    for bad in (69,71):
        try:route_partition([dict(exact_pairs=33,orphan_stages={"0":4})],bad)
        except ValueError:pass
        else:raise AssertionError("incorrect partition admitted")
    print("GT_P05_TWENTY_SECOND_TRANSLATION_ROUTES_CONTROLS_PASS")

def route_partition(rows,slots):
    exact=sum(x["exact_pairs"] for x in rows)
    orphans=sum(sum(x["orphan_stages"].values()) for x in rows)
    need(exact>=0 and orphans>=0 and 2*exact+orphans==slots,"population_replay")
    return exact,orphans

def audit_tree(tree,p):
    report,unique=second.census.inventory_shader(tree)
    need(report["status"]=="all_serialized_slots_linked" and report["observation"]["route_states"]==p["source_variant_pair_states"] and len(unique)==p["source_unique_programs"],"census_replay")
    parsed=tree["m_ParsedForm"];subs,slots=pc.pass_slots(tree)
    rawpasses=[x for sub in parsed["m_SubShaders"] for x in sub["m_Passes"]]
    names=parsed["m_KeywordNames"]
    need(type(names) is list and len(names)<=8192 and all(type(n) is str for n in names) and len(names)==len(set(names)),"keyword_registry")
    tables=[pc.records(parts) for platform,parts in pc.decoded_platforms(tree) if platform==4]
    need(subs==p["source_subshaders"] and len(rawpasses)==len(slots)==PASSES and len(tables)==1,"topology")
    table=tables[0];programs=set();refs=set();cache={};metadata_states=Counter();metadata_totals=Counter();out=[];projection_counts=Counter()
    for index,(state,stage_slots) in enumerate(zip(rawpasses,slots,strict=True)):
        groups=defaultdict(dict);by_stage={0:[],1:[]};stage_counts=Counter();mdcounts=Counter();projection=[];exact_signature=Counter()
        for field,st,bucket,ordinal,meta in stage_slots:
            need(st in (0,1),"stage_scope")
            key=(bucket,variant_key(meta))
            need(st not in groups[key],"duplicate_exact_route")
            code,origin=pc.linked_program(meta,table,st)
            ident=(st,hashlib.sha256(code).digest());programs.add(ident);refs.add(origin["blob_index"])
            row=dict(stage=st,bucket=bucket,ordinal=ordinal,meta=meta,code=code)
            groups[key][st]=row;by_stage[st].append(row);stage_counts[str(st)]+=1
            md=metadata(row,state[field],state,table,cache);metadata_states[md["state"]]+=1;mdcounts[md["state"]]+=1
            if md["state"]=="decoded":
                for k,v in md.items():
                    if k not in ("state","parameter_blob_index"):metadata_totals[k]+=v
        need(dict(stage_counts)==p["source_stage_slots_by_pass"][index],"stage_occurrence_replay")
        n=0;orphans=Counter()
        for group in groups.values():
            if set(group)=={0,1}:
                n+=1
                try:exact_signature["compatible"]+=1;exact_signature["varying_records"]+=verify_varyings(group[1]["code"],group[0]["code"])
                except ValueError:
                    exact_signature["compatible"]-=1;exact_signature["unproved"]+=1
                continue
            need(len(group)==1,"pair_partition")
            st,row=next(iter(group.items()));orphans[str(st)]+=1
            r,c=compare_orphan(row,by_stage[1-st],names)
            if c is not None:
                v,f=(row,c) if st==1 else (c,row)
                try:
                    r["varying_records"]=verify_varyings(v["code"],f["code"]);r["signature"]="compatible"
                except ValueError:r["signature"]="incompatible"
            r["stage"]=st;projection.append(r);projection_counts[r["kind"]]+=1
        try:mode=mode_of(state["m_State"]) or "unproved"
        except (ValueError,KeyError,TypeError):mode="unproved"
        out.append(dict(pass_ordinal=index,source_pass_mode=mode,normal_pass=state.get("m_Type")==0,stage_occurrences=dict(stage_counts),exact_pairs=n,orphan_stages=dict(orphans),exact_signature=dict(exact_signature),metadata_states=dict(mdcounts),anonymous_orphan_observations=projection))
    need(programs==unique,"population_replay")
    exact,orphans=route_partition(out,SLOTS)
    expected=Counter({"unique_linked_vertex_fragment":exact,"unpaired_permutation":orphans})
    need(+expected==Counter(p["source_variant_pair_states"]),"route_census_agreement")
    raw,unref,entries=raw_inventory(table,refs)
    need(programs<=raw,"raw_table_coverage")
    return dict(source_unique_programs=len(programs),source_stage_slots=SLOTS,exact_pairs=exact,orphan_stages=orphans,source_stage_occurrences=p["source_stage_occurrences"],
        source_variant_pair_states=p["source_variant_pair_states"],source_stage_slots_by_pass=p["source_stage_slots_by_pass"],passes=out,
        projection_population=dict(projection_counts),declared_keyword_count=len(names),
        metadata_states=dict(metadata_states),metadata_totals=dict(metadata_totals),distinct_decoded_parameter_blobs=len(cache),
        raw_d3d11_record_count=len(table),raw_distinct_programs=len(raw),raw_stage_entries=entries,
        raw_distinct_unreferenced_programs_by_stage=dict(Counter(str(st) for st,h in unref-programs)),
        source_route_audit_only=True,original_stage_sharing_verified=False,original_runtime_keyword_mapping_verified=False,
        named_metadata_is_not_runtime_binding_proof=True,numeric_or_visual_equivalence=False)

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
    earlier=[select_target(result["anonymous_priority"][i],groups,names,source,raw["anonymous_raw_dummy_shader_priority"]) for i in range(RANK-1)]
    need(len(set(earlier+[target]))==RANK,"distinct_rank_target")
    selected={k for k,v in shader_of.items() if v==target}
    need(len(selected)==3,"selected_material_population")
    used=Counter()
    for k,(_,slots,_) in renderers.items():
        if slots is None:continue
        for ptr in slots:
            m,state=fan.material_target(k[0],ptr,tables,materials,extra_materials)
            if state=="original_material" and m in selected:used[m]+=1
    need(len(used)==2 and sum(used.values())==2,"selected_material_usage")
    path=root/target[0]
    env=UnityPy.load(str(path))
    obj=env.file.objects.get(target[1])
    need(obj is not None and obj.type.name=="Shader","candidate_object")
    t=obj.read_typetree()
    need(dep.shader_meta(t)==metas[target],"candidate_metadata")
    # Reuse the validated translator with exact rank22 population guards scoped to this call.
    with patch.multiple(second,PASSES=PASSES,SLOTS=SLOTS):
        translated=second.translate_tree(t,a.work/"private-translation")
    route=None;blocked=None
    try:route=audit_tree(t,translated)
    except (ValueError,RuntimeError,KeyError,IndexError,TypeError,AttributeError,OverflowError,OSError) as e:
        known={"census_replay","keyword_registry","topology","stage_scope","duplicate_exact_route","stage_occurrence_replay","pair_partition","population_replay","route_census_agreement","raw_table_coverage","raw_stage"}
        blocked=dict(type=type(e).__name__,code=str(e) if str(e) in known else "unclassified")
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_TWENTY_SECOND_WEIGHTED_RESIDUAL_TRANSLATION_ROUTES",prior_run=49078007504,rank=RANK,distinct_from_first_twenty_one_targets=True,rank21_property_native_and_null_texture_receipts_verified=True,
        rank18_compile_blocked_not_admitted=True,exact_priority_replay=True,private_source_candidate_unique=True,source_candidate=result["anonymous_priority"][RANK-1],
        **translated,route_audit_completed=route is not None,route_audit=route,route_audit_blocked=blocked,original_source_unchanged=True,source_only=True,
        same_export_residual_guid_identity_verified=False,current_postrestorer_recount_verified=False,
        unity_executed=False,production=False,game=False,device=False,XAPK=False,
        original_identifiers_published=False,original_payloads_published=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-twenty-second-residual-translation-routes-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TWENTY_SECOND_TRANSLATION_ROUTES_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"rank21_property","rank21_null_texture","rank21_native","rank22_scope","rank_neighbors","selected_material_usage","prior_receipt","prior_scope","prior_top","candidate_state","candidate_ambiguous","program_extent","program_hash_collision","source_linkage","source_topology","independent_dedup","translation_tools","translation_result","translation_order","exact_priority_replay","candidate_object","candidate_metadata","distinct_rank_target","selected_material_population","rank20_scope","rank18_blocked","rank19_proof","rank2_scope","rank1_proof","raw_scope","historical_provenance","historical_member_digest","historical_scope","historical_summary","historical_name_groups","source_weight_replay","group_partition","source_graph_replay","source_fanout_replay","source_mutation","paths"}
        print("GT_P05_TWENTY_SECOND_TRANSLATION_ROUTES_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
