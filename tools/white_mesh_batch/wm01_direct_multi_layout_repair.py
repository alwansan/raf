"""Scoped repair of documented property flags; independently isolate pass LOD.
No removal of original state, no full shader admission, no runtime claim.
UnityCsReference 2021.3 ShaderProperties: Normal=1<<3, Gamma=1<<5.
Unity 2021.3 manual SL-ShaderLOD documents SubShader LOD, not Pass LOD.
"""
import copy,json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_state_layout as state

FLAG_PREFIX={(8,4):"[Normal] ",(32,3):"[Gamma] "}
EXPECTED={"0:0":2,"0:2":6,"0:3":5,"0:4":7,"1:2":4,"32:3":1,"8:4":2}

def history():
    state.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47412257790.json").read_text());q=a["observation"]
    direct.need(a["run"]==47412257790 and a["job"]==145318602604 and a["head"]=="baf67fcf226a747ada7dce24ffa0914595b1fdc7" and a["conclusion"]=="success" and a["authored_controls"]==53 and a["artifact"]["id"]==15880774678
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_STATE_LAYOUT_CENSUS" and q["source_owners_rehashed"] is True and q["multi_state_layout_shader_owner_rehashed"] is True and q["multi_state_layout_measurement_complete"] is True
        and q["multi_state_layout_property_flag_type_counts"]==EXPECTED and q["multi_state_layout_profiles"]["strict"]["properties_admitted"]==20 and q["multi_state_layout_profiles"]["drawer_exact"]["properties_admitted"]==24
        and q["multi_state_layout_profiles"]["drawer_hdr_range_exact"]["property_failures"]=={"PROPERTY_FLAGS_OR_ATTRIBUTES":3} and q["multi_state_layout_exact_pass_states"]==0
        and q["multi_state_layout_pass_states"]==[{"exact":False,"reason":"Unexpected pass-local LOD needs explicit recovery"}]*7
        and q["multi_state_layout_header_exact"] is True and all(q[k] is False for k in ("multi_state_layout_production_authorized","multi_state_layout_shaderlab_composed","game_runtime","XAPK")),"multi_layout_repair_history")

def serialize_row(parsed,prop):
    from scripts.t3_particle108_source_propstate import serialize_properties
    direct.need(type(prop["m_Flags"]) is int and type(prop["m_Type"]) is int,"multi_layout_repair_schema")
    flag,typ=prop["m_Flags"],prop["m_Type"];prefix=FLAG_PREFIX.get((flag,typ),"")
    direct.need(flag in (0,1) or bool(prefix),"multi_layout_repair_schema")
    item=copy.deepcopy(prop)
    if prefix:
        # Exactly these documented flag/type pairs, no other combinations.
        # Preserve original attributes if present; reject a duplicate prefix.
        direct.need(item["m_Attributes"]==[],"multi_layout_repair_schema")
        item["m_Flags"]=0
    small=dict(parsed,m_PropInfo=dict(parsed["m_PropInfo"],m_Props=[item]))
    text,stats=serialize_properties(small,allow_hidden_and_toggle=True,allow_original_per_renderer_and_drawer=True)
    lines=text.splitlines()
    direct.need(len(lines)==3 and lines[0]=="Properties {" and lines[2]=="}" and stats["original_authored_property_count"]==1,"multi_layout_repair_schema")
    return prefix+lines[1]

def lod_relation(parent,local):
    direct.need(type(parent) is int and 0<=parent<=10000 and type(local) is int and 0<=local<=10000,"multi_layout_repair_schema")
    return "zero" if local==0 else "equal_parent" if local==parent else "different_parent"

def pass_remainder(parent,source):
    from scripts.w1_depth_shaderlab import render_state
    relation=lod_relation(parent,source["m_LOD"])
    # Diagnostic decomposition ONLY. Never claim equivalence, never install
    # this as a reconstructed pass; source object and LOD stay untouched.
    candidate=copy.deepcopy(source);candidate["m_LOD"]=0
    try:
        text=render_state(candidate,allow_selective_color_mask=True)
        direct.need(bool(text),"multi_layout_repair_schema")
        return {"lod_relation":relation,"remaining_state_serializable":True}
    except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:
        return {"lod_relation":relation,"remaining_state_serializable":False,"reason":state.safe_error(e)}

def census(parsed):
    props=parsed["m_PropInfo"]["m_Props"]
    direct.need(len(props)==27 and dict(Counter(str(p["m_Flags"])+":"+str(p["m_Type"]) for p in props))==EXPECTED
        and len({p["m_Name"] for p in props})==27,"multi_layout_repair_population")
    original=copy.deepcopy(parsed)
    errors=Counter();prefixes=Counter();lines=[]
    for p in props:
        try:
            lines.append(serialize_row(parsed,p))
            if (p["m_Flags"],p["m_Type"]) in FLAG_PREFIX:prefixes[str(p["m_Flags"])]+=1
        except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:errors[state.safe_error(e)]+=1
    passes=[pass_remainder(sub["m_LOD"],p["m_State"]) for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    direct.need(len(passes)==7 and parsed==original,"multi_layout_repair_population")
    # No private property text or numeric LOD values are written to outputs.
    return dict(multi_layout_repair_properties_serialized=len(lines),multi_layout_repair_flag_prefix_counts=dict(prefixes),
        multi_layout_repair_property_failures=dict(errors),multi_layout_repair_property_table_representable=len(lines)==27 and not errors,
        multi_layout_repair_pass_lod_and_remaining_state=passes,multi_layout_repair_pass_lod_relations=dict(Counter(x["lod_relation"] for x in passes)),
        multi_layout_repair_remaining_states_serializable=sum(x["remaining_state_serializable"] for x in passes),
        multi_layout_repair_source_unchanged=True,multi_layout_repair_pass_lod_equivalence_verified=False,
        multi_layout_repair_unity_import_verified=False,multi_layout_repair_shaderlab_composed=False,multi_layout_repair_production_authorized=False,
        multi_layout_repair_measurement_complete=True)
