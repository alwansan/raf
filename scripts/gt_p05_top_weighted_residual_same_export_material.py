#!/usr/bin/env python3
"""Exact same-export identity and material keyword evidence, never runtime routing."""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_weighted_same_export_shader_priority as raw
from scripts import gt_p05_top_weighted_residual_translation as top
from scripts import gt_p05_historical_post23_weighted_residual as hist
from scripts import gt_material_route_keyword_state as kw
from scripts import b43_material_keyword_fidelity as b43
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_keyword_candidate_plan as candidate
from scripts.w1_recover_depth_passes import variant_key
need=raw.need
UNITY=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-unity-actual-49083101570.json")
COUNTS=[8,5,8]
ORPHANS=[8,0,0]
MODES=["ForwardBase","ForwardAdd","Deferred"]

def admission():
    u=json.loads(UNITY.read_text())
    q=u["observed"]
    need(u["run"]==49083101570 and u["head"]=="c4848c7e34877fc3d913d1f6ccd018a6c4250140" and u["conclusion"]=="success" and u["independent_bundle_decode_pass"] and u["cleanup_pass"],"unity_receipt")
    need(q["vertex_routes_by_pass"]==q["fragment_routes_by_pass"]==COUNTS and q["source_pass_modes"]==MODES and q["unity_errors"]==0 and q["vertex_and_fragment_entrypoints_verified"] and not q["same_export_guid_verified"] and not q["original_runtime_keyword_mapping_verified"],"unity_scope")
    prior,previous,groups=hist.admission()
    return prior,previous,groups

def material_from_fields(v):
    need(type(v) is tuple and len(v)==3 and all(type(x) is tuple for x in v),"export_keyword_field_shape")
    return {key:list(row) for key,row in zip(b43.FIELDS,v,strict=True)}

def route_observation(valid,invalid,universe,paired,orphans):
    # Projection onto this pass is only a serialized-material observation.
    # Absence of a serialized keyword is not proof of engine/global state.
    need(not valid&invalid and all(x<=universe for x in paired+orphans) and len(set(paired+orphans))==len(paired)+len(orphans),"route_sets")
    projected=valid&universe
    return dict(exact_projected_paired_count=sum(x==projected for x in paired),
        exact_projected_orphan_count=sum(x==projected for x in orphans),
        paired_superset_of_serialized_valid_count=sum(projected<=x for x in paired),
        orphan_superset_of_serialized_valid_count=sum(projected<=x for x in orphans),
        paired_intersect_serialized_invalid_count=sum(bool(invalid&x) for x in paired),
        orphan_intersect_serialized_invalid_count=sum(bool(invalid&x) for x in orphans),
        valid_keywords_in_pass_universe=len(projected),invalid_keywords_in_pass_universe=len(invalid&universe))

def selftest():
    admission()
    assert kw.compare({"m_ValidKeywords":["A"],"m_InvalidKeywords":["B"],"disabledShaderPasses":[]},material_from_fields((("A",),("B",),())))=={"valid_keyword":1,"invalid_keyword":1,"disabled_pass":0}
    try:kw.compare({"m_ValidKeywords":["A"],"m_InvalidKeywords":["B"],"disabledShaderPasses":[]},material_from_fields((("B",),("A",),())))
    except kw.Mismatch:pass
    else:raise AssertionError("keyword lane swap admitted")
    r=route_observation(frozenset(["A"]),frozenset(["B"]),frozenset(["A","B"]),[frozenset(["A"]),frozenset(["A","B"])],[frozenset(["B"])])
    assert r["exact_projected_paired_count"]==1 and r["paired_superset_of_serialized_valid_count"]==2 and r["paired_intersect_serialized_invalid_count"]==1 and r["exact_projected_orphan_count"]==0
    try:route_observation(frozenset(),frozenset(),frozenset(["A"]),[frozenset(["A"])],[frozenset(["A"])])
    except ValueError:pass
    else:raise AssertionError("paired and orphan collision admitted")
    print("GT_P05_TOP_SAME_EXPORT_CONTROLS_PASS")

def audit_target(a,cap,prior_raw,groups):
    import UnityPy
    target=top.select_target(top.previous()["anonymous_priority"][0],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
    selected={k for k,v in cap["shader_of"].items() if v==target}
    need(len(selected)==3 and all(k in cap["joins"] for k in selected),"selected_source_material_population")
    destinations=[]
    for k in selected:
        status,dst=cap["joins"][k]
        need(status==raw.DUMMY and dst is not None,"selected_raw_material_pointer")
        destinations.append(dst)
    need(len(set(destinations))==3,"selected_material_yaml_identity")
    pointer=cap["shaders"][raw.short(target)]
    need(pointer[0]==4800000 and pointer[2]=="3" and cap["shader_counts"][pointer]==1 and all(cap["actual"][d]==pointer for d in destinations),"selected_shader48_guid_identity")
    need(sum(p==pointer for p in cap["actual"].values())==3,"actual_shader_reference_population")
    pins=raw.dep.zip2.manifest(a.checkout)
    paths={o:a.source/o for o in raw.dep.OWNERS};paths.update({o:a.supplemental/o for o in raw.dep.SUPPLEMENTAL})
    def load(key,kind):
        o,pid=key;path=paths[o]
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"source_owner_pin")
        env=UnityPy.load(str(path))
        obj=env.file.objects.get(pid)
        need(obj is not None and obj.type.name==kind,"source_object_identity")
        t=obj.read_typetree()
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"source_owner_changed")
        return t
    tree=load(target,"Shader");parsed=tree["m_ParsedForm"]
    pc=top.pc
    ts=[pc.records(parts) for platform,parts in pc.decoded_platforms(tree) if platform==4]
    need(len(ts)==1,"source_d3d11_table")
    pairs,orphans,passes,distinct=av.enumerate_all(parsed,ts[0],variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(3,21,8,36))
    packet,routing=kr.keyword_routes(parsed,pairs,orphans,passes)
    need(routing["source_exact_keyword_routes_by_pass"]==COUNTS and routing["source_unmatched_vertex_keyword_sets_by_pass"]==ORPHANS and [candidate.mode_of(p["original_state"]) for p in passes]==MODES,"source_route_topology")
    names=frozenset(parsed["m_KeywordNames"])
    flags=Counter(str(x) for x in parsed["m_KeywordFlags"])
    before=raw.full.inventory(a.project)
    exported=b43.exported_materials(a.project)
    need(len(exported)==1536 and all(d in exported for d in destinations),"keyword_yaml_population")
    buckets=Counter();per_material=[];equal=0;matched=0
    for k in sorted(selected):
        original=load(k,"Material")
        dst=cap["joins"][k][1]
        actual=material_from_fields(exported[dst])
        v,i,disabled=kw.normalize(original)
        avv,avi,avd=kw.normalize(actual)
        same=kw.compare(original,actual)
        equal+=1
        matched+=int(v==avv and i==avi and disabled==avd)
        buckets.update(same)
        row=dict(valid_keywords=len(v),invalid_keywords=len(i),disabled_passes=len(disabled),valid_outside_shader_table=len(v-names),invalid_outside_shader_table=len(i-names),pass_observations=[])
        for r in packet:
            universe=frozenset(x["name"] for x in r["keyword_universe"])
            row["pass_observations"].append(route_observation(v,i,universe,[frozenset(x["enabled"]) for x in r["routes"]],[frozenset(x) for x in r["unmatched_vertex_keywords"]]))
        per_material.append(row)
    need(equal==matched==3 and raw.full.inventory(a.project)==before,"material_keyword_parity")
    return dict(selected_source_material_documents=3,exact_selected_material_trace_yaml_joins=3,selected_raw_dummy_shader_guid_count=1,
        exact_same_raw_export_shader48_guid_verified=True,selected_raw_yaml_material_documents=3,selected_serialized_keyword_pass_parity=equal,
        shader_keyword_flag_population=dict(flags),shader_declared_keyword_count=len(names),material_keyword_lane_totals=dict(buckets),
        anonymous_material_route_observations=sorted(per_material,key=lambda x:json.dumps(x,sort_keys=True)),
        source_exact_pairs_by_pass=COUNTS,unmatched_vertex_by_pass=ORPHANS,source_pass_modes=MODES,source_unique_programs=len(distinct),
        source_material_keyword_projection_only=True,original_source_and_export_unchanged=True)

def actual(a):
    prior,prior_raw,groups=admission();cap={};joins={}
    classify=raw.classify;weighted=raw.weighted
    def classify_wrap(k,sh,mats,shaders,actual,profiles,names,mc,sc):
        res=classify(k,sh,mats,shaders,actual,profiles,names,mc,sc)
        joins[k]=res
        cap.update(names=names,shaders=shaders,actual=actual,shader_counts=sc)
        return res
    def weighted_wrap(renderers,tables,materials,extra,shader_of,states,rows):
        result=weighted(renderers,tables,materials,extra,shader_of,states,rows)
        cap.update(shader_of=shader_of,source=hist.source_weights(renderers,tables,materials,extra,shader_of,rows))
        return result
    with patch.object(raw,"classify",side_effect=classify_wrap),patch.object(raw,"weighted",side_effect=weighted_wrap):
        replay=raw.actual(a)
    need(replay==prior_raw,"full_raw_weighted_replay")
    cap["joins"]=joins
    selected=audit_target(a,cap,prior_raw,groups)
    return dict(status="OBSERVED_P05_TOP_WEIGHTED_RESIDUAL_SAME_EXPORT_MATERIAL",prior_unity_run=49083101570,prior_weighted_export_run=49075483588,exact_full_raw_weighted_replay=True,
        selected_source_scene_slots=10721,selected_source_all_owner_slots=10724,**selected,raw_export_only=True,postrestorer_dummy_status_verified=False,
        original_runtime_keyword_mapping_verified=False,original_keyword_scope_verified=False,numeric_or_visual_equivalence=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.project),"paths")
        for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out):raw.dep.zip2.safe(x)
        with (a.out.parent/"gt-p05-top-same-export-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_SAME_EXPORT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        print("GT_P05_TOP_SAME_EXPORT_BLOCKED type="+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
