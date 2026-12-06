"""Same-run default skybox image binding and interface drift audit.
One minimal previously built source candidate, three independent authored
binding controls. Metadata and SSA graph checks are not runtime upload proof.
"""
import argparse,contextlib,json,re,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_compiler_variants as prev
from tools.white_mesh_batch import wm01_direct_multi_unity_binding_calibration as cal
from tools.white_mesh_batch import wm01_direct_multi_unity_shared_sampler as shared
from tools.white_mesh_batch import wm01_direct_multi_unity_samplerless as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_tagged_binding as tagged
from tools.white_mesh_batch import wm01_shadow_adapter_groups as adapter
from tools.white_mesh_batch import wm01_direct_multi_unity_stage_guard as guard
native=prev.native;ROOT=prev.ROOT;need=prev.need
CONTROLS={"binding_control":("Hidden/WM01/BindingCalibration/default",cal.authored_shader),"shared_control":("Hidden/WM01/SharedSampler/default",shared.source),"samplerless_control":("Hidden/WM01/Samplerless/default",direct.source)}
def history():
    prev.history();r=native.load(Path("clients/WHITE_MESH/actual-47617346597.json"));q=r["observation"]
    need(r["run_id"]==47617346597 and r["job_id"]==145980400418 and r["head_sha"]=="3049e28f12131a6e7beb0de85a552c9e11b77a5a" and r["conclusion"]=="success")
    need(q["measurement_complete"] is True and q["built_variants"]==3 and q["exact_io_resource_variants"]==0)
    need([x["label"] for x in q["rows"] if x["built"]]==["raw_default","guard_default","guard_coordinate_default"])
    for x in q["rows"]:
        if x["built"]:need(x["material"]["colors_exact"]==6 and x["material"]["floats_exact"]==20 and x["modules"]["interstage_compatible"] is True)
    return r
def varying_history():
    r=native.load(Path("clients/WHITE_MESH/actual-47622302569.json"));q=r["observation"]
    need(r["conclusion"]=="success" and r["head_sha"]=="059505e5719067746c6d6bc963db8dcff9cc66e8" and r["authored_controls"]==7)
    need(q["measurement_complete"] is True and q["all_named_image_graphs_exact"] is True and len(q["graph_rows"])==3 and all(x["graph_exact"] for x in q["graph_rows"]))
    need(q["state_difference_fields"]==["gpuProgramID"] and q["other_state_difference_count"]==0 and q["interstage_compatible"] is True)
    need(all(q[k] is False for k in ("game_runtime","runtime_binding_verified","original_skybox_render_verified","white_mesh_repair_verified","XAPK")))
    return r

def varying_schema(parts,expected):
    # Retain original declaration order and exact explicit semantic numbers.
    # Only the seven simple float lanes are supported by this authored control.
    pat=re.compile(r"\[\[vk::location\((\d+)\)\]\]\s+((?:(?:nointerpolation|linear|centroid|noperspective|sample)\s+)*)"
                   r"(float[234]?)\s+[A-Za-z_]\w*\s*:\s*TEXCOORD(\d+)\s*;")
    rows=[]
    for text,stage,side in ((parts[1],"0","outputs"),(parts[2],"4","inputs")):
        out=[]
        for m in pat.finditer(text):
            loc,qual,typ,sem=m.groups();need(loc==sem)
            n=int(loc);dim=int(typ[-1]) if typ[-1].isdigit() else 1
            out.append(dict(location=n,qualifier=qual.strip(),type=typ,dimension=dim))
        need(len(out)==7 and len({x["location"] for x in out})==7)
        need({str(x["location"]):("float" if x["dimension"]==1 else "vec"+str(x["dimension"])) for x in out}==expected[stage][side])
        rows.append(out)
    need({x["location"]:(x["type"],x["qualifier"]) for x in rows[0]}=={x["location"]:(x["type"],x["qualifier"]) for x in rows[1]})
    return rows

def sentinel_words(row):
    # Exactly representable, unique per lane/component, independent of order.
    n=row["location"];need(0<=n<128)
    return [struct.unpack("<I",struct.pack("<f",float(100+8*n+j)))[0] for j in range(row["dimension"])]

def varying_binding_source(schema):
    raw=cal.authored_shader("default").decode()
    def decl(name,rows):
        return "struct "+name+" { float4 pos:SV_POSITION; "+" ".join((x["qualifier"]+" " if x["qualifier"] else "")+x["type"]+" v"+str(x["location"])+":TEXCOORD"+str(x["location"])+";" for x in rows)+" };"
    def assignment(x):
        vals=[str(100+8*x["location"]+j)+".0" for j in range(x["dimension"])]
        return "o.v"+str(x["location"])+"="+(vals[0] if len(vals)==1 else x["type"]+"("+",".join(vals)+")")+";"
    def read(x):
        n="i.v"+str(x["location"])
        return n if x["dimension"]==1 else "dot("+n+","+x["type"]+"("+",".join(["1.0"]*x["dimension"])+"))"
    old="struct V { float4 pos:SV_POSITION; float3 uv:TEXCOORD0; };\nV vert(float4 p:POSITION){ V o; o.pos=p; o.uv=p.xyz; return o; }\nfloat4 frag(V i):SV_Target {"
    new=decl("V",schema[0])+"\n"+decl("F",schema[1])+"\nV vert(float4 p:POSITION){ V o; o.pos=p; "+" ".join(assignment(x) for x in schema[0])+" return o; }\nfloat4 frag(F i):SV_Target {\n float t="+"+".join(read(x) for x in schema[1])+"; float3 uv=float3(t,t*0.5,t*0.25);"
    need(raw.count(old)==1 and raw.count("i.uv")==3)
    return raw.replace(old,new,1).replace("i.uv","uv").encode()

def location_inventory(raw,storage):
    # Names, semantic strings and raw decoration operands are private only.
    need(len(raw)>=20 and len(raw)%4==0);w=struct.unpack("<"+"I"*(len(raw)//4),raw);need(w[0]==0x07230203)
    names={};semantic={};variables={};locs={};decor={};constants={};composites={};stores={};i=5
    def string(words):return struct.pack("<"+"I"*len(words),*words).split(b"\0",1)[0].decode("utf-8")
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535;need(n>0 and i+n<=len(w));a=w[i+1:i+n]
        if op==5 and n>=3:need(a[0] not in names);names[a[0]]=string(a[1:])
        elif op==5632 and n>=4 and a[1]==5635:need(a[0] not in semantic);semantic[a[0]]=string(a[2:])
        elif op==59 and n in (4,5):variables[a[1]]=a[2]
        elif op==71 and n>=3:
            if a[1]==30 and n==4:need(a[0] not in locs);locs[a[0]]=a[2]
            elif a[1] in (13,14,15,16,17,31,32):decor.setdefault(a[0],[]).append(tuple(a[1:]))
        elif op==43 and n==4:constants[a[1]]=a[2]
        elif op in (44,80) and n>=4:composites[a[1]]=a[2:]
        elif op==83 and n==4:composites[a[1]]=(a[2],)
        elif op==62 and n>=3:stores.setdefault(a[0],[]).append(a[1])
        i+=n
    def words(ident,depth=0):
        if depth>8:return None
        if ident in constants:return [constants[ident]]
        if ident not in composites:return None
        vals=[words(x,depth+1) for x in composites[ident]]
        return [v for z in vals for v in z] if all(z is not None for z in vals) else None
    out={}
    for ident,loc in locs.items():
        if variables.get(ident)!=storage:continue
        need(loc not in out)
        out[loc]=dict(name=names.get(ident),semantic=semantic.get(ident),decorations=sorted(decor.get(ident,[])),
                      constant_store=words(stores[ident][0]) if len(stores.get(ident,[]))==1 else None)
    return out

def stage_binary(tmp,model):
    from scripts.gt_verify_921_shader_bundle import spirv_execution_models
    paths=[p for p in sorted(tmp.glob("*.spv")) if spirv_execution_models(p.read_bytes())=={model}]
    need(len(paths)==1);return paths[0]

def sentinel_locations(inventory,schema):
    expected={tuple(sentinel_words(x)):x["location"] for x in schema}
    need(len(expected)==7 and len(inventory)==7)
    found={}
    for loc,row in inventory.items():
        k=tuple(row["constant_store"] or [])
        need(k in expected and expected[k] not in found);found[expected[k]]=loc
    need(set(found)==set(expected.values()));return found

def stage_varying_map(old,actual,control,calibration,old_types,actual_types):
    # Exact identifiers only. A type match, dense order or position alone
    # cannot disambiguate repeated varying types.
    evidence={};ambiguous=0
    for dst,row in actual.items():
        candidates=set()
        for src,before in old.items():
            if old_types.get(str(src))!=actual_types.get(str(dst)):continue
            ref=control.get(calibration.get(src),{})
            # Explicit original names or names independently identified by
            # the constant-store calibration. Ignore absent names.
            if row["name"] and row["name"] in (before["name"],ref.get("name")):candidates.add(src)
            if row["semantic"] and row["semantic"]==("TEXCOORD"+str(src)):candidates.add(src)
        if len(candidates)==1:evidence[dst]=next(iter(candidates))
        elif candidates:ambiguous+=1
    complete=len(evidence)==len(old)==len(actual)==7 and len(set(evidence.values()))==7
    exact_decor=sum(actual[dst]["decorations"]==old[src]["decorations"] for dst,src in evidence.items())
    return evidence,dict(actual_location_count=len(actual),actual_named_count=sum(bool(x["name"]) for x in actual.values()),
        actual_explicit_semantic_count=sum(bool(x["semantic"]) for x in actual.values()),independent_identity_matches=len(evidence),
        ambiguous_identity_rows=ambiguous,unique_complete_identity=complete,matched_interpolation_decorations_exact=exact_decor)

def varying_observation(p,actual,o):
    schema=p["varying_schema"];baseline=ROOT/"compiler-baseline";control=ROOT/"audit-binding_control";source=ROOT/"audit-raw_default"
    old={m:location_inventory((baseline/suffix).read_bytes(),storage) for m,suffix,storage in ((0,"vert.spv",3),(4,"frag.spv",1))}
    ctrl={m:location_inventory(stage_binary(control,m).read_bytes(),storage) for m,storage in ((0,3),(4,1))}
    live={m:location_inventory(stage_binary(source,m).read_bytes(),storage) for m,storage in ((0,3),(4,1))}
    q=dict(control_vertex_count=len(ctrl[0]),control_fragment_count=len(ctrl[4]),sentinel_identity_complete=False,control_failure_type=None)
    o["varying_semantics"]=q
    calibration={}
    try:
        calibration=sentinel_locations(ctrl[0],schema[0])
        need(set(calibration.values())==set(ctrl[4]))
        q["sentinel_identity_complete"]=True;q["sentinel_locations_changed"]=sum(k!=v for k,v in calibration.items())
    except Exception as e:q["control_failure_type"]=prev.safe_error(e);calibration={}
    rows={};maps={}
    for m,side in ((0,"outputs"),(4,"inputs")):
        old_types=p["binding_modules"][str(m)][side];new_types=actual[str(m)][0][side]
        need(set(map(str,old[m]))==set(old_types) and set(map(str,live[m]))==set(new_types))
        maps[m],rows[str(m)]=stage_varying_map(old[m],live[m],ctrl[m],calibration,old_types,new_types)
    q["stage_rows"]=rows
    q["both_stage_identity_complete"]=all(x["unique_complete_identity"] for x in rows.values())
    q["same_cross_stage_identity_map"]=q["both_stage_identity_complete"] and maps[0]==maps[4]
    q["all_interpolation_decorations_exact"]=q["same_cross_stage_identity_map"] and all(x["matched_interpolation_decorations_exact"]==7 for x in rows.values())
    q["runtime_varying_equivalence_verified"]=False

def stage(a,o):
    history();varying_history();prev.stage(a,o)
    need(o["status"]=="PREPARED_SKYBOX_COMPILER_VARIANTS")
    p=native.load(ROOT/"input.json");rows=[x for x in p["variants"] if x["label"]=="raw_default"]
    need(len(rows)==1 and rows[0]["admitted"] is True and rows[0]["comparison_only_location_remap"] is True)
    rows[0].update(shader_name=native.NAME+"/raw_default",property_count=0,control=False)
    p["binding_modules"]={str(model):adapter.signature(ROOT/"compiler-baseline"/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
    p["varying_schema"]=varying_schema(native.load(ROOT/"compiler-baseline"/"stage-sections.json"),p["binding_modules"])
    for label,(name,fn) in CONTROLS.items():
        raw=varying_binding_source(p["varying_schema"]) if label=="binding_control" else fn("default");(ROOT/(label+".shader")).write_bytes(raw)
        rows.append(dict(label=label,shader_name=name,property_count=27,control=True,compiler="default",sha256=native.sha(raw),admitted=True))
    p["variants"]=rows
    (ROOT/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    o.update(status="PREPARED_SKYBOX_BINDING_AUDIT",source_candidates=1,authored_binding_controls=3,authored_varying_lanes=7)
def consumer_graph(raw):
    """Separate real sample/gather consumers from sampled-image assembly for
    OpImage + fetch/query. Only direct descriptor loads are admitted."""
    need(len(raw)>=20 and len(raw)%4==0)
    w=struct.unpack("<"+"I"*(len(raw)//4),raw);need(w[0]==0x07230203)
    dec={};loads={};construct={};extract={};samples=[];access=[];i=5
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535;need(n>0 and i+n<=len(w))
        if op==71 and n==4 and w[i+2] in (33,34):
            d=dec.setdefault(w[i+1],{});need(w[i+2] not in d);d[w[i+2]]=w[i+3]
        elif op==61 and n>=4:loads[w[i+2]]=w[i+3]
        elif op==86 and n==5:construct[w[i+2]]=(w[i+3],w[i+4])
        elif op==100 and n==4:extract[w[i+2]]=w[i+3]
        elif op in (87,88,89,90,91,92,93,94,96,97) and n>=4:samples.append(w[i+3])
        elif op in direct.DIRECT_OPS and n>=4:access.append((direct.DIRECT_OPS[op],w[i+3]))
        i+=n
    def coord(x):
        d=dec.get(loads.get(x),{});need(set(d)=={33,34});return [d[34],d[33]]
    def pair(x):
        need(x in construct);a,b=construct[x];return [coord(a),coord(b)]
    true_pairs=[pair(x) for x in samples]
    transport=[];direct_rows=[];used=set(samples);used_extract=set()
    for op,x in access:
        if x in extract:
            used_extract.add(x);v=extract[x];used.add(v);p=pair(v)
            transport.append([op,*p]);direct_rows.append([op,p[0]])
        else:direct_rows.append([op,coord(x)])
    need(used==set(construct) and used_extract==set(extract))
    raw_pairs=cal.sampled_pairs(raw);raw_direct=direct.image_accesses(raw)
    need(raw_pairs["unknown"]==raw_direct["unknown"]==0)
    need(Counter(map(canonical,raw_pairs["pairs"]))==Counter(canonical(pair(x)) for x in construct))
    need(Counter(map(canonical,raw_direct["rows"]))==Counter(map(canonical,direct_rows)))
    return dict(pairs=true_pairs,total=len(true_pairs),unknown=0,transport=transport,direct_rows=direct_rows,assembly_count=len(construct))

def fragment_consumer_graph(tmp):
    from scripts.gt_verify_921_shader_bundle import spirv_execution_models
    rows=[]
    for path in sorted(tmp.glob("*.spv")):
        raw=path.read_bytes()
        if spirv_execution_models(raw)=={4}:rows.append(consumer_graph(raw))
    need(len(rows)==1);return rows[0]

def consumer_summary(g):
    return dict(real_sample_ops=g["total"],sampled_image_assemblies=g["assembly_count"],direct_ops=len(g["direct_rows"]),direct_via_sampled_image=len(g["transport"]))

def calibrate_samplerless_lowering(tables,module,g):
    """Require actual fetch plus exactly two true sample consumers. A compiler
    may assemble a sampled image solely to extract the image for a fetch.
    A transport sampler is not an independently proved no-sampler sentinel."""
    images=cal.descriptors(module,"separate_images");samplers=cal.descriptors(module,"separate_samplers")
    need(len(images)==3 and len(samplers)==2 and g["total"]==2 and len(g["direct_rows"])==1)
    by_type={r["type"]:k for k,r in images.items()};need(set(by_type)==set(cal.AUTHORED.values()))
    fetch=by_type["texture2D"];edges={tuple(i):tuple(s) for i,s in g["pairs"]}
    need(g["direct_rows"]==[["OpImageFetch",list(fetch)]] and set(edges)==set(images)-{fetch} and set(edges.values())==set(samplers))
    need(len(g["transport"])<=1 and g["assembly_count"] in (2,3))
    transport=None
    if g["transport"]:
        op,i,s=g["transport"][0];need(op=="OpImageFetch" and tuple(i)==fetch and tuple(s) in samplers);transport=tuple(s)
    missing=[];explicit=0
    for table in tables:
        by_name={n:(ix,si) for ix,(n,si) in table.items()}
        need(len(by_name)==len(table)==3 and set(by_name)==set(cal.AUTHORED))
        for name,typ in cal.AUTHORED.items():
            k=by_type[typ];ix,si=by_name[name];need(tagged.decode(ix)==k)
            if k==fetch:
                if transport is not None and tagged.decode(si)==transport:explicit+=1
                else:
                    need(type(si) is int and si<0 and tagged.decode(si) is None);missing.append(si)
            else:need(tagged.decode(si)==edges[k])
    need(bool(tables) and (len(missing)==len(tables) or explicit==len(tables)) and len(set(missing))<=1)
    no_sampler=transport is None and len(missing)==len(tables)
    return dict(measurement_complete=True,authored_fetch_proven=True,authored_sampled_edges_exact=True,
        authored_variant_comparisons=len(tables),fetch_transport_present=transport is not None,
        fetch_transport_metadata_explicit_rows=explicit,fetch_metadata_missing_rows=len(missing),
        sentinel_calibrated=no_sampler,sentinel=missing[0] if no_sampler else None)

def graph_check(table,actual,original,shared_control,samplerless_control):
    q=dict(metadata_image_map_exact=False,metadata_sampler_map_exact=False,named_sampling_multiplicity_exact=False,named_direct_access_exact=False,sampler_groups_exact=False,graph_exact=False)
    ai=cal.descriptors(actual,"separate_images");as_=cal.descriptors(actual,"separate_samplers")
    oi=cal.descriptors(original,"separate_images");os_=cal.descriptors(original,"separate_samplers")
    q.update(actual_images=len(ai),original_images=len(oi),actual_samplers=len(as_),original_samplers=len(os_))
    ap=actual["sampled_pairs"];op=original["sampled_pairs"];ad=actual["image_accesses"];od=original["image_accesses"]
    q.update(actual_samples=ap["total"],original_samples=op["total"],actual_direct_ops=ad["total"],original_direct_ops=od["total"],unresolved_ops=sum(x["unknown"] for x in (ap,op,ad,od)))
    if q["unresolved_ops"]:return q
    im={tagged.decode(i):n for i,(n,s) in table.items()};om={k:v["name"] for k,v in oi.items()}
    old={v["name"]:v for v in oi.values()}
    if None in im or None in old or len(im)!=len(table) or len(old)!=len(oi) or len(set(im.values()))!=len(im) or set(im)!=set(ai) or set(im.values())!=set(old):return q
    q["metadata_image_map_exact"]=all((ai[i]["type"],ai[i]["array"])==(old[n]["type"],old[n]["array"]) for i,n in im.items())
    if not q["metadata_image_map_exact"]:return q
    ae=[(tuple(i),tuple(s)) for i,s in ap["pairs"]];oe=[(tuple(i),tuple(s)) for i,s in op["pairs"]]
    da=[(op,tuple(i)) for op,i in ad["rows"]];do=[(op,tuple(i)) for op,i in od["rows"]]
    if {i for i,s in ae}|{i for _,i in da}!=set(ai) or {s for i,s in ae}!=set(as_) or {i for i,s in oe}|{i for _,i in do}!=set(oi) or {s for i,s in oe}!=set(os_):return q
    sm={};missing={}
    for ix,(n,si) in table.items():
        i=tagged.decode(ix);s=tagged.decode(si)
        if s is None:missing[i]=si
        else:sm[i]=s
    edges={}
    for i,s in ae:
        if i in edges and edges[i]!=s:return q
        edges[i]=s
    if any(edges.get(i)!=s for i,s in sm.items()):return q
    shared_rows=direct_rows=0
    for i,s in missing.items():
        if i in edges:
            if not(shared_control["shared_sentinel_calibrated"] and s==shared_control["shared_sentinel"] and edges[i] in sm.values()):return q
            shared_rows+=1
        else:
            if not(samplerless_control["measurement_complete"] and samplerless_control.get("sentinel_calibrated") is True and s==samplerless_control["sentinel"] and i in {v for _,v in da}):return q
            direct_rows+=1
    q.update(metadata_sampler_map_exact=True,shared_sentinel_rows=shared_rows,samplerless_sentinel_rows=direct_rows)
    q["sampler_groups_exact"]=tagged.pair_groups(ae,im)==tagged.pair_groups(oe,om) and len(as_)==len(os_)
    q["named_sampling_multiplicity_exact"]=Counter(im[i] for i,s in ae)==Counter(om[i] for i,s in oe)
    q["named_direct_access_exact"]=Counter((op,im[i]) for op,i in da)==Counter((op,om[i]) for op,i in do)
    q["graph_exact"]=all(q[k] for k in ("metadata_image_map_exact","metadata_sampler_map_exact","sampler_groups_exact","named_sampling_multiplicity_exact","named_direct_access_exact"))
    return q
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"))
def io_shape(old,new):
    a,b=Counter(old.values()),Counter(new.values())
    return dict(original_count=len(old),actual_count=len(new),type_multiset_exact=a==b,locations_exact=old==new,unique_type_only_bijection=a==b and all(x==1 for x in a.values()))
def verify(a,o):
    import UnityPy
    history();varying_history();s=native.load(a.stage_receipt);need(s["status"]=="PREPARED_SKYBOX_BINDING_AUDIT" and s["authored_varying_lanes"]==7)
    p=native.load(ROOT/"input.json");r=native.load(ROOT/"compiler-receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==native.sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["private_guard"] is True and r["complete"] is True)
    need((ROOT/"editor-output-private").read_text().strip()==a.run_id and (ROOT/"editor-exit-code").read_text().strip()=="0" and len(r["rows"])==4)
    controls={};source=None
    o["same_run_controls"]=controls
    o["bundle_rows"]=[]
    for x,v in zip(p["variants"],r["rows"],strict=True):
        label=x["label"];need(label in ("raw_default",*CONTROLS) and v["label"]==label)
        row=dict(label=label,phase="editor_result",built=v["built"],shader_errors=v["shader_errors"],editor_phase=v["phase"] if v["phase"] in {"entry","import","material","bundle","directory","build_call","manifest_check","compiler_check","size_check","complete"} else "other")
        o["bundle_rows"].append(row)
        try:
            cats=v.get("diagnostics") or [];need(len(cats)<=64 and set(cats)<=prev.diag.CLASSES)
            row["diagnostic_classes"]={k:cats.count(k) for k in sorted(set(cats))}
            need(v["built"] is True and v["shader_errors"]==0)
            row["phase"]="source_hash"
            need(native.sha((ROOT/(label+".shader")).read_bytes())==x["sha256"])
            row["phase"]="bundle_hash"
            data=(ROOT/label/"wm01-skybox").read_bytes();need(0<len(data)<=16*1024**2 and native.sha(data)==v["bundle_sha256"])
            row["phase"]="bundle_container"
            env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
            assets=native.serialized_container(owners[0],owners[0].read_typetree(),{"wm01_skybox_shader":"Shader"}|({} if x["control"] else {"wm01_skybox_material":"Material"}),row)
            row["phase"]="shader_schema"
            sh=assets["wm01_skybox_shader"];tree=sh.read_typetree();z=tree["m_ParsedForm"]
            row.update(shader_name_exact=z["m_Name"]==x["shader_name"],actual_property_count=len(z["m_PropInfo"]["m_Props"]),android_vulkan_only=list(tree["platforms"])==[18],subshader_count=len(z["m_SubShaders"]),pass_count=sum(len(q["m_Passes"]) for q in z["m_SubShaders"]))
            need(row["shader_name_exact"] and row["actual_property_count"]==x["property_count"] and row["android_vulkan_only"] and row["subshader_count"]==row["pass_count"]==1)
            sub=z["m_SubShaders"][0];sp=sub["m_Passes"][0]
            row["phase"]="module_decode"
            (platform,segments),=list(native.pair.prior.decoded_platforms(tree));need(platform==18)
            entries=native.pair.prior.records(segments);tmp=ROOT/("audit-"+label);tmp.mkdir(mode=0o700)
            modules=native.sample.pass_modules(sp,entries,a.decoder,tmp,binding_audit=True)
            row.update(vertex_modules=len(modules["0"]),fragment_modules=len(modules["4"]))
            need(len(modules["0"])==len(modules["4"])==1)
            m=modules["4"][0]
            row["fragment_measurement"]=dict(image_count=len(cal.descriptors(m,"separate_images")),sampler_count=len(cal.descriptors(m,"separate_samplers")),sampled_edges=m["sampled_pairs"]["total"],sampled_unknown=m["sampled_pairs"]["unknown"],direct_ops=m["image_accesses"]["total"],direct_unknown=m["image_accesses"]["unknown"])
            row["phase"]="metadata_tables"
            g=fragment_consumer_graph(tmp);row["consumer_measurement"]=consumer_summary(g)
            tables=cal.metadata_tables(sp,entries)
            row["metadata_table_sizes"]=[len(t) for t in tables]
            row["metadata_table_count"]=len(tables)
            row["phase"]="material_or_control"
            if x["control"]:
                name,fn=CONTROLS[label];need((varying_binding_source(p["varying_schema"]) if label=="binding_control" else fn("default"))==(ROOT/(label+".shader")).read_bytes())
                row["phase"]="control_calibration"
                if label=="samplerless_control":
                    controls[label]=calibrate_samplerless_lowering(tables,modules["4"][0],g)
                else:
                    need(not g["direct_rows"] and Counter(map(canonical,g["pairs"]))==Counter(map(canonical,modules["4"][0]["sampled_pairs"]["pairs"])))
                    controls[label]=(cal.calibrate if label=="binding_control" else shared.calibrate_control)(tables,modules["4"])
            else:
                m=assets["wm01_skybox_material"].read_typetree();need(m["m_Shader"]==dict(m_FileID=0,m_PathID=sh.path_id))
                o["material"]=native.values(m,p);source=(sub,sp,modules,tables,g)
            row["phase"]="complete"
        except Exception as e:row["failure_type"]=prev.safe_error(e)
    o["phase"]="source_bundle_admission";need(source is not None)
    sub,sp,actual,tables,g=source;expected=p["binding_modules"];layout=p["source_layout"]
    o["phase"]="interface_and_state"
    o["interface"]={side:io_shape(expected[k][z],actual[k][0][z]) for side,k,z in (("vertex_inputs","0","inputs"),("vertex_outputs","0","outputs"),("fragment_inputs","4","inputs"),("fragment_outputs","4","outputs"))}
    o["interstage_compatible"]=native.sample.compare_modules(p["modules"],actual)["interstage_compatible"]
    o["subshader_tags_exact"]=canonical(sub["m_Tags"])==canonical(layout["tags"])
    o["pass_tags_exact"]=canonical(sp["m_State"]["m_Tags"])==canonical(layout["state"]["m_Tags"])
    o["lod_exact"]=sub["m_LOD"]==layout["lod"]
    o["pass_type_exact"]=sp["m_Type"]==layout["pass_type"]
    allowed={"m_Name","m_LOD","gpuProgramID","m_Tags","rtBlend0","rtBlend1","rtBlend2","rtBlend3","rtBlend4","rtBlend5","rtBlend6","rtBlend7","rtSeparateBlend","zTest","zWrite","zClip","culling","offsetFactor","offsetUnits","alphaToMask","fogColor","fogMode","fogDensity","fogStart","fogEnd","stencilOp","stencilOpFront","stencilOpBack","stencilRef","stencilReadMask","stencilWriteMask","lighting","conservative"}
    diffs={k for k in set(sp["m_State"])|set(layout["state"]) if canonical(sp["m_State"].get(k))!=canonical(layout["state"].get(k))}
    o["state_difference_fields"]=sorted(diffs&allowed);o["other_state_difference_count"]=len(diffs-allowed)
    o["phase"]="calibrated_metadata"
    need(set(controls)==set(CONTROLS))
    need(controls["binding_control"]["image_candidates"]==controls["binding_control"]["sampler_candidates"]==["tag08_set0_low8"] and controls["shared_control"]["shared_sentinel_calibrated"] is True and controls["samplerless_control"]["measurement_complete"] is True)
    o["phase"]="named_image_graph";o["metadata_table_count"]=len(tables)
    oldg=consumer_graph((ROOT/"compiler-baseline"/"frag.spv").read_bytes())
    o["original_consumer_measurement"]=consumer_summary(oldg)
    o["actual_consumer_measurement"]=consumer_summary(g)
    # The graph comparison uses real consuming instructions, not construction
    # counts. No generic direct-sentinel inference from transport metadata.
    am=actual["4"][0]|dict(sampled_pairs={k:g[k] for k in ("pairs","total","unknown")})
    om=expected["4"]|dict(sampled_pairs={k:oldg[k] for k in ("pairs","total","unknown")})
    o["graph_rows"]=[graph_check(t,am,om,controls["shared_control"],controls["samplerless_control"]) for t in tables]
    need(bool(o["graph_rows"]))
    o["phase"]="varying_semantics";varying_observation(p,actual,o)
    o.update(status="OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT",phase="complete",measurement_complete=True,all_named_image_graphs_exact=all(x["graph_exact"] for x in o["graph_rows"]),runtime_binding_verified=False,original_skybox_render_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","out","stage-receipt","decoder"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_BINDING_DRIFT "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_previous_partial(self):
        r=native.load(Path("clients/WHITE_MESH/actual-47618177759.json"))
        need(r["conclusion"]=="failure" and r["observation"]["phase"]=="bundle_decode" and r["observation"]["material"]["colors_exact"]==6 and r["observation"]["material"]["floats_exact"]==20)
    def test_previous_samplerless_failure(self):
        r=native.load(Path("clients/WHITE_MESH/actual-47619001106.json"));q=r["observation"]
        need(r["conclusion"]=="failure" and q["phase"]=="calibrated_metadata" and q["state_difference_fields"]==["gpuProgramID"])
        row=next(x for x in q["bundle_rows"] if x["label"]=="samplerless_control")
        need(row["built"] is True and row["phase"]=="control_calibration" and row["fragment_measurement"]==dict(image_count=3,sampler_count=2,sampled_edges=3,sampled_unknown=0,direct_ops=1,direct_unknown=0))
    def test_sample_assembly_is_not_sample_consumer(self):
        # Authored opcode fixture, not a complete executable SPIR-V module.
        def ins(op,*args):return [(len(args)+1)<<16|op,*args]
        w=[0x07230203,0x10000,0,100,0]
        for ident,b in ((10,0),(11,1),(12,2),(13,3),(14,4)):
            w+=ins(71,ident,34,0)+ins(71,ident,33,b)+ins(61,1,ident+20,ident)
        w+=ins(86,1,50,30,33)+ins(100,1,51,50)+ins(95,1,52,51,2)
        w+=ins(86,1,53,31,33)+ins(87,1,54,53,2)+ins(86,1,55,32,34)+ins(87,1,56,55,2)
        g=consumer_graph(struct.pack("<"+"I"*len(w),*w))
        self.assertEqual(consumer_summary(g),dict(real_sample_ops=2,sampled_image_assemblies=3,direct_ops=1,direct_via_sampled_image=1))
        self.assertEqual(g["pairs"],[[[0,1],[0,3]],[[0,2],[0,4]]])
        self.assertEqual(g["transport"],[["OpImageFetch",[0,0],[0,3]]])
        # Unknown sample operand must fail closed.
        w+=ins(87,1,57,99,2)
        with self.assertRaises(ValueError):consumer_graph(struct.pack("<"+"I"*len(w),*w))
    def test_transport_metadata_not_sentinel(self):
        def desc(kind,typ,b):return dict(kind=kind,type=typ,binding=b,set=0,array=[])
        m=dict(descriptors=[desc("separate_images",typ,b) for b,typ in enumerate(("texture2D","texture3D","textureCube"))]+[desc("separate_samplers","sampler",b) for b in (3,4)])
        g=dict(total=2,pairs=[[[0,1],[0,3]],[[0,2],[0,4]]],direct_rows=[["OpImageFetch",[0,0]]],transport=[["OpImageFetch",[0,0],[0,3]]],assembly_count=3)
        base=0x08000000;t={base:("_Cal2D",-1),base+1:("_Cal3D",base+3),base+2:("_CalCube",base+4)}
        q=calibrate_samplerless_lowering([t],m,g)
        self.assertTrue(q["measurement_complete"]);self.assertFalse(q["sentinel_calibrated"]);self.assertIsNone(q["sentinel"])
        q=calibrate_samplerless_lowering([t],m,g|dict(transport=[],assembly_count=2))
        self.assertTrue(q["sentinel_calibrated"]);self.assertEqual(q["sentinel"],-1)
        with self.assertRaises(ValueError):calibrate_samplerless_lowering([t|{base:("_Cal2D",base+4)}],m,g)
    def test_varying_history(self):varying_history()
    def test_varying_sentinel_and_identity(self):
        schema=[dict(location=i,qualifier="",type="float2",dimension=2) for i in range(7)]
        a={i:dict(name="authored_"+str(i),semantic=None,decorations=[],constant_store=sentinel_words(schema[6-i])) for i in range(7)}
        mapping=sentinel_locations(a,schema);self.assertEqual(mapping,{i:6-i for i in range(7)})
        old={i:dict(name="old_"+str(i),semantic=None,decorations=[],constant_store=None) for i in range(7)}
        typ={str(i):"vec2" for i in range(7)}
        m,q=stage_varying_map(old,a,a,mapping,typ,typ)
        self.assertTrue(q["unique_complete_identity"]);self.assertEqual(m,{i:6-i for i in range(7)})
        stripped={i:x|dict(name=None) for i,x in a.items()}
        m,q=stage_varying_map(old,stripped,a,mapping,typ,typ)
        self.assertFalse(q["unique_complete_identity"]);self.assertEqual(m,{})
        bad=dict(a);bad[0]=bad[1]
        with self.assertRaises(ValueError):sentinel_locations(bad,schema)
    def test_varying_control_source(self):
        schema=[dict(location=i,qualifier="",type="float2",dimension=2) for i in range(7)]
        raw=varying_binding_source([schema,list(reversed(schema))]).decode()
        self.assertEqual(raw.count(":TEXCOORD"),14);self.assertEqual(raw.count(".Sample("),3)
        self.assertIn("o.v6=float2(148.0,149.0);",raw);self.assertNotIn("i.uv",raw)
    def test_interface(self):
        q=io_shape({"0":"vec4","1":"vec4"},{"2":"vec4","3":"vec4"})
        self.assertTrue(q["type_multiset_exact"]);self.assertFalse(q["unique_type_only_bijection"]);self.assertFalse(q["locations_exact"])
    def test_json_normalization(self):self.assertEqual(canonical([("a","b")]),canonical([["a","b"]]))
if __name__=="__main__":raise SystemExit(main())
