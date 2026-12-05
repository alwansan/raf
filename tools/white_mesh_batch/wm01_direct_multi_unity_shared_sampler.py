"""Measure whether a missing per-image sampler index denotes a shared sampler.
A same-mode authored calibration and actual independent sample graph must
agree; unrecognized metadata stays unresolved. No runtime binding claim.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_samplerless as prior
from tools.white_mesh_batch import wm01_direct_multi_unity_tagged_binding as tagged
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal
MODES=("dxc","default")

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47451055492.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47451055492 and a["job"]==145452649340 and a["head"]=="2f0188890d0c387f8a55e2ecdd71c7ac7c790667" and a["conclusion"]=="success" and a["authored_controls"]==158 and a["artifact"]["id"]==15902673761
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_samplerless_staged"] is True
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and q["full_sample_bundle_built"] is True and q["editor_shader_has_error"] is False and q["multi_unity_tagged_binding_exact"]==15
        and q["multi_unity_samplerless_comparisons"]==15 and q["multi_unity_samplerless_exact"]==9 and q["multi_unity_samplerless_original_named_access_exact"]==9
        and q["multi_unity_samplerless_controls"]["dxc"]["measurement_complete"] is True and q["multi_unity_samplerless_controls"]["dxc"]["sentinel"]==-1
        and q["multi_unity_samplerless_controls"]["default"]["measurement_complete"] is False
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered","multi_unity_samplerless_runtime_verified","multi_unity_samplerless_production_authorized")),"multi_unity_shared_sampler_history")
    for i in (0,4):
        rr=q["multi_unity_sample_per_pass"][i]["samplerless_census"]["comparisons"]
        direct.need(len(rr)==3 and all(r["authored_sentinel_rows"]==1 and r["unsupported_image_rows"]==r["unsupported_sampler_rows"]==r["actual_direct_unknown"]==r["original_direct_unknown"]==0 and r["actual_direct_ops"]==r["original_direct_ops"]=={} and r["extended_metadata_map_exact"] is False for r in rr),"multi_unity_shared_sampler_history")

def source(mode):
    direct.need(mode in MODES,"multi_unity_shared_sampler_schema")
    s=cal.authored_shader(mode).decode()
    for a,b in (("Hidden/WM01/BindingCalibration/"+mode,"Hidden/WM01/SharedSampler/"+mode),
        ("SamplerState sampler_Cal2D;\n",""),("_Cal2D.Sample(sampler_Cal2D,i.uv.xy)","_Cal2D.Sample(sampler_Cal3D,i.uv.xy)")):
        direct.need(s.count(a)==1,"multi_unity_shared_sampler_schema");s=s.replace(a,b,1)
    return s.encode()

def stage_controls(private):
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    rows=[]
    for ordinal,mode in enumerate(MODES,13):
        raw=source(mode);(private/f"shared-{ordinal}.shader").write_bytes(raw)
        rows.append(dict(ordinal=ordinal,mode=mode,name="Hidden/WM01/SharedSampler/"+mode,sha=layout.digest(raw)))
    return rows

def graph(m):
    a=m["sampled_pairs"]
    if a["unknown"]!=0 or m["image_accesses"]["total"]!=0:return None
    pairs=[(tuple(i),tuple(s)) for i,s in a["pairs"]]
    images={i for i,s in pairs};edges={}
    for i,s in pairs:
        if i in edges and edges[i]!=s:return None
        edges[i]=s
    return edges,pairs

def calibrate_control(tables,modules):
    values=[];direct_count=0;observations=0
    for m in modules:
        images=cal.descriptors(m,"separate_images");samplers=cal.descriptors(m,"separate_samplers")
        g=graph(m);direct.need(g is not None,"multi_unity_shared_sampler_schema")
        edges,pairs=g
        direct.need(len(images)==3 and len(samplers)==2 and len(pairs)==3 and set(edges)==set(images) and set(edges.values())==set(samplers),"multi_unity_shared_sampler_schema")
        by_type={r["type"]:k for k,r in images.items()}
        direct.need(set(by_type)==set(cal.AUTHORED.values()) and edges[by_type["texture2D"]]==edges[by_type["texture3D"]]!=edges[by_type["textureCube"]],"multi_unity_shared_sampler_schema")
        for table in tables:
            by_name={n:(ix,si) for ix,(n,si) in table.items()}
            direct.need(len(by_name)==len(table)==3 and set(by_name)==set(cal.AUTHORED),"multi_unity_shared_sampler_schema")
            for name,typ in cal.AUTHORED.items():
                coord=by_type[typ];ix,si=by_name[name]
                direct.need(tagged.decode(ix)==coord,"multi_unity_shared_sampler_schema")
                if name=="_Cal2D":
                    if tagged.decode(si)==edges[coord]:direct_count+=1
                    else:
                        direct.need(type(si) is int and tagged.decode(si) is None,"multi_unity_shared_sampler_schema")
                        values.append(si)
                else:direct.need(tagged.decode(si)==edges[coord],"multi_unity_shared_sampler_schema")
            observations+=1
    direct.need(observations>0 and (not values or len(set(values))==1),"multi_unity_shared_sampler_schema")
    return dict(measurement_complete=True,authored_shared_sampler_graph_exact=True,authored_variant_comparisons=observations,
        authored_explicit_shared_index_rows=direct_count,authored_missing_shared_index_rows=len(values),shared_sentinel=values[0] if values else None,
        shared_sentinel_calibrated=len(values)==observations and direct_count==0)

def observe_controls(a,packet,receipt,stage,out):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    direct.need(stage.get("multi_unity_shared_sampler_staged") is True and len(packet["shared_sampler"])==len(receipt["sharedSamplerLanes"])==2,"multi_unity_shared_sampler_schema")
    result={}
    for i,mode,p,l in zip((13,14),MODES,packet["shared_sampler"],receipt["sharedSamplerLanes"],strict=True):
        q=dict(measurement_complete=False,bundle_built=l["bundleBuilt"])
        try:
            direct.need(p["ordinal"]==l["ordinal"]==i and p["mode"]==mode and p["name"]=="Hidden/WM01/SharedSampler/"+mode and p["sha"]==layout.digest(source(mode))==l["sourceSha"]==l["assetSha"],"multi_unity_shared_sampler_schema")
            direct.need(l["bundleBuilt"] is True and l["imported"] is True and l["shaderError"] is False and l["errors"]==0 and l["propertyCount"]==27,"multi_unity_shared_sampler_schema")
            b=layout.read(sample.PROJECT/f"ProbeResults/SharedSampler/{i}/wm01-shared-{i}",128*1024**2)
            direct.need(layout.digest(b)==l["bundleSha"],"multi_unity_shared_sampler_schema")
            trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
            matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==p["name"]]
            direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"multi_unity_shared_sampler_schema")
            tree=matches[0];(platform,segments),=list(decoded_platforms(tree));passes=[x for sub in tree["m_ParsedForm"]["m_SubShaders"] for x in sub["m_Passes"]]
            direct.need(platform==18 and len(passes)==1,"multi_unity_shared_sampler_schema")
            entries=records(segments);tmp=sample.PRIVATE/f"shared-spv-{i}";tmp.mkdir(mode=0o700)
            actual=sample.pass_modules(passes[0],entries,a.decoder,tmp,binding_audit=True)
            q.update(calibrate_control(cal.metadata_tables(passes[0],entries),actual["4"]))
        except Exception as e:q["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"
        result[mode]=q
    out.update(multi_unity_shared_sampler_controls=result,multi_unity_shared_sampler_controls_complete=all(x["measurement_complete"] for x in result.values()))
    return result


def check_table(table,module,expected,control):
    q=dict(extended_metadata_map_exact=False,original_named_edges_exact=False,original_sampler_groups_exact=False,
        unsupported_image_rows=0,unsupported_sampler_rows=0,sentinel_rows=0,sentinel_graph_resolved=0,sentinel_calibrated_rows=0,
        actual_sampled_edge_count=module["sampled_pairs"]["total"],original_sampled_edge_count=expected["sampled_pairs"]["total"],
        actual_direct_operation_count=module["image_accesses"]["total"],original_direct_operation_count=expected["image_accesses"]["total"],runtime_binding_verified=False)
    images=cal.descriptors(module,"separate_images");samplers=cal.descriptors(module,"separate_samplers")
    oi=cal.descriptors(expected,"separate_images");os=cal.descriptors(expected,"separate_samplers")
    ag=graph(module);og=graph(expected)
    if ag is None or og is None:return q
    ae,ap=ag;oe,op=og
    im={};sm={};missing={}
    for ix,(name,si) in table.items():
        i=tagged.decode(ix);s=tagged.decode(si)
        if i is None:q["unsupported_image_rows"]+=1;continue
        im[i]=name
        if s is not None:sm[i]=s
        else:
            missing[i]=si;q["sentinel_rows"]+=int(si==-1)
            if si!=-1:q["unsupported_sampler_rows"]+=1
    q["sentinel_graph_resolved"]=sum(i in ae and ae[i] in sm.values() for i,si in missing.items() if si==-1)
    q["sentinel_calibrated_rows"]=sum(si==-1 and control.get("shared_sentinel_calibrated") is True and control.get("shared_sentinel")==si for si in missing.values())
    if q["unsupported_image_rows"] or q["unsupported_sampler_rows"]:return q
    names={v["name"]:v for v in oi.values()}
    if None in names or len(names)!=len(oi) or len(set(im.values()))!=len(im) or set(im)!=set(images) or set(im.values())!=set(names):return q
    if not all((images[k]["type"],tuple(images[k]["array"]))==(names[n]["type"],tuple(names[n]["array"])) for k,n in im.items()):return q
    if set(ae)!=set(images) or set(ae.values())!=set(samplers) or set(oe)!=set(oi) or set(oe.values())!=set(os):return q
    if any(ae.get(i)!=s for i,s in sm.items()) or any(i not in ae or ae[i] not in sm.values() for i in missing):return q
    old={k:r["name"] for k,r in oi.items()}
    q["original_sampler_groups_exact"]=tagged.pair_groups(ap,im)==tagged.pair_groups(op,old) and len(samplers)==len(os)
    q["original_named_edges_exact"]=q["original_sampler_groups_exact"] and Counter(im[i] for i,s in ap)==Counter(old[i] for i,s in op)
    # The independently measured graph may resolve a missing index, but
    # exact metadata admission additionally requires same-mode authored proof.
    q["extended_metadata_map_exact"]=not missing or q["sentinel_calibrated_rows"]==len(missing)
    return q

def source_census(p,entries,expected,actual,calibration,control):
    out=dict(measurement_complete=False,comparisons=[],production_authorized=False,runtime_binding_verified=False)
    if not calibration["measurement_complete"] or tagged.MODE not in calibration["image_candidates"] or tagged.MODE not in calibration["sampler_candidates"]:return out
    try:
        for table in cal.metadata_tables(p,entries):
            for module in actual["4"]:out["comparisons"].append(check_table(table,module,expected["4"],control))
        out["measurement_complete"]=bool(out["comparisons"])
    except Exception as e:out["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError"} else "other"
    return out
