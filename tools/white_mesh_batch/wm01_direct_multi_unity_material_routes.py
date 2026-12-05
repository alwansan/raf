"""Material-projected original pair sample, not runtime keyword selection.
Reauthenticate exact material saved keywords, retain full source bucket/tier
and pair identity, and build one non-baseline pair per eligible pass/material.
No orphan pairing or fabricated route for the two projection-empty passes.
"""
import copy,json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_shared_sampler as prior
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
from tools.white_mesh_batch import wm01_direct_multi_route_layout as routes
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose
from tools.white_mesh_batch import wm01_direct_multi_pinned_varyings as pinned
from tools.white_mesh_batch import wm01_direct_multi_layout_repair as repair

COUNTS=[[24,16],[39,26],[0,0],[24,16],[12,8],[30,20],[0,0]]
LANES=[(15+i,pi,mi) for i,(pi,mi) in enumerate((pi,mi) for pi in range(7) for mi in range(2) if COUNTS[pi][mi])]

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47452339925.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47452339925 and a["job"]==145457046850 and a["head"]=="612b70886506b54e121987f30e681e9a89005bb6" and a["conclusion"]=="success" and a["authored_controls"]==164 and a["artifact"]["id"]==15903016999
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_shared_sampler_staged"] is True
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and q["full_sample_bundle_built"] is True and q["editor_exit_zero"] is True and q["editor_shader_has_error"] is False
        and q["multi_unity_sample_counts"]["interstage_compatible"]==7 and q["multi_unity_shared_sampler_controls_complete"] is True and q["multi_unity_shared_sampler_measurement_complete"] is True
        and q["multi_unity_shared_sampler_comparisons"]==q["multi_unity_shared_sampler_exact"]==q["multi_unity_shared_sampler_original_named_edges_exact"]==21
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered","multi_unity_shared_sampler_runtime_verified","multi_unity_shared_sampler_production_authorized")),"multi_unity_material_route_history")
    for mode in ("dxc","default"):
        r=q["multi_unity_shared_sampler_controls"][mode]
        direct.need(r["measurement_complete"] is True and r["shared_sentinel_calibrated"] is True and r["shared_sentinel"]==-1 and r["authored_missing_shared_index_rows"]==r["authored_variant_comparisons"]==3,"multi_unity_material_route_history")
    for i,r in enumerate(q["multi_unity_sample_per_pass"]):
        rr=r["shared_sampler_census"]["comparisons"]
        direct.need(len(rr)==3 and all(x["extended_metadata_map_exact"] is True and x["original_named_edges_exact"] is True and x["sentinel_calibrated_rows"]==(1 if i in (0,4) else 0) for x in rr),"multi_unity_material_route_history")

def select_indices(names,material_keywords,pass_keys,*,counts=COUNTS):
    direct.need(len(names)==len(set(names)) and len(material_keywords)==2 and len(pass_keys)==len(counts),"multi_unity_material_route_schema")
    wants=[set(x) for x in material_keywords]
    direct.need([len(x) for x in wants]==[2,1] and all(x<=set(names) for x in wants) and wants[0]!=wants[1],"multi_unity_material_route_schema")
    universe=set().union(*wants);selected=[];observed=[];offset=0
    for pi,keys in enumerate(pass_keys):
        direct.need(bool(keys) and len(set(keys))==len(keys),"multi_unity_material_route_schema")
        keywords=[{names[i] for i in routes.keyword_key(k,len(names))} for k in keys]
        matches=[[j for j,k in enumerate(keywords) if k&universe==want] for want in wants]
        observed.append([len(x) for x in matches])
        for mi,eligible in enumerate(matches):
            if not eligible:continue
            # Prefer a non-baseline source pair; deterministic minimal enabled
            # keyword population, then original full-key ordering. Not an
            # engine route selection or hardware-tier collapse.
            alternate=[j for j in eligible if j!=0]
            direct.need(bool(alternate),"multi_unity_material_route_schema")
            j=min(alternate,key=lambda x:(len(keywords[x]),x))
            selected.append((pi,mi,offset+j))
        offset+=len(keys)
    direct.need(observed==counts and len({j for _,_,j in selected})==len(selected),"multi_unity_material_route_schema")
    return selected,observed

def single_shader(parsed,pi,ordinal,program):
    from scripts.w1_depth_shaderlab import tags,render_state
    before=layout.packed(layout.layout_snapshot(parsed));props=parsed["m_PropInfo"]["m_Props"]
    passes=[(sub,p) for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    direct.need(len(props)==27 and len(passes)==7,"multi_unity_material_route_schema")
    sub,p=passes[pi];state=copy.deepcopy(p["m_State"])
    direct.need(p["m_Type"]==0 and repair.lod_relation(sub["m_LOD"],state["m_LOD"])=="equal_parent","multi_unity_material_route_schema")
    state["m_LOD"]=0;name=f"Hidden/WM01/MaterialProjection{ordinal}"
    raw=("\n".join(["// source material projection diagnostic only",f'Shader "{name}" {{',"Properties {",*[repair.serialize_row(parsed,x) for x in props],"}","SubShader {","LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"]),"Pass {",render_state(state,allow_selective_color_mask=True),program,"}","}","}"])+"\n").encode()
    direct.need(raw.count(program.encode())==1 and 0<len(raw)<=32*1024**2 and before==layout.packed(layout.layout_snapshot(parsed)),"multi_unity_material_route_schema")
    return raw,name,dict(properties=props,lod=sub["m_LOD"],pass_type=p["m_Type"])

def stage_routes(parsed,tasks,route_rows,material_keywords,dirs,temp,private,out):
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch.wm01_direct_multi_unity_samplerless import image_accesses
    from scripts.t3_spirv_interface_name_drift import read_reflection
    history()
    direct.need(len(route_rows)==7 and len(tasks)==524,"multi_unity_material_route_schema")
    pass_keys=[sorted(r[2],key=repr) for r in route_rows]
    selected,observed=select_indices(parsed["m_KeywordNames"],material_keywords,pass_keys)
    direct.need([(p,m) for p,m,j in selected]==[(p,m) for _,p,m in LANES],"multi_unity_material_route_schema")
    # Verify the original exact key-to-pair ordering from parameter stage.
    expected_tasks=[(pi,v[k],f[k]) for pi,(v,f,ps,ov,of) in enumerate(route_rows) for k in sorted(ps,key=repr)]
    direct.need(all(t[:3]==x for t,x in zip(tasks,expected_tasks,strict=True)),"multi_unity_material_route_schema")
    root=temp/"material-route-sample";root.mkdir(mode=0o700);packet=[]
    for (ordinal,pi,mi),(p,m,j) in zip(LANES,selected,strict=True):
        direct.need((pi,mi)==(p,m) and tasks[j][0]==pi,"multi_unity_material_route_schema")
        q=compose.combined_pair((j,tasks[j]),dirs,temp,root,pinned_varyings=True)
        direct.need(pinned.exact_interstage(q) and q["vertex_io_locations_exact"] and q["fragment_io_locations_exact"] and q["vertex_resource_names_types_exact"] and q["fragment_resource_names_types_exact"],"multi_unity_material_route_offline")
        folder=root/f"pair-{j:04d}";program=sample.program((folder/"combined.hlsl").read_text())
        raw,name,snapshot=single_shader(parsed,pi,ordinal,program)
        (private/f"material-route-{ordinal}.shader").write_bytes(raw)
        modules={}
        for model,suffix in ((0,"vert"),(4,"frag")):
            path=folder/(suffix+".spv");spv=path.read_bytes()
            modules[str(model)]=sample.signature(read_reflection(path))|dict(sampled_pairs=cal.sampled_pairs(spv),image_accesses=image_accesses(spv))
        packet.append(dict(ordinal=ordinal,pass_ordinal=pi,material_slot=mi+1,sha=layout.digest(raw),name=name,expected=snapshot,modules=modules))
    out.update(multi_unity_material_route_staged=True,multi_unity_material_route_saved_projection_counts=observed,multi_unity_material_route_candidates=len(packet),multi_unity_material_route_nonbaseline_pairs=len(packet),multi_unity_material_route_offline_exact_pairs=len(packet),multi_unity_material_route_engine_selected=False)
    return packet

def observe_routes(a,packet,receipt,stage,calibration,shared,out):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch.wm01_direct_multi_unity_diagnostics import errors
    from tools.white_mesh_batch.wm01_direct_multi_unity_detail import compiler_details
    history()
    direct.need(stage.get("multi_unity_material_route_staged") is True and stage["multi_unity_material_route_candidates"]==stage["multi_unity_material_route_offline_exact_pairs"]==10
        and stage["multi_unity_material_route_saved_projection_counts"]==COUNTS and len(packet["material_routes"])==len(receipt["materialRouteLanes"])==10,"multi_unity_material_route_schema")
    rows=observe_rows(a,packet,receipt,calibration,shared,LANES)
    out.update(multi_unity_material_route_measurement_complete=len(rows)==10 and all(r["measurement_complete"] for r in rows),
        multi_unity_material_route_rows=rows,multi_unity_material_route_bundles_built=sum(r["bundle_built"] is True for r in rows),
        multi_unity_material_route_compiler_failures=sum(r.get("compiler_failure_observed") is True for r in rows),
        multi_unity_material_route_interstage_compatible=sum(r.get("interstage_compatible") is True for r in rows),
        multi_unity_material_route_metadata_exact=sum(bool(r.get("shared_sampler_census",{}).get("comparisons")) and all(x["extended_metadata_map_exact"] and x["original_named_edges_exact"] for x in r["shared_sampler_census"]["comparisons"]) for r in rows),
        multi_unity_material_route_engine_selected=False,multi_unity_material_route_production_authorized=False,multi_unity_material_route_runtime_verified=False)

def observe_rows(a,packet,receipt,calibration,shared,lanes):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch.wm01_direct_multi_unity_diagnostics import errors
    from tools.white_mesh_batch.wm01_direct_multi_unity_detail import compiler_details
    rows=[]
    for (ordinal,pi,mi),p,l in zip(lanes,packet["material_routes"],receipt["materialRouteLanes"],strict=True):
        row=dict(ordinal=ordinal,pass_ordinal=pi,material_slot=mi+1,bundle_built=l["bundleBuilt"],measurement_complete=False)
        try:
            raw=layout.read(sample.PRIVATE/f"material-route-{ordinal}.shader",32*1024**2)
            direct.need(p["ordinal"]==l["ordinal"]==ordinal and p["pass_ordinal"]==pi and p["material_slot"]==mi+1 and p["name"]==f"Hidden/WM01/MaterialProjection{ordinal}"
                and p["sha"]==layout.digest(raw)==l["sourceSha"]==l["assetSha"],"multi_unity_material_route_schema")
            row.update(compiler_diagnostics=errors(l,raw),compiler_detail=compiler_details(sample.PRIVATE,ordinal,l,raw))
            if l["bundleBuilt"] is False:
                direct.need(l["imported"] is True and l["shaderError"] is True and l["errors"]>0,"multi_unity_material_route_schema")
                row.update(measurement_complete=True,compiler_failure_observed=True)
                rows.append(row);continue
            direct.need(l["imported"] is True and l["shaderError"] is False and l["errors"]==0 and l["propertyCount"]==27,"multi_unity_material_route_schema")
            b=layout.read(sample.PROJECT/f"ProbeResults/MaterialRoute/{ordinal}/wm01-material-route-{ordinal}",128*1024**2)
            direct.need(layout.digest(b)==l["bundleSha"],"multi_unity_material_route_schema")
            trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
            matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==p["name"]]
            direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"multi_unity_material_route_schema")
            tree=matches[0];(platform,segments),=list(decoded_platforms(tree));parsed=tree["m_ParsedForm"];passes=[x for s in parsed["m_SubShaders"] for x in s["m_Passes"]]
            direct.need(platform==18 and len(passes)==1,"multi_unity_material_route_schema")
            entries=records(segments);tmp=sample.PRIVATE/f"route-spv-{ordinal}";tmp.mkdir(mode=0o700)
            actual=sample.pass_modules(passes[0],entries,a.decoder,tmp,binding_audit=True)
            row.update(sample.compare_modules(p["modules"],actual))
            row["properties_exact"]=layout.packed(parsed["m_PropInfo"]["m_Props"])==layout.packed(p["expected"]["properties"])
            row["lod_and_pass_type_exact"]=passes[0]["m_State"]["m_LOD"]==p["expected"]["lod"] and passes[0]["m_Type"]==p["expected"]["pass_type"]
            row["shared_sampler_census"]=prior.source_census(passes[0],entries,p["modules"],actual,calibration,shared)
            row["measurement_complete"]=True
        except Exception as e:row["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"
        rows.append(row)
    return rows
