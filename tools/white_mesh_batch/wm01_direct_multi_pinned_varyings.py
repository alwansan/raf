"""Offline explicit Vulkan location discriminator for the exact original pairs.
Retain previously validated interstage location attributes, not Unity syntax.
No arbitrary remapping, no original runtime or Unity compiler admission.
"""
import json,re
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose

FIELDS=("pinned_attribute_population_preserved","vertex_inputs_locations_exact","vertex_outputs_locations_exact",
        "fragment_inputs_locations_exact","fragment_outputs_locations_exact","vertex_resource_names_types_exact",
        "fragment_resource_names_types_exact","combined_pair_varying_locations_compatible","accepted")
PASS_COUNTS=[80,156,32,80,40,120,16]
PREVIOUS_COMPATIBLE=[70,144,20,0,40,108,16]

def history():
    compose.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47424167303.json").read_text());q=a["observation"]
    c=q["multi_pair_compose_summary"]["counts"]
    direct.need(a["run"]==47424167303 and a["job"]==145360228284 and a["head"]=="4a2c3f6e143378946cf896e282382bd0c0de3016" and a["conclusion"]=="success" and a["authored_controls"]==76 and a["artifact"]["id"]==15888443921
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_PAIR_COMPOSITION_CENSUS" and q["source_owners_rehashed"] is True and q["multi_parameter_bindings_all_exact"] is True
        and q["multi_pair_compose_measurement_complete"] is True and q["multi_pair_compose_all_entrypoints_valid"] is True
        and c==dict(accepted=524,combined_hlsl=524,combined_pair_varying_locations_compatible=398,fragment_compiled=524,fragment_io_locations_exact=12,fragment_resource_names_types_exact=524,fragment_valid=524,merged_layouts=524,observed=524,vertex_compiled=524,vertex_io_locations_exact=8,vertex_resource_names_types_exact=524,vertex_valid=524)
        and q["multi_pair_compose_summary"]["failures"]=={}
        and [r["counts"]["observed"] for r in q["multi_pair_compose_by_pass"]]==PASS_COUNTS
        and [r["counts"]["combined_pair_varying_locations_compatible"] for r in q["multi_pair_compose_by_pass"]]==PREVIOUS_COMPATIBLE
        and all(q[k] is False for k in ("multi_pair_compose_actual_unity_verified","multi_pair_compose_full_numeric_parity_verified","multi_pair_compose_orphans_paired","multi_pair_compose_runtime_route_verified","multi_pair_compose_fog_equivalence_verified","multi_pair_compose_production_authorized","game_runtime","XAPK")),"multi_pinned_varyings_history")
    fog=q["multi_pair_source_fog_tokens_by_pass"]
    direct.need(q["multi_pair_source_fog_token_measurement_only"] is True and len(fog)==7
        and all(set(p)=={"0","1"} and all(set(d)==set(compose.FOG_SYMBOLS) and all(set(v)=={"absent"} and type(v["absent"]) is int and v["absent"]>0 for v in d.values()) for d in p.values()) for p in fog)
        and sum(p[stage]["unity_FogColor"]["absent"] for p in fog for stage in ("0","1"))==1435,"multi_pinned_varyings_history")

def location_population(source):
    return Counter(int(m) for m in re.findall(r"\[\[vk::location\(([0-9]+)\)\]\]",source))

def exact_interstage(row):
    return all(row.get(k) is True for k in ("accepted","pinned_attribute_population_preserved","vertex_outputs_locations_exact","fragment_inputs_locations_exact","combined_pair_varying_locations_compatible"))

def census(rows):
    direct.need(len(rows)==524 and [sum(r["pass_ordinal"]==i for r in rows) for i in range(7)]==PASS_COUNTS,"multi_pinned_varyings_population")
    counts=lambda rr:dict(observed=len(rr),**{k:sum(x.get(k) is True for x in rr) for k in FIELDS},exact_interstage=sum(exact_interstage(x) for x in rr))
    total=counts(rows);per=[counts([x for x in rows if x["pass_ordinal"]==i]) for i in range(7)]
    return dict(multi_pinned_varyings_measurement_complete=True,multi_pinned_varyings_totals=total,multi_pinned_varyings_per_pass=per,
        multi_pinned_varyings_previous_compatible=398,multi_pinned_varyings_compatible_delta=total["combined_pair_varying_locations_compatible"]-398,
        multi_pinned_varyings_all_exact_interstage=total["exact_interstage"]==524,
        multi_pinned_varyings_unity_compatible_syntax=False,multi_pinned_varyings_actual_unity_verified=False,
        multi_pinned_varyings_production_authorized=False,multi_pinned_varyings_runtime_equivalence_verified=False)
