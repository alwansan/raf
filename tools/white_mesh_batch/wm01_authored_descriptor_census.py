"""Source-free Unity Vulkan serialized descriptor census.
Publish exact integer coordinates ONLY for fixed authored property names.
No original game assets, manifests, shaders, or source acquisition.
A low-bit projection is a measured hypothesis, not an engine ABI guarantee.
"""
import argparse,contextlib,json,re
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as prior
from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample

CASES=((11,"dxc","base"),(12,"default","base"),(13,"dxc","reversed_cb"),(14,"default","reversed_cb"))
PROJECTIONS=("binding","low8","low16","high8","high16","bits8_8","bits16_8","low24")
STAGED="PREPARED_AUTHORED_WM01_DESCRIPTOR_CENSUS"
OBSERVED="OBSERVED_AUTHORED_WM01_DESCRIPTOR_CENSUS"

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47447270768.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47447270768 and a["job"]==145439815867 and a["head"]=="5e8fc4d28c1a37dc6e73f08b5a0c5ee46ce8229f" and a["conclusion"]=="success" and a["authored_controls"]==143 and a["artifact"]["id"]==15901432124
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_binding_calibration_staged"] is True
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and q["full_sample_bundle_built"] is True and q["multi_unity_sample_counts"]["interstage_compatible"]==7
        and q["multi_unity_binding_calibration_measurement_complete"] is True and q["multi_unity_binding_calibration_production_authorized"] is False
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered")),"authored_descriptor_history")
    for mode in prior.MODES:
        r=q["multi_unity_binding_calibration"][mode]
        direct.need(r["bundle_built"] is True and r["measurement_complete"] is True and r["calibration_observations"]==9 and r["known_dimension_oracle_exact"] is True and r["actual_sampled_edges_complete"] is True and r["image_candidates"]==r["sampler_candidates"]==[],"authored_descriptor_history")

def source(mode,case):
    direct.need((mode,case) in [(m,c) for _,m,c in CASES],"authored_descriptor_case")
    raw=prior.authored_shader(mode).decode()
    raw=raw.replace("Hidden/WM01/BindingCalibration/"+mode,"Hidden/WM01/AuthoredDescriptor/"+mode+"/"+case,1)
    if case=="base":return raw.encode()
    # Exactly the same authored texture dimensions, but change declaration
    # order and introduce active uniform data in both stages to discriminate
    # descriptor slots from packed stage/set/type bits.
    anchor="Texture2D<float4> _Cal2D;\nTexture3D<float4> _Cal3D;\nTextureCube<float4> _CalCube;\nSamplerState sampler_Cal2D;\nSamplerState sampler_Cal3D;\nSamplerState sampler_CalCube;"
    replacement="cbuffer CalV { float4 _CalV : packoffset(c0); };\ncbuffer CalF { float4 _CalF : packoffset(c0); };\nTextureCube<float4> _CalCube;\nSamplerState sampler_CalCube;\nTexture3D<float4> _Cal3D;\nSamplerState sampler_Cal3D;\nTexture2D<float4> _Cal2D;\nSamplerState sampler_Cal2D;"
    direct.need(raw.count(anchor)==1,"authored_descriptor_case")
    raw=raw.replace(anchor,replacement,1).replace("o.pos=p; o.uv=p.xyz;","o.pos=p+_CalV*0.001; o.uv=p.xyz+_CalV.xyz*0.01;",1).replace("return _Cal2D.Sample","return _CalF*0.125 + _Cal2D.Sample",1)
    return raw.encode()

def stage(a,out):
    history();direct.need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) and not sample.PRIVATE.exists() and not sample.PROJECT.exists(),"authored_descriptor_fresh")
    sample.PRIVATE.mkdir(mode=0o700);ed=sample.PROJECT/"Assets/Editor";ed.mkdir(parents=True)
    (ed/"Wm01MultiSampleDiagnostics.cs").write_bytes(Path(__file__).with_name("Wm01AuthoredDescriptorCensus.cs").read_bytes())
    (sample.PROJECT/"Packages").mkdir();(sample.PROJECT/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (sample.PROJECT/"ProjectSettings").mkdir();(sample.PROJECT/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    lanes=[]
    for i,m,c in CASES:
        raw=source(m,c);(sample.PRIVATE/f"calibration-{i}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=i,mode=m,case=c,name="Hidden/WM01/AuthoredDescriptor/"+m+"/"+c,sha=layout.digest(raw)))
    (sample.PRIVATE/"packet.json").write_bytes(layout.packed(dict(schema=1,run=a.run_id,authored_only=True,lanes=lanes)))
    out.update(status=STAGED,lanes=4,original_source_acquired=False)

def projection(value,mode):
    direct.need(type(value) is int and -2**31<=value<2**32 and mode in PROJECTIONS,"authored_descriptor_integer")
    v=value&0xffffffff
    return {"binding":v,"low8":v&255,"low16":v&65535,"high8":v>>8,"high16":v>>16,"bits8_8":(v>>8)&255,"bits16_8":(v>>16)&255,"low24":v&0xffffff}[mode]

def exact_rows(tables,modules):
    result=[]
    for mi,module in enumerate(modules):
        images=prior.descriptors(module,"separate_images");samplers=prior.descriptors(module,"separate_samplers");pairs=module["sampled_pairs"]
        direct.need(len(images)==len(samplers)==3 and pairs["unknown"]==0 and pairs["total"]==3,"authored_descriptor_oracle")
        by_type={r["type"]:k for k,r in images.items()};edges={tuple(x):tuple(y) for x,y in pairs["pairs"]}
        direct.need(set(by_type)==set(prior.AUTHORED.values()) and set(edges)==set(images) and set(edges.values())==set(samplers),"authored_descriptor_oracle")
        for ti,table in enumerate(tables):
            by_name={n:(ix,s) for ix,(n,s) in table.items()}
            direct.need(len(by_name)==len(table)==3 and set(by_name)==set(prior.AUTHORED),"authored_descriptor_oracle")
            for name,typ in prior.AUTHORED.items():
                ix,si=by_name[name];coord=by_type[typ];sc=edges[coord]
                # Public values refer EXCLUSIVELY to this authored oracle.
                direct.need(type(ix) is int and type(si) is int and 0<=ix<2**32 and 0<=si<2**32,"authored_descriptor_integer")
                result.append(dict(module=mi,variant=ti,authored_property=name,texture_type=typ,image_index=ix,sampler_index=si,image_set=coord[0],image_binding=coord[1],sampler_set=sc[0],sampler_binding=sc[1]))
    direct.need(bool(result),"authored_descriptor_oracle")
    return result

def characterize(rows):
    direct.need(bool(rows),"authored_descriptor_oracle")
    out={}
    for kind in ("image","sampler"):
        matching=[p for p in PROJECTIONS if all(projection(x[kind+"_index"],p)==x[kind+"_binding"] for x in rows)]
        # Exact projections of authored integer fields, not proof of runtime
        # descriptor binding or a complete format.
        out[kind+"_binding_projections"]=matching
        out[kind+"_set_bit_projections"]=[p for p in PROJECTIONS if all(projection(x[kind+"_index"],p)==x[kind+"_set"] for x in rows)]
        out[kind+"_distinct_indices"]=len({x[kind+"_index"] for x in rows})
        out[kind+"_distinct_bindings"]=len({(x[kind+"_set"],x[kind+"_binding"]) for x in rows})
    return out

def verify(a,out):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    history();pb=layout.read(sample.PRIVATE/"packet.json",65536);packet=json.loads(pb)
    direct.need(packet["run"]==a.run_id and packet["schema"]==1 and packet["authored_only"] is True and len(packet["lanes"])==4 and (sample.PRIVATE/"editor-output-private").read_text().strip()==a.run_id,"authored_descriptor_receipt")
    r=json.loads(layout.read(sample.PROJECT/"ProbeResults/build-safe.json",65536));child=(sample.PRIVATE/"editor-exit-code").read_text().strip()
    direct.need(r["runId"]==a.run_id and r["packetSha"]==layout.digest(pb) and r["vulkanOnly"] is True and r["phase"]=="complete" and len(r["calibrationLanes"])==4 and r["success"]==(child=="0"),"authored_descriptor_receipt")
    lanes=[];by_mode={m:[] for m in prior.MODES}
    for (i,m,c),p,l in zip(CASES,packet["lanes"],r["calibrationLanes"],strict=True):
        direct.need(p["ordinal"]==l["ordinal"]==i and p["mode"]==m and p["case"]==c and p["name"]=="Hidden/WM01/AuthoredDescriptor/"+m+"/"+c and p["sha"]==layout.digest(source(m,c))==l["sourceSha"]==l["assetSha"],"authored_descriptor_receipt")
        lane=dict(ordinal=i,mode=m,case=c,bundle_built=l["bundleBuilt"],compiler_errors=l["errors"],measurement_complete=False)
        try:
            direct.need(l["bundleBuilt"] is True and l["imported"] is True and l["shaderError"] is False and l["errors"]==0 and l["propertyCount"]==27,"authored_descriptor_build")
            b=layout.read(sample.PROJECT/f"ProbeResults/Calibration/{i}/wm01-calibration-{i}",128*1024**2)
            direct.need(layout.digest(b)==l["bundleSha"],"authored_descriptor_receipt")
            trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
            matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==p["name"]]
            direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"authored_descriptor_platform")
            tree=matches[0];(platform,segments),=list(decoded_platforms(tree));passes=[x for sub in tree["m_ParsedForm"]["m_SubShaders"] for x in sub["m_Passes"]]
            direct.need(platform==18 and len(passes)==1,"authored_descriptor_platform")
            entries=records(segments);tmp=sample.PRIVATE/f"authored-spv-{i}";tmp.mkdir(mode=0o700)
            actual=sample.pass_modules(passes[0],entries,a.decoder,tmp,binding_audit=True)
            rows=exact_rows(prior.metadata_tables(passes[0],entries),actual["4"])
            lane.update(measurement_complete=True,authored_rows=rows,**characterize(rows));by_mode[m].extend(rows)
        except Exception as e:lane["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"
        lanes.append(lane)
    out.update(status=OBSERVED,lanes=lanes,editor_exit_zero=child=="0",authored_measurement_complete=all(x["measurement_complete"] for x in lanes),
        by_mode={m:characterize(rows) for m,rows in by_mode.items() if rows},original_source_acquired=False,production_authorized=False,runtime_binding_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("stage","verify"));p.add_argument("--run-id",required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--decoder",type=Path);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",authored_only=True,original_source_acquired=False,game_runtime=False,XAPK=False)
    try:
        with open("/dev/null","w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.action=="stage" else verify)(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in {"authored_descriptor_history","authored_descriptor_case","authored_descriptor_fresh","authored_descriptor_receipt","authored_descriptor_integer","authored_descriptor_oracle"} else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n");print("WM01_AUTHORED_DESCRIPTOR_CENSUS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STAGED,OBSERVED) else 2
if __name__=="__main__":raise SystemExit(main())
