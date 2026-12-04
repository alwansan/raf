"""Single-variable actual Unity discriminator: authored CGPROGRAM instead of
HLSLPROGRAM, exact original ShaderLab state/props and test functions unchanged.
No assumed fog equivalence; never use diagnostic program for production.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_layout_import as imp
from tools.white_mesh_batch import wm01_direct_multi_state_diff as diff

def history():
    diff.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47420915222.json").read_text());q=a["verify"];s=a["stage"]
    direct.need(a["run"]==47420915222 and a["job"]==145348897756 and a["head"]=="b7e4bf19b116a9d741a755f5d0fdded244eaff11" and a["conclusion"]=="success" and a["authored_controls"]==67 and a["artifact"]["id"]==15886896567
        and s["status"]==imp.STAGED and s["source_owners_rehashed"] is True and s["multi_layout_import_run_id"]=="47420915222-1"
        and q["status"]==imp.OBSERVED and q["actual_vulkan_serialization_observed"] is True and q["editor_exit_zero"] is True and q["editor_shader_has_error"] is False
        and q["exact_property_rows"]==27 and q["exact_pass_lod_rows"]==7 and q["pass_topology_exact"] is True and q["multi_state_diff_measurement_complete"] is True
        and q["multi_state_diff_root_totals"]=={"fogColor":2,"gpuProgramID":7}
        and q["multi_state_diff_leaf_totals"]=={"fogColor.name:name_activity_changed":2,"gpuProgramID:numeric_value_changed":7}
        and q["multi_state_diff_directive_groups"]=={"Color":2} and q["multi_state_diff_directive_exact"]==5 and q["multi_state_diff_directive_comparable"]==7
        and [i for i,p in enumerate(q["multi_state_diff_per_pass"]) if not p["shaderlab_directives"]["exact"]]==[1,5]
        and all(q[k] is False for k in ("serialized_layout_exact","multi_state_diff_normalized_admission","multi_state_diff_runtime_equivalence_verified","game_runtime","XAPK")),"multi_fog_probe_history")

def cg_program(source):
    direct.need(source.startswith("HLSLPROGRAM\n") and source.endswith("\nENDHLSL") and source.count("HLSLPROGRAM")==source.count("ENDHLSL")==1,"multi_fog_probe_schema")
    return "CGPROGRAM"+source[len("HLSLPROGRAM"):-len("ENDHLSL")]+"ENDCG"

def name_value(record):
    x=record.get("name")
    if type(x) is dict and set(x)=={"name"}:x=x["name"]
    direct.need(x is None or type(x) is str,"multi_fog_probe_schema")
    return None if x in (None,"","<noninit>") else x

def binding_class(name,props):
    if name is None:return "inactive"
    if name in props:
        t=props[name]
        return {0:"declared_color",1:"declared_vector",2:"declared_float",3:"declared_range",4:"declared_texture"}.get(t,"declared_other")
    if name=="unity_FogColor":return "unity_builtin_fog_color"
    return "active_not_declared"

def census(expected,actual):
    props={p["m_Name"]:p["m_Type"] for p in expected["properties"]}
    direct.need(len(props)==27,"multi_fog_probe_schema")
    es,ass=expected["subshaders"],actual["subshaders"]
    direct.need(len(es)==len(ass) and all(len(x["passes"])==len(y["passes"]) for x,y in zip(es,ass)),"multi_fog_probe_schema")
    rows=[]
    for a,b in zip(es,ass):
        for x,y in zip(a["passes"],b["passes"]):
            v,w=x["state"],y["state"];f,g=v["fogColor"],w["fogColor"]
            n,m=name_value(f),name_value(g)
            # Only fixed schema keys and aggregate booleans leave runner.
            vv={k:z for k,z in v.items() if k!="gpuProgramID"};ww={k:z for k,z in w.items() if k!="gpuProgramID"}
            rows.append(dict(source_binding=binding_class(n,props),imported_binding=binding_class(m,props),
                binding_name_exact=n==m,raw_color_exact=imp.packed(f)==imp.packed(g),
                other_color_fields_exact=imp.packed({k:z for k,z in f.items() if k!="name"})==imp.packed({k:z for k,z in g.items() if k!="name"}),
                pass_state_except_gpu_program_id_exact=imp.packed(vv)==imp.packed(ww) and x["type"]==y["type"],
                gpu_program_id_equal=v.get("gpuProgramID")==w.get("gpuProgramID")))
    direct.need(len(rows)==7,"multi_fog_probe_schema")
    return dict(multi_fog_probe_mode="CGPROGRAM",multi_fog_probe_per_pass=rows,multi_fog_probe_source_binding_classes=dict(Counter(x["source_binding"] for x in rows)),
        multi_fog_probe_imported_binding_classes=dict(Counter(x["imported_binding"] for x in rows)),
        multi_fog_probe_binding_names_exact=sum(x["binding_name_exact"] for x in rows),
        multi_fog_probe_raw_color_exact=sum(x["raw_color_exact"] for x in rows),
        multi_fog_probe_pass_states_except_gpu_id_exact=sum(x["pass_state_except_gpu_program_id_exact"] for x in rows),
        multi_fog_probe_measurement_complete=True,multi_fog_probe_original_programs_composed=False,
        multi_fog_probe_runtime_equivalence_verified=False,multi_fog_probe_production_authorized=False)
