"""Compile every exact pair in the two saved material keyword projections.
The 215 original pair keys remain distinct; no hardware-tier or bucket
collapse, orphan pairing, or runtime route selection. Build in bounded groups
with isolated fallback. Only aggregate results leave the runner.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_material_routes as prior
from tools.white_mesh_batch.wm01_direct_multi_unity_material_routes import COUNTS,single_shader
from tools.white_mesh_batch import wm01_direct_multi_route_layout as routes
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose
from tools.white_mesh_batch import wm01_direct_multi_pinned_varyings as pinned
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout

TOTAL=215
LANES=[(15+j,pi,mi) for j,(pi,mi) in enumerate((pi,mi) for pi,row in enumerate(COUNTS) for mi,n in enumerate(row) for _ in range(n))]

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47453667464.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47453667464 and a["job"]==145461568006 and a["head"]=="dca923ce84196590f6faf4676b0fdcbd8eeb3700" and a["conclusion"]=="success" and a["authored_controls"]==169 and a["artifact"]["id"]==15904492498
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_material_route_staged"] is True
        and s["multi_unity_material_route_saved_projection_counts"]==COUNTS and s["multi_unity_material_route_candidates"]==s["multi_unity_material_route_nonbaseline_pairs"]==s["multi_unity_material_route_offline_exact_pairs"]==10
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and q["full_sample_bundle_built"] is True and q["multi_unity_shared_sampler_exact"]==21
        and q["multi_unity_material_route_measurement_complete"] is True and q["multi_unity_material_route_bundles_built"]==q["multi_unity_material_route_interstage_compatible"]==q["multi_unity_material_route_metadata_exact"]==10 and q["multi_unity_material_route_compiler_failures"]==0
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered","multi_unity_material_route_engine_selected","multi_unity_material_route_production_authorized","multi_unity_material_route_runtime_verified")),"multi_unity_material_population_history")
    direct.need(len(q["multi_unity_material_route_rows"])==10,"multi_unity_material_population_history")
    for (ordinal,pi,mi),r in zip(prior.LANES,q["multi_unity_material_route_rows"],strict=True):
        direct.need(r["ordinal"]==ordinal and r["pass_ordinal"]==pi and r["material_slot"]==mi+1 and all(r[k] is True for k in ("bundle_built","measurement_complete","vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","interstage_compatible","properties_exact","lod_and_pass_type_exact"))
            and r["compiler_diagnostics"]["compiler_errors"]==0 and len(r["shared_sampler_census"]["comparisons"])==3
            and all(x["extended_metadata_map_exact"] and x["original_named_edges_exact"] for x in r["shared_sampler_census"]["comparisons"]),"multi_unity_material_population_history")

def select_all(names,material_keywords,pass_keys,*,counts=COUNTS):
    direct.need(len(names)==len(set(names)) and len(material_keywords)==2 and len(pass_keys)==len(counts),"multi_unity_material_route_schema")
    wants=[set(x) for x in material_keywords]
    direct.need([len(x) for x in wants]==[2,1] and all(x<=set(names) for x in wants) and wants[0]!=wants[1],"multi_unity_material_route_schema")
    universe=set().union(*wants);selected=[];observed=[];offset=0
    for pi,keys in enumerate(pass_keys):
        direct.need(bool(keys) and len(set(keys))==len(keys),"multi_unity_material_route_schema")
        projected=[{names[i] for i in routes.keyword_key(k,len(names))}&universe for k in keys]
        matches=[[j for j,k in enumerate(projected) if k==want] for want in wants]
        observed.append([len(x) for x in matches])
        for mi,eligible in enumerate(matches):
            selected.extend((pi,mi,offset+j) for j in eligible)
        offset+=len(keys)
    direct.need(observed==counts and len(selected)==len({j for _,_,j in selected})==sum(sum(x) for x in counts),"multi_unity_material_route_schema")
    return selected,observed

def stage_routes(parsed,tasks,route_rows,material_keywords,dirs,temp,private,out):
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch.wm01_direct_multi_unity_samplerless import image_accesses
    from scripts.t3_spirv_interface_name_drift import read_reflection
    history()
    direct.need(len(route_rows)==7 and len(tasks)==524,"multi_unity_material_route_schema")
    pass_keys=[sorted(r[2],key=repr) for r in route_rows]
    selected,observed=select_all(parsed["m_KeywordNames"],material_keywords,pass_keys)
    direct.need([(p,m) for p,m,j in selected]==[(p,m) for _,p,m in LANES],"multi_unity_material_route_schema")
    # Verify the original exact key-to-pair ordering from parameter stage.
    expected_tasks=[(pi,v[k],f[k]) for pi,(v,f,ps,ov,of) in enumerate(route_rows) for k in sorted(ps,key=repr)]
    direct.need(all(t[:3]==x for t,x in zip(tasks,expected_tasks,strict=True)),"multi_unity_material_route_schema")
    root=temp/"material-route-population";root.mkdir(mode=0o700);packet=[]
    from concurrent.futures import ThreadPoolExecutor
    def offline(x):
        _,_,j=x
        return compose.combined_pair((j,tasks[j]),dirs,temp,root,pinned_varyings=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks=list(pool.map(offline,selected))
    for (ordinal,pi,mi),(p,m,j),q in zip(LANES,selected,checks,strict=True):
        direct.need((pi,mi)==(p,m) and tasks[j][0]==pi,"multi_unity_material_route_schema")
        direct.need(pinned.exact_interstage(q) and q["vertex_io_locations_exact"] and q["fragment_io_locations_exact"] and q["vertex_resource_names_types_exact"] and q["fragment_resource_names_types_exact"],"multi_unity_material_route_offline")
        folder=root/f"pair-{j:04d}";program=sample.program((folder/"combined.hlsl").read_text())
        raw,name,snapshot=single_shader(parsed,pi,ordinal,program)
        (private/f"material-route-{ordinal}.shader").write_bytes(raw)
        modules={}
        for model,suffix in ((0,"vert"),(4,"frag")):
            path=folder/(suffix+".spv");spv=path.read_bytes()
            modules[str(model)]=sample.signature(read_reflection(path))|dict(sampled_pairs=cal.sampled_pairs(spv),image_accesses=image_accesses(spv))
        packet.append(dict(ordinal=ordinal,pass_ordinal=pi,material_slot=mi+1,sha=layout.digest(raw),name=name,expected=snapshot,modules=modules))
    out.update(multi_unity_material_population_staged=True,multi_unity_material_population_saved_projection_counts=observed,multi_unity_material_population_candidates=len(packet),multi_unity_material_population_offline_exact_pairs=len(packet),multi_unity_material_population_engine_selected=False)
    return packet


def summarize(rows):
    def exact_metadata(r):
        c=r.get("shared_sampler_census",{})
        return c.get("measurement_complete") is True and bool(c.get("comparisons")) and all(x["extended_metadata_map_exact"] and x["original_named_edges_exact"] for x in c["comparisons"])
    def tally(group):
        return dict(requested=len(group),measured=sum(r.get("measurement_complete") is True for r in group),bundles=sum(r["bundle_built"] is True for r in group),
            compiler_failures=sum(r.get("compiler_failure_observed") is True for r in group),
            interstage_compatible=sum(r.get("interstage_compatible") is True for r in group),
            all_io_exact=sum(all(r.get(k) is True for k in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact")) for r in group),
            properties_exact=sum(r.get("properties_exact") is True for r in group),lod_pass_type_exact=sum(r.get("lod_and_pass_type_exact") is True for r in group),
            metadata_named_graph_exact=sum(exact_metadata(r) for r in group),
            metadata_comparisons=sum(len(r.get("shared_sampler_census",{}).get("comparisons",[])) for r in group))
    categories=Counter();fail_types=Counter()
    for r in rows:
        categories.update(r.get("compiler_diagnostics",{}).get("error_category_counts",{}))
        if "failure_type" in r:fail_types[r["failure_type"]]+=1
    return dict(totals=tally(rows),by_pass_material=[[tally([r for r in rows if r["pass_ordinal"]==pi and r["material_slot"]==mi+1]) for mi in range(2)] for pi in range(7)],
        compiler_error_categories=dict(categories),measurement_failures=dict(fail_types),
        failed_ordinals=[r["ordinal"] for r in rows if not r["bundle_built"] or not r["measurement_complete"] or not exact_metadata(r) or not all(r.get(k) is True for k in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","interstage_compatible","properties_exact","lod_and_pass_type_exact"))])

def observe_routes(a,packet,receipt,stage,calibration,shared,out):
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    history()
    direct.need(stage.get("multi_unity_material_population_staged") is True and stage["multi_unity_material_population_candidates"]==stage["multi_unity_material_population_offline_exact_pairs"]==TOTAL
        and stage["multi_unity_material_population_saved_projection_counts"]==COUNTS and len(packet["material_routes"])==len(receipt["materialRouteLanes"])==len(LANES)==TOTAL,"multi_unity_material_route_schema")
    rows=prior.observe_rows(a,packet,receipt,calibration,shared,LANES)
    direct.need(len(rows)==TOTAL,"multi_unity_material_route_schema")
    # Complete bounded rows remain private; public summary is by original
    # pass/material and ordinal-only residuals.
    (sample.PRIVATE/"material-population-measurement.json").write_bytes(layout.packed(rows))
    summary=summarize(rows)
    out.update(multi_unity_material_population=summary,multi_unity_material_population_measurement_complete=summary["totals"]["measured"]==TOTAL,
        multi_unity_material_population_batch_groups=receipt["materialBatchGroups"],multi_unity_material_population_batch_fallback_groups=receipt["materialBatchFallbackGroups"],
        multi_unity_material_population_engine_selected=False,multi_unity_material_population_runtime_verified=False,multi_unity_material_population_production_authorized=False)
