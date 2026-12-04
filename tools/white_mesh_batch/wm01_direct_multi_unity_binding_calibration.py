"""Authored descriptor encoding calibration in the same actual Unity editor.
Distinct authored texture dimensions and actual OpSampledImage edges establish
a name-to-descriptor oracle independently of stripped debug names or ordering.
Finite packing hypotheses are measured, never assumed; ambiguity is explicit.
No source names, binding values, SPIR-V IDs, or raw payload are exported.
"""
import json,struct
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_semantic_default as prior
from tools.white_mesh_batch.wm01_direct_multi_unity_repair_probe import texture_rows

MODES=("dxc","default")
AUTHORED={"_Cal2D":"texture2D","_Cal3D":"texture3D","_CalCube":"textureCube"}
FORMATS=("binding","set8_binding","set16_binding","set24_binding","binding8_set","binding16_set","binding24_set","tag08_set0_low8")
def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47445906314.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47445906314 and a["job"]==145435176254 and a["head"]=="47b42101b334f153413104febd8379acd2d6654a" and a["conclusion"]=="success" and a["authored_controls"]==138 and a["artifact"]["id"]==15901225734
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_sample_offline_exact_pairs"]==7 and s["multi_unity_semantic_default_applied_passes"]==[2,6]
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and q["full_sample_bundle_built"] is True and q["editor_exit_zero"] is True and q["editor_shader_has_error"] is False
        and q["multi_unity_sample_measurement_complete"] is True and q["multi_unity_sample_module_failures"]=={}
        and q["multi_unity_sample_counts"]==dict(fragment_inputs_exact=5,fragment_outputs_exact=7,fragment_resource_names_types_exact=0,interstage_compatible=7,vertex_inputs_exact=7,vertex_outputs_exact=5,vertex_resource_names_types_exact=7)
        and q["exact_property_rows"]==27 and q["exact_pass_lod_rows"]==7 and q["pass_topology_exact"] is True
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered","serialized_layout_exact")),"multi_unity_binding_calibration_history")
    rows=q["multi_unity_sample_per_pass"];direct.need(len(rows)==7,"multi_unity_binding_calibration_history")
    for i,r in enumerate(rows):
        d=r["serialized_resource_metadata"]["4"]
        direct.need(r["interstage_compatible"] is True and r["vertex_outputs_exact"]==(i not in (2,6)) and r["fragment_inputs_exact"]==(i not in (2,6))
            and d["measurement_complete"] is True and len(d["comparisons"])==3 and all(v["serialized_texture_name_population_exact"] is True and v["runtime_binding_verified"] is False for v in d["comparisons"]),"multi_unity_binding_calibration_history")

def authored_shader(mode):
    direct.need(mode in MODES,"multi_unity_binding_calibration_prepare")
    props=['_Cal2D ("2D", 2D) = "white" {}','_Cal3D ("3D", 3D) = "" {}','_CalCube ("Cube", Cube) = "" {}']
    props.extend(f'_CalPadding{i} ("Padding", Float) = 0' for i in range(24))
    # Different dimensionality identifies each image independently. Each has
    # its own matching sampler name; the actual OpSampledImage edges are
    # parsed rather than inferring sampler pairing from descriptor order.
    hlsl="""Texture2D<float4> _Cal2D;
Texture3D<float4> _Cal3D;
TextureCube<float4> _CalCube;
SamplerState sampler_Cal2D;
SamplerState sampler_Cal3D;
SamplerState sampler_CalCube;
struct V { float4 pos:SV_POSITION; float3 uv:TEXCOORD0; };
V vert(float4 p:POSITION){ V o; o.pos=p; o.uv=p.xyz; return o; }
float4 frag(V i):SV_Target {
    return _Cal2D.Sample(sampler_Cal2D,i.uv.xy)*0.25
      + _Cal3D.Sample(sampler_Cal3D,i.uv)*0.375
      + _CalCube.Sample(sampler_CalCube,i.uv)*0.5;
}"""
    return ("Shader \"Hidden/WM01/BindingCalibration/"+mode+"\" {\nProperties {\n"+"\n".join(props)+"\n}\nSubShader { Pass { HLSLPROGRAM\n#pragma target 5.0\n#pragma only_renderers vulkan\n"+("#pragma use_dxc vulkan\n" if mode=="dxc" else "")+"#pragma vertex vert\n#pragma fragment frag\n"+hlsl+"\nENDHLSL\n} } }\n").encode()

def stage_calibration(private):
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    out=[]
    for i,mode in enumerate(MODES,11):
        raw=authored_shader(mode);(private/f"calibration-{i}.shader").write_bytes(raw)
        out.append(dict(ordinal=i,mode=mode,name="Hidden/WM01/BindingCalibration/"+mode,sha=layout.digest(raw)))
    return out

def sampled_pairs(raw):
    """Direct SSA OpLoad -> OpSampledImage provenance, fail closed on other
    forms. Values stay in the private signature."""
    direct.need(len(raw)%4==0 and len(raw)>=20,"multi_unity_binding_calibration_prepare")
    w=struct.unpack("<"+"I"*(len(raw)//4),raw);direct.need(w[0]==0x07230203,"multi_unity_binding_calibration_prepare")
    decorations={};loads={};pairs=[];i=5
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535
        direct.need(n>0 and i+n<=len(w),"multi_unity_binding_calibration_prepare")
        if op==71 and n==4 and w[i+2] in (33,34):
            d=decorations.setdefault(w[i+1],{})
            direct.need(w[i+2] not in d,"multi_unity_binding_calibration_prepare");d[w[i+2]]=w[i+3]
        elif op==61 and n>=4:
            loads[w[i+2]]=w[i+3]
        elif op==86 and n==5:
            pairs.append((w[i+3],w[i+4]))
        i+=n
    def coordinate(operand):
        d=decorations.get(loads.get(operand),{})
        return [d[34],d[33]] if set(d)=={33,34} else None
    mapped=[];unknown=0
    for image,sampler in pairs:
        a,b=coordinate(image),coordinate(sampler)
        if a is None or b is None:unknown+=1
        else:mapped.append([a,b])
    return dict(pairs=mapped,unknown=unknown,total=len(pairs))

def metadata_tables(p,entries):
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    prog=p["progFragment"];rows=stage_variants(prog)
    if not rows:prog=p["progVertex"];rows=stage_variants(prog)
    direct.need(bool(rows) and len(rows)<=32,"multi_unity_binding_calibration_prepare")
    names=original_name_registry(p["m_NameIndices"]);indices=prog.get("m_ParameterBlobIndices",[]);tables=[]
    for bucket,ordinal,row in rows:
        overrides=[]
        if bucket is not None and indices:
            ix=indices[bucket][ordinal];direct.need(type(ix) is int and 0<=ix<len(entries),"multi_unity_binding_calibration_prepare")
            d={};parse_parameter_blob(entries[ix][1],private_layout=d);overrides=d["resources"]
        elif row.get("m_Parameters"):raise ValueError("inline_parameter_schema")
        tables.append(texture_rows(prog["m_CommonParameters"],names,overrides))
    return tables

def encode(mode,coord):
    s,b=coord
    direct.need(type(s) is int and type(b) is int and 0<=s<256 and 0<=b<65536,"multi_unity_binding_calibration_prepare")
    if mode=="binding":return b
    if mode=="tag08_set0_low8":
        return 0x08000000+b if s==0 and b<256 else None
    left,right=mode.split("_");shift=int("".join(c for c in left if c.isdigit()))
    a,z=(s,b) if left.startswith("set") else (b,s)
    if z>=1<<shift or a>=1<<(32-shift):return None
    return (a<<shift)|z

def matches(observations):
    return [f for f in FORMATS if observations and all(encode(f,coord)==index for index,coord in observations)]

def descriptors(module,kind):
    rows=[x for x in module["descriptors"] if x["kind"]==kind]
    out={}
    for r in rows:
        key=(r["set"],r["binding"])
        direct.need(all(type(x) is int and x>=0 for x in key) and key not in out and not r["array"],"multi_unity_binding_calibration_prepare")
        out[key]=r
    return out

def calibrate(tables,modules):
    obs_i=[];obs_s=[];count=0
    for module in modules:
        images=descriptors(module,"separate_images");samplers=descriptors(module,"separate_samplers");pair=module["sampled_pairs"]
        direct.need(len(images)==3 and len(samplers)==3 and pair["unknown"]==0 and pair["total"]==3,"multi_unity_binding_calibration_prepare")
        by_type={r["type"]:key for key,r in images.items()}
        direct.need(set(by_type)==set(AUTHORED.values()),"multi_unity_binding_calibration_prepare")
        edges={tuple(x):tuple(y) for x,y in pair["pairs"]}
        direct.need(set(edges)==set(images) and set(edges.values())==set(samplers),"multi_unity_binding_calibration_prepare")
        for table in tables:
            by_name={name:(ix,s) for ix,(name,s) in table.items()}
            direct.need(len(by_name)==len(table)==3 and set(by_name)==set(AUTHORED),"multi_unity_binding_calibration_prepare")
            for name,typ in AUTHORED.items():
                coord=by_type[typ];ix,s=by_name[name]
                direct.need(s>=0,"multi_unity_binding_calibration_prepare")
                obs_i.append((ix,coord));obs_s.append((s,edges[coord]));count+=1
    return dict(image_candidates=matches(obs_i),sampler_candidates=matches(obs_s),calibration_observations=count,known_dimension_oracle_exact=True,actual_sampled_edges_complete=True)

def observe_calibration(a,packet,receipt,stage,out):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    direct.need(stage.get("multi_unity_binding_calibration_staged") is True and len(packet["calibration"])==len(receipt["calibrationLanes"])==2,"multi_unity_binding_calibration_prepare")
    result={}
    for p,l in zip(packet["calibration"],receipt["calibrationLanes"],strict=True):
        i=p["ordinal"];mode=p["mode"];q=dict(measurement_complete=False,bundle_built=l["bundleBuilt"],image_candidates=[],sampler_candidates=[])
        try:
            direct.need(mode in MODES and i==11+MODES.index(mode)==l["ordinal"] and p["name"]=="Hidden/WM01/BindingCalibration/"+mode and p["sha"]==layout.digest(authored_shader(mode))==l["sourceSha"]==l["assetSha"],"multi_unity_binding_calibration_prepare")
            direct.need(l["bundleBuilt"] is True and l["imported"] is True and l["shaderError"] is False and l["errors"]==0 and l["propertyCount"]==27,"multi_unity_binding_calibration_prepare")
            b=layout.read(sample.PROJECT/f"ProbeResults/Calibration/{i}/wm01-calibration-{i}",128*1024**2)
            direct.need(layout.digest(b)==l["bundleSha"],"multi_unity_binding_calibration_prepare")
            trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
            matches_=[t for t in trees if t["m_ParsedForm"]["m_Name"]==p["name"]]
            direct.need(len(matches_)==1 and list(matches_[0]["platforms"])==[18],"multi_unity_binding_calibration_prepare")
            tree=matches_[0];(platform,segments),=list(decoded_platforms(tree));passes=[x for sub in tree["m_ParsedForm"]["m_SubShaders"] for x in sub["m_Passes"]]
            direct.need(platform==18 and len(passes)==1,"multi_unity_binding_calibration_prepare")
            entries=records(segments);tmp=sample.PRIVATE/f"calibration-spv-{i}";tmp.mkdir(mode=0o700)
            actual=sample.pass_modules(passes[0],entries,a.decoder,tmp,binding_audit=True)
            q.update(calibrate(metadata_tables(passes[0],entries),actual["4"]));q["measurement_complete"]=True
        except Exception as e:q["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"
        result[mode]=q
    out.update(multi_unity_binding_calibration=result,multi_unity_binding_calibration_measurement_complete=all(q["measurement_complete"] for q in result.values()),multi_unity_binding_calibration_production_authorized=False)
    return result

def check_table(table,module,expected,cal):
    images=descriptors(module,"separate_images");samplers=descriptors(module,"separate_samplers")
    e={x["name"]:(x["type"],tuple(x["array"])) for x in expected["descriptors"] if x["kind"]=="separate_images"}
    q=dict(candidate_pairs=0,complete_candidate_pairs=0,unambiguous_mapping=False,actual_sampled_edges_match=False,metadata_resource_map_verified=False,runtime_binding_verified=False)
    pair=module["sampled_pairs"];actual_edges={(tuple(x),tuple(y)) for x,y in pair["pairs"]}
    maps=[]
    for fi in cal["image_candidates"]:
        for fs in cal["sampler_candidates"]:
            q["candidate_pairs"]+=1
            im={};sm={};ok=True
            for ix,(name,s) in table.items():
                matches_i=[k for k in images if encode(fi,k)==ix]
                matches_s=[k for k in samplers if encode(fs,k)==s]
                if len(matches_i)!=1 or len(matches_s)!=1 or name not in e or matches_i[0] in im:
                    ok=False;break
                k=matches_i[0];v=images[k]
                if (v["type"],tuple(v["array"]))!=e[name]:ok=False;break
                im[k]=name;sm[k]=matches_s[0]
            if not ok or set(im)!=set(images) or set(im.values())!=set(e) or set(sm.values())!=set(samplers):continue
            if pair["unknown"]!=0 or set(sm.items())!=actual_edges:continue
            q["complete_candidate_pairs"]+=1;maps.append((tuple(sorted(im.items())),tuple(sorted(sm.items()))))
    q["actual_sampled_edges_match"]=bool(maps)
    # All successful candidate pairs must agree on the same actual mapping;
    # rejected packing hypotheses are not evidence for runtime correctness.
    q["unambiguous_mapping"]=bool(maps) and len(set(maps))==1
    q["metadata_resource_map_verified"]=q["unambiguous_mapping"] and q["complete_candidate_pairs"]==q["candidate_pairs"]
    return q

def source_census(p,entries,expected,actual,cal):
    out=dict(measurement_complete=False,comparisons=[],production_authorized=False,runtime_binding_verified=False)
    if not cal["measurement_complete"] or not cal["image_candidates"] or not cal["sampler_candidates"]:return out
    try:
        for table in metadata_tables(p,entries):
            for module in actual["4"]:out["comparisons"].append(check_table(table,module,expected["4"],cal))
        out["measurement_complete"]=True
    except Exception as e:out["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError"} else "other"
    return out
