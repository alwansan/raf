"""Source-bound draw-input census after full material-projected compiler gate.
Recover the original ordered mesh vertex bytes, material values and declared
stage parameter requirements. Do not assume saved-property presence implies
runtime upload, infer fallback colors, choose engine routes, or publish names.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_material_population as prior
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_direct_multi_programs as programs
from tools.white_mesh_batch.wm01_direct_multi_unity_repair_probe import texture_rows

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47454816849.json").read_text());s=a["stage"];q=a["verify"]
    direct.need(a["run"]==47454816849 and a["job"]==145465496694 and a["head"]=="7f7115e01d9368fd874eb76038f1e0d80f6568b3" and a["conclusion"]=="success" and a["authored_controls"]==174 and a["artifact"]["id"]==15905040813
        and s["source_owners_rehashed"] is True and s["multi_unity_material_population_candidates"]==s["multi_unity_material_population_offline_exact_pairs"]==215 and s["multi_unity_material_population_saved_projection_counts"]==prior.COUNTS
        and q["full_sample_bundle_built"] is True and q["multi_unity_shared_sampler_exact"]==21 and q["multi_unity_material_population_measurement_complete"] is True and q["multi_unity_material_population_batch_groups"]==18 and q["multi_unity_material_population_batch_fallback_groups"]==0
        and all(q[k] is False for k in ("game_runtime","XAPK","engine_routes_verified","full_original_shader_recovered","multi_unity_material_population_engine_selected","multi_unity_material_population_runtime_verified","multi_unity_material_population_production_authorized")),"multi_draw_inputs_history")
    p=q["multi_unity_material_population"];t=p["totals"]
    direct.need(t==dict(requested=215,measured=215,bundles=215,compiler_failures=0,interstage_compatible=215,all_io_exact=215,properties_exact=215,lod_pass_type_exact=215,metadata_named_graph_exact=215,metadata_comparisons=645)
        and p["failed_ordinals"]==[] and p["compiler_error_categories"]==p["measurement_failures"]=={},"multi_draw_inputs_history")
    for row,counts in zip(p["by_pass_material"],prior.COUNTS,strict=True):
        for r,n in zip(row,counts,strict=True):
            direct.need(r=={k:(0 if k=="compiler_failures" else 3*n if k=="metadata_comparisons" else n) for k in t},"multi_draw_inputs_history")

def semantic_channel(name,index):
    # Unity VertexAttribute indices; no inference for system values or custom
    # semantics. Float/normalized format classification is separate.
    base={"POSITION":0,"NORMAL":1,"TANGENT":2,"COLOR":3,"BLENDWEIGHT":12,"BLENDINDICES":13}
    if name=="TEXCOORD" and 0<=index<=7:return 4+index
    return base.get(name) if index==0 else None

def vertex_requirements(signature,channels):
    q=Counter()
    for x in signature:
        if x["system_value"]:
            q["system_value_records"]+=1;continue
        if not x["used_mask"]:
            q["unused_user_records"]+=1;continue
        q["used_user_records"]+=1
        attr=semantic_channel(x["semantic"],x["index"])
        if attr is None:q["unmapped_semantic_records"]+=1;continue
        if attr>=len(channels) or not channels[attr]["dimension"]:
            q["missing_channel_records"]+=1;continue
        ch=channels[attr];dim=ch["dimension"]%16;fmt=ch["format"]
        direct.need(1<=dim<=4 and 0<=fmt<=11,"multi_draw_inputs_schema")
        q["present_channel_records"]+=1
        if x["used_mask"] & ~((1<<dim)-1):q["component_fill_required_records"]+=1
        else:q["used_component_extent_exact_records"]+=1
        # DXBC component type: 1 uint, 2 sint, 3 float. Unity UNorm/SNorm
        # feed float input; exact conversion/implicit fill needs device proof.
        expected=3 if fmt<=5 else 1 if fmt in (6,8,10) else 2
        if x["type"]==expected:q["component_type_compatible_records"]+=1
        else:q["component_type_conversion_required_records"]+=1
    return dict(q)

def texture_class(name,saved,declared):
    if name in saved:return "saved_nonnull" if saved[name] is not None else "saved_null"
    if name in declared:return "declared_no_saved_value"
    return "nonproperty_or_global_unresolved"

def numeric_class(name,saved_numeric,saved_texture,declared_numeric,declared_texture):
    if name in saved_numeric:return "saved_numeric"
    for suffix,kind in (("_ST","texture_transform"),("_TexelSize","texture_size")):
        if name.endswith(suffix):
            base=name[:-len(suffix)]
            if base in saved_texture:return kind+"_saved_nonnull" if saved_texture[base] is not None else kind+"_saved_null"
            if base in declared_texture:return kind+"_declared_no_saved_value"
    if name in declared_numeric:return "declared_numeric_no_saved_value"
    return "nonproperty_or_engine_unresolved"

def stage_metadata(p,stage,record,table,decoded):
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    idx=record["parameter_index"]
    if idx not in decoded:
        q={};parse_parameter_blob(table[idx][1],private_layout=q);decoded[idx]=q
    q=decoded[idx];names=original_name_registry(p["m_NameIndices"]);common=p["progVertex" if stage==1 else "progFragment"]["m_CommonParameters"]
    textures={n for n,_ in texture_rows(common,names,q["resources"]).values()}
    # Census named serialized declarations; not asserted active. Variant and
    # common names both represented, structures kept as a separate count.
    numeric={m["name"] for g in q["groups"] for m in g["members"]}
    structs=sum(len(g["structs"]) for g in q["groups"])
    for cb in common["m_ConstantBuffers"]:
        for field in ("m_VectorParams","m_MatrixParams"):
            numeric.update(names[m["m_NameIndex"]] for m in cb[field])
        structs+=len(cb["m_StructParams"])
    return textures,numeric,structs

def classify_pair(v,f,p,table,decoded,source,channels,material,declared):
    from scripts.t3_original_921_dxbc_semantic_join import read_original_dxbc_signatures
    vt,vn,vs=stage_metadata(p,1,v,table,decoded);ft,fn,fs=stage_metadata(p,0,f,table,decoded)
    saved_tex={x["name"]:x["target"] for x in material["slots"]}
    saved_num={x["name"] for k in ("floats","colors","ints") for x in material[k]}
    dt,dn=declared
    a=vertex_requirements(read_original_dxbc_signatures(source[v["ident"]])["input"],channels)
    t=Counter(texture_class(n,saved_tex,dt) for n in vt|ft)
    n=Counter(numeric_class(x,saved_num,saved_tex,dn,dt) for x in vn|fn)
    return dict(vertex=a,textures=dict(t),numeric=dict(n),struct_declarations=vs+fs)

def probe(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    from scripts import gt_verify_original_mesh_export as geo
    from scripts.gt_zip2_payloads import fingerprint
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.w1_recover_graphics_programs import decoded_platforms,records as program_records
    from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from tools.white_mesh_batch.wm01_direct_material_bundle import source_row
    history();direct.need(out["multi_metadata_closure_complete"] is True,"multi_draw_inputs_schema")
    from tools.white_mesh_batch.wm01_direct_multi_vertex_contract import history as vertex_history,channel_rows,signature_rows,aggregate
    previous=vertex_history()
    row=closure.select_multi(rows,materials);refs=[tuple(x) for x in row["material_refs"]];mesh=tuple(row["mesh"])
    direct.need(len(refs)==len(set(refs))==3 and row["material_slot"]==0,"multi_draw_inputs_schema")
    cache={}
    def file(n):
        if n not in cache:cache[n]=UnityPy.load(str(paths[n])).file
        return cache[n]
    def obj(k,typ):
        v,why=closure.typed_key(file,paths,k,typ);direct.need(why=="typed","multi_draw_inputs_schema");return v
    out["phase"]="multi_draw_exact_mesh_payload"
    tree=obj(mesh,"Mesh").read_typetree();v=tree["m_VertexData"];channels=v["m_Channels"];count=v["m_VertexCount"]
    # The previous official run already authenticated the exact complete
    # vertex provider. Re-read immutable serialized mesh metadata and index
    # extent, match the pinned channel schema, without re-downloading that
    # 545736336-byte provider. Do not claim fresh vertex byte validation.
    indices=geo.source_byte_array(tree["m_IndexBuffer"])
    name,off,size=geo.source_stream_descriptor(tree["m_StreamData"])
    ranges=[tuple(x[k] for k in ("firstByte","indexCount","topology","baseVertex","firstVertex","vertexCount")) for x in tree["m_SubMeshes"]]
    mesh_prior=previous["multi_draw_input_mesh"]
    direct.need(count==mesh_prior["vertices"]==26310 and len(ranges)==3 and [r[1]//3 for r in ranges]==mesh_prior["triangles_by_ordered_slot"]==[2078,32160,1344]
        and len(indices)==mesh_prior["index_bytes"] and size==mesh_prior["vertex_bytes"] and mesh_prior["source_stream_payload"] is True,"multi_draw_inputs_mesh")
    ix=direct.index_observation(count,tree["m_IndexFormat"],indices,ranges)
    direct.need(ix["out_of_vertex_range_indices"]==ix["repeated_index_triangles"]==0 and records["Raft_Data/"+name][1]==mesh_prior["source_stream"]["stream_provider_bytes_authenticated"] and 0<=off<=off+size<=records["Raft_Data/"+name][1],"multi_draw_inputs_mesh")
    observed_channels=channel_rows(channels)
    direct.need([{k:v for k,v in c.items() if k!="offset"} for c in observed_channels]==previous["multi_draw_input_mesh_channels"],"multi_vertex_contract_schema")
    out.update(multi_vertex_contract_prior_payload_receipt=47457236082,multi_vertex_contract_prior_payload_authenticated=True,
        multi_vertex_contract_fresh_vertex_payload_acquired=False,multi_vertex_contract_mesh_channels=observed_channels,
        multi_vertex_contract_index_extent_exact=True,multi_vertex_contract_stride=size//count)
    out["phase"]="multi_draw_material_saved_inputs"
    matrows=[];shaderkeys=[]
    for k in refs[1:]:
        t=obj(k,"Material").read_typetree();ext=[x.path for x in file(k[0]).externals]
        shaderkeys.append(resolve_pointer(k[0],ext,t["m_Shader"]))
        m=source_row(t,k[0],ext,normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
        for x in m["slots"]:
            if x["target"] is not None:obj(x["target"],"Texture2D")
        matrows.append(m)
    direct.need(shaderkeys[0]==shaderkeys[1] and shaderkeys[0]!=shader and shaderkeys[0] is not None,"multi_draw_inputs_schema")
    out["multi_draw_input_materials"]=[dict(material_slot=i+1,saved_texture_slots=len(m["slots"]),nonnull_slots=sum(x["target"] is not None for x in m["slots"]),null_slots=sum(x["target"] is None for x in m["slots"]),saved_numeric_counts={k:len(m[k]) for k in ("colors","floats","ints")},saved_keyword_count=len(m["keywords"])) for i,m in enumerate(matrows)]
    st=obj(shaderkeys[0],"Shader").read_typetree();parsed=st["m_ParsedForm"];tables=[program_records(x) for platform,x in decoded_platforms(st) if platform==4]
    direct.need(len(tables)==1,"multi_draw_inputs_schema");table=tables[0]
    src,routes=programs.gather(parsed,table,{},variants=stage_variants,permutation=variant_key,linker=linked_program)
    passkeys=[sorted(r[2],key=repr) for r in routes]
    selected,observed=prior.select_all(parsed["m_KeywordNames"],[m["keywords"] for m in matrows],passkeys)
    tasks=[(pi,v[k],f[k]) for pi,(v,f,ps,ov,of) in enumerate(routes) for k in sorted(ps,key=repr)]
    props=parsed["m_PropInfo"]["m_Props"];dt={x["m_Name"] for x in props if x["m_Type"]==4};dn={x["m_Name"] for x in props if x["m_Type"]!=4}
    direct.need(len(dt|dn)==27 and len(selected)==215,"multi_draw_inputs_schema")
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];decoded={};observations=[];contracts=[]
    out["phase"]="multi_draw_projected_stage_input_coverage"
    for pi,mi,j in selected:
        pp,vv,ff=tasks[j];direct.need(pi==pp,"multi_draw_inputs_schema")
        q=classify_pair(vv,ff,passes[pi],table,decoded,src,channels,matrows[mi],(dt,dn))
        observations.append((pi,mi,q))
        from scripts.t3_original_921_dxbc_semantic_join import read_original_dxbc_signatures
        contracts.append((pi,mi,signature_rows(read_original_dxbc_signatures(src[vv["ident"]])["input"],channels)))
    def tally(group):
        result={k:Counter() for k in ("vertex","textures","numeric")}
        for q in group:
            for k in result:result[k].update(q[k])
        return dict(pairs=len(group),**{k:dict(sorted(c.items())) for k,c in result.items()},struct_declarations=sum(q["struct_declarations"] for q in group))
    measured=aggregate(contracts)
    direct.need(measured["totals"]["pairs"]==215 and measured["totals"]["missing_channel_records"]==previous["multi_draw_inputs_totals"]["vertex"]["missing_channel_records"] and measured["totals"]["component_fill_required_records"]==previous["multi_draw_inputs_totals"]["vertex"]["component_fill_required_records"],"multi_vertex_contract_schema")
    out.update(multi_vertex_contract=measured,multi_vertex_contract_measurement_complete=True,multi_vertex_contract_runtime_default_verified=False,multi_vertex_contract_repair_authorized=False)
    out.update(multi_draw_inputs_measurement_complete=len(observations)==215,multi_draw_inputs_projection_counts=observed,
        multi_draw_inputs_totals=tally([q for _,_,q in observations]),
        multi_draw_inputs_by_pass_material=[[tally([q for p,m,q in observations if (p,m)==(pi,mi)]) for mi in range(2)] for pi in range(7)],
        multi_draw_inputs_parameter_blobs_decoded=len(decoded),multi_draw_inputs_metadata_only=True,
        multi_draw_inputs_vertex_fetch_verified=False,multi_draw_inputs_runtime_upload_verified=False,multi_draw_inputs_engine_route_selected=False,multi_draw_inputs_production_authorized=False,multi_renderer_draw_verified=False)
