"""Isolate the original 27-property / seven-pass layout without recompiling
already verified programs. Only existing source-specific serializers are tried.
All names, attributes, defaults, shader text and states remain private.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_direct_multi_route_layout as route

PROFILES={
    "strict":{},
    "range_exact":{"allow_out_of_range_defaults":True},
    "drawer_exact":{"allow_original_per_renderer_and_drawer":True},
    "drawer_range_exact":{"allow_original_per_renderer_and_drawer":True,"allow_out_of_range_defaults":True},
    "drawer_hdr_range_exact":{"allow_original_per_renderer_and_drawer":True,"allow_next23b_texture_hdr_flags":True,"allow_out_of_range_defaults":True},
}
STATE_ERRORS={"Unexpected pass-local LOD needs explicit recovery","Dynamic original render state requires explicit property recovery","Unsupported original render-state enum","Conservative raster state requires targeted support proof","Unknown original fog mode","Disabled/property-driven stencil comparison unresolved","Unsupported original Unity 2021 ColorWriteMask","Invalid original render-state property identifier","Invalid serialized ShaderLab string","Invalid original ShaderLab number"}

def history():
    route.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47410715681.json").read_text());q=a["observation"]
    direct.need(a["run"]==47410715681 and a["job"]==145313166912 and a["head"]=="854ca14ebec371ebf166742ac3dce24089939ec6" and a["conclusion"]=="success" and a["authored_controls"]==49 and a["artifact"]["id"]==15881474372
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_ROUTE_LAYOUT_CENSUS" and q["source_owners_rehashed"] is True and q["multi_parameter_bindings_all_exact"] is True
        and q["multi_route_layout_measurement_complete"] is True and q["multi_route_layout_strict_serialized"] is False and q["multi_route_layout_failure"]=="PrivateContractError"
        and q["multi_route_layout_totals"]==dict(conflicting_pair_sets=0,duplicate_byte_identical_pair_sets=0,orphan_fs_observed=203,orphan_only_sets=387,orphan_vs_observed=184,paired_keyword_sets=524,paired_sets_with_orphans=0,pairs_observed=524,sets_with_both_orphan_stages=0,singleton_pair_sets=524,unambiguous_singleton_sets=524)
        and [x["unambiguous_singleton_sets"] for x in q["multi_route_layout_per_pass"]]==[80,156,32,80,40,120,16]
        and all(q[k] is False for k in ("multi_route_bucket_or_tier_collapse_authorized","multi_route_orphans_paired","multi_route_shaderlab_composed","multi_route_runtime_verified","game_runtime","XAPK")),"multi_state_layout_history")

def safe_error(exc):
    from scripts.t3_particle108_source_propstate import PrivateContractError,CATEGORIES
    if isinstance(exc,PrivateContractError) and exc.category in CATEGORIES:return exc.category
    if str(exc) in STATE_ERRORS:return str(exc)
    return type(exc).__name__ if type(exc).__name__ in {"ValueError","KeyError","TypeError","IndexError","AttributeError"} else "other_failure"

def census(parsed):
    from scripts.t3_particle108_source_propstate import serialize_properties
    from scripts.gt_original_921_keyword_routes import shaderlab_layout
    from scripts.w1_depth_shaderlab import render_state,tags,quoted
    props=parsed["m_PropInfo"]["m_Props"]
    passes=[{"subshader":si,"pass":pi,"original_state":p["m_State"]} for si,sub in enumerate(parsed["m_SubShaders"]) for pi,p in enumerate(sub["m_Passes"])]
    direct.need(len(props)==27 and len(passes)==7,"multi_state_layout_population")
    results={}
    for name,opts in PROFILES.items():
        errors=Counter();admitted=0
        for prop in props:
            try:
                # Preserve full keyword registry, test each property in isolation.
                small=dict(parsed,m_PropInfo=dict(parsed["m_PropInfo"],m_Props=[prop]))
                _,stats=serialize_properties(small,allow_hidden_and_toggle=True,**opts)
                direct.need(stats["original_authored_property_count"]==1,"multi_state_layout_population")
                admitted+=1
            except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:errors[safe_error(e)]+=1
        r=dict(properties_admitted=admitted,property_failures=dict(sorted(errors.items())),full_table_exact=False,full_layout_exact=False)
        try:
            text,stats=serialize_properties(parsed,allow_hidden_and_toggle=True,**opts)
            direct.need(bool(text) and stats["original_authored_property_count"]==27,"multi_state_layout_population")
            r["full_table_exact"]=True
        except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:r["full_table_failure"]=safe_error(e)
        try:
            text,stats=shaderlab_layout(parsed,passes,expected_property_count=27,**opts)
            direct.need(bool(text) and stats["original_authored_property_count"]==27 and stats["original_render_states_serialized"]==7,"multi_state_layout_population")
            r["full_layout_exact"]=True
        except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:r["full_layout_failure"]=safe_error(e)
        results[name]=r
    states=[]
    for p in passes:
        try:
            direct.need(bool(render_state(p["original_state"],allow_selective_color_mask=True)),"multi_state_layout_population")
            states.append({"exact":True})
        except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:states.append({"exact":False,"reason":safe_error(e)})
    header=True
    try:
        quoted(parsed["m_Name"])
        for sub in parsed["m_SubShaders"]:tags(sub["m_Tags"])
        for k in ("m_FallbackName","m_CustomEditorName"):
            if parsed.get(k):quoted(parsed[k])
    except (ValueError,KeyError,TypeError,IndexError,AttributeError):header=False
    # Only aggregate schema attributes; do not disclose drawer strings or values.
    return dict(multi_state_layout_profiles=results,multi_state_layout_pass_states=states,
        multi_state_layout_exact_pass_states=sum(x["exact"] for x in states),multi_state_layout_header_exact=header,
        multi_state_layout_property_flag_type_counts=dict(Counter(str(p["m_Flags"])+":"+str(p["m_Type"]) for p in props)),
        multi_state_layout_property_attribute_count_histogram=dict(Counter(str(len(p["m_Attributes"])) for p in props)),
        multi_state_layout_measurement_complete=True,multi_state_layout_production_authorized=False,multi_state_layout_shaderlab_composed=False)

def probe(paths,records,rows,materials,shader,groups,out,*,repair=False,import_run_id=None,fog_probe=False):
    import UnityPy
    from scripts.gt_zip2_payloads import fingerprint
    from scripts.w1_probe_original_shader_links import resolve_pointer
    direct.need(out["multi_metadata_closure_complete"] is True and out["multi_triangles_by_ordered_slot"]==[2078,32160,1344],"multi_state_layout_identity")
    row=closure.select_multi(rows,materials);refs=[tuple(x) for x in row["material_refs"]]
    direct.need(len(refs)==3 and row["material_slot"]==0,"multi_state_layout_identity")
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    keys=[]
    for k in refs[1:]:
        mat,why=closure.typed_key(file,paths,k,"Material");direct.need(why=="typed","multi_state_layout_identity")
        keys.append(resolve_pointer(k[0],[e.path for e in file(k[0]).externals],mat.read_typetree()["m_Shader"]))
    direct.need(keys[0]==keys[1] and keys[0]!=shader and keys[0] is not None and len(groups.get(keys[0],set()))==674,"multi_state_layout_identity")
    k=keys[0];obj,why=closure.typed_key(file,paths,k,"Shader")
    direct.need(why=="typed" and fingerprint(paths[k[0]])==tuple(records["Raft_Data/"+k[0]][1:]),"multi_state_layout_identity")
    summary,_=closure.shader_summary(obj)
    direct.need((summary["properties"],summary["passes"],summary["pairs"],summary["unmatched_vs"],summary["unmatched_fs"],summary["distinct_programs"])==(27,7,524,184,203,661),"multi_state_layout_identity")
    out["phase"]="multi_state_layout_isolate"
    parsed=obj.read_typetree()["m_ParsedForm"]
    if repair:
        from tools.white_mesh_batch.wm01_direct_multi_layout_repair import census as repair_census
        out.update(repair_census(parsed))
    else:out.update(census(parsed))
    direct.need(fingerprint(paths[k[0]])==tuple(records["Raft_Data/"+k[0]][1:]),"multi_state_layout_identity")
    out["multi_state_layout_shader_owner_rehashed"]=True
    if import_run_id:
        from tools.white_mesh_batch.wm01_direct_multi_layout_import import stage
        stage(parsed,import_run_id,out,fog_probe=fog_probe)
