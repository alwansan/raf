#!/usr/bin/env python3
"""Rank-twenty-second source Material families, serialized route state and stage resource join.
Replay exact compiled native/original-name candidate; no Unity rerun or full export.
"""
import argparse,contextlib,json,math,struct
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twenty_second_weighted_residual_translation_routes as rank22
from scripts import gt_p05_twenty_second_weighted_residual_native_original_name as native
from scripts import gt_material_route_keyword_state as keywords
from scripts import gt_p05_second_weighted_residual_same_export_material as material_routes
from scripts import gt_p05_top_weighted_residual_property_join as join
from scripts import t3_original_921_material_property_contract as families
from scripts import t3_particle108_shaderlab_property_parity as parity
from scripts.t3_particle108_source_propstate import serialize_properties
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context/")
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-twenty-second-weighted-residual-native-original-name-actual-49253256655.json")
need=rank22.need
source=rank22
BLOCKED=BASE/"p05-twenty-second-weighted-residual-property-join-blocked-49256855758.json"

def previous():
    old=json.loads(BLOCKED.read_text())
    need(old["run"]==49256855758 and old["head"]=="124c7011124b6ea99de289fff20ec3b12fee47d8" and old["conclusion"]=="failure" and old["error_type"]=="PrivateFamilyDecodeError" and old["cleanup_pass"] and old["artifact"] is None,"blocked_receipt")
    native.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];st=q["source_stage"]
    need(r["run"]==49253256655 and r["head"]=="5e1fab159ac03403ea6b7b27524efcb467cc8d05" and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"],"native_receipt")
    need(q["both_full_exact"] and q["original_name_compile_verified"] and q["all_four_native_passes_module_parity"] and q["common_route_stage_entries"]==q["equal_debug_stripped_module_sets"]==78 and q["different_debug_stripped_module_sets"]==0 and [p["equal"] for p in q["per_pass_module_parity"]]==[32,26,16,4] and not q["original_runtime_keyword_mapping_verified"] and not q["original_stage_sharing_verified"],"native_scope")
    need(st["expected_routes"]==[16,13,8,2] and st["source_properties"]==4 and st["source_stage_slots"]==70 and st["source_unique_programs"]==54 and st["source_deferred_present"] and st["source_shadowcaster_present"] and st["forwardadd_fullshadows"] and st["native_pass_count"]==4 and st["prior_named_pairs_run"]==49249823427 and st["exact_source_translation_route_replay"],"native_scope")
    shadow=st["shadow_projection"]
    need(shadow["fixed_shadow_bit_count"]==shadow["unknown_keyword_count"]==shadow["unknown_always_enabled_count"]==1 and shadow["projection_bijective"] and shadow["original_keyword_count"]==3 and shadow["projected_keyword_count"]==2 and shadow["unknown_route_populations"]==[2] and shadow["unknown_serialized_flags"]==[0],"shadow_scope")
    prop=st["property_contract"]
    need(prop["strict_original_contract"] and prop["strict_failure_category"] is None and prop["flag_population"]=={"0":3,"1":1} and prop["attribute_property_count"]==0 and prop["property_fragment_identity"],"property_scope")
    return st

def aggregate(parsed,records,shaders,expected):
    declared,dc=families.declared_property_families(parsed)
    need(len(declared)==4 and len(records)==70,"property_stage_population")
    ranges=native.original_range_contract_safe_census(parsed)
    props,_=serialize_properties(parsed,allow_hidden_and_toggle=True,allow_out_of_range_defaults=ranges["source_original_Range_default_outside_lower_upper_count"]>0)
    need(native.sha(props.encode())==expected["property_contract"]["property_fragment_sha256"] and all(s.decode("utf-8").count(props)==1 for s in shaders),"property_fragment_identity")
    comparisons=[parity.compare(props,s.decode("utf-8")) for s in shaders]
    need(len(comparisons)==2 and all(q["original_authored_property_names_types_exact"] and q["original_authored_property_defaults_semantically_equal"] and q["counts"]["original_names_and_types_matched"]==4 for q in comparisons),"candidate_properties")
    by=[dict(stage_records=0,textures=[],samplers=[],uniforms=[],nested=0) for _ in range(4)]
    for row in records:
        p=row["pass"];need(type(p) is int and 0<=p<4 and row["subshader"]==0,"stage_pass")
        x=by[p];x["stage_records"]+=1
        for b in row["source_texture_sampler_bindings"]:
            need(b["kind"] in ("t","s") and type(b["source_texture_name"]) is str,"resource_kind")
            x["textures" if b["kind"]=="t" else "samplers"].append(b["source_texture_name"])
        for block in row["source_constant_buffer_layouts"]:
            x["uniforms"].extend(m["name"] for m in block["members"])
            x["nested"]+=sum(len(s["members"]) for s in block["structs"])
    need([r["stage_records"] for r in by]==[24,26,16,4],"stage_pass_population")
    return declared,dict(dc),by

def number_kind(v,scalar=False):
    if type(v) not in (float,int):return "invalid_type"
    try:
        n=float(v)
        if math.isnan(n):return "nan"
        if math.isinf(n):return "positive_infinity" if n>0 else "negative_infinity"
        if scalar:struct.pack("<f",n)
        return "finite"
    except (OverflowError,struct.error):return "out_of_range"

def rows_for(saved,field,declared):
    if type(saved) is not dict or field not in saved:return dict(container="absent",entries=0,shape_errors=0,duplicate_names=0,declared_name_entries=0,component_classes={},declared_component_classes={})
    items=saved[field]
    if type(items) is not list:return dict(container="unsupported",entries=0,shape_errors=0,duplicate_names=0,declared_name_entries=0,component_classes={},declared_component_classes={})
    need(len(items)<=256,"diagnostic_budget")
    shapes=dups=dec=0;names=set();classes=Counter();dclasses=Counter()
    for item in items:
        if isinstance(item,(list,tuple)) and len(item)==2:k,v=item
        elif type(item) is dict and set(item)=={"m_First","m_Second"}:k,v=item["m_First"],item["m_Second"]
        else:shapes+=1;continue
        if type(k) is not str or not k:shapes+=1;continue
        if k in names:dups+=1
        names.add(k);is_declared=k in declared;dec+=int(is_declared)
        if field=="m_Colors":
            if type(v) is not dict or set(v)!={"r","g","b","a"}:shapes+=1;continue
            obs=[number_kind(v[c]) for c in ("r","g","b","a")]
        elif field=="m_Floats":obs=[number_kind(v,True)]
        elif field=="m_Ints":obs=["finite" if type(v) is int and -(2**31)<=v<2**31 else "invalid_int32"]
        else:
            # Texture identity and UV are independently parsed by the existing strict reader.
            obs=[]
        classes.update(obs)
        if is_declared:dclasses.update(obs)
    return dict(container="array",entries=len(items),shape_errors=shapes,duplicate_names=dups,declared_name_entries=dec,component_classes=dict(classes),declared_component_classes=dict(dclasses))

def family_diagnostic(saved,declared):
    fields=("m_TexEnvs","m_Colors","m_Floats","m_Ints")
    result={f:rows_for(saved,f,declared) for f in fields}
    try:
        owned,stats,bound=families.normalize_private_saved_properties(saved)
    except families.PrivateFamilyDecodeError as e:
        category=e.category
        need(category in families.FAMILY_FAILURES,"diagnostic_category")
        return None,None,None,dict(strict_state="blocked",category=category,fields=result)
    else:return owned,stats,bound,dict(strict_state="decoded",category=None,fields=result)

def actual(a):
    import UnityPy
    expected=previous();cap={}
    weight=source.source_weights;select=source.select_target
    stage_records=native.av.stage_parameter_records;layout=native.kr.shaderlab_layout
    rank22_row=rank22.previous()["anonymous_priority"][21]
    def capture_weights(renderers,tables,materials,extra,shader_of,rows):
        q=weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return q
    def capture_target(*args):
        target=select(*args)
        if args[0]==rank22_row:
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
        stage=native.stage(a)
    need(stage==expected,"candidate_replay")
    shaders=[(a.project/"Assets"/("GTNative%d.shader"%i)).read_bytes() for i in (0,1)]
    need([native.sha(s) for s in shaders]==expected["shader_sha256"] and native.sha((a.project/"GTNativeRequests.json").read_bytes())==expected["request_sha256"],"candidate_hash")
    declared,dc,by=aggregate(cap["parsed"],cap["records"],shaders,expected)
    selected=cap["selected"];target=cap["target"]
    need(len(selected)==3 and sum(x[0] for x in selected.values())==0 and sorted(x[1] for x in selected.values())==[0,1,1],"material_weight")
    pins=source.dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    totals=Counter();weighted=Counter();owner_weighted=Counter();rows=[]
    for k,w in sorted(selected.items()):
        path=root/k[0];pin=pins["Raft_Data/"+k[0]][1:]
        need(source.dep.zip2.fingerprint(path)==pin,"source_material_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(k[1]);need(obj is not None and obj.type.name=="Material","material_class")
        m=obj.read_typetree(check_read=False)
        resolved,_=source.dep.resolve(k[0],source.dep.typed_pointer(m["m_Shader"]),{k[0]:[x.path for x in env.file.externals]})
        need(resolved==target,"material_shader_rejoin")
        saved=m["m_SavedProperties"];owned,stats,bound,diagnostic=family_diagnostic(saved,declared)
        q=None;parts=[]
        if owned is not None:
            q=join.partition(declared,owned);totals.update(q);weighted.update({key:value*w[0] for key,value in q.items()});owner_weighted.update({key:value*w[1] for key,value in q.items()})
            for i,p in enumerate(by):
                parts.append(dict(pass_ordinal=i,texture_resource_occurrences=join.resource_partition(p["textures"],declared,owned,True),sampler_resource_occurrences=join.resource_partition(p["samplers"],declared,owned,True),top_level_uniform_occurrences=join.resource_partition(p["uniforms"],declared,owned,False)))
        # Preserve independently authenticated texture pointer and UV evidence, even if
        # the color/scalar reader blocks. Do not manufacture a successful family join.
        tex=normalize_texenvs(saved["m_TexEnvs"])
        b=sum(ptr[1]!=0 and declared.get(name)=="texture" for name,(ptr,uv) in tex.items())
        n=sum(ptr[1]==0 and declared.get(name)=="texture" for name,(ptr,uv) in tex.items())
        uv_count=sum(uv is not None and declared.get(name)=="texture" for name,(ptr,uv) in tex.items())
        need(uv_count<=b+n,"declared_texture_uv_scope")
        if owned is not None:need(b==sum(name in bound and declared.get(name)=="texture" for name in tex),"texture_crosscheck")
        packet,route_counts=native.kr.keyword_routes(cap["parsed"],cap["pairs"],cap["orphans"],cap["passes"])
        need(route_counts["source_exact_keyword_routes_by_pass"]==[8,13,8,2] and route_counts["source_unmatched_vertex_keyword_sets_by_pass"]==[8,0,0,0],"keyword_topology")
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
        rows.append(dict(scene_slots=w[0],all_owner_slots=w[1],saved_family_counts=stats,declared_partition=q,family_diagnostic=diagnostic,declared_texture_saved_bound=b,declared_texture_saved_null=n,declared_texture_uv_finite=uv_count,pass_resource_partitions=parts,serialized_keyword_scope=keyword_scope))
        need(source.dep.zip2.fingerprint(path)==pin,"source_material_changed")
    decoded=sum(r["family_diagnostic"]["strict_state"]=="decoded" for r in rows)
    need(sum(totals[k] for k in ("matched","absent","wrong_family_only"))==4*decoded and len(rows)==3,"material_partition")
    blocked=Counter(r["family_diagnostic"]["category"] for r in rows if r["family_diagnostic"]["strict_state"]=="blocked")
    need(sum(blocked.values())==3-decoded and bool(blocked),"prior_failure_not_reproduced")
    return dict(status="OBSERVED_P05_RANK22_MATERIAL_FAMILY_DIAGNOSTIC",prior_blocked_run=49256855758,strict_decoded_materials=decoded,strict_blocked_materials=3-decoded,strict_blocked_categories=dict(blocked),full_material_family_join_verified=False,prior_native_run=49253256655,exact_prior_candidate_replay=True,selected_source_materials=3,used_source_materials=2,source_scene_slots=0,source_all_owner_slots=2,declared_properties=4,declared_families=dc,candidate_property_parity_arms=2,candidate_property_names_types_defaults_matched_each=4,stage_records=70,
        pass_resource_populations=[dict(pass_ordinal=i,stage_records=p["stage_records"],texture_resource_occurrences=len(p["textures"]),sampler_resource_occurrences=len(p["samplers"]),top_level_uniform_occurrences=len(p["uniforms"]),nested_uniform_member_occurrences=p["nested"]) for i,p in enumerate(by)],
        material_declared_partition=dict(totals),scene_slot_weighted_partition=dict(weighted),all_owner_slot_weighted_partition=dict(owner_weighted),anonymous_material_observations=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),source_only=True,source_names_only_for_resource_join=True,unsaved_default_possible_not_evaluated=True,undeclared_resource_engine_binding_not_inferred=True,source_deferred_present=True,source_shadowcaster_present=True,forwardadd_fullshadows=True,strict_original_property_fragment_replayed=True,fixed_shadow_projection_replayed=True,exact_request_hash_replayed=True,isolated_prior_native_compile_verified=True,same_export_guid_verified=False,source_texture_payload_or_runtime_binding_verified=False,postrestorer_dummy_status_verified=False,original_runtime_keyword_mapping_verified=False,original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();join.selftest();native.selftest()
    assert join.partition({"X":"texture"},{"X":{"texture","float"}})["wrong_family_entries"]==1
    assert join.resource_partition(["A","A","B"],{"A":"texture"},{"A":{"texture"}},True)=={"declared_matching_saved_family":2,"not_declared":1}
    fixture={"m_TexEnvs":[],"m_Colors":[("fixture",{"r":float("nan"),"g":1.0,"b":float("inf"),"a":float("-inf")})],"m_Floats":[],"m_Ints":[]}
    _,_,_,d=family_diagnostic(fixture,{"fixture":"color"})
    need(d["category"]=="COLORS_READER" and d["fields"]["m_Colors"]["declared_component_classes"]=={"nan":1,"finite":1,"positive_infinity":1,"negative_infinity":1},"diagnostic_control")
    fixture["m_Colors"]=[]
    fixture["m_Floats"]=[("fixture",float("inf"))]
    _,_,_,d=family_diagnostic(fixture,{"fixture":"float"})
    need(d["category"]=="SCALARS_READER" and d["fields"]["m_Floats"]["declared_component_classes"]=={"positive_infinity":1},"diagnostic_control")
    fixture["m_Floats"]=[("fixture",1.0)]
    _,_,_,d=family_diagnostic(fixture,{"fixture":"float"})
    need(d["strict_state"]=="decoded" and d["category"] is None,"diagnostic_control")
    print("GT_P05_RANK22_MATERIAL_FAMILY_DIAGNOSTIC_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank22-family-diagnostic-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK22_MATERIAL_FAMILY_DIAGNOSTIC_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"blocked_receipt","diagnostic_budget","diagnostic_category","diagnostic_control","prior_failure_not_reproduced","texture_crosscheck","property_scope","property_fragment_identity","declared_texture_uv_scope","native_receipt","native_scope","shadow_scope","keyword_topology","property_stage_population","candidate_properties","stage_pass","resource_kind","stage_pass_population","duplicate_target","duplicate_records","duplicate_layout","candidate_replay","candidate_hash","material_weight","source_material_pin","material_class","material_shader_rejoin","source_material_changed","material_partition","paths"}
        print("GT_P05_RANK22_MATERIAL_FAMILY_DIAGNOSTIC_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
