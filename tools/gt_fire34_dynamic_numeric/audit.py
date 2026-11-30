"""Controlled runtime-load vs literal fragment comparison on CPU Vulkan.

All source external loads are privately joined to their original register or
input components. Replace those loads and the exact single material sample
with either literal values or identical values fetched from a real authored
Vulkan UBO. Original arithmetic is retained; this is neither actual texture
sampling nor the Unity compiler nor original engine constant-buffer upload.
"""
import argparse,json,math,re,struct
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_alpha_numeric import audit as n
from scripts.gt_original_921_cb_layout import BLOCK,bind_constant_buffers,constant_buffer_lanes
from scripts.gt_resource_register_contract import mask_noncode

need=n.need
STATUS="OBSERVED_FIRE34_RUNTIME_LOAD_VS_LITERAL_NUMERIC"
PREFLIGHT="OBSERVED_FIRE34_RUNTIME_LOAD_SOURCEFREE_PREFLIGHT"
FALSE=dict(n.FALSE,original_constant_buffer_numeric_equivalence_verified=False,
           original_texture_sample_runtime_verified=False,unity_compiler_cause_verified=False)
ALPHAS=(0.,.25,.75,1.)
BINDING=4
# Diagnostic buffer layout: exact color register, sampled RGBA, COLOR, TEXCOORD.
ROLES=("uniform","sample","color","texcoord")

def integer(defs,x):
    op,a=defs[x]
    need(op=="OpConstant" and len(a)==2 and n.type_info(defs,a[0])[2] in ("uint","int"),"static_access_index")
    v=int(a[1],0);need(0<=v<=65536,"static_access_index")
    return v

def decoration(rows,x,name,member=None):
    op="OpDecorate" if member is None else "OpMemberDecorate"
    prefix=(x,name) if member is None else (x,str(member),name)
    a=[args[-1] for _,kind,args in rows if kind==op and args[:-1]==prefix]
    need(len(a)==1,"static_layout_decoration")
    return int(a[0],0)

def access(defs,rows,ptr,root):
    """Resolve a statically indexed typed pointer's exact byte offset."""
    path=[];x=ptr;seen=set()
    while x!=root:
        need(x not in seen and len(seen)<8,"static_access_pointer");seen.add(x)
        op,a=defs[x];need(op in ("OpAccessChain","OpInBoundsAccessChain") and len(a)>=3,"static_access_pointer")
        path=[integer(defs,j) for j in a[2:]]+path;x=a[1]
    op,a=defs[root];need(op=="OpVariable" and len(a)>=2,"static_access_pointer")
    typ,p=defs[a[0]];need(typ=="OpTypePointer" and p[0]==a[1],"static_access_pointer")
    current=p[1];offset=0
    for index in path:
        op,a=defs[current]
        if op=="OpTypeStruct":
            need(index<len(a),"static_access_index")
            offset+=decoration(rows,current,"Offset",index);current=a[index]
        elif op=="OpTypeArray":
            need(index<integer(defs,a[1]),"static_access_index")
            stride=decoration(rows,current,"ArrayStride")
            need(stride==16,"static_layout_stride")
            offset+=index*stride;current=a[0]
        elif op=="OpTypeVector":
            need(index<int(a[1]),"static_access_index")
            need(n.type_info(defs,a[0])[2]=="float","static_access_type")
            offset+=4*index;current=a[0]
        else:raise ValueError("static_access_type")
    return current,offset

def external_rows(text,expected,register_offset=None,*,uniform_set=0):
    defs,rows,names,locations,components,builtins=n.parse(text)
    roots=n.input_roots(defs,names,locations,components,builtins,expected)
    entries=[a for _,op,a in rows if op=="OpEntryPoint"]
    need(len(entries)==1 and entries[0][0]=="Fragment" and entries[0][2]=="main","fragment_entry")
    samples=[(dst,op,a) for dst,op,a in rows if op.startswith("OpImageSample") or op.startswith("OpImageSparseSample")]
    need(len(samples)==1 and samples[0][1] in n.SAMPLES,"sample_instruction_population")
    need(not any(op in ("OpImageFetch","OpImageRead","OpImageGather","OpImageDrefGather","OpImageSparseFetch",
                        "OpImageSparseRead","OpImageSparseGather","OpImageWrite","OpCopyMemory","OpCopyMemorySized")
                 for _,op,_ in rows),"unsupported_external_operation")
    result={};uniforms=set();seen_inputs=set();seen_lanes=set();counts=Counter()
    for dst,op,a in rows:
        if dst is None:continue
        if op in n.SAMPLES:
            typ=a[0];scalar,width,kind=n.type_info(defs,typ)
            need(width==4 and kind=="float","sample_result_type")
            result[dst]=(typ,scalar,width,1,0);counts["sample"]+=1
        elif op=="OpLoad":
            root,storage=n.ptr_root(defs,a[1])
            if storage not in ("Input","Uniform"):continue
            typ=a[0];scalar,width,kind=n.type_info(defs,typ)
            current,offset=access(defs,rows,a[1],root)
            need(current==typ and kind=="float" and offset%4==0,"static_access_type")
            if storage=="Uniform":
                need(type(uniform_set) is int and uniform_set>=0 and decoration(rows,root,"DescriptorSet")==uniform_set,"uniform_descriptor_set")
                uniforms.add(root)
                if register_offset is None:
                    need(width==4 and offset%16==0,"uniform_register_shape")
                    register_offset=offset
                lane=(offset-register_offset)//4
                need(0<=lane and lane+width<=4 and offset>=register_offset,"uniform_register_shape")
                role=0;seen_lanes.update(range(lane,lane+width))
            else:
                need(root in roots,"fragment_input_join")
                role={"COLOR":2,"TEXCOORD":3}[roots[root]]
                lane=offset//4;seen_inputs.add(root)
                need(0<=lane and lane+width<=4,"fragment_input_type")
            result[dst]=(typ,scalar,width,role,lane);counts[ROLES[role]]+=1
    need(len(uniforms)==1 and seen_lanes==set(range(4)) and seen_inputs==set(roots)
         and counts["sample"]==1 and register_offset is not None,"external_population")
    binding=decoration(rows,next(iter(uniforms)),"Binding")
    return defs,rows,result,dict(counts),register_offset,binding

def specialize(text,expected,offset,values,dynamic,*,uniform_set=0):
    defs,rows,loads,counts,actual_offset,_=external_rows(text,expected,offset,uniform_set=uniform_set)
    need(actual_offset==offset and len(values)==4 and all(len(v)==4 and all(math.isfinite(x) for x in v) for v in values),"profile_shape")
    sample,=[v for v in loads.values() if v[3]==1]
    vec,scalar,width,_,_=sample
    need(all(v[1]==scalar for v in loads.values()),"static_access_type")
    declared=[];annotations=[];replace={};used=set()
    prefix="%gt_runtime_"
    def add(name,expression):
        ident=prefix+name;declared.append(ident+" = "+expression);return ident
    def find_type(op,args):
        ids=[i for i,(k,a) in defs.items() if k==op and a==tuple(args)]
        need(len(ids)<=1,"duplicate_spirv_type")
        return ids[0] if ids else None
    if dynamic:
        uint=find_type("OpTypeInt",("32","0")) or add("uint","OpTypeInt 32 0")
        indices=[add("index"+str(i),"OpConstant "+uint+" "+str(i)) for i in range(4)]
        size=add("size","OpConstant "+uint+" 4")
        array=add("array","OpTypeArray "+vec+" "+size)
        block=add("block","OpTypeStruct "+array)
        bp=add("block_ptr","OpTypePointer Uniform "+block)
        vp=find_type("OpTypePointer",("Uniform",vec)) or add("vec_ptr","OpTypePointer Uniform "+vec)
        var=add("data","OpVariable "+bp+" Uniform")
        annotations=["OpDecorate "+array+" ArrayStride 16","OpDecorate "+block+" Block",
                     "OpMemberDecorate "+block+" 0 Offset 0","OpDecorate "+var+" DescriptorSet 0",
                     "OpDecorate "+var+" Binding 4"]
    cache={}
    def const(v):
        key=struct.pack("<f",v)
        if key not in cache:cache[key]=add("constant"+str(len(cache)),"OpConstant "+scalar+" "+repr(float(struct.unpack("<f",key)[0])))
        return cache[key]
    for i,(dst,(typ,_,w,role,lane)) in enumerate(loads.items()):
        if dynamic:
            ptr=prefix+"ptr"+str(i);val=prefix+"val"+str(i)
            ops=[ptr+" = OpAccessChain "+vp+" "+var+" "+indices[0]+" "+indices[role],
                 val+" = OpLoad "+vec+" "+ptr]
            if w==4 and lane==0:ops.append(dst+" = OpCopyObject "+typ+" "+val)
            elif w==1:ops.append(dst+" = OpCompositeExtract "+typ+" "+val+" "+str(lane))
            else:ops.append(dst+" = OpVectorShuffle "+typ+" "+val+" "+val+" "+" ".join(str(k) for k in range(lane,lane+w)))
            replace[dst]="\n".join(ops)
        else:
            members=[const(v) for v in values[role][lane:lane+w]]
            value=members[0] if w==1 else add("literal"+str(i),"OpConstantComposite "+typ+" "+" ".join(members))
            replace[dst]=dst+" = OpCopyObject "+typ+" "+value
    out=[];ann=False;dec=False
    for line in text.splitlines():
        m=re.match(r"\s*(%[0-9]+)\s*=\s*(Op[A-Za-z0-9]+)\b",line)
        if m and m[2].startswith("OpType") and not ann:
            out.extend(annotations);ann=True
        if m and m[2]=="OpFunction" and not dec:
            out.extend(declared);dec=True
        if m and m[1] in replace:out.append(replace[m[1]]);used.add(m[1])
        else:out.append(line)
    need(ann and dec and used==set(replace),"specialization_population")
    return "\n".join(out)+"\n",counts

def residual(spv,dynamic):
    refl=n.read_reflection(spv)
    need(not any(refl.get(k) for k in ("ssbos","separate_images","separate_samplers","textures","images","push_constants",
                                     "subpass_inputs","acceleration_structures","inputs")),"residual_external_resource")
    outputs=refl.get("outputs",[])
    need(len(outputs)==1 and outputs[0].get("location")==0 and outputs[0].get("type")=="vec4","residual_output_shape")
    ubos=refl.get("ubos",[])
    need(len(ubos)==int(dynamic) and (not dynamic or
         (ubos[0].get("set")==0 and ubos[0].get("binding")==BINDING and ubos[0].get("block_size")==64)),
         "residual_uniform_contract")
    defs,rows,_,loc,_,builtins=n.parse(n.command(["spirv-dis","--raw-id",spv],"disassemble").decode())
    ext=[(x,a[1]) for x,(op,a) in defs.items() if op=="OpVariable" and a[1] not in ("Private","Function")]
    outputs=[x for x,storage in ext if storage=="Output"]
    need(len(outputs)==1 and loc.get(outputs[0])==0 and outputs[0] not in builtins
         and len(ext)==1+int(dynamic),"residual_external_resource")
    need(not any(op.startswith("OpImage") for _,op,_ in rows),"residual_external_resource")
    if dynamic:
        root,=[x for x,storage in ext if storage=="Uniform"]
        need(decoration(rows,root,"Binding")==BINDING and decoration(rows,root,"DescriptorSet")==0,"residual_uniform_contract")
        roles=set()
        for _,op,a in rows:
            if op!="OpLoad":continue
            q,storage=n.ptr_root(defs,a[1])
            if storage=="Uniform":
                need(q==root,"residual_uniform_contract")
                _,offset=access(defs,rows,a[1],root);roles.add(offset//16)
        need({0,1}<=roles and roles<={0,1,2,3},"residual_runtime_load_population")
        return len(roles)
    return 0

def binary(text,expected,offset,values,dynamic,root,tag,*,uniform_set=0):
    patched,counts=specialize(text,expected,offset,values,dynamic,uniform_set=uniform_set)
    asm=root/(tag+".spvasm");first=root/(tag+"-raw.spv");final=root/(tag+".spv")
    asm.write_text(patched)
    n.command(["spirv-as","--target-env","vulkan1.1",asm,"-o",first],"specialization_assemble")
    n.command(["spirv-val","--target-env","vulkan1.1",first],"specialization_validate")
    n.command(["spirv-opt","--target-env=vulkan1.1","--eliminate-dead-code-aggressive","--eliminate-dead-variables",
               "--eliminate-dead-const","--remove-unused-interface-variables","--eliminate-dead-code-aggressive",
               first,"-o",final],"specialization_optimize")
    n.command(["spirv-val","--target-env","vulkan1.1",final],"specialization_validate")
    return final,counts,residual(final,dynamic)

def data_file(path,values):
    raw=struct.pack("<16f",*(x for row in values for x in row))
    need(len(raw)==64 and not path.exists(),"profile_shape")
    path.write_bytes(raw);path.chmod(0o600)
    return path

def raster(runner,vs,a,b,data):
    output=n.command([runner,vs,a,vs,b,15,0,8,19,0,0,1,data],"software_vulkan_execution",timeout=60).decode()
    lines=[x for x in output.splitlines() if x.startswith("RAFT_W1_RASTER_DIFF ")]
    need(len(lines)==1,"raster_receipt");q=json.loads(lines[0].split(" ",1)[1])
    need(q["cpu_vulkan"] is True and q["synchronization_validation_enabled"] is True and
         q["android_or_unity_render"] is False and q["vulkan_validation_errors"]==0 and
         q["nonfinite_components"]==0 and q["coverage_mismatch_pixels"]==0 and
         q["changed_original_pixels"]==q["changed_rebuilt_pixels"]>0 and q["private_uniform_bytes_loaded"]==64,"raster_receipt")
    total=q["changed_original_pixels"]
    for k in ("original_positive_alpha_pixels","rebuilt_positive_alpha_pixels","alpha_different_pixels"):
        need(type(q[k]) is int and 0<=q[k]<=total,"raster_receipt")
    return dict(coverage=total,dynamic_positive_alpha=q["original_positive_alpha_pixels"],
                comparison_positive_alpha=q["rebuilt_positive_alpha_pixels"],
                alpha_different_pixels=q["alpha_different_pixels"],rgba_within_tolerance=q["within_tolerance"])

def profile(color,alpha,vertex_alpha=1.):
    return (tuple(color),(.25,.5,.75,alpha),(1.,1.,1.,vertex_alpha),(.25,.75,0.,0.))

def preflight(a,out):
    from tools.gt_fire34_alpha_numeric.preflight import FS,EXPECTED
    # The earlier authored shader had only one scalar uniform. Use a known
    # vec4 register and exercise all four lanes, including alpha.
    fs=FS.replace("float factor;","vec4 factor;").replace("s.rgb*c.rgb,s.a*c.a*u.factor","s.rgb*c.rgb*u.factor.rgb,s.a*c.a*u.factor.a")
    with TemporaryDirectory(prefix="gt-fire34-private-dynamic-numeric-",dir=a.out.parent) as tmp:
        root=Path(tmp);vs=n.compile_glsl(n.VS,"vert",root,"vertex")
        frag=n.compile_glsl(fs,"frag",root,"authored")
        text=n.command(["spirv-dis","--raw-id",frag],"disassemble").decode()
        values=profile((.5,.75,.25,.5),.5)
        alternate=profile((.5,.75,.25,0.),.5)
        zero_sample=profile((.5,.75,.25,.5),0.)
        d,c,roles=binary(text,EXPECTED,0,values,True,root,"dynamic")
        literal,lc,_=binary(text,EXPECTED,0,values,False,root,"literal")
        alt,_,_=binary(text,EXPECTED,0,alternate,False,root,"uniform-zero")
        sample,_,_=binary(text,EXPECTED,0,zero_sample,False,root,"sample-zero")
        data=data_file(root/"uniform.bin",values)
        equal=raster(a.runner,vs,d,literal,data)
        un=raster(a.runner,vs,d,alt,data);sa=raster(a.runner,vs,d,sample,data)
        need(c==lc and roles>=2 and equal["rgba_within_tolerance"] and
             equal["dynamic_positive_alpha"]==equal["comparison_positive_alpha"]==equal["coverage"],"preflight_equal")
        for q in (un,sa):
            need(q["coverage"]==equal["coverage"] and not q["rgba_within_tolerance"] and
                 q["dynamic_positive_alpha"]==q["alpha_different_pixels"]==q["coverage"] and
                 q["comparison_positive_alpha"]==0,"preflight_negative")
        zero_data=data_file(root/"zero.bin",alternate)
        zero=raster(a.runner,vs,d,alt,zero_data)
        need(zero["rgba_within_tolerance"] and zero["dynamic_positive_alpha"]==zero["comparison_positive_alpha"]==0,
             "preflight_runtime_buffer_mutation")
        out.update(status=PREFLIGHT,phase="complete",sourcefree=True,coverage=equal["coverage"],
                   authored_runtime_load_comparisons=4,runtime_buffer_mutation_verified=True,
                   sample_negative_detected=True,uniform_negative_detected=True,
                   dynamic_literal_parity=True,authenticated_load_counts=c,residual_runtime_roles=roles)

def saved_color(raw,buffers,descriptor,offset,material,parsed):
    need(offset%16==0,"uniform_register_shape")
    matches=[b for b in buffers if b["translated_binding"]==descriptor]
    need(len(matches)==1,"uniform_source_buffer");b=matches[0];reg=offset//16
    blocks=[m for m in BLOCK.finditer(raw) if int(m[1])==descriptor and int(m[2])==b["source_slot"]]
    need(len(blocks)==1 and reg<int(blocks[0][3]),"uniform_raw_block")
    block=blocks[0];arr=re.search(r"\b(cb\d+_0(?:_\d+)?_m0)\[",block[0])[1]
    tail=mask_noncode(raw[block.end():]);p=re.compile(r"\b"+re.escape(arr)+r"\s*\[\s*(\d+)[uU]?\s*\]")
    reads=list(p.finditer(tail))
    need(len(reads)==1 and int(reads[0][1])==reg and re.search(r"\b"+re.escape(arr)+r"\b",p.sub("",tail)) is None,"uniform_raw_access")
    lanes=constant_buffer_lanes(b)[offset//4:offset//4+4]
    need(len(lanes)==4 and all(x is not None and x["type"]==0 and x["matrix"] is False and
         len(x["path"])==1 and x["row"]==i for i,x in enumerate(lanes))
         and len({x["path"][0] for x in lanes})==1,"source_color_vector")
    name=lanes[0]["path"][0]
    props=[x for x in parsed["m_PropInfo"]["m_Props"] if x["m_Name"]==name and x["m_Type"]==0]
    need(len(props)==1,"source_color_vector")
    found=[]
    for row in material["m_SavedProperties"]["m_Colors"]:
        if type(row) in (tuple,list) and len(row)==2:k,v=row
        elif type(row) is dict and set(row)=={"m_First","m_Second"}:k,v=row["m_First"],row["m_Second"]
        else:raise ValueError("source_color_vector")
        if k==name:found.append(v)
    need(len(found)==1 and type(found[0]) is dict and set(found[0])==set("rgba"),"source_color_vector")
    color=tuple(struct.unpack("<f",struct.pack("<f",found[0][x]))[0] for x in "rgba")
    need(all(math.isfinite(x) for x in color),"source_color_vector")
    return color

def run(a,out):
    saved={}
    def identity(s,m,t,material,slot,uv):saved.update(keywords=n.link.saved_keywords(material),material=material)
    shader,slot=n.select_shader(a.original,a.manifest,admit_identity=identity)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    tables=[n.records(s) for platform,s in n.decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=n.pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=n.switch_contract(parsed,groups,common)
    need(saved["keywords"]<={keyword},"saved_keyword_scope")
    active=keyword in saved["keywords"];key=routes[active]
    bucket,index,meta=groups[1][key];dx,_=n.linked_program(meta,tables[0],0)
    names=n.original_name_registry(p["m_NameIndices"])
    layout=n.variant_parameter_layout(p["progFragment"],tables[0],bucket,index)
    tx,sm=n.original_names_and_registers(p["progFragment"],p["m_NameIndices"],layout["resources"])
    samples=n.sample_operand_pairs(dx)
    need(len(samples)==1 and n.classify_samples(samples,tx,sm,slot)==1 and n.verify_sample_bindings(dx,tx,sm)==1,"saved_route_sample_population")
    with TemporaryDirectory(prefix="gt-fire34-private-dynamic-numeric-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source";source.mkdir(mode=0o700)
        out.update(phase="translate")
        tr=n.translate(dx,0,source)
        need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
        raw=(source/"private.hlsl").read_text()
        named,_,_,_=n.bind_stage_parameters(raw,dx,0,p["progFragment"],p["m_NameIndices"],names,layout,source/"named")
        fs=n.fields(raw);need(fs==n.fields(named),"named_interface_drift")
        expected={}
        sig=n.input_signature(dx);ref=n.read_reflection(source/"original.spv")
        for row in sig:
            if not row["used"]:continue
            need(not row["system"] and row["semantic"] in ("COLOR","TEXCOORD"),"saved_route_input_shape")
            joined=n.link.reflected(row,sig,ref,"inputs",fs,"v")
            need(joined is not None and joined["type"]=="float","fragment_input_join")
            expected[row["register"]]=dict(category=row["semantic"],width=joined["width"])
        need(len(expected)==2 and {x["category"] for x in expected.values()}=={"COLOR","TEXCOORD"},"saved_route_input_shape")
        named_spv=source/"named.spv";named_spv.write_bytes(n.compile_stage(named,0,keyword,active,root))
        modules={k:n.command(["spirv-dis","--raw-id",path],"disassemble").decode() for k,path in
                 (("direct",source/"original.spv"),("raw_hlsl",source/"roundtrip.spv"),("named_hlsl",named_spv))}
        out.update(phase="source_register_join")
        _,_,_,counts,offset,descriptor=external_rows(modules["direct"],expected)
        need(counts["uniform"]==1,"uniform_register_shape")
        buffers=bind_constant_buffers(raw,p["progFragment"]["m_CommonParameters"],names,layout)
        color=saved_color(raw,buffers,descriptor,offset,saved["material"],parsed)
        for key,code in modules.items():
            _,_,_,q,actual,_=external_rows(code,expected,offset)
            need(actual==offset and q["uniform"]==({"direct":1,"raw_hlsl":1,"named_hlsl":4}[key]),"uniform_register_shape")
        out.update(phase="runtime_comparisons",source_color_register_joined=True,source_uniform_lane_count=4,
                   source_sample_sites=1,source_input_rows=2)
        vs=n.compile_glsl(n.VS,"vert",root,"authored-vertex")
        rows=[];profiles=(color,(.25,.5,.75,.5))
        for pi,col in enumerate(profiles):
            for ai,alpha in enumerate(ALPHAS):
                values=profile(col,alpha)
                with TemporaryDirectory(prefix="case-",dir=root) as tmp2:
                    case=Path(tmp2);data=data_file(case/"uniform.bin",values)
                    bins={};counts={};roles={}
                    for key,code in modules.items():
                        d,c,rr=binary(code,expected,offset,values,True,case,key+"-dynamic")
                        l,lc,_=binary(code,expected,offset,values,False,case,key+"-literal")
                        need(c==lc,"specialization_population")
                        bins[key]=(d,l);counts[key]=c;roles[key]=rr
                    ref=bins["direct"][0]
                    comparisons={key+"_runtime_vs_literal":raster(a.runner,vs,d,l,data) for key,(d,l) in bins.items()}
                    for key in ("raw_hlsl","named_hlsl"):
                        comparisons["direct_vs_"+key+"_runtime"]=raster(a.runner,vs,ref,bins[key][0],data)
                    need(len({x["coverage"] for x in comparisons.values()})==1,"raster_receipt")
                    rows.append(dict(profile=pi,alpha_index=ai,comparisons=comparisons,
                                     load_counts=counts,residual_runtime_roles=roles))
                    out.update(completed_scenarios=len(rows),scenarios=rows)
        need(len(rows)==8,"scenario_population")
        out.update(status=STATUS,phase="complete",completed_raster_comparisons=40,
                   runtime_vs_literal_mismatch_scenarios={k:sum(not x["comparisons"][k+"_runtime_vs_literal"]["rgba_within_tolerance"] for x in rows) for k in modules},
                   runtime_cross_translation_mismatch_scenarios={k:sum(not x["comparisons"]["direct_vs_"+k+"_runtime"]["rgba_within_tolerance"] for x in rows) for k in ("raw_hlsl","named_hlsl")},
                   same_profile_bytes_dynamic_and_literal=True,actual_runtime_ubo_loads_verified=True,
                   source_saved_color_profile_verified=True,synthetic_sample_and_interpolants=True,
                   source_reference_is_direct_dxbc_derived_spirv=True,large_texture_provider_acquired=False,unity_editor_executed=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("preflight","actual"))
    for k in ("original","manifest","out","runner"):p.add_argument("--"+k,type=Path,required=k in ("out","runner"))
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and (a.original is None or not a.out.resolve().is_relative_to(a.original.resolve())),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase=a.mode,**FALSE)
    try:{"actual":run,"preflight":preflight}[a.mode](a,out)
    except Exception as e:
        safe={"static_access_index","static_layout_decoration","static_access_pointer","static_layout_stride","static_access_type",
              "fragment_entry","sample_instruction_population","unsupported_external_operation","sample_result_type","uniform_descriptor_set",
              "uniform_register_shape","external_population","fragment_input_join","fragment_input_type","profile_shape","duplicate_spirv_type",
              "specialization_population","residual_external_resource","residual_output_shape","residual_uniform_contract",
              "residual_runtime_load_population","disassemble","specialization_assemble","specialization_validate","specialization_optimize",
              "software_vulkan_execution","raster_receipt","preflight_equal","preflight_negative","preflight_runtime_buffer_mutation",
              "uniform_source_buffer","uniform_raw_block","uniform_raw_access","source_color_vector","scenario_population",
              "translation","program_table","route_population","saved_keyword_scope","saved_route_sample_population","saved_route_input_shape",
              "named_interface_drift","candidate_stage_compile","candidate_stage_validate","authored_shader_compile"}
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "private_failure_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,PREFLIGHT) else 2
if __name__=="__main__":raise SystemExit(main())
