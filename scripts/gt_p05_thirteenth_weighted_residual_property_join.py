#!/usr/bin/env python3
"""Rank-thirteen source Material families, serialized route state and stage resource join.
Replay exact compiled native/original-name candidate; no Unity rerun or full export.
"""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_thirteenth_weighted_residual_translation_routes as thirteenth
from scripts import gt_p05_thirteenth_weighted_residual_native_original_name as native
from scripts import gt_material_route_keyword_state as keywords
from scripts import gt_p05_second_weighted_residual_same_export_material as material_routes
from scripts import gt_p05_top_weighted_residual_property_join as join
from scripts import t3_original_921_material_property_contract as families
from scripts import t3_particle108_shaderlab_property_parity as parity
from scripts.t3_particle108_source_propstate import serialize_properties
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context/")
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-thirteenth-weighted-residual-native-original-name-actual-49181369397.json")
need=thirteenth.need

def previous():
    native.previous();native.strip_prior()
    r=json.loads(PROOF.read_text());q=r["observed"];st=q["source_stage"];t=q["callback_totals"]
    need(r["run"]==49181369397 and r["head"]=="b7e8af87227b35c3360fef93409afd08d428d9e3" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"native_receipt")
    need(q["both_excluded_masks_removed"] and q["callback_calls"]>0 and t["removed9"]>0 and t["removed11"]>0 and t["unknownKept"]==t["otherKept"]==0 and st["scoped_filter_staged"] and st["filter_expected_masks"]==native.EXPECTED and st["filter_excluded_masks"]==native.EXCLUDED and not q["unfiltered_rank13_failure_verified"],"strip_scope")
    need(q["both_full_exact"] and q["original_name_compile_verified"] and q["all_two_native_passes_module_parity"] and q["equal_debug_stripped_module_sets"]==22 and q["different_debug_stripped_module_sets"]==0 and st["source_properties"]==4 and st["source_stage_slots"]==20 and st["source_unique_programs"]==19 and st["source_deferred_absent"] and st["source_shadowcaster_absent"] and st["forwardadd_without_fullshadows"] and st["native_pass_count"]==2,"native_scope")
    return st

def aggregate(parsed,records,shaders):
    declared,dc=families.declared_property_families(parsed)
    need(len(declared)==4 and len(records)==20,"property_stage_population")
    props,_=serialize_properties(parsed,allow_hidden_and_toggle=True,allow_out_of_range_defaults=True)
    comparisons=[parity.compare(props,s.decode("utf-8")) for s in shaders]
    need(len(comparisons)==2 and all(q["original_authored_property_names_types_exact"] and q["original_authored_property_defaults_semantically_equal"] and q["counts"]["original_names_and_types_matched"]==4 for q in comparisons),"candidate_properties")
    by=[dict(stage_records=0,textures=[],samplers=[],uniforms=[],nested=0) for _ in range(2)]
    for row in records:
        p=row["pass"];need(type(p) is int and 0<=p<2 and row["subshader"]==0,"stage_pass")
        x=by[p];x["stage_records"]+=1
        for b in row["source_texture_sampler_bindings"]:
            need(b["kind"] in ("t","s") and type(b["source_texture_name"]) is str,"resource_kind")
            x["textures" if b["kind"]=="t" else "samplers"].append(b["source_texture_name"])
        for block in row["source_constant_buffer_layouts"]:
            x["uniforms"].extend(m["name"] for m in block["members"])
            x["nested"]+=sum(len(s["members"]) for s in block["structs"])
    need([r["stage_records"] for r in by]==[10,10],"stage_pass_population")
    return declared,dict(dc),by

def actual(a):
    import UnityPy
    expected=previous();cap={}
    weight=thirteenth.source_weights;select=thirteenth.select_target
    stage_records=native.av.stage_parameter_records;layout=native.kr.shaderlab_layout
    rank13=thirteenth.previous()["anonymous_priority"][12]
    def capture_weights(renderers,tables,materials,extra,shader_of,rows):
        q=weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return q
    def capture_target(*args):
        target=select(*args)
        if args[0]==rank13:
            need("target" not in cap,"duplicate_target")
            cap["target"]=target
            selected={k:[0,0] for k,v in cap["shader_of"].items() if v==target}
            for k,(_,slots,_) in cap["renderers"].items():
                if slots is None:continue
                for ptr in slots:
                    m,state=thirteenth.fan.material_target(k[0],ptr,cap["tables"],cap["materials"],cap["extra"])
                    if state=="original_material" and m in selected:
                        selected[m][1]+=1
                        if k[0] in thirteenth.SCENES:selected[m][0]+=1
            cap["selected"]=selected
        return target
    def capture_records(pairs,orphans,passes,table,private,folders,**kwargs):
        q=stage_records(pairs,orphans,passes,table,private,folders,**kwargs)
        need("records" not in cap,"duplicate_records")
        cap["records"]=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        cap["pairs"]=pairs;cap["orphans"]=orphans;cap["passes"]=passes
        return q
    def capture_layout(parsed,passes,**kwargs):
        need("parsed" not in cap,"duplicate_layout");cap["parsed"]=parsed
        return layout(parsed,passes,**kwargs)
    with patch.object(thirteenth,"source_weights",side_effect=capture_weights),patch.object(thirteenth,"select_target",side_effect=capture_target),patch.object(native.av,"stage_parameter_records",side_effect=capture_records),patch.object(native.kr,"shaderlab_layout",side_effect=capture_layout):
        stage=native.stage(a)
    need(stage==expected,"candidate_replay")
    shaders=[(a.project/"Assets"/("GTNative%d.shader"%i)).read_bytes() for i in (0,1)]
    need([native.sha(s) for s in shaders]==expected["shader_sha256"],"candidate_hash")
    declared,dc,by=aggregate(cap["parsed"],cap["records"],shaders)
    selected=cap["selected"];target=cap["target"]
    need(len(selected)==1 and sum(x[0] for x in selected.values())==6 and sum(x[1] for x in selected.values())==6,"material_weight")
    pins=thirteenth.dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    totals=Counter();weighted=Counter();rows=[]
    for k,w in sorted(selected.items()):
        path=root/k[0];pin=pins["Raft_Data/"+k[0]][1:]
        need(thirteenth.dep.zip2.fingerprint(path)==pin,"source_material_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(k[1]);need(obj is not None and obj.type.name=="Material","material_class")
        m=obj.read_typetree(check_read=False)
        resolved,_=thirteenth.dep.resolve(k[0],thirteenth.dep.typed_pointer(m["m_Shader"]),{k[0]:[x.path for x in env.file.externals]})
        need(resolved==target,"material_shader_rejoin")
        saved=m["m_SavedProperties"];owned,stats,bound=families.normalize_private_saved_properties(saved)
        q=join.partition(declared,owned);totals.update(q);weighted.update({key:value*w[0] for key,value in q.items()})
        tex=normalize_texenvs(saved["m_TexEnvs"])
        b=sum(name in bound and declared.get(name)=="texture" for name in tex)
        n=sum(ptr[1]==0 and declared.get(name)=="texture" for name,(ptr,uv) in tex.items())
        parts=[]
        for i,p in enumerate(by):
            parts.append(dict(pass_ordinal=i,texture_resource_occurrences=join.resource_partition(p["textures"],declared,owned,True),sampler_resource_occurrences=join.resource_partition(p["samplers"],declared,owned,True),top_level_uniform_occurrences=join.resource_partition(p["uniforms"],declared,owned,False)))
        packet,route_counts=native.kr.keyword_routes(cap["parsed"],cap["pairs"],cap["orphans"],cap["passes"])
        need(route_counts["source_exact_keyword_routes_by_pass"]==[4,5] and route_counts["source_unmatched_vertex_keyword_sets_by_pass"]==[2,0],"keyword_topology")
        try:
            valid,invalid,disabled=keywords.normalize(m)
        except keywords.Unproven as e:
            # A legacy/unsupported material keyword container must not turn
            # into a guessed empty set or invalidate independent property work.
            keyword_scope=dict(state="unproven_serialized_schema",valid_count=None,invalid_count=None,disabled_pass_count=None,pass_observations=[])
        else:
            observations=[]
            for route in packet:
                universe=frozenset(x["name"] for x in route["keyword_universe"])
                observations.append(material_routes.route_observation(valid,invalid,universe,[frozenset(x["enabled"]) for x in route["routes"]],[frozenset(x) for x in route["unmatched_vertex_keywords"]]))
            keyword_scope=dict(state="decoded_serialized_only",valid_count=len(valid),invalid_count=len(invalid),disabled_pass_count=len(disabled),pass_observations=observations)
        rows.append(dict(scene_slots=w[0],all_owner_slots=w[1],saved_family_counts=stats,declared_partition=q,declared_texture_saved_bound=b,declared_texture_saved_null=n,pass_resource_partitions=parts,serialized_keyword_scope=keyword_scope))
        need(thirteenth.dep.zip2.fingerprint(path)==pin,"source_material_changed")
    need(sum(totals[k] for k in ("matched","absent","wrong_family_only"))==4*len(selected),"material_partition")
    return dict(status="OBSERVED_P05_THIRTEENTH_MATERIAL_PROPERTY_STAGE_JOIN",prior_native_run=49181369397,exact_prior_candidate_replay=True,selected_source_materials=1,source_scene_slots=6,source_all_owner_slots=6,declared_properties=4,declared_families=dc,candidate_property_parity_arms=2,candidate_property_names_types_defaults_matched_each=4,stage_records=20,
        pass_resource_populations=[dict(pass_ordinal=i,stage_records=p["stage_records"],texture_resource_occurrences=len(p["textures"]),sampler_resource_occurrences=len(p["samplers"]),top_level_uniform_occurrences=len(p["uniforms"]),nested_uniform_member_occurrences=p["nested"]) for i,p in enumerate(by)],
        material_declared_partition=dict(totals),scene_slot_weighted_partition=dict(weighted),anonymous_material_observations=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),source_only=True,source_names_only_for_resource_join=True,unsaved_default_possible_not_evaluated=True,undeclared_resource_engine_binding_not_inferred=True,source_deferred_absent=True,source_shadowcaster_absent=True,forwardadd_without_fullshadows=True,exact_strip_configuration_replayed=True,isolated_prior_compile_parity_verified=True,unfiltered_rank13_failure_verified=False,same_export_guid_verified=False,source_texture_payload_or_runtime_binding_verified=False,postrestorer_dummy_status_verified=False,original_runtime_keyword_mapping_verified=False,original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();join.selftest();native.selftest()
    assert join.partition({"X":"texture"},{"X":{"texture","float"}})["wrong_family_entries"]==1
    assert join.resource_partition(["A","A","B"],{"A":"texture"},{"A":{"texture"}},True)=={"declared_matching_saved_family":2,"not_declared":1}
    print("GT_P05_THIRTEENTH_PROPERTY_JOIN_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-thirteenth-property-join-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_THIRTEENTH_PROPERTY_JOIN_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"native_receipt","native_scope","strip_scope","keyword_topology","property_stage_population","candidate_properties","stage_pass","resource_kind","stage_pass_population","duplicate_target","duplicate_records","duplicate_layout","candidate_replay","candidate_hash","material_weight","source_material_pin","material_class","material_shader_rejoin","source_material_changed","material_partition","paths"}
        print("GT_P05_THIRTEENTH_PROPERTY_JOIN_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
