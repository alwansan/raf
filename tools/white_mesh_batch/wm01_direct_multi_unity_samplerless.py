"""Identify an independently calibrated no-sampler metadata sentinel.
Require direct original and actual image operations in addition to sampled
image edges. Never guess unknown tags, indices, source names, or runtime
equivalence. Only the authored control sentinel may be exported as a value.
"""
import json,struct
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_tagged_binding as tagged
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal

MODES=("dxc","default")
DIRECT_OPS={95:"OpImageFetch",98:"OpImageRead",101:"OpImageQueryFormat",102:"OpImageQueryOrder",103:"OpImageQuerySizeLod",104:"OpImageQuerySize",106:"OpImageQueryLevels",107:"OpImageQuerySamples"}

def history():
    tagged.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47449826042.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47449826042 and a["job"]==145448474340 and a["head"]=="6c06cee038925e8ed92bcb2f567df195cd35ac1a" and a["conclusion"]=="success" and a["authored_controls"]==152 and a["artifact"]["id"]==15902701232
        and s["status"]=="PREPARED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and s["source_owners_rehashed"] is True and s["multi_unity_tagged_binding_staged"] is True
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_SHADER_UNITY_SAMPLE" and q["full_sample_bundle_built"] is True and q["editor_shader_has_error"] is False
        and q["multi_unity_tagged_binding_measurement_complete"] is True and q["multi_unity_tagged_binding_comparisons"]==21 and q["multi_unity_tagged_binding_exact"]==q["multi_unity_tagged_binding_original_named_sampler_edges_exact"]==15
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered","multi_unity_tagged_binding_runtime_verified","multi_unity_tagged_binding_production_authorized")),"multi_unity_samplerless_history")
    for i,row in enumerate(q["multi_unity_sample_per_pass"]):
        rr=row["tagged_binding_census"]["comparisons"]
        direct.need(len(rr)==3 and all(r["unsupported_index_rows"]==(1 if i in (0,4) else 0) and r["tagged_metadata_map_exact"]==(i not in (0,4)) for r in rr),"multi_unity_samplerless_history")

def source(mode):
    direct.need(mode in MODES,"multi_unity_samplerless_schema")
    s=cal.authored_shader(mode).decode()
    for a,b in (("Hidden/WM01/BindingCalibration/"+mode,"Hidden/WM01/Samplerless/"+mode),
        ("SamplerState sampler_Cal2D;\n",""),("_Cal2D.Sample(sampler_Cal2D,i.uv.xy)","_Cal2D.Load(int3(int2(i.uv.xy),0))")):
        direct.need(s.count(a)==1,"multi_unity_samplerless_schema");s=s.replace(a,b,1)
    return s.encode()

def stage_controls(private):
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    rows=[]
    for ordinal,mode in enumerate(MODES,13):
        raw=source(mode);(private/f"samplerless-{ordinal}.shader").write_bytes(raw)
        rows.append(dict(ordinal=ordinal,mode=mode,name="Hidden/WM01/Samplerless/"+mode,sha=layout.digest(raw)))
    return rows

def image_accesses(raw):
    """Trace only direct OpLoad or OpImage extraction from OpSampledImage.
    Unsupported provenance is counted, never mapped by ordering."""
    direct.need(len(raw)>=20 and len(raw)%4==0,"multi_unity_samplerless_schema")
    w=struct.unpack("<"+"I"*(len(raw)//4),raw);direct.need(w[0]==0x07230203,"multi_unity_samplerless_schema")
    deco={};loads={};sampled={};extracted={};ops=[];i=5
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535
        direct.need(n>0 and i+n<=len(w),"multi_unity_samplerless_schema")
        if op==71 and n==4 and w[i+2] in (33,34):
            d=deco.setdefault(w[i+1],{});direct.need(w[i+2] not in d,"multi_unity_samplerless_schema");d[w[i+2]]=w[i+3]
        elif op==61 and n>=4:loads[w[i+2]]=w[i+3]
        elif op==86 and n==5:sampled[w[i+2]]=w[i+3]
        elif op==100 and n==4:extracted[w[i+2]]=w[i+3]
        elif op in DIRECT_OPS and n>=4:ops.append((DIRECT_OPS[op],w[i+3]))
        i+=n
    rows=[];unknown=0
    for name,operand in ops:
        if operand in extracted:operand=sampled.get(extracted[operand])
        d=deco.get(loads.get(operand),{})
        if set(d)=={33,34}:rows.append([name,[d[34],d[33]]])
        else:unknown+=1
    return dict(rows=rows,unknown=unknown,total=len(ops))

def calibrate_control(tables,modules):
    values=[];observations=0
    for m in modules:
        images=cal.descriptors(m,"separate_images");samplers=cal.descriptors(m,"separate_samplers")
        p=m["sampled_pairs"];d=m["image_accesses"]
        direct.need(len(images)==3 and len(samplers)==2 and p["unknown"]==d["unknown"]==0 and p["total"]==2 and d["total"]==1,"multi_unity_samplerless_schema")
        by_type={r["type"]:k for k,r in images.items()};direct.need(set(by_type)==set(cal.AUTHORED.values()),"multi_unity_samplerless_schema")
        fetch=by_type["texture2D"];edges={tuple(i):tuple(s) for i,s in p["pairs"]}
        direct.need(d["rows"]==[["OpImageFetch",list(fetch)]] and set(edges)==set(images)-{fetch} and set(edges.values())==set(samplers),"multi_unity_samplerless_schema")
        for table in tables:
            by_name={n:(ix,si) for ix,(n,si) in table.items()}
            direct.need(len(by_name)==len(table)==3 and set(by_name)==set(cal.AUTHORED),"multi_unity_samplerless_schema")
            for name,typ in cal.AUTHORED.items():
                coord=by_type[typ];ix,si=by_name[name]
                direct.need(tagged.decode(ix)==coord,"multi_unity_samplerless_schema")
                if name=="_Cal2D":
                    direct.need(type(si) is int and tagged.decode(si) is None,"multi_unity_samplerless_schema")
                    values.append(si)
                else:direct.need(tagged.decode(si)==edges[coord],"multi_unity_samplerless_schema")
            observations+=1
    direct.need(bool(values) and len(set(values))==1,"multi_unity_samplerless_schema")
    return dict(measurement_complete=True,sentinel=values[0],authored_variant_comparisons=observations,authored_fetch_proven=True,authored_sampled_edges_exact=True)

def observe_controls(a,packet,receipt,stage,out):
    import UnityPy
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
    from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
    direct.need(stage.get("multi_unity_samplerless_staged") is True and len(packet["samplerless"])==len(receipt["samplerlessLanes"])==2,"multi_unity_samplerless_schema")
    result={}
    for i,mode,p,l in zip((13,14),MODES,packet["samplerless"],receipt["samplerlessLanes"],strict=True):
        q=dict(measurement_complete=False,bundle_built=l["bundleBuilt"])
        try:
            direct.need(p["ordinal"]==l["ordinal"]==i and p["mode"]==mode and p["name"]=="Hidden/WM01/Samplerless/"+mode and p["sha"]==layout.digest(source(mode))==l["sourceSha"]==l["assetSha"],"multi_unity_samplerless_schema")
            direct.need(l["bundleBuilt"] is True and l["imported"] is True and l["shaderError"] is False and l["errors"]==0 and l["propertyCount"]==27,"multi_unity_samplerless_schema")
            b=layout.read(sample.PROJECT/f"ProbeResults/Samplerless/{i}/wm01-samplerless-{i}",128*1024**2)
            direct.need(layout.digest(b)==l["bundleSha"],"multi_unity_samplerless_schema")
            trees=[o.read_typetree() for o in UnityPy.load(b).objects if o.type.name=="Shader"]
            matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]==p["name"]]
            direct.need(len(matches)==1 and list(matches[0]["platforms"])==[18],"multi_unity_samplerless_schema")
            tree=matches[0];(platform,segments),=list(decoded_platforms(tree));passes=[x for sub in tree["m_ParsedForm"]["m_SubShaders"] for x in sub["m_Passes"]]
            direct.need(platform==18 and len(passes)==1,"multi_unity_samplerless_schema")
            entries=records(segments);tmp=sample.PRIVATE/f"samplerless-spv-{i}";tmp.mkdir(mode=0o700)
            actual=sample.pass_modules(passes[0],entries,a.decoder,tmp,binding_audit=True)
            q.update(calibrate_control(cal.metadata_tables(passes[0],entries),actual["4"]))
        except Exception as e:q["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError","TimeoutExpired"} else "other"
        result[mode]=q
    out.update(multi_unity_samplerless_controls=result,multi_unity_samplerless_controls_complete=all(x["measurement_complete"] for x in result.values()))
    return result

def check_table(table,module,expected,sentinel):
    q=dict(extended_metadata_map_exact=False,original_named_access_exact=False,original_sampler_groups_exact=False,
        unsupported_image_rows=0,unsupported_sampler_rows=0,authored_sentinel_rows=0,actual_direct_ops={},original_direct_ops={},runtime_binding_verified=False)
    direct.need(type(sentinel) is int and tagged.decode(sentinel) is None,"multi_unity_samplerless_schema")
    im={};sm={};unpaired=set()
    for ix,(name,si) in table.items():
        coord=tagged.decode(ix);sc=tagged.decode(si)
        if coord is None:q["unsupported_image_rows"]+=1
        if si==sentinel:q["authored_sentinel_rows"]+=1
        elif sc is None:q["unsupported_sampler_rows"]+=1
        if coord is not None:
            im[coord]=name
            if si==sentinel:unpaired.add(coord)
            elif sc is not None:sm[coord]=sc
    a=module["sampled_pairs"];e=expected["sampled_pairs"];ad=module["image_accesses"];ed=expected["image_accesses"]
    q.update(actual_direct_ops=dict(Counter(op for op,_ in ad["rows"])),original_direct_ops=dict(Counter(op for op,_ in ed["rows"])),actual_direct_unknown=ad["unknown"],original_direct_unknown=ed["unknown"])
    if q["unsupported_image_rows"] or q["unsupported_sampler_rows"]:return q
    images=cal.descriptors(module,"separate_images");samplers=cal.descriptors(module,"separate_samplers")
    oi=cal.descriptors(expected,"separate_images");os=cal.descriptors(expected,"separate_samplers")
    names={v["name"]:v for v in oi.values()}
    if None in names or len(names)!=len(oi) or len(set(im.values()))!=len(im) or set(im)!=set(images) or set(im.values())!=set(names) or set(sm.values())!=set(samplers):return q
    if not all((images[k]["type"],tuple(images[k]["array"]))==(names[n]["type"],tuple(names[n]["array"])) for k,n in im.items()):return q
    if any(x["unknown"] for x in (a,e,ad,ed)):return q
    ae=[(tuple(i),tuple(s)) for i,s in a["pairs"]];ee=[(tuple(i),tuple(s)) for i,s in e["pairs"]]
    aa=[(op,tuple(i)) for op,i in ad["rows"]];ea=[(op,tuple(i)) for op,i in ed["rows"]]
    if set(ae)!=set(sm.items()) or not {i for _,i in aa}<=set(images) or not unpaired<={i for _,i in aa}:return q
    if unpaired & {i for i,s in ae} or set(im)!=({i for i,s in ae}|{i for _,i in aa}):return q
    q["extended_metadata_map_exact"]=True
    old={k:r["name"] for k,r in oi.items()}
    if {i for i,s in ee}|{i for _,i in ea}!=set(oi) or {s for i,s in ee}!=set(os):return q
    q["original_sampler_groups_exact"]=tagged.pair_groups(ae,im)==tagged.pair_groups(ee,old) and len(samplers)==len(os)
    q["original_named_access_exact"]=q["original_sampler_groups_exact"] and Counter(im[i] for i,s in ae)==Counter(old[i] for i,s in ee) and Counter((op,im[i]) for op,i in aa)==Counter((op,old[i]) for op,i in ea)
    return q

def source_census(p,entries,expected,actual,calibration,control):
    out=dict(measurement_complete=False,comparisons=[],production_authorized=False,runtime_binding_verified=False)
    if not control["measurement_complete"] or not calibration["measurement_complete"] or tagged.MODE not in calibration["image_candidates"] or tagged.MODE not in calibration["sampler_candidates"]:return out
    try:
        for table in cal.metadata_tables(p,entries):
            for module in actual["4"]:out["comparisons"].append(check_table(table,module,expected["4"],control["sentinel"]))
        out["measurement_complete"]=bool(out["comparisons"])
    except Exception as e:out["failure_type"]=type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","IndexError","OSError"} else "other"
    return out
