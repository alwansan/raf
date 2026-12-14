#!/usr/bin/env python3
"""Rank-twenty-first source Material families, serialized route state and stage resource join.
Replay exact compiled native/original-name candidate; no Unity rerun or full export.
"""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twenty_first_weighted_residual_translation_routes as rank21
from scripts import gt_p05_twenty_first_weighted_residual_native_original_name as native
from scripts import gt_p05_twenty_first_native_exact_strip as strip
from scripts import gt_material_route_keyword_state as keywords
from scripts import gt_p05_second_weighted_residual_same_export_material as material_routes
from scripts import gt_p05_top_weighted_residual_property_join as join
from scripts import t3_original_921_material_property_contract as families
from scripts import t3_particle108_shaderlab_property_parity as parity
from scripts.t3_particle108_source_propstate import serialize_properties
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context/")
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-twenty-first-native-exact-strip-actual-49244917851.json")
need=rank21.need
source=rank21.old

def previous():
    original,_=strip.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];st=q["source_stage"];n=q["native_observed"];t=q["callback_totals"]
    need(r["run"]==49244917851 and r["head"]=="ca0314e41bf47896141f529c315974d09b080ea5" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"],"native_receipt")
    need(q["isolated_native_compile_repair_verified"] and q["both_excluded_masks_removed"] and q["callback_calls"]==1 and t["removed9"]==t["removed11"]==3 and t["unknownKept"]==t["otherKept"]==0 and st["original_stage"]==original and st["source_guard_and_shader_bytes_unchanged"] and st["only_forwardbase_vulkan_candidate_filter"] and st["expected_masks"]==strip.EXPECTED and st["excluded_masks"]==strip.EXCLUDED,"strip_scope")
    need(n["source_stage"]==original and n["both_full_exact"] and n["original_name_compile_verified"] and n["all_three_native_passes_module_parity"] and n["equal_debug_stripped_module_sets"]==26 and n["different_debug_stripped_module_sets"]==0 and original["source_properties"]==6 and original["source_stage_slots"]==24 and original["source_unique_programs"]==22 and original["source_deferred_absent"] and original["source_shadowcaster_present"] and original["fixed_shadow_bit_projection"] and not original["forwardadd_fullshadows"] and original["native_pass_count"]==3,"native_scope")
    prop=original["property_contract"]
    need(prop["strict_original_contract"] and prop["strict_failure_category"] is None and prop["flag_population"]=={"0":4,"1":2} and prop["attribute_property_count"]==0 and prop["property_fragment_identity"],"property_scope")
    return st

def aggregate(parsed,records,shaders,expected):
    declared,dc=families.declared_property_families(parsed)
    need(len(declared)==6 and len(records)==24,"property_stage_population")
    ranges=native.original_range_contract_safe_census(parsed)
    props,_=serialize_properties(parsed,allow_hidden_and_toggle=True,allow_out_of_range_defaults=ranges["source_original_Range_default_outside_lower_upper_count"]>0)
    need(native.sha(props.encode())==expected["original_stage"]["property_contract"]["property_fragment_sha256"] and all(s.decode("utf-8").count(props)==1 for s in shaders),"property_fragment_identity")
    comparisons=[parity.compare(props,s.decode("utf-8")) for s in shaders]
    need(len(comparisons)==2 and all(q["original_authored_property_names_types_exact"] and q["original_authored_property_defaults_semantically_equal"] and q["counts"]["original_names_and_types_matched"]==6 for q in comparisons),"candidate_properties")
    by=[dict(stage_records=0,textures=[],samplers=[],uniforms=[],nested=0) for _ in range(3)]
    for row in records:
        p=row["pass"];need(type(p) is int and 0<=p<3 and row["subshader"]==0,"stage_pass")
        x=by[p];x["stage_records"]+=1
        for b in row["source_texture_sampler_bindings"]:
            need(b["kind"] in ("t","s") and type(b["source_texture_name"]) is str,"resource_kind")
            x["textures" if b["kind"]=="t" else "samplers"].append(b["source_texture_name"])
        for block in row["source_constant_buffer_layouts"]:
            x["uniforms"].extend(m["name"] for m in block["members"])
            x["nested"]+=sum(len(s["members"]) for s in block["structs"])
    need([r["stage_records"] for r in by]==[10,10,4],"stage_pass_population")
    return declared,dict(dc),by

def actual(a):
    import UnityPy
    expected=previous();cap={}
    weight=source.source_weights;select=source.select_target
    stage_records=native.av.stage_parameter_records;layout=native.kr.shaderlab_layout
    rank21_row=rank21.previous()["anonymous_priority"][20]
    def capture_weights(renderers,tables,materials,extra,shader_of,rows):
        q=weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return q
    def capture_target(*args):
        target=select(*args)
        if args[0]==rank21_row:
            need("target" not in cap,"duplicate_target")
            cap["target"]=target
            selected={k:[0,0] for k,v in cap["shader_of"].items() if v==target}
            for k,(_,slots,_) in cap["renderers"].items():
                if slots is None:continue
                for ptr in slots:
                    m,state=source.fan.material_target(k[0],ptr,cap["tables"],cap["materials"],cap["extra"])
                    if state=="original_material" and m in selected:
                        selected[m][1]+=1
                        if k[0] in source.SCENES:selected[m][0]+=1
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
    with patch.object(source,"source_weights",side_effect=capture_weights),patch.object(source,"select_target",side_effect=capture_target),patch.object(native.av,"stage_parameter_records",side_effect=capture_records),patch.object(native.kr,"shaderlab_layout",side_effect=capture_layout):
        stage=strip.stage(a)
    need(stage==expected,"candidate_replay")
    shaders=[(a.project/"Assets"/("GTNative%d.shader"%i)).read_bytes() for i in (0,1)]
    need([native.sha(s) for s in shaders]==expected["original_stage"]["shader_sha256"],"candidate_hash")
    declared,dc,by=aggregate(cap["parsed"],cap["records"],shaders,expected)
    selected=cap["selected"];target=cap["target"]
    need(len(selected)==1 and sum(x[0] for x in selected.values())==0 and sum(x[1] for x in selected.values())==4,"material_weight")
    pins=source.dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    totals=Counter();weighted=Counter();rows=[]
    for k,w in sorted(selected.items()):
        path=root/k[0];pin=pins["Raft_Data/"+k[0]][1:]
        need(source.dep.zip2.fingerprint(path)==pin,"source_material_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(k[1]);need(obj is not None and obj.type.name=="Material","material_class")
        m=obj.read_typetree(check_read=False)
        resolved,_=source.dep.resolve(k[0],source.dep.typed_pointer(m["m_Shader"]),{k[0]:[x.path for x in env.file.externals]})
        need(resolved==target,"material_shader_rejoin")
        saved=m["m_SavedProperties"];owned,stats,bound=families.normalize_private_saved_properties(saved)
        q=join.partition(declared,owned);totals.update(q);weighted.update({key:value*w[0] for key,value in q.items()})
        tex=normalize_texenvs(saved["m_TexEnvs"])
        b=sum(name in bound and declared.get(name)=="texture" for name in tex)
        n=sum(ptr[1]==0 and declared.get(name)=="texture" for name,(ptr,uv) in tex.items())
        uv_count=sum(uv is not None and declared.get(name)=="texture" for name,(ptr,uv) in tex.items())
        need(uv_count==b+n,"declared_texture_uv_scope")
        parts=[]
        for i,p in enumerate(by):
            parts.append(dict(pass_ordinal=i,texture_resource_occurrences=join.resource_partition(p["textures"],declared,owned,True),sampler_resource_occurrences=join.resource_partition(p["samplers"],declared,owned,True),top_level_uniform_occurrences=join.resource_partition(p["uniforms"],declared,owned,False)))
        packet,route_counts=native.kr.keyword_routes(cap["parsed"],cap["pairs"],cap["orphans"],cap["passes"])
        need(route_counts["source_exact_keyword_routes_by_pass"]==[4,5,2] and route_counts["source_unmatched_vertex_keyword_sets_by_pass"]==[2,0,0],"keyword_topology")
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
        rows.append(dict(scene_slots=w[0],all_owner_slots=w[1],saved_family_counts=stats,declared_partition=q,declared_texture_saved_bound=b,declared_texture_saved_null=n,declared_texture_uv_finite=uv_count,pass_resource_partitions=parts,serialized_keyword_scope=keyword_scope))
        need(source.dep.zip2.fingerprint(path)==pin,"source_material_changed")
    need(sum(totals[k] for k in ("matched","absent","wrong_family_only"))==6*len(selected),"material_partition")
    return dict(status="OBSERVED_P05_RANK21_MATERIAL_PROPERTY_STAGE_JOIN",prior_native_run=49244917851,exact_prior_candidate_replay=True,selected_source_materials=1,source_scene_slots=0,source_all_owner_slots=4,declared_properties=6,declared_families=dc,candidate_property_parity_arms=2,candidate_property_names_types_defaults_matched_each=6,stage_records=24,
        pass_resource_populations=[dict(pass_ordinal=i,stage_records=p["stage_records"],texture_resource_occurrences=len(p["textures"]),sampler_resource_occurrences=len(p["samplers"]),top_level_uniform_occurrences=len(p["uniforms"]),nested_uniform_member_occurrences=p["nested"]) for i,p in enumerate(by)],
        material_declared_partition=dict(totals),scene_slot_weighted_partition=dict(weighted),anonymous_material_observations=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),source_only=True,source_names_only_for_resource_join=True,unsaved_default_possible_not_evaluated=True,undeclared_resource_engine_binding_not_inferred=True,source_deferred_absent=True,source_shadowcaster_present=True,forwardadd_without_fullshadows=True,strict_original_property_fragment_replayed=True,fixed_shadow_projection_replayed=True,exact_strip_configuration_replayed=True,isolated_prior_compile_repair_verified=True,same_export_guid_verified=False,source_texture_payload_or_runtime_binding_verified=False,postrestorer_dummy_status_verified=False,original_runtime_keyword_mapping_verified=False,original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();join.selftest();strip.selftest()
    assert join.partition({"X":"texture"},{"X":{"texture","float"}})["wrong_family_entries"]==1
    assert join.resource_partition(["A","A","B"],{"A":"texture"},{"A":{"texture"}},True)=={"declared_matching_saved_family":2,"not_declared":1}
    print("GT_P05_RANK21_PROPERTY_JOIN_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank21-property-join-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK21_PROPERTY_JOIN_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"property_scope","property_fragment_identity","declared_texture_uv_scope","native_receipt","native_scope","strip_scope","keyword_topology","property_stage_population","candidate_properties","stage_pass","resource_kind","stage_pass_population","duplicate_target","duplicate_records","duplicate_layout","candidate_replay","candidate_hash","material_weight","source_material_pin","material_class","material_shader_rejoin","source_material_changed","material_partition","paths"}
        print("GT_P05_RANK21_PROPERTY_JOIN_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
