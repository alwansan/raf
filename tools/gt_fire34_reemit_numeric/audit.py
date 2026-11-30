"""Independent source-only optimized direct SPIR-V re-emission gate.
Never export source text, identifiers, actual property values, or binaries.
A passing gate is not Unity, original texture sampling, or game execution.
"""
import argparse,json
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_alpha_numeric import audit as n
from tools.gt_fire34_dynamic_numeric import audit as dyn
from scripts.gt_original_921_cb_layout import bind_constant_buffers
need=n.need
STATUS="OBSERVED_FIRE34_SOURCE_DERIVED_REEMIT_NUMERIC"
FALSE=dict(dyn.FALSE,original_shader_reemit_unity_draw_verified=False)

def interface_gate(raw,optimized,named,reemit):
    need(n.fields(raw)==n.fields(optimized) and n.fields(named)==n.fields(reemit)
         and n.link.output_fields(raw)==n.link.output_fields(optimized)
         and n.link.output_fields(named)==n.link.output_fields(reemit),"reemit_interface_drift")

def join_source_register_modules(modules,expected,offset):
    counts={"direct":1,"raw_hlsl":1,"named_hlsl":4}
    need(set(modules)==set(counts),"uniform_register_shape")
    for key,code in modules.items():
        _,_,_,q,actual,_=dyn.external_rows(code,expected,offset)
        need(actual==offset and q["uniform"]==counts[key],"uniform_register_shape")

def numeric_gate(comparisons,coverage):
    need(len(comparisons)==8 and coverage>0,"reemit_numeric_population")
    need(all(set(q)=={"direct_vs_reemit_runtime","reemit_runtime_vs_literal"} for q in comparisons),"reemit_numeric_population")
    for q in comparisons:
        for d in q.values():
            need(d["coverage"]==coverage and d["alpha_different_pixels"]==0 and d["rgba_within_tolerance"] is True
                 and d["dynamic_positive_alpha"]==d["comparison_positive_alpha"],"reemit_numeric_mismatch")
    need(any(q["direct_vs_reemit_runtime"]["dynamic_positive_alpha"]>0 for q in comparisons)
         and any(q["direct_vs_reemit_runtime"]["dynamic_positive_alpha"]==0 for q in comparisons),"reemit_numeric_discrimination")

def run(a,out,*,admit=None):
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
    with TemporaryDirectory(prefix="gt-fire34-private-reemit-numeric-",dir=a.out.parent) as tmp:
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
        _,_,_,counts,offset,descriptor=dyn.external_rows(modules["direct"],expected)
        need(counts["uniform"]==1,"uniform_register_shape")
        buffers=bind_constant_buffers(raw,p["progFragment"]["m_CommonParameters"],names,layout)
        color=dyn.saved_color(raw,buffers,descriptor,offset,saved["material"],parsed)
        join_source_register_modules(modules,expected,offset)
        out.update(phase="optimized_direct_reemit",source_color_register_joined=True,source_uniform_lane_count=4)
        direct=source/"original.spv";opt=source/"optimized.spv";recovered=source/"optimized.hlsl"
        n.command(["spirv-opt","--target-env=vulkan1.1","-O",direct,"-o",opt],"reemit_optimize")
        n.command(["spirv-val","--target-env","vulkan1.1",opt],"reemit_validate")
        n.command(["spirv-cross",opt,"--hlsl","--shader-model","50","--output",recovered],"reemit_hlsl")
        need(recovered.is_file() and 0<recovered.stat().st_size<=1024*1024,"reemit_hlsl")
        optimized=recovered.read_text(encoding="utf8")
        out.update(phase="reemit_source_binding",optimized_direct_validated=True,
                   original_to_optimized_binary_changed=opt.read_bytes()!=direct.read_bytes(),
                   original_to_optimized_hlsl_changed=optimized!=raw)
        opt_buffers=bind_constant_buffers(optimized,p["progFragment"]["m_CommonParameters"],names,layout)
        need(dyn.saved_color(optimized,opt_buffers,descriptor,offset,saved["material"],parsed)==color,"reemit_source_color_drift")
        reemit,_,_,stats=n.bind_stage_parameters(optimized,dx,0,p["progFragment"],p["m_NameIndices"],names,layout,source/"reemit-named")
        need(stats["original_DXBC_sample_operand_pairs_verified"]==1,"saved_route_sample_population")
        interface_gate(raw,optimized,named,reemit)
        candidate=source/"reemit.spv"
        candidate.write_bytes(n.compile_stage(reemit,0,keyword,active,root))
        codes={k:n.command(["spirv-dis","--raw-id",spv],"disassemble").decode()
               for k,spv in (("direct",direct),("reemit",candidate))}
        _,_,_,rc,ro,_=dyn.external_rows(codes["reemit"],expected,offset)
        need(ro==offset,"uniform_register_shape")
        out.update(phase="controlled_runtime_comparison",reemit_source_interface_equal=True,reemit_source_color_equal=True,
                   reemit_exact_source_sample_binding=True,reemit_named_stage_validated=True,reemit_external_load_counts=rc,
                   named_hlsl_changed=reemit!=named)
        vs=n.compile_glsl(n.VS,"vert",root,"reemit-vs");rows=[]
        for pi,col in enumerate((color,(.25,.5,.75,.5))):
            for ai,alpha in enumerate(dyn.ALPHAS):
                values=dyn.profile(col,alpha)
                with TemporaryDirectory(prefix="case-",dir=root) as temp:
                    case=Path(temp);data=dyn.data_file(case/"uniform.bin",values)
                    dr,_,roles_d=dyn.binary(codes["direct"],expected,offset,values,True,case,"direct")
                    rr,_,roles_r=dyn.binary(codes["reemit"],expected,offset,values,True,case,"reemit")
                    rl,_,_=dyn.binary(codes["reemit"],expected,offset,values,False,case,"reemit-literal")
                    q=dict(direct_vs_reemit_runtime=dyn.raster(a.runner,vs,dr,rr,data),
                           reemit_runtime_vs_literal=dyn.raster(a.runner,vs,rr,rl,data))
                    rows.append(dict(profile=pi,alpha_index=ai,comparisons=q,
                                     residual_runtime_roles=dict(direct=roles_d,reemit=roles_r)))
                    out.update(completed_scenarios=len(rows),scenarios=rows)
        coverage=rows[0]["comparisons"]["direct_vs_reemit_runtime"]["coverage"]
        numeric_gate([q["comparisons"] for q in rows],coverage)
        # In-process private handoff only after actual numeric admission.
        if admit is not None:admit(active,named,reemit)
        out.update(status=STATUS,phase="complete",completed_raster_comparisons=16,completed_scenarios=8,
                   source_derived_reemit=True,source_color_register_joined=True,retains_runtime_uniform_loads=True,
                   numeric_coverage=coverage,numeric_rgba_mismatches=0,numeric_alpha_mismatches=0,
                   source_reference_is_direct_dxbc_derived_spirv=True,large_texture_provider_acquired=False,
                   unity_editor_executed=False,synthetic_sample_and_interpolants=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out","runner"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source_join",**FALSE)
    try:run(a,out)
    except Exception as e:
        safe={"reemit_interface_drift","reemit_numeric_population","reemit_numeric_mismatch","reemit_numeric_discrimination",
              "reemit_optimize","reemit_validate","reemit_hlsl","reemit_source_color_drift","source_color_vector",
              "uniform_register_shape","uniform_source_buffer","uniform_raw_block","uniform_raw_access","static_access_type",
              "static_layout_decoration","static_access_pointer","static_access_index","external_population","residual_runtime_load_population",
              "residual_external_resource","residual_uniform_contract","specialization_assemble","specialization_validate",
              "specialization_optimize","software_vulkan_execution","raster_receipt","saved_route_input_shape","fragment_input_join",
              "saved_route_sample_population","candidate_stage_compile","candidate_stage_validate","translation",
              "ORIGINAL_CONSTANT_BUFFER_LAYOUT_UNPROVEN","program_table","route_population","saved_keyword_scope","disassemble"}
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "private_failure_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
