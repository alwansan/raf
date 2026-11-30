"""Fire34 saved-route direct DXBC-derived SPIR-V vs raw and named HLSL.

This diagnostic specializes external float/32-bit integer input and uniform
loads to controlled synthetic bits, and replaces the one authenticated material
sample result with a synthetic RGBA. Run the remaining fragment arithmetic on
software Vulkan raster with authored geometry. No original shader, input values,
frames, binding names or private compiler diagnostics are published. It is NOT
a reconstruction of original material uniform uploads or Android execution.
"""
import argparse,json,re,struct,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,classify_samples,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract,compile_stage
from tools.gt_fire34_vertex_abi.audit import fields,input_signature
from tools.gt_fire34_interstage import audit as link
from tools.gt_fire34_fragment_alpha_flow.flow import parse,SAMPLES
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.gt_particle108_unity_bindings import variant_parameter_layout,original_names_and_registers,verify_sample_bindings,bind_stage_parameters
from scripts.gt_particle108_source_sampling_pairs import sample_operand_pairs
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.t3_spirv_interface_name_drift import read_reflection

STATUS="OBSERVED_FIRE34_CONTROLLED_FRAGMENT_NUMERIC_COMPARISON"
FALSE=dict(original_shader_draw_verified=False,original_game_runtime_verified=False,
           original_fragment_alpha_dependency_verified=False,original_runtime_keyword_selection_verified=False,
           original_identifiers_exported=False,original_payload_exported=False,
           original_fragment_numeric_equivalence_verified=False,original_sample_runtime_equivalence_verified=False,
           original_material_uniform_upload_verified=False,black_fire_restored=False,production=False,android_device=False,XAPK=False)
ALPHAS=(0.,.125,.25,.5,.75,.875,.99609375,1.)
UNIFORMS=(0.,1.)
VS="""#version 450
layout(location=0) in vec4 pos;
void main(){gl_Position=vec4(pos.xyz,1.0);}
"""

def command(args,reason,timeout=60):
    p=subprocess.run([str(x) for x in args],capture_output=True,timeout=timeout,check=False)
    need(p.returncode==0 and len(p.stdout)<=4*1024*1024 and len(p.stderr)<=4*1024*1024,reason)
    return p.stdout

def type_info(defs,typ):
    op,a=defs[typ]
    if op=="OpTypeVector":
        need(len(a)==2 and a[1] in ("2","3","4"),"specialization_type")
        scalar,width=a[0],int(a[1])
    else:scalar,width=typ,1
    op,a=defs[scalar]
    if op=="OpTypeFloat":
        need(a==("32",),"specialization_type");kind="float"
    elif op=="OpTypeInt":
        need(a in (("32","0"),("32","1")),"specialization_type")
        kind="uint" if a[1]=="0" else "int"
    else:raise ValueError("specialization_type")
    return scalar,width,kind

def ptr_root(defs,x):
    seen=set()
    while True:
        need(x in defs and x not in seen and len(seen)<64,"specialization_pointer")
        seen.add(x);op,a=defs[x]
        if op=="OpVariable":
            need(len(a)>=2,"specialization_pointer")
            return x,a[1]
        if op in ("OpAccessChain","OpInBoundsAccessChain"):
            need(len(a)>=3,"specialization_pointer");x=a[1]
        else:raise ValueError("specialization_pointer")

def input_roots(defs,names,locations,components,builtins,expected):
    """Join by authenticated source register-coded field, never order alone."""
    found={}
    for x,(op,a) in defs.items():
        if op!="OpVariable" or len(a)<2 or a[1]!="Input":continue
        need(x not in builtins and x not in components and x in locations and x in names,"unexpected_fragment_input")
        name=names[x];match=re.search(r"(?:^|[._])v([0-9]+)$",name)
        need(match is not None,"fragment_input_name")
        reg=int(match[1])
        need(reg in expected and reg not in found,"fragment_input_join")
        p,pa=defs[a[0]]
        need(p=="OpTypePointer" and pa[0]=="Input","fragment_input_type")
        _,width,kind=type_info(defs,pa[1])
        need(kind=="float" and width==expected[reg]["width"],"fragment_input_type")
        found[reg]=x
    need(set(found)==set(expected),"fragment_input_population")
    return {x:expected[reg]["category"] for reg,x in found.items()}

def scalar_literal(kind,val):
    if kind=="float":return repr(float(val))
    bits=struct.unpack("<I",struct.pack("<f",val))[0]
    if kind=="int" and bits>=1<<31:bits-=1<<32
    return str(bits)

def specialize(text,expected,sample_alpha,uniform,*,color=1.,uv=.25):
    defs,rows,names,loc,components,builtins=parse(text)
    entries=[a for _,op,a in rows if op=="OpEntryPoint"]
    need(len(entries)==1 and entries[0][0]=="Fragment" and entries[0][2]=="main","fragment_entry")
    roots=input_roots(defs,names,loc,components,builtins,expected)
    sample_rows=[(dst,op,a) for dst,op,a in rows if op.startswith("OpImageSample") or op.startswith("OpImageSparseSample")]
    need(len(sample_rows)==1 and sample_rows[0][1] in SAMPLES,"sample_instruction_population")
    need(not any(op in ("OpImageFetch","OpImageRead","OpImageGather","OpImageDrefGather",
                        "OpImageSparseFetch","OpImageSparseRead","OpImageSparseGather","OpImageWrite")
                 for _,op,_ in rows),"unsupported_image_operation")
    declarations=[];cache={};replacements={};counts=Counter();seen_input_roots=set()
    def constant(typ,values):
        scalar,width,kind=type_info(defs,typ)
        need(len(values)==width,"constant_width")
        key=(typ,tuple(values))
        if key in cache:return cache[key]
        if width==1:
            name="%gt_diag_"+str(len(declarations))
            declarations.append(name+" = OpConstant "+typ+" "+scalar_literal(kind,values[0]))
        else:
            members=[constant(scalar,(v,)) for v in values]
            name="%gt_diag_"+str(len(declarations))
            declarations.append(name+" = OpConstantComposite "+typ+" "+" ".join(members))
        cache[key]=name
        return name
    for dst,op,a in rows:
        if dst is None:continue
        if op in SAMPLES:
            typ=a[0];_,width,kind=type_info(defs,typ)
            need(width==4 and kind=="float","sample_result_type")
            v=constant(typ,(.25,.5,.75,sample_alpha))
            replacements[dst]=dst+" = OpCopyObject "+typ+" "+v
            counts["sample_replacements"]+=1
        elif op=="OpLoad":
            need(len(a)>=2,"load_shape")
            root,storage=ptr_root(defs,a[1])
            if storage not in ("Input","Uniform"):continue
            typ=a[0];_,width,kind=type_info(defs,typ)
            if storage=="Input":
                need(root in roots and kind=="float" and roots[root] in ("COLOR","TEXCOORD"),"fragment_input_type")
                value=color if roots[root]=="COLOR" else uv
                counts["input_load_replacements"]+=1
                counts["input_"+roots[root].lower()+"_load_replacements"]+=1
                seen_input_roots.add(root)
            else:
                value=uniform;counts["uniform_load_replacements"]+=1
            v=constant(typ,(value,)*width)
            replacements[dst]=dst+" = OpCopyObject "+typ+" "+v
        elif op=="OpCopyMemory" or op=="OpCopyMemorySized":
            raise ValueError("unsupported_external_memory_copy")
    # One declared input may be loaded multiple times, including component
    # accesses. Count actual instructions, but require every authenticated
    # input root to have been specialized (not merely two arbitrary loads).
    need(counts["sample_replacements"]==1 and seen_input_roots==set(roots)
         and counts["input_load_replacements"]==counts["input_color_load_replacements"]+counts["input_texcoord_load_replacements"],
         "specialization_population")
    out=[];inserted=False;used=set()
    for line in text.splitlines():
        m=re.match(r"\s*(%[0-9]+)\s*=\s*(Op[A-Za-z0-9]+)\b",line)
        if m and m[2]=="OpFunction" and not inserted:
            out.extend(declarations);inserted=True
        if m and m[1] in replacements:
            out.append(replacements[m[1]]);used.add(m[1])
        else:out.append(line)
    need(inserted and used==set(replacements),"specialization_population")
    return "\n".join(out)+"\n",dict(counts)

def residual_contract(spv):
    refl=read_reflection(spv)
    resource_keys=("ubos","ssbos","separate_images","separate_samplers","textures","images","push_constants",
                   "subpass_inputs","acceleration_structures","inputs")
    need(not any(refl.get(k) for k in resource_keys),"residual_external_resource")
    outputs=refl.get("outputs",[])
    need(type(outputs) is list and len(outputs)==1 and outputs[0].get("location")==0
         and outputs[0].get("type")=="vec4","residual_output_shape")
    # Reflection alone can omit unused declarations or built-ins. Require
    # optimized module has no external variables except the one color output.
    txt=command(["spirv-dis","--raw-id",spv],"disassemble").decode()
    defs,rows,names,loc,components,builtins=parse(txt)
    external=[(x,a[1]) for x,(op,a) in defs.items() if op=="OpVariable" and len(a)>=2
              and a[1] not in ("Private","Function")]
    need(len(external)==1 and external[0][1]=="Output" and loc.get(external[0][0])==0
         and external[0][0] not in builtins,"residual_external_resource")
    need(not any(op.startswith("OpImage") for _,op,_ in rows),"residual_external_resource")

def specialize_binary(text,expected,alpha,uniform,root,tag):
    patched,counts=specialize(text,expected,alpha,uniform)
    asm=root/(tag+".spvasm");first=root/(tag+"-raw.spv");final=root/(tag+".spv")
    asm.write_text(patched)
    command(["spirv-as","--target-env","vulkan1.1",asm,"-o",first],"specialization_assemble")
    command(["spirv-val","--target-env","vulkan1.1",first],"specialization_validate")
    command(["spirv-opt","--target-env=vulkan1.1","--eliminate-dead-code-aggressive",
             "--eliminate-dead-variables","--eliminate-dead-const","--remove-unused-interface-variables",
             "--eliminate-dead-code-aggressive",first,"-o",final],"specialization_optimize")
    command(["spirv-val","--target-env","vulkan1.1",final],"specialization_validate")
    residual_contract(final)
    return final,counts

def raster(runner,vs,a,b):
    output=command([runner,vs,a,vs,b,15,0,8,19,0,0,1],"software_vulkan_execution",timeout=60).decode()
    lines=[x for x in output.splitlines() if x.startswith("RAFT_W1_RASTER_DIFF ")]
    need(len(lines)==1,"raster_receipt")
    q=json.loads(lines[0].split(" ",1)[1])
    need(q["cpu_vulkan"] is True and q["synchronization_validation_enabled"] is True and
         q["android_or_unity_render"] is False and q["vulkan_validation_errors"]==0 and
         q["nonfinite_components"]==0 and q["coverage_mismatch_pixels"]==0 and
         q["changed_original_pixels"]==q["changed_rebuilt_pixels"]>0,"raster_receipt")
    total=q["changed_original_pixels"]
    for key in ("original_positive_alpha_pixels","rebuilt_positive_alpha_pixels","alpha_different_pixels"):
        need(type(q[key]) is int and 0<=q[key]<=total,"raster_receipt")
    return dict(coverage=total,direct_positive_alpha=q["original_positive_alpha_pixels"],
                comparison_positive_alpha=q["rebuilt_positive_alpha_pixels"],
                alpha_different_pixels=q["alpha_different_pixels"],rgba_within_tolerance=q["within_tolerance"])

def compile_glsl(text,stage,folder,tag):
    src=folder/(tag+"."+stage);dst=folder/(tag+".spv");src.write_text(text)
    command(["glslangValidator","-V","--target-env","vulkan1.1","-S",stage,"-o",dst,src],"authored_shader_compile")
    command(["spirv-val","--target-env","vulkan1.1",dst],"specialization_validate")
    return dst

def canary(runner,root,vs):
    frag=lambda a:"#version 450\nlayout(location=0) out vec4 color;\nvoid main(){color=vec4(.25,.5,.75,"+str(a)+");}\n"
    zero=compile_glsl(frag(0.),"frag",root,"canary-zero")
    one=compile_glsl(frag(1.),"frag",root,"canary-one")
    a=raster(runner,vs,zero,zero);b=raster(runner,vs,zero,one)
    need(a["rgba_within_tolerance"] is True and a["alpha_different_pixels"]==0 and
         a["direct_positive_alpha"]==a["comparison_positive_alpha"]==0 and
         b["rgba_within_tolerance"] is False and b["direct_positive_alpha"]==0 and
         b["comparison_positive_alpha"]==b["alpha_different_pixels"]==b["coverage"],"raster_canary")
    return a["coverage"]

def run(a,out):
    saved={}
    def identity(s,m,t,material,slot,uv):saved["keywords"]=link.saved_keywords(material)
    shader,slot=select_shader(a.original,a.manifest,admit_identity=identity)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=switch_contract(parsed,groups,common)
    need(saved["keywords"]<={keyword},"saved_keyword_scope")
    active=keyword in saved["keywords"];key=routes[active]
    bucket,index,meta=groups[1][key];dx,_=linked_program(meta,tables[0],0)
    names=original_name_registry(p["m_NameIndices"])
    layout=variant_parameter_layout(p["progFragment"],tables[0],bucket,index)
    tx,sm=original_names_and_registers(p["progFragment"],p["m_NameIndices"],layout["resources"])
    samples=sample_operand_pairs(dx)
    need(len(samples)==1 and classify_samples(samples,tx,sm,slot)==1 and verify_sample_bindings(dx,tx,sm)==1,"saved_route_sample_population")
    with TemporaryDirectory(prefix="gt-fire34-private-alpha-numeric-",dir=a.out.parent) as tmp:
        root=Path(tmp);source=root/"source";source.mkdir(mode=0o700)
        out.update(phase="translate")
        tr=translate(dx,0,source)
        need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
        raw=(source/"private.hlsl").read_text()
        named,_,_,_=bind_stage_parameters(raw,dx,0,p["progFragment"],p["m_NameIndices"],names,layout,source/"named")
        fs=fields(raw);need(fs==fields(named),"named_interface_drift")
        expected={}
        sig=input_signature(dx);ref=read_reflection(source/"original.spv")
        for row in sig:
            if not row["used"]:continue
            need(not row["system"] and row["semantic"] in ("COLOR","TEXCOORD"),"saved_route_input_shape")
            joined=link.reflected(row,sig,ref,"inputs",fs,"v")
            need(joined is not None and joined["type"]=="float","fragment_input_join")
            expected[row["register"]]=dict(category=row["semantic"],width=joined["width"])
        need(len(expected)==2 and {x["category"] for x in expected.values()}=={"COLOR","TEXCOORD"},"saved_route_input_shape")
        named_spv=source/"named.spv";named_spv.write_bytes(compile_stage(named,0,keyword,active,root))
        modules={k:command(["spirv-dis","--raw-id",path],"disassemble").decode() for k,path in
                 (("direct",source/"original.spv"),("raw_hlsl",source/"roundtrip.spv"),("named_hlsl",named_spv))}
        out.update(phase="software_vulkan_canary")
        vs=compile_glsl(VS,"vert",root,"authored-vertex")
        coverage=canary(a.runner,root,vs)
        out.update(phase="controlled_alpha_sweep",authored_equal_and_unequal_canaries_passed=True,canary_coverage=coverage,
                   source_sample_sites=1,source_used_input_rows=2,synthetic_uniform_profiles=len(UNIFORMS),synthetic_sample_alpha_levels=len(ALPHAS))
        comparisons=[];profile_counts={}
        for ui,uniform in enumerate(UNIFORMS):
            for ai,alpha in enumerate(ALPHAS):
                row=dict(uniform_profile=ui,synthetic_sample_alpha_index=ai)
                with TemporaryDirectory(prefix="case-",dir=root) as case:
                    d=Path(case);binaries={}
                    for name,code in modules.items():
                        binaries[name],counts=specialize_binary(code,expected,alpha,uniform,d,name)
                        if name in profile_counts:need(counts==profile_counts[name],"specialization_population")
                        else:profile_counts[name]=counts
                    row["raw_hlsl"]=raster(a.runner,vs,binaries["direct"],binaries["raw_hlsl"])
                    row["named_hlsl"]=raster(a.runner,vs,binaries["direct"],binaries["named_hlsl"])
                    need(row["raw_hlsl"]["coverage"]==row["named_hlsl"]["coverage"]==coverage and
                         row["raw_hlsl"]["direct_positive_alpha"]==row["named_hlsl"]["direct_positive_alpha"],"raster_receipt")
                comparisons.append(row)
                out.update(completed_scenarios=len(comparisons),specialization_counts=profile_counts,scenarios=comparisons)
        need(len(comparisons)==len(UNIFORMS)*len(ALPHAS),"scenario_population")
        out.update(status=STATUS,phase="complete",completed_raster_comparisons=2*len(comparisons),
                   raw_hlsl_alpha_different_scenarios=sum(q["raw_hlsl"]["alpha_different_pixels"]>0 for q in comparisons),
                   named_hlsl_alpha_different_scenarios=sum(q["named_hlsl"]["alpha_different_pixels"]>0 for q in comparisons),
                   raw_hlsl_rgba_mismatch_scenarios=sum(not q["raw_hlsl"]["rgba_within_tolerance"] for q in comparisons),
                   named_hlsl_rgba_mismatch_scenarios=sum(not q["named_hlsl"]["rgba_within_tolerance"] for q in comparisons),
                   controlled_synthetic_external_bits_only=True,source_reference_is_direct_dxbc_derived_spirv=True,
                   large_texture_provider_acquired=False,unity_editor_executed=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out","runner"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source",**FALSE)
    try:run(a,out)
    except Exception as exc:
        known={"specialization_type","specialization_pointer","unexpected_fragment_input","fragment_input_name",
               "fragment_input_join","fragment_input_type","fragment_input_population","fragment_entry","sample_instruction_population",
               "unsupported_image_operation","constant_width","sample_result_type","load_shape","unsupported_external_memory_copy",
               "specialization_population","residual_external_resource","residual_output_shape","specialization_assemble",
               "specialization_validate","specialization_optimize","disassemble","software_vulkan_execution","raster_receipt",
               "authored_shader_compile","raster_canary","program_table","route_population","saved_keyword_scope",
               "saved_route_sample_population","saved_route_input_shape","translation","named_interface_drift",
               "scenario_population","candidate_stage_compile","candidate_stage_validate"}
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in known else "private_failure_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
