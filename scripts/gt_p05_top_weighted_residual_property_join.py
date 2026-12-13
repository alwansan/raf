#!/usr/bin/env python3
"""P05: authenticated original material property families and named stage resource join.
Only private source data and byte-exact native candidate replay. No runtime binding
or post-restorer inference. Export aggregate counts, never original identifiers.
"""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_native_routes as native
from scripts import gt_p05_top_weighted_residual_raw_install as install
from scripts import gt_p05_top_weighted_residual_translation as top
from scripts import t3_original_921_material_property_contract as families
from scripts import t3_particle108_shaderlab_property_parity as parity
from scripts.t3_particle108_source_propstate import serialize_properties
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
need=top.need

def partition(declared,owned):
    matched=sum(kind in owned.get(name,()) for name,kind in declared.items())
    absent=len(set(declared)-set(owned))
    wrong_only=len(declared)-matched-absent
    wrong_entries=sum(len(kinds-{declared[name]}) for name,kinds in owned.items() if name in declared)
    extras=sum(len(kinds) for name,kinds in owned.items() if name not in declared)
    return dict(matched=matched,absent=absent,wrong_family_only=wrong_only,wrong_family_entries=wrong_entries,undeclared_saved_entries=extras,cross_family_names=sum(len(kinds)>1 for kinds in owned.values()))

def resource_partition(names,declared,owned,texture=False):
    counts=Counter()
    for name in names:
        kind=declared.get(name)
        if kind is None:category="not_declared"
        elif texture!=(kind=="texture"):category="declared_other_family"
        elif kind in owned.get(name,()):category="declared_matching_saved_family"
        elif name not in owned:category="declared_unsaved"
        else:category="declared_wrong_saved_family"
        counts[category]+=1
    return dict(counts)

def selftest():
    install.admission()
    d={"A":"texture","B":"color","C":"float","D":"float"}
    o={"A":frozenset(["texture","float"]),"B":frozenset(["float"]),"C":frozenset(["float"]),"X":frozenset(["int","color"])}
    need(partition(d,o)==dict(matched=2,absent=1,wrong_family_only=1,wrong_family_entries=2,undeclared_saved_entries=2,cross_family_names=2),"family_control")
    need(resource_partition(["A","B","C","D","X"],d,o,texture=True)=={"declared_matching_saved_family":1,"declared_other_family":3,"not_declared":1},"texture_control")
    need(resource_partition(["A","B","C","D","X"],d,o)=={"declared_other_family":1,"declared_wrong_saved_family":1,"declared_matching_saved_family":1,"declared_unsaved":1,"not_declared":1},"uniform_control")
    print("GT_P05_PROPERTY_JOIN_CONTROLS_PASS")

def audit(a,private,shaders,cap):
    import UnityPy
    manifest=json.loads((private/"original-private-variant-manifest.json").read_text())
    parsed=manifest["original_shader_ParsedForm_full_private"]
    records=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
    declared,dc=families.declared_property_families(parsed)
    need(len(declared)==9 and len(records)==50,"property_stage_population")
    # Both regenerated variants must preserve all nine authored property
    # names/types/defaults (including the source-authenticated Range policy).
    props,_=serialize_properties(parsed,allow_hidden_and_toggle=True,allow_out_of_range_defaults=True)
    compared=[parity.compare(props,s.decode("utf-8")) for s in shaders]
    need(len(compared)==2 and all(q["original_authored_property_names_types_exact"] and q["original_authored_property_defaults_semantically_equal"] and q["counts"]["original_names_and_types_matched"]==9 for q in compared),"candidate_properties")
    textures=[];samplers=[];uniforms=[];nested=0
    for row in records:
        for b in row["source_texture_sampler_bindings"]:
            need(b["kind"] in ("t","s") and type(b["source_texture_name"]) is str,"resource_kind")
            (textures if b["kind"]=="t" else samplers).append(b["source_texture_name"])
        for block in row["source_constant_buffer_layouts"]:
            uniforms.extend(m["name"] for m in block["members"])
            nested+=sum(len(s["members"]) for s in block["structs"])
    need(len(textures)==97 and len(samplers)==89,"stage_resource_population")
    root=a.work/"owners/Raft/Raft_Data"
    pins=top.dep.zip2.manifest(a.checkout)
    target=cap["target"];selected=cap["selected"]
    need(len(selected)==3 and sum(v[0] for v in selected.values())==10721 and sum(v[1] for v in selected.values())==10724,"material_weight")
    material_rows=[];total=Counter();weighted=Counter()
    for k,weight in sorted(selected.items()):
        path=root/k[0];need(top.dep.zip2.fingerprint(path)==pins["Raft_Data/"+k[0]][1:],"source_material_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(k[1]);need(obj is not None and obj.type.name=="Material","material_class")
        material=obj.read_typetree(check_read=False)
        ext={k[0]:[v.path for v in env.file.externals]}
        resolved,_=top.dep.resolve(k[0],top.dep.typed_pointer(material["m_Shader"]),ext)
        # The earlier graph census also authenticated class and aliases.
        # Require the direct material pointer to resolve to the selected owner.
        need(resolved==target,"material_shader_rejoin")
        saved=material["m_SavedProperties"]
        owned,stats,bound=families.normalize_private_saved_properties(saved)
        q=partition(declared,owned);total.update(q)
        weighted.update({key:value*weight[0] for key,value in q.items()})
        tex=normalize_texenvs(saved["m_TexEnvs"])
        bound_declared=sum(name in bound and declared.get(name)=="texture" for name in tex)
        null_declared=sum(ptr[1]==0 and declared.get(name)=="texture" for name,(ptr,uv) in tex.items())
        material_rows.append(dict(scene_slots=weight[0],all_owner_slots=weight[1],saved_family_counts=stats,declared_partition=q,declared_texture_saved_bound=bound_declared,declared_texture_saved_null=null_declared,
          texture_resource_occurrences=resource_partition(textures,declared,owned,True),sampler_resource_occurrences=resource_partition(samplers,declared,owned,True),top_level_uniform_occurrences=resource_partition(uniforms,declared,owned,False)))
        need(top.dep.zip2.fingerprint(path)==pins["Raft_Data/"+k[0]][1:],"material_source_changed")
    need(sum(total[k] for k in ("matched","absent","wrong_family_only"))==27,"material_partition")
    return dict(status="OBSERVED_P05_ORIGINAL_MATERIAL_PROPERTY_STAGE_JOIN",selected_source_materials=3,source_scene_slots=10721,source_all_owner_slots=10724,declared_properties=9,declared_families=dict(dc),candidate_property_parity_arms=2,candidate_property_names_types_defaults_matched_each=9,stage_records=50,texture_resource_occurrences=len(textures),sampler_resource_occurrences=len(samplers),top_level_uniform_occurrences=len(uniforms),nested_uniform_member_occurrences=nested,material_declared_partition=dict(total),scene_slot_weighted_partition=dict(weighted),anonymous_material_observations=sorted(material_rows,key=lambda r:json.dumps(r,sort_keys=True)),
        source_only=True,source_names_only_for_resource_join=True,unsaved_default_possible_not_evaluated=True,undeclared_resource_engine_binding_not_inferred=True,source_texture_payload_or_runtime_binding_verified=False,postrestorer_dummy_status_verified=False,original_runtime_keyword_mapping_verified=False,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def actual(a):
    expected,_=install.admission();cap={};reports=[]
    weights=top.source_weights;select=top.select_target;compose=native.compose
    def capture_weights(renderers,tables,materials,extra,shader_of,rows):
        result=weights(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return result
    def capture_target(*args):
        target=select(*args);cap["target"]=target
        selected={k:[0,0] for k,v in cap["shader_of"].items() if v==target}
        for k,(_,slots,_) in cap["renderers"].items():
            if slots is None:continue
            for raw in slots:
                mk,state=top.fan.material_target(k[0],raw,cap["tables"],cap["materials"],cap["extra"])
                if state=="original_material" and mk in selected:
                    selected[mk][1]+=1
                    if k[0] in top.SCENES:selected[mk][0]+=1
        cap["selected"]=selected
        return target
    def capture_compose(private):
        shaders,request=compose(private)
        reports.append(audit(a,private,shaders,cap))
        return shaders,request
    with patch.object(top,"source_weights",side_effect=capture_weights),patch.object(top,"select_target",side_effect=capture_target),patch.object(native,"compose",side_effect=capture_compose):
        staged=native.stage(a)
    need(staged==expected and len(reports)==1,"exact_native_stage_replay")
    return dict(**reports[0],exact_prior_native_candidate_replay=True,prior_native_run=49090239032,prior_same_export_run=49084754602)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-property-join-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_PROPERTY_JOIN_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"property_stage_population","candidate_properties","resource_kind","stage_resource_population","material_weight","source_material_pin","material_class","material_shader_rejoin","material_source_changed","material_partition","exact_native_stage_replay","paths"}
        print("GT_P05_PROPERTY_JOIN_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
