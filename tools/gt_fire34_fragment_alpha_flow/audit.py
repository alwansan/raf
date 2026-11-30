"""Original Fire34 DXBC material sample -> component def-use structural comparison.

Source identities and SPIR-V stay private. Direct VKD3D translation and the
exact source-named HLSL roundtrip are independently optimized/validated.
Classify only fully supported structural dependencies; not numerical proof.
"""
import argparse,json,subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,classify_samples,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract
from tools.gt_fire34_fragment_alpha_flow.flow import analyze,FlowError
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate,command
from scripts.w1_recover_depth_passes import linked_program
from scripts.gt_particle108_unity_bindings import (variant_parameter_layout,original_names_and_registers,
    verify_sample_bindings,bind_stage_parameters)
from scripts.gt_particle108_source_sampling_pairs import sample_operand_pairs
from scripts.b25_foam_cb_namebridge import original_name_registry

STATUS="OBSERVED_FIRE34_FRAGMENT_SAMPLE_COMPONENT_FLOW"
def quiet(argv):
    r=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=False)
    need(r.returncode==0,"private_spirv_tool_failed")
    return r.stdout
def ssa_text(path,folder,stem):
    opt=folder/(stem+".optimized.spv")
    quiet(["spirv-opt","-O",str(path),"-o",str(opt)])
    quiet(["spirv-val","--target-env","vulkan1.1",str(opt)])
    result=quiet(["spirv-dis","--raw-id",str(opt)])
    need(0<len(result)<=2*1024*1024,"module_budget")
    return result.decode("utf-8")
def compare_flows(direct,named):
    fields=("target_alpha_reaches_output_alpha","target_alpha_reaches_output_rgb_channels",
            "target_rgb_reaches_output_alpha","target_rgb_reaches_output_rgb_channels",
            "target_alpha_reaches_control_condition","target_rgb_reaches_control_condition",
            "target_alpha_reaches_auxiliary_output","target_rgb_reaches_auxiliary_output",
            "syntactic_rgba_store_coverage")
    return all(direct[k]==named[k] for k in fields)

def run(a,out):
    shader,slot=select_shader(a.original,a.manifest)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"prior_program_table")
    table=tables[0];groups,common,uv,uf=pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=switch_contract(parsed,groups,common)
    names=original_name_registry(p["m_NameIndices"])
    out.update(phase="fragment_routes",source_paired_permutations=2,source_texture_links=1)
    observations=[]
    with TemporaryDirectory(prefix="gt-fire34-private-alpha-flow-",dir=a.out.parent) as scratch:
        root=Path(scratch)
        for ordinal,key in enumerate(routes.values()):
            out.update(phase="source_link",route_ordinal=ordinal)
            bucket,index,meta=groups[1][key];prog=p["progFragment"]
            dxbc,_=linked_program(meta,table,0)
            layout=variant_parameter_layout(prog,table,bucket,index)
            tx,sm=original_names_and_registers(prog,p["m_NameIndices"],layout["resources"])
            samples=sample_operand_pairs(dxbc)
            need(classify_samples(samples,tx,sm,slot)==1 and verify_sample_bindings(dxbc,tx,sm)==len(samples),"source_sample_identity")
            target,=set((t,s) for t,s,_ in samples if tx[t]==slot)
            direct_pairs=Counter(("t"+str(t),"s"+str(s)) for t,s,_ in samples)
            named_pairs=Counter((tx[t],sm[s]) for t,s,_ in samples)
            folder=root/f"fragment-{ordinal}";folder.mkdir(mode=0o700)
            tr=translate(dxbc,0,folder)
            need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
            hlsl,offsets,buffers,stats=bind_stage_parameters((folder/"private.hlsl").read_text(encoding="utf-8"),
                dxbc,0,prog,p["m_NameIndices"],names,layout,folder/"named")
            need(stats["original_DXBC_sample_operand_pairs_verified"]==len(samples),"source_sample_identity")
            src=folder/"bound.hlsl";src.write_text(hlsl,encoding="utf-8")
            named=folder/"bound.spv"
            need(command(["glslangValidator","-V","-D","-S","frag","-e","main","-o",str(named),str(src)])
                 and command(["spirv-val","--target-env","vulkan1.1",str(named)]),"named_validation")
            out.update(phase="direct_source_flow")
            direct_shape={};named_shape={};dm=[];nm=[]
            out["current_direct_output_shape"]=direct_shape
            d=analyze(ssa_text(folder/"original.spv",folder,"direct"),direct_pairs,
                      ("t"+str(target[0]),"s"+str(target[1])),private_masks=dm,shape=direct_shape)
            out.update(phase="named_roundtrip_flow",direct_routes_classified=ordinal+1)
            out["current_named_output_shape"]=named_shape
            n=analyze(ssa_text(named,folder,"named"),named_pairs,(tx[target[0]],sm[target[1]]),
                      private_masks=nm,shape=named_shape)
            agree=compare_flows(d,n) and len(dm)==len(nm)==4 and dm==nm
            observations.append(dict(direct=d,named=n,component_flow_agrees=agree))
            out.update(anonymous_route_observations=observations,named_routes_classified=ordinal+1)
    need(len(observations)==2 and all(o["component_flow_agrees"] for o in observations),"component_flow_drift")
    out.update(status=STATUS,phase="complete",all_two_route_component_flow_agrees=True,
               routes_with_texture_alpha_to_fragment_alpha=sum(o["direct"]["target_alpha_reaches_output_alpha"] for o in observations),
               routes_with_texture_alpha_to_fragment_rgb=sum(o["direct"]["target_alpha_reaches_output_rgb_channels"]>0 for o in observations),
               routes_with_texture_alpha_to_control=sum(o["direct"]["target_alpha_reaches_control_condition"] for o in observations))
def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not a.out.is_symlink() and not a.out.resolve().is_relative_to(a.original.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source_join",original_identifiers_exported=False,
             original_payload_exported=False,structural_def_use_only=True,
             original_fragment_alpha_dependency_verified=False,original_fragment_numeric_equivalence_verified=False,
             original_shader_draw_verified=False,original_runtime_keyword_selection_verified=False,
             same_export_verified=False,original_game_runtime_verified=False,black_fire_restored=False,
             production=False,android_device=False,XAPK=False)
    try:run(a,out)
    except Exception as exc:
        safe={"prior_program_table","route_population","source_sample_identity","translation","named_validation",
              "private_spirv_tool_failed","module_budget","component_flow_drift","index_literal","instruction_shape",
              "duplicate_id","name_shape","location_shape","source_pair_population","unknown_id","vector_type",
              "scalar_type","unsupported_value_type","value_type","pointer_shape","unresolved_pointer",
              "sample_resource_load","sample_resource_pointer","sample_pair_shape","fragment_entry_shape",
              "unresolved_function_call","output_location_unknown","color_output_population","unsupported_sample",
              "unsupported_image_operation","sample_pair_population_drift","cyclic_or_deep_ssa","lane_width",
              "load_shape","unresolved_mutable_load","composite_index_depth","composite_insert_shape","unary_shape",
              "binary_shape","select_shape","phi_shape","extension_set","unsupported_extended_producer",
              "unsupported_value_producer","value_width","color_store_shape","unsupported_memory_write","color_store_missing"}
        safe.update({"component_shape","output_index_shape","output_pointer_type","color_store_dynamic_component",
            "color_store_index_type","color_store_index_range","color_output_component_overlap","color_output_rgba_not_declared",
            "color_store_vector_width","color_store_component_depth","color_store_component_width",
            "color_store_component_type","color_store_rgba_incomplete","private_mask_output"})
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in safe else "unclassified_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
