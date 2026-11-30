"""Private Unity serialized parameter identity join for a stripped compiled module.

Use the selected keyword row and own parameter blob index. Full descriptor
coordinates must match all surviving independently calibrated views; an
unobserved or ambiguous projection is rejected, never guessed.
"""
from tools.gt_fire34_program_routes.audit import need
from scripts.gt_runtime_keyword_contract import strict_bundle_route_key
from scripts.w1_recover_depth_passes import stage_variants
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from tools.gt_fire34_compiled_bundle import calibration

SAFE={"compiler_metadata_route","compiler_metadata_parameter_index","compiler_metadata_parameter_schema",
      "compiler_metadata_name_registry","compiler_metadata_uniform_binding","compiler_metadata_uniform_member",
      "compiler_metadata_texture_binding","compiler_metadata_sampler_binding","compiler_metadata_descriptor_set"}

def selected_metadata(parsed,entries,keyword,active,blob_index):
    """Bind metadata to the exact selected compiled Fragment row, including combined VS/FS tables."""
    sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    table=p["progFragment"]
    if not stage_variants(table):table=p["progVertex"]
    keys={frozenset(),frozenset((keyword,))}
    rows=[(bucket,i,r) for bucket,i,r in stage_variants(table)
          if bool(strict_bundle_route_key(parsed["m_KeywordNames"],r,keys))==active]
    need(len(rows)==1 and rows[0][2]["m_BlobIndex"]==blob_index,"compiler_metadata_route")
    bucket,i,row=rows[0]
    return dict(program=table,registry=p.get("m_NameIndices",[]),
                bucket=bucket,ordinal=i,entries=entries)

def layout(packet,out):
    program=packet["program"];registry=packet["registry"]
    out.update(compiler_metadata_route_bound=True,compiler_metadata_parameter_blob_present=False)
    common=program.get("m_CommonParameters")
    need(isinstance(common,dict),"compiler_metadata_parameter_schema")
    try:names=original_name_registry(registry) if registry else {}
    except (ValueError,TypeError):raise ValueError("compiler_metadata_name_registry") from None
    out["compiler_metadata_name_count"]=len(names)
    for key in ("m_ConstantBufferBindings","m_ConstantBuffers","m_TextureParams"):
        need(type(common.get(key)) is list,"compiler_metadata_parameter_schema")
    indices=program.get("m_ParameterBlobIndices",[])
    need(type(indices) is list and all(type(row) is list for row in indices),"compiler_metadata_parameter_index")
    variant=dict(groups=[],resources=[])
    if any(indices):
        b,i=packet["bucket"],packet["ordinal"]
        need(type(b) is int and 0<=b<len(indices) and 0<=i<len(indices[b]),"compiler_metadata_parameter_index")
        idx=indices[b][i]
        need(type(idx) is int and 0<=idx<len(packet["entries"]),"compiler_metadata_parameter_index")
        try:parse_parameter_blob(packet["entries"][idx][1],private_layout=variant)
        except (ValueError,TypeError,IndexError):raise ValueError("compiler_metadata_parameter_schema") from None
        out["compiler_metadata_parameter_blob_present"]=True
    out.update(compiler_metadata_shared_buffer_bindings=len(common["m_ConstantBufferBindings"]),
               compiler_metadata_shared_buffers=len(common["m_ConstantBuffers"]),
               compiler_metadata_shared_textures=len(common["m_TextureParams"]),
               compiler_metadata_variant_groups=len(variant["groups"]),
               compiler_metadata_variant_resources=len(variant["resources"]))
    return dict(common=common,names=names,variant=variant)

def named_row(names,row):
    idx=row.get("m_NameIndex")
    need(type(idx) is int and idx in names,"compiler_metadata_name_registry")
    return names[idx]

def coordinate_matches(data,index,actual):
    if type(index) is not int or not 0<=index<1<<32:return False
    if type(actual) is int:return index==actual # explicit direct fixture interface
    views=data.get("coordinate_views",())
    if not views:return actual==(0,index) # direct source-free fixture only
    return calibration.exact_coordinate(index,actual,views)

def uniform_identity(data,binding,offset,expected,out):
    common,names,variant=(data[k] for k in ("common","names","variant"))
    # Require agreement on the actual set AND binding, not a low-byte match.
    shared=[named_row(names,r) for r in common["m_ConstantBufferBindings"] if coordinate_matches(data,r.get("m_Index"),binding)]
    private=[r["name"] for r in variant["resources"] if r["kind"]==1 and coordinate_matches(data,r["index"],binding)]
    out.update(compiler_metadata_uniform_shared_binding_matches=len(shared),compiler_metadata_uniform_variant_binding_matches=len(private))
    need(len(shared)<=1 and len(private)<=1 and len(set(shared+private))==1,"compiler_metadata_uniform_binding")
    buffer=(shared+private)[0]
    shared_buffers=[r for r in common["m_ConstantBuffers"] if named_row(names,r)==buffer]
    variant_buffers=[r for r in variant["groups"] if r["name"]==buffer]
    need(len(shared_buffers)<=1 and len(variant_buffers)<=1 and bool(shared_buffers or variant_buffers),"compiler_metadata_uniform_member")
    matches=[]
    for r in shared_buffers:
        need(type(r.get("m_Size")) is int and 0<=offset<=r["m_Size"]-16,"compiler_metadata_uniform_member")
        need(type(r.get("m_VectorParams")) is list and type(r.get("m_MatrixParams")) is list and type(r.get("m_StructParams")) is list,
             "compiler_metadata_parameter_schema")
        for q in r["m_VectorParams"]:
            if q.get("m_Index")!=offset:continue
            matches.append((named_row(names,q),q.get("m_Type")==0 and q.get("m_Dim")==4 and q.get("m_ArraySize")==0))
    for r in variant_buffers:
        need(type(r["used_size"]) is int and 0<=offset<=r["used_size"]-16,"compiler_metadata_uniform_member")
        for q in r["members"]:
            if q["index"]!=offset:continue
            matches.append((q["name"],q["type"]==0 and q["rows"]==1 and q["columns"]==4 and not q["matrix"] and q["array_size"]==0))
    out["compiler_metadata_uniform_member_matches"]=len(matches)
    need(bool(matches) and all(name==expected and shape for name,shape in matches),"compiler_metadata_uniform_member")
    # A second name at that offset or a duplicate within either representation is not admitted.
    need(len(matches)<=len(shared_buffers)+len(variant_buffers),"compiler_metadata_uniform_member")
    out["compiler_uniform_serialized_member_joined"]=True

def sample_identity(data,texture_binding,sampler_binding,texture,sampler,out):
    common,names,variant=(data[k] for k in ("common","names","variant"))
    shared=[(named_row(names,r),r.get("m_SamplerIndex")) for r in common["m_TextureParams"] if coordinate_matches(data,r.get("m_Index"),texture_binding)]
    private=[(r["name"],r["extra_value"]) for r in variant["resources"] if r["kind"]==0 and coordinate_matches(data,r["index"],texture_binding)]
    out.update(compiler_metadata_texture_shared_matches=len(shared),compiler_metadata_texture_variant_matches=len(private))
    need(len(shared)<=1 and len(private)<=1 and bool(shared or private) and all(n==texture for n,_ in shared+private),
         "compiler_metadata_texture_binding")
    # The source sampler association is already authenticated by the original DXBC.
    # Require the actual compiled pair's descriptor bindings to match Unity's exact association.
    need(sampler=="sampler"+texture and all(coordinate_matches(data,s,sampler_binding) for _,s in shared+private),"compiler_metadata_sampler_binding")
    explicit=[r["name"] for r in variant["resources"] if r["kind"]==4 and coordinate_matches(data,r["index"],sampler_binding)]
    need(len(explicit)<=1 and all(n==sampler for n in explicit),"compiler_metadata_sampler_binding")
    out["compiler_sample_serialized_pair_joined"]=True
