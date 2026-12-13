#!/usr/bin/env python3
"""Classify remaining source program gap reachability and stage-index boundary.

No platform candidate is promoted, no raw shader identifiers or bytes leave
the runner. The input graph and entire previous program census must replay.
"""
import argparse,contextlib,gc,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_p05_full_original_shader_program_census as prev
from scripts import gt_p03_shader_dependency_graph as dep
from tools.gt_full_b46_native_arrays import shader_program_census as pc

CENSUS=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-full-original-shader-program-census-actual-49069471967.json")
JOIN=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-supplemental-material-same-export-join-actual-49068686716.json")
def need(ok,code):
    if not ok:raise ValueError(code)
def admission():
    c=json.loads(CENSUS.read_text());j=json.loads(JOIN.read_text())
    need(c["run"]==49069471967 and j["run"]==49068686716,"receipt_runs")
    for q in (c,j):
        need(q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["artifact_crc_verified"] and q["log_canonical_matches_local_archive"] and q["independent_aggregate_pass"],"receipt_integrity")
    need(prev.canonical(c["observed"])==c["canonical_observed_json_digest"],"census_digest")
    for k,h in j["canonical_digests"].items():need(prev.canonical(j[k])==h,"join_digest")
    p=c["observed"]["cohorts"]
    need(p["original_82"]["linked_stage_slots"]==17656 and p["all"]["unlinked_stage_slots"]==67 and p["all"]["shader_objects"]==225 and p["supplemental_3"]["status_counts"]=={"all_serialized_slots_linked":52,"some_slots_unproven":6,"no_serialized_slots":1,"program_schema_or_budget_unproven":1},"census_scope")
    a=j["observed"]["cohorts"]
    need(a["exact_path"]["assignment_rows"]=={"engine_material_redirect_no_yaml":2} and a["name_only_alias"]["assignment_rows"]=={"exact_font_bytes_importer_no_yaml_shader":14} and not j["observed"]["source_alias_promoted_to_native_identity"],"join_scope")
    return c["observed"]
def link_state(meta,entries,stage):
    # Match prior exact linker success independently; retain the first precise
    # structural failure, not merely a broad exception or bytecode guess.
    idx=meta.get("m_BlobIndex")
    if type(idx) is not int:return "invalid_index_type"
    if not 0<=idx<len(entries):return "index_out_of_range"
    _,entry=entries[idx]
    try:found=pc.linked_program(meta,entries,stage)
    except Exception as e:
        reason=str(e)
        if reason=="Linked pass record lacks exactly one original DXBC":return "dxbc_container_count_not_one"
        if reason=="Original pass-stage/bytecode mismatch":return "dxbc_stage_or_version_token_mismatch"
        return "other_linker_rejection"
    need(type(found[0]) is bytes and len(found[0])>0,"invalid_linked_payload")
    return "exact_stage_dxbc"
def gap_rows(tree):
    _,passes=pc.pass_slots(tree);pc.platform_budget(tree)
    by_platform=defaultdict(list);decode_errors=0
    for enum,segments in pc.decoded_platforms(tree):
        try:by_platform[enum].append(pc.records(segments))
        except Exception:by_platform[enum].append(None);decode_errors+=1
    need(len(by_platform[4])==1 and by_platform[4][0] is not None,"d3d11_replay")
    d3d=by_platform[4][0];reasons=Counter();alternative=Counter();types=Counter();stages=Counter();linked=0
    for pas in passes:
        for field,stage,bucket,ordinal,meta in pas:
            state=link_state(meta,d3d,stage)
            if state=="exact_stage_dxbc":linked+=1;continue
            reasons[state]+=1;stages[field]+=1
            typ=meta.get("m_GpuProgramType");types[str(typ) if type(typ) is int and 0<=typ<=255 else "absent_or_unsupported"]+=1
            # A same index in a different platform table is a diagnostic
            # observation, not proof the metadata selects that platform.
            eligible=[e[0] for enum,e in by_platform.items() if enum!=4 and len(e)==1 and e[0] is not None]
            candidates=sum(link_state(meta,e,stage)=="exact_stage_dxbc" for e in eligible)
            code="one_other_platform_same_index_dxbc_candidate" if candidates==1 else "multiple_other_platform_same_index_dxbc_candidates" if candidates>1 else "no_other_platform_same_index_dxbc_candidate" if eligible else "no_other_platform_table_observed"
            alternative[code]+=1
    need(sum(reasons.values())==sum(alternative.values())==sum(types.values())==sum(stages.values()),"gap_partition")
    return dict(linked=linked,reasons=dict(reasons),other_platform_candidates=dict(alternative),gpu_program_type_metadata=dict(types),stages=dict(stages),other_platform_table_decode_failures=decode_errors)
def reachability(rows,edges,weights,array_weights):
    known=set(rows);need(set(edges)==known and all(v<=known for v in edges.values()),"graph_scope")
    gaps={k for k,r in rows.items() if r["status"]!="all_serialized_slots_linked"}
    kinds=Counter();material=Counter();array=Counter();reached=set();gap_fanout=Counter();used=set()
    for k in known:
        reachable=dep.closure({k},edges);g=reachable&gaps
        if weights.get(k,0):used.update(reachable);reached.update(g)
        code="direct_gap" if k in gaps else "transitive_gap_only" if g else "all_reachable_slots_linked"
        kinds[code]+=1;material[code]+=weights.get(k,0);array[code]+=array_weights.get(k,0)
        if weights.get(k,0):
            for x in g:gap_fanout[x]+=weights[k]
    need(sum(kinds.values())==len(known) and sum(material.values())==sum(weights.values()) and sum(array.values())==sum(array_weights.values()),"reach_partition")
    return dict(shader_root_counts=dict(kinds),direct_material_root_counts=dict(material),array_slot_root_counts=dict(array),unique_shaders_reachable_from_material_roots=len(used),
        program_gap_shader_objects=len(gaps),gap_objects_reached_by_exact_material_roots=len(reached),gap_objects_not_reached_by_exact_material_roots=len(gaps-reached),
        reached_gap_status_counts=dict(Counter(rows[k]["status"] for k in reached)),reached_gap_material_weights=sorted(gap_fanout.values(),reverse=True),
        named_edges_included=False,unresolved_aliases_included=False,runtime_dependency_activation_verified=False)
def selftest():
    from unittest.mock import patch
    admission()
    r={k:{"status":s} for k,s in ((0,"all_serialized_slots_linked"),(1,"all_serialized_slots_linked"),(2,"some_slots_unproven"),(3,"no_serialized_slots"),(4,"all_serialized_slots_linked"))}
    e={0:{1,2},1:{0,2},2:set(),3:set(),4:set()}
    q=reachability(r,e,{0:10,1:5,2:0,4:3},{0:4,4:1})
    assert q["direct_material_root_counts"]["transitive_gap_only"]==15 and q["direct_material_root_counts"]["all_reachable_slots_linked"]==3
    assert q["array_slot_root_counts"]["transitive_gap_only"]==4 and q["reached_gap_material_weights"]==[15] and q["gap_objects_not_reached_by_exact_material_roots"]==1
    assert link_state({"m_BlobIndex":True},[(0,b"x")],1)=="invalid_index_type"
    assert link_state({"m_BlobIndex":1},[(0,b"x")],1)=="index_out_of_range"
    for error,reason in (("Linked pass record lacks exactly one original DXBC","dxbc_container_count_not_one"),("Original pass-stage/bytecode mismatch","dxbc_stage_or_version_token_mismatch"),("other","other_linker_rejection")):
        with patch.object(pc,"linked_program",side_effect=ValueError(error)):
            assert link_state({"m_BlobIndex":0},[(0,b"x")],1)==reason
    with patch.object(pc,"linked_program",return_value=(b"authored",{})):
        assert link_state({"m_BlobIndex":0},[(0,b"x")],1)=="exact_stage_dxbc"
    print("GT_P05_TRANSITIVE_PROGRAM_GAP_CONTROLS_PASS")
def actual(a):
    import UnityPy
    prior=admission()
    need(prev.actual(a)==prior,"full_census_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    rows={};metas={};tables={};types={};materials={};arrays=set();gap=Counter();alt=Counter();gpu=Counter();stages=Counter();decode_errors=0;schema=Counter();empty=0
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    for o in owners:
        path=root/o;need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[o]=[r.path for r in env.file.externals]
        if o in dep.SUPPLEMENTAL:types[o]={i:x.type.name for i,x in env.file.objects.items()}
        for pid,obj in env.file.objects.items():
            k=(o,pid)
            if obj.type.name=="Shader":
                tree=obj.read_typetree();metas[k]=dep.shader_meta(tree);r,_=prev.inventory_shader(tree);rows[k]=r
                if r["status"]=="some_slots_unproven":
                    q=gap_rows(tree)
                    need(q["linked"]==r["observation"]["link_states"].get("linked_exact_stage_dxbc",0) and sum(q["reasons"].values())==r["observation"]["link_states"].get("stage_record_unproven",0),"gap_link_replay")
                    gap.update(q["reasons"]);alt.update(q["other_platform_candidates"]);gpu.update(q["gpu_program_type_metadata"]);stages.update(q["stages"]);decode_errors+=q["other_platform_table_decode_failures"]
                elif r["status"]=="program_schema_or_budget_unproven":schema[r["reason"]]+=1
                elif r["status"]=="no_serialized_slots":empty+=1
            elif obj.type.name=="Material" and o in dep.OWNERS:
                t=obj.read_typetree(check_read=False);materials[k]=(dep.typed_pointer(t["m_Shader"]),dep.normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
            elif obj.type.name=="Texture2DArray" and o in dep.OWNERS:arrays.add(k)
        del env;gc.collect()
    known=set(rows);need(len(known)==225 and len(materials)==1556 and len(arrays)==9,"source_population")
    edges={k:{v for p in metas[k]["ptrs"] if (v:=prev.source_target(k[0],p,tables,types,known)) is not None} for k in known}
    need(sum(map(len,edges.values()))==116,"graph_scope")
    weights=Counter();aw=Counter();unresolved=0
    for (owner,_),(ptr,texenv) in materials.items():
        k=prev.source_target(owner,ptr,tables,types,known)
        if k is None:unresolved+=1
        else:weights[k]+=1
        n=sum(dep.resolve(owner,p,tables)[0] in arrays for p,_ in texenv.values())
        if n:
            need(k is not None,"array_root_missing");aw[k]+=n
    need(sum(weights.values())==1542 and unresolved==14 and sum(aw.values())==28,"material_population")
    r=reachability(rows,edges,weights,aw)
    need(r["program_gap_shader_objects"]==8 and sum(gap.values())==sum(alt.values())==sum(gpu.values())==sum(stages.values())==67 and schema=={"subshader_schema":1} and empty==1,"gap_population")
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_TRANSITIVE_PROGRAM_GAP_BOUNDARY",prior_full_census_replay_exact=True,source_shader_objects=225,source_exact_material_links=1542,unresolved_font_material_aliases=14,source_array_slots=28,
        gap_stage_rows=67,gap_reason_counts=dict(gap),other_platform_candidate_counts=dict(alt),gpu_program_type_metadata_counts=dict(gpu),gap_stage_counts=dict(stages),
        other_platform_table_decode_failures=decode_errors,unproven_schema_counts=dict(schema),empty_program_shader_count=empty,reachability=r,
        original_source_unchanged=True,source_only=True,other_platform_candidates_promoted=False,android_program_equivalence_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-gap-boundary-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TRANSITIVE_PROGRAM_GAP_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        safe={"receipt_runs","receipt_integrity","census_digest","join_digest","census_scope","join_scope","invalid_linked_payload","d3d11_replay","gap_partition","graph_scope","reach_partition","full_census_replay","owner_pin","gap_link_replay","source_population","array_root_missing","material_population","gap_population","source_mutation","paths"}
        print("GT_P05_TRANSITIVE_PROGRAM_GAP_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
