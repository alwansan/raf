"""Private numerical join of actual serialized Unity fragment to authenticated DXBC.
Only debug/source-name and exact semantic joins, never location/width guesses.
The comparison replaces authenticated external inputs with synthetic matched values;
does not establish Unity editor-bound code or actual texture sampling.
"""
import json,math,re
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_alpha_numeric import audit as n
from tools.gt_fire34_dynamic_numeric import audit as dyn
from scripts.gt_original_921_cb_layout import bind_constant_buffers
from tools.gt_fire34_compiled_bundle import parameter_join
need=n.need
STATUS="OBSERVED_FIRE34_UNITY_SERIALIZED_VULKAN_NUMERIC"
SAFE={"compiler_census_drift","compiler_input_identity","compiler_input_population","compiler_input_type",
      "compiler_uniform_identity","compiler_uniform_layout","compiler_sample_identity","compiler_entry",
      "compiler_numeric_reference","compiler_numeric_population","compiler_direct_control","compiler_coverage",
      "source_color_vector","source_register_join","fragment_input_join","fragment_input_population",
      "fragment_input_type","fragment_input_name","unexpected_fragment_input","uniform_register_shape",
      "uniform_descriptor_set","static_access_type","static_access_pointer","static_layout_decoration",
      "static_access_index","static_layout_stride","external_population","sample_instruction_population",
      "unsupported_external_operation","residual_external_resource","residual_uniform_contract",
      "residual_runtime_load_population","specialization_population","specialization_assemble",
      "specialization_validate","specialization_optimize","software_vulkan_execution","raster_receipt",
      "residual_output_shape","private_tool_failed","disassemble"}

def prepare_reference(a,m,shader,slot,material):
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    tables=[n.records(s) for platform,s in n.decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"compiler_numeric_reference")
    groups,common,uv,uf=n.pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"compiler_numeric_reference")
    keyword,routes=n.switch_contract(parsed,groups,common)
    active=keyword in n.link.saved_keywords(material)
    need(active==m["active"] and n.link.saved_keywords(material)<={keyword},"compiler_numeric_reference")
    bucket,index,meta=groups[1][routes[active]];dx,_=n.linked_program(meta,tables[0],0)
    names=n.original_name_registry(p["m_NameIndices"])
    layout=n.variant_parameter_layout(p["progFragment"],tables[0],bucket,index)
    tx,sm=n.original_names_and_registers(p["progFragment"],p["m_NameIndices"],layout["resources"])
    samples=n.sample_operand_pairs(dx)
    need(len(samples)==1 and n.classify_samples(samples,tx,sm,slot)==1 and n.verify_sample_bindings(dx,tx,sm)==1,"compiler_numeric_reference")
    t,s,_=samples[0]
    with TemporaryDirectory(prefix="gt-fire34-reference-",dir=a.source_private) as folder:
        root=Path(folder)
        tr=n.translate(dx,0,root)
        need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"compiler_numeric_reference")
        raw=(root/"private.hlsl").read_text()
        fields=n.fields(raw);sig=n.input_signature(dx);ref=n.read_reflection(root/"original.spv")
        expected={};interfaces=[]
        for row in sig:
            if not row["used"]:continue
            need(not row["system"] and row["semantic"] in ("COLOR","TEXCOORD"),"compiler_numeric_reference")
            j=n.link.reflected(row,sig,ref,"inputs",fields,"v")
            need(j is not None and j["type"]=="float","compiler_numeric_reference")
            reg=row["register"];expected[reg]=dict(category=row["semantic"],width=j["width"])
            interfaces.append(dict(register=reg,category=row["semantic"],width=j["width"],field=j["field"],
                                   generated_semantic=j["generated"][0]+str(j["generated"][1])))
        need(len(expected)==2 and {x["category"] for x in expected.values()}=={"COLOR","TEXCOORD"},"compiler_numeric_reference")
        asm=n.command(["spirv-dis","--raw-id",root/"original.spv"],"disassemble").decode()
        _,_,_,counts,offset,binding=dyn.external_rows(asm,expected)
        need(counts["uniform"]==1,"compiler_numeric_reference")
        buffers=bind_constant_buffers(raw,p["progFragment"]["m_CommonParameters"],names,layout)
        color=dyn.saved_color(raw,buffers,binding,offset,material,parsed)
        lanes=m["lanes"]
        need(len(lanes)==4 and all(x["kind"]=="saved_color" and x["index"]==x["component"]==i
                 and n.struct.pack("<f",x["expected"])==n.struct.pack("<f",color[i]) for i,x in enumerate(lanes))
             and len({x["name"] for x in lanes})==1,"compiler_numeric_reference")
        return dict(runId=a.run_id,active=active,keyword=keyword,asm=asm,interfaces=interfaces,
                    uniform=lanes[0]["name"],offset=offset,color=color,texture=tx[t],sampler=sm[s])

def expected_inputs(ref):
    return {x["register"]:dict(category=x["category"],width=x["width"]) for x in ref["interfaces"]}

def input_aliases(field,semantic):
    # These are explicit compiler symbol forms, not any numerical location mapping.
    return {field,"stage_input."+field,"stage_input_"+field,semantic,"in_"+semantic,
            "in.var."+semantic,"vs_"+semantic,"in."+semantic,"stage_input."+semantic}

def join_inputs(asm,ref,out):
    defs,rows,names,loc,components,builtins=n.parse(asm)
    expected=expected_inputs(ref)
    variables=[(x,a) for x,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2 and a[1]=="Input"]
    out.update(compiler_input_variables=len(variables),compiler_named_input_variables=sum(x in names for x,_ in variables),
               compiler_input_identity_rows=0)
    found={};renames={}
    for x,a in variables:
        need(x not in builtins and x not in components and x in loc,"compiler_input_type")
        sem=[v[2] for _,op,v in rows if op in ("OpDecorateString","OpDecorateStringGOOGLE")
             and len(v)==3 and v[0]==x and v[1] in ("UserSemantic","HlslSemanticGOOGLE")]
        need(len(sem)<=1,"compiler_input_identity")
        symbol=names.get(x)
        matches=[]
        for j in ref["interfaces"]:
            aliases=input_aliases(j["field"],j["generated_semantic"])
            if (symbol in aliases or (sem and sem[0]==j["generated_semantic"])) and (not sem or sem[0]==j["generated_semantic"]):
                matches.append(j)
        need(len(matches)==1,"compiler_input_identity")
        j=matches[0];reg=j["register"];need(reg not in found,"compiler_input_identity")
        typ,ptr=defs[a[0]];need(typ=="OpTypePointer" and ptr[0]=="Input","compiler_input_type")
        _,width,kind=n.type_info(defs,ptr[1])
        need(kind=="float" and width==j["width"],"compiler_input_type")
        found[reg]=x;renames[x]=j["field"];out["compiler_input_identity_rows"]+=1
    need(set(found)==set(expected) and len(variables)==len(expected),"compiler_input_population")
    return defs,rows,names,renames

def join_uniform(defs,rows,names,ref,out,metadata=None):
    loads=[]
    for _,op,a in rows:
        if op!="OpLoad":continue
        root,storage=n.ptr_root(defs,a[1])
        if storage=="Uniform":loads.append((root,a))
    out.update(compiler_uniform_loads=len(loads),compiler_uniform_named_member_rows=0)
    need(len(loads)==1,"compiler_uniform_layout")
    root,a=loads[0];typ,offset=dyn.access(defs,rows,a[1],root)
    _,width,kind=n.type_info(defs,typ)
    need(typ==a[0] and kind=="float" and width==4 and offset%16==0,"compiler_uniform_layout")
    # Require the actual accessed member of the reflected struct to have the source name.
    op,path=defs[a[1]];need(op in ("OpAccessChain","OpInBoundsAccessChain") and path[1]==root and len(path)==3,"compiler_uniform_layout")
    idx=dyn.integer(defs,path[2]);op,var=defs[root];pt,pointer=defs[var[0]]
    need(op=="OpVariable" and pt=="OpTypePointer" and pointer[0]=="Uniform","compiler_uniform_layout")
    st=pointer[1];op,members=defs[st]
    need(op=="OpTypeStruct" and idx<len(members) and members[idx]==typ and dyn.decoration(rows,st,"Offset",idx)==offset,"compiler_uniform_layout")
    member_names=[v[2] for _,op,v in rows if op=="OpMemberName" and len(v)==3 and v[0]==st and v[1]==str(idx)]
    out["compiler_uniform_named_member_rows"]=len(member_names)
    set_id=dyn.decoration(rows,root,"DescriptorSet");binding=dyn.decoration(rows,root,"Binding")
    need(type(set_id) is int and set_id>=0,"uniform_descriptor_set")
    if metadata is None:need(set_id==0,"uniform_descriptor_set")
    if member_names:
        need(member_names==[ref["uniform"]],"compiler_uniform_identity")
        out["compiler_uniform_debug_member_joined"]=True
    else:
        need(metadata is not None,"compiler_uniform_identity")
        parameter_join.uniform_identity(metadata(),(set_id,binding),offset,ref["uniform"],out)
    return offset

def join_sample(defs,rows,names,ref,out,metadata=None):
    samples=[(op,a) for _,op,a in rows if op.startswith("OpImageSample") or op.startswith("OpImageSparseSample")]
    out.update(compiler_sample_operations=len(samples),compiler_sample_identity_rows=0)
    need(len(samples)==1 and samples[0][0] in n.SAMPLES,"compiler_sample_identity")
    op,args=defs[samples[0][1][1]]
    need(op=="OpSampledImage" and len(args)==3,"compiler_sample_identity")
    roots=[];missing=False
    for ident,want in zip(args[1:],(ref["texture"],ref["sampler"])):
        op,load=defs[ident];need(op=="OpLoad","compiler_sample_identity")
        root,storage=n.ptr_root(defs,load[1]);need(storage=="UniformConstant","compiler_sample_identity")
        symbol=names.get(root)
        if symbol is None:missing=True
        else:need(symbol==want,"compiler_sample_identity");out["compiler_sample_identity_rows"]+=1
        roots.append(root)
    if missing:
        need(metadata is not None,"compiler_sample_identity")
        bindings=[(dyn.decoration(rows,x,"DescriptorSet"),dyn.decoration(rows,x,"Binding")) for x in roots]
        need(len(set(bindings))==2,"compiler_sample_identity")
        parameter_join.sample_identity(metadata(),*bindings,ref["texture"],ref["sampler"],out)
        out["compiler_sample_identity_rows"]=2

def normalize_names(asm,rows,names,renames):
    # Diagnostic debug-name aliases are emitted only after an exact private source join.
    # No arithmetic, memory address, resource binding or interface location is changed.
    entries=[a for _,op,a in rows if op=="OpEntryPoint"]
    need(len(entries)==1 and entries[0][0]=="Fragment","compiler_entry")
    lines=[];added=set();inserted=False
    for line in asm.splitlines():
        q=re.match(r'^\s*OpName\s+(%\d+)\s+"[^"]*"\s*$',line)
        if q and q[1] in renames:
            lines.append("OpName "+q[1]+" "+json.dumps(renames[q[1]]));added.add(q[1]);continue
        if not inserted and re.match(r'^\s*Op(?:ModuleProcessed|Decorate\w*|MemberDecorate\w*)\b',line):
            for x in renames:
                if x not in names:lines.append("OpName "+x+" "+json.dumps(renames[x]));added.add(x)
            inserted=True
        if re.match(r'^\s*OpEntryPoint\s+Fragment\s+%\d+\s+"[^"]+"',line):
            line=re.sub(r'(^\s*OpEntryPoint\s+Fragment\s+%\d+\s+)"[^"]+"',r'\1"main"',line,count=1)
        lines.append(line)
    need(added==set(renames),"compiler_input_identity")
    return "\n".join(lines)+"\n"

def join_actual(asm,ref,out,private_metadata=None,views=()):
    defs,rows,names,renames=join_inputs(asm,ref,out)
    cache=[]
    def metadata():
        need(private_metadata is not None,"compiler_metadata_route")
        if not cache:
            data=parameter_join.layout(private_metadata,out);data["coordinate_views"]=views;cache.append(data)
        return cache[0]
    offset=join_uniform(defs,rows,names,ref,out,metadata)
    join_sample(defs,rows,names,ref,out,metadata)
    uniform_roots={n.ptr_root(defs,a[1])[0] for _,op,a in rows if op=="OpLoad" and n.ptr_root(defs,a[1])[1]=="Uniform"}
    need(len(uniform_roots)==1,"compiler_uniform_layout")
    uniform_set=dyn.decoration(rows,next(iter(uniform_roots)),"DescriptorSet")
    normalized=normalize_names(asm,rows,names,renames)
    _,_,_,counts,actual,_=dyn.external_rows(normalized,expected_inputs(ref),offset,uniform_set=uniform_set)
    need(actual==offset and counts["uniform"]==counts["sample"]==1,"compiler_numeric_reference")
    return normalized,offset,uniform_set

def compare_numeric(a,ref,results,census,out,*,views=()):
    need(census["canonical_aba_all_routes_and_stages"] and census["vertex_canonical_parity_all_arms"]
         and census["alternate_fragment_canonical_parity"] and census["saved_reemit_fragment_canonical_equal"],"compiler_census_drift")
    need(ref["runId"]==a.run_id and type(ref["active"]) is bool and len(ref["color"])==4
         and all(math.isfinite(x) for x in ref["color"]),"compiler_numeric_reference")
    key=(ref["active"],4);selected=results["fixed_corrected"][key]
    unity,offset,uniform_set=join_actual(selected["asm"],ref,out,selected.get("private_metadata"),views)
    out.update(compiler_source_binding_joined=True,phase="controlled_serialized_program_numeric")
    expected=expected_inputs(ref);rows=[]
    with TemporaryDirectory(prefix="gt-fire34-private-bundle-numeric-",dir=a.private) as folder:
        root=Path(folder);vs=n.compile_glsl(n.VS,"vert",root,"compiler-numeric-vs")
        for pi,col in enumerate((ref["color"],(.25,.5,.75,.5))):
            for ai,alpha in enumerate(dyn.ALPHAS):
                values=dyn.profile(col,alpha)
                with TemporaryDirectory(prefix="case-",dir=root) as temp:
                    p=Path(temp);data=dyn.data_file(p/"uniform.bin",values)
                    dr,_,rd=dyn.binary(ref["asm"],expected,ref["offset"],values,True,p,"direct-runtime")
                    dl,_,_=dyn.binary(ref["asm"],expected,ref["offset"],values,False,p,"direct-literal")
                    ur,_,ru=dyn.binary(unity,expected,offset,values,True,p,"unity-runtime",uniform_set=uniform_set)
                    ul,_,_=dyn.binary(unity,expected,offset,values,False,p,"unity-literal",uniform_set=uniform_set)
                    q=dict(direct_runtime_vs_literal=dyn.raster(a.runner,vs,dr,dl,data),
                           direct_vs_unity_runtime=dyn.raster(a.runner,vs,dr,ur,data),
                           unity_runtime_vs_literal=dyn.raster(a.runner,vs,ur,ul,data))
                    rows.append(dict(profile=pi,alpha_index=ai,comparisons=q,residual_runtime_roles=dict(direct=rd,unity=ru)))
                    out.update(completed_numeric_scenarios=len(rows),completed_numeric_comparisons=3*len(rows))
    need(len(rows)==8,"compiler_numeric_population")
    coverage=rows[0]["comparisons"]["direct_runtime_vs_literal"]["coverage"]
    def equal(q):
        return q["alpha_different_pixels"]==0 and q["rgba_within_tolerance"] is True and q["dynamic_positive_alpha"]==q["comparison_positive_alpha"]
    need(coverage>0 and all(v["coverage"]==coverage for row in rows for v in row["comparisons"].values()),"compiler_coverage")
    need(all(equal(x["comparisons"]["direct_runtime_vs_literal"]) for x in rows)
         and all(x["comparisons"]["direct_runtime_vs_literal"]["dynamic_positive_alpha"]==(0 if x["alpha_index"]==0 else coverage) for x in rows),"compiler_direct_control")
    out.update(numeric_status=STATUS,numeric_coverage=coverage,completed_numeric_scenarios=8,completed_numeric_comparisons=24,
               direct_vs_unity_mismatch_scenarios=sum(not equal(x["comparisons"]["direct_vs_unity_runtime"]) for x in rows),
               unity_runtime_vs_literal_mismatch_scenarios=sum(not equal(x["comparisons"]["unity_runtime_vs_literal"]) for x in rows),
               numeric_scenarios=rows,synthetic_sample_and_interpolants=True,actual_editor_pipeline_not_verified=True)
