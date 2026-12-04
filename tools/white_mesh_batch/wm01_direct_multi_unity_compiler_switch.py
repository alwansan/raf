"""Compare Unity's default Vulkan compiler route to explicitly requested DXC.
Only the two measured failed passes lose the opt-in directive; exact HLSL
program bodies, pass metadata, and the five successful passes are unchanged.
The actual default backend is NOT assumed from the absent pragma.
"""
import json,re
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_fragment_coordinate as prior

BAD=(2,6)
GOOD=(0,1,3,4,5)
DXC="#pragma use_dxc vulkan\n"

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47441635227.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47441635227 and a["job"]==145420592195 and a["head"]=="2bd87fd115a3eac6e143b2f3ec4274f9669e33b8" and a["conclusion"]=="success" and a["authored_controls"]==128 and a["artifact"]["id"]==15898136937
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_fragment_coordinate_staged"] is True
        and s["multi_unity_fragment_coordinate_applied_passes"]==[2,6] and s["multi_unity_fragment_coordinate_measurement_complete"] is True
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_FAILURE_ISOLATION" and q["full_sample_bundle_built"] is False and q["isolation_bundles_built"]==5 and q["isolation_compiler_failures"]==2 and q["isolation_interstage_compatible"]==5
        and q["multi_unity_fragment_coordinate_applied_passes"]==[2,6] and q["multi_unity_fragment_coordinate_production_authorized"] is False
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered")),"multi_unity_compiler_switch_history")
    rows=s["multi_unity_fragment_coordinate_rows"]
    direct.need(len(rows)==7,"multi_unity_compiler_switch_history")
    for i,count in ((2,2),(6,1)):
        r=rows[i];v=q["isolation_per_pass"][i];d=v["compiler_detail"]["detail_records"]
        direct.need(r["ordinal"]==i and r["applied"] is True and r["offline_binary_identity"] is True and r["mode"]=="all" and r["casts"]==r["fragment_sampling_calls"]==count
            and r["unknown_texture_calls"]==r["fragment_load_calls"]==0 and r["original_fragment_image_opcodes"]=={"OpImageSampleImplicitLod":count,"OpSampledImage":count}
            and r["attempts"][0]["frag_normalized_binary_exact"] is True and r["attempts"][0]["vert_normalized_binary_exact"] is True
            and v["compiler_failure_observed"] is True and len(d)==1 and d[0]["validator_diagnostic_class"]=="image_coordinate_not_float","multi_unity_compiler_switch_history")

def compiler_switch(program,ordinal):
    direct.need(type(ordinal) is int and 0<=ordinal<7 and program.count(DXC)==1 and program.count("#pragma only_renderers vulkan\n")==1 and program.startswith("HLSLPROGRAM\n") and program.endswith("ENDHLSL"),"multi_unity_compiler_switch_prepare")
    if ordinal not in BAD:return program
    # Restore the exact original byte sequence by inserting the removed
    # directive at the known location. No shader body edit.
    new=program.replace(DXC,"",1)
    direct.need(new.replace("#pragma only_renderers vulkan\n","#pragma only_renderers vulkan\n"+DXC,1)==program,"multi_unity_compiler_switch_prepare")
    return new

def check_program_modes(raw):
    blocks=re.findall(rb"(?m)^HLSLPROGRAM\s*\n([\s\S]*?)^ENDHLSL",raw)
    # Layout serializer may indent program boundaries.
    if not blocks:blocks=re.findall(rb"(?m)^\s*HLSLPROGRAM[^\S\n]*\n([\s\S]*?)^\s*ENDHLSL",raw)
    direct.need(len(blocks)==7,"multi_unity_compiler_switch_prepare")
    for i,b in enumerate(blocks):
        direct.need(b.count(DXC.encode())==(0 if i in BAD else 1) and b.count(b"#pragma only_renderers vulkan\n")==1,"multi_unity_compiler_switch_prepare")
