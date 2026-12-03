"""Source-bound CPU diagnosis of remaining named CB and combined offset blockers.
Do not opt into typed padding substitution, change source, or admit a candidate.
All extra compiler options are counterfactuals; publish fixed counts only.
"""
import argparse,contextlib,json,os,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import interface_probe as ip
from scripts import gt_original_921_cb_hlsl as cb
d,w,t,gap,r,seq,a,need=ip.d,ip.w,ip.t,ip.gap,ip.r,ip.seq,ip.a,ip.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-interface-probe-actual-47044394035.json"
RECEIPT_SHA="d6cd68d30624320de34cb9384ccca926a2a00512"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_CB_COUNTERFACTUAL"
MODES={"hlsl_offsets":("--hlsl-offsets",),"no_optimization":("-Od",),
       "hlsl_offsets_no_optimization":("--hlsl-offsets","-Od")}
CB_ERRORS={
 "named_constant_buffer_candidate_compile_failed":"named_compile",
 "named_constant_buffer_candidate_spirv_invalid":"named_validation",
 "named_constant_buffer_reflection_failed":"named_reflection",
 "named_constant_buffer_descriptor_collision":"descriptor_collision",
 "named_constant_buffer_source_name_at_wrong_descriptor":"wrong_descriptor",
 "named_constant_buffer_source_block_not_reflected":"missing_block",
 "named_constant_buffer_source_block_name_changed":"name_changed",
 "named_constant_buffer_offset_mismatch":"member_offset",
 "named_constant_buffer_array_count_mismatch":"array_count",
 "named_constant_buffer_matrix_stride_mismatch":"matrix_stride",
 "named_constant_buffer_struct_stride_mismatch":"struct_stride",
 "named_constant_buffer_array_stride_mismatch":"array_stride"}
BASE_STATES=set(CB_ERRORS.values())|{"buffer_lookup_missing","buffer_lookup_duplicate",
    "buffer_descriptor_schema","unknown_contract","unobserved"}
MODE_STATES={"compile_failed","validation_failed","reflection_failed","strict_offsets_failed",
             "entrypoint_failed","strict_offsets_pass","source_unavailable","tool_unproven"}
def retained():
    plan=ip.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47044394035 and h["job"]==144040446271 and h["conclusion"]=="success"
        and h["new_controls_passed"]==10 and q["status"]==ip.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["original_pass_first_failure_phases"]=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1}
        and q["cpu_location_counterfactual_attempts"]==q["cpu_location_counterfactual_passes"]==13
        and q["cpu_attribute_candidates_admitted_to_shaderlab"]==0 and q["source_bound_candidates"]==0
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["shader_program_parity_proven"] is False)
    return plan

def base_category(exc):
    if type(exc) is ValueError and len(exc.args)==1 and type(exc.args[0]) is str:
        return CB_ERRORS.get(exc.args[0],"unknown_contract")
    return "unknown_contract"

def final_offset_category(reflected,layouts,stage):
    try:
        resources=reflected.get("ubos",[])
        need(type(resources) is list)
        for item in layouts:
            name=item["name"]
            if name=="$Globals":name=f"gt_{stage}_raft921_cb{item['source_slot']}_Globals"
            matches=[r for r in resources if r.get("name")==name]
            if not matches:return "buffer_lookup_missing"
            if len(matches)!=1:return "buffer_lookup_duplicate"
            if matches[0].get("set")!=0 or type(matches[0].get("binding")) is not int:
                return "buffer_descriptor_schema"
        w.offsets(reflected,layouts,stage)
    except Exception as exc:return base_category(exc)
    return "unobserved"

def run_mode(source,folder,stage,entry,mode,check_offsets,combined=False):
    need(mode in MODES and stage in (0,1) and type(combined) is bool)
    if not source.is_file() or source.is_symlink() or not 0<source.stat().st_size<=w.MAX_WRAPPER:
        return "source_unavailable"
    before=source.read_bytes()
    suffix="vert" if stage==1 else "frag"
    binary=folder/(mode+".spv")
    argv=["glslangValidator","-V","-D"]
    if combined:argv+=["--target-env","vulkan1.1","--auto-map-bindings"]
    argv+=list(MODES[mode])+["-S",suffix,"-e",entry]
    if combined:argv+=["-DSHADER_STAGE_"+("VERTEX" if stage==1 else "FRAGMENT")+"=1"]
    try:
        try:d.run_tool(argv+["-o",str(binary),str(source)],compiler=True)
        except Exception:return "compile_failed"
        try:d.run_tool(["spirv-val","--target-env","vulkan1.1",str(binary)])
        except Exception:return "validation_failed"
        try:reflection=w.read_reflection(binary)
        except Exception:return "reflection_failed"
        if [row.get("name") for row in reflection.get("entryPoints",[])]!=[entry]:
            return "entrypoint_failed"
        try:check_offsets(reflection)
        except Exception:return "strict_offsets_failed"
        return "strict_offsets_pass"
    except Exception:return "tool_unproven"
    finally:need(source.read_bytes()==before)

def all_modes(source,folder,stage,entry,checker,combined=False):
    folder.mkdir(mode=0o700)
    return {name:run_mode(source,folder,stage,entry,name,checker,combined) for name in MODES}

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    failures=[]
    original=cb.verify_named_constant_buffers
    def observe(bound,stage,buffers,**kwargs):
        try:return original(bound,stage,buffers,**kwargs)
        except Exception as exc:
            failures.append((bound,stage,buffers,base_category(exc)))
            raise
    with patch.object(cb,"verify_named_constant_buffers",side_effect=observe):
        result,block=d.diagnose_pass(pair,passes,table,private,program_dirs)
    phase=result[0]
    if phase=="parameter_binding":
        if len(failures)!=1:return result,block,("named","unobserved",{k:"tool_unproven" for k in MODES})
        bound,stage,buffers,category=failures[0]
        modes=all_modes(bound/"named-constant-buffers.hlsl",private/"named-cb-options",
                        stage,"main",lambda ref:cb.verify_offsets(ref,buffers))
        return result,block,("named",category,modes)
    if phase=="vertex_offsets":
        try:
            rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
            need(len(rows)==2 and [x["stage"] for x in rows]==[1,0])
            need(all((x["subshader"],x["pass"])==(pair["subshader"],pair["pass"]) for x in rows))
            layouts=w.paired_uniform_layouts(rows)
            reflected=w.read_reflection(private/"vs-combined.spv")
            category=final_offset_category(reflected,layouts[0],"vs")
            modes=all_modes(private/"combined.hlsl",private/"combined-cb-options",1,"gt_vs_main",
                            lambda ref:w.offsets(ref,layouts[0],"vs"),True)
            return result,block,("combined",category,modes)
        except Exception:return result,block,("combined","unobserved",{k:"tool_unproven" for k in MODES})
    return result,block,None

def summarize_probes(audits,phases):
    kinds=Counter();causes={k:Counter() for k in ("named","combined")}
    options={k:{m:Counter() for m in MODES} for k in causes}
    recovered=Counter()
    for kind,category,modes in audits:
        need(kind in causes and category in BASE_STATES and set(modes)==set(MODES))
        need(all(v in MODE_STATES for v in modes.values()))
        kinds[kind]+=1;causes[kind][category]+=1
        for name,status in modes.items():options[kind][name][status]+=1
        if "strict_offsets_pass" in modes.values():recovered[kind]+=1
    need(kinds["named"]==phases.get("parameter_binding",0)
         and kinds["combined"]==phases.get("vertex_offsets",0))
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        cb_failure_population=dict(kinds),cb_first_failure_categories={k:dict(v) for k,v in causes.items()},
        cb_option_states={k:{m:dict(v) for m,v in modes.items()} for k,modes in options.items()},
        cb_failures_with_any_strict_offset_counterfactual=dict(recovered),counterfactuals_admitted=0,
        original_hlsl_source_unchanged=True,shader_program_parity_proven=False)

def compare(args,q):
    import UnityPy
    counts,rows,catalog,_=retained()
    pin=rows[seq.PROVIDER];subset={seq.PROVIDER:pin}
    a.ex.verify_original(args.source,subset)
    try:
        q["phase"]="private_source_selection"
        codes={};trees=[];weights=Counter()
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            env=UnityPy.load(str(d.provider_path(args.source)))
            anchor=r.local_anchor(seq.observe(env,seq.PROVIDER,catalog,counts[seq.PROVIDER]))
            need(len(anchor)==10)
            for ident in anchor:
                obj=env.file.objects.get(ident)
                need(obj is not None and seq.d.prior.native_id(obj,ident,seq.a.TARGET))
                tree=obj.read_typetree(check_read=True);local={};pairs,weight=t.collect(tree,local)
                need(all(len(v)==len(f)==1 for v,f in pairs))
                for k,code in local.items():
                    need(k not in codes or codes[k]==code);codes[k]=code
                trees.append((tree,(len(pairs),len(local))));weights.update(weight)
            del env
        need(len(codes)==27 and sum(weights.values())==34 and sum(n for _,(n,_) in trees)==17)
        q["phase"]="private_stage_regeneration"
        with tempfile.TemporaryDirectory(prefix="gt-terrain-private-first-failure-") as tmp:
            private=Path(tmp);program_dirs={}
            for i,(k,code) in enumerate(sorted(codes.items())):
                folder=private/f"program-{i:03d}";folder.mkdir(mode=0o700)
                result=w.translate(code,k[0],folder)
                need(result.get("dxbc_sha256")==k[1].hex() and result.get("stage")==k[0]
                    and t.result_state(result)=="roundtrip_vulkan11_valid")
                program_dirs[(k[0],k[1].hex())]=folder
            q["distinct_private_programs_staged"]=27
            q["phase"]="independent_original_pass_diagnosis"
            groups=[];audits=[]
            with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
                for si,(tree,(npass,ndistinct)) in enumerate(trees):
                    parsed=tree["m_ParsedForm"]
                    tables=[gap.records(s) for p,s in gap.decoded_platforms(tree) if p==4]
                    need(len(tables)==1)
                    pairs,orphans,passes,distinct=w.enumerate_all(parsed,tables[0],variants=gap.stage_variants,
                        permutation=w.variant_key,linker=gap.linked_program,topology=(npass,npass,0,ndistinct))
                    need(not orphans and all(k in program_dirs for k in distinct))
                    routes,_=w.keyword_routes(parsed,pairs,orphans,passes);w.one_empty_route(routes,passes)
                    layout,props=w.shaderlab_layout(parsed,passes,
                        expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),
                        allow_next23b_texture_hdr_flags=True)
                    need(props["original_render_states_serialized"]==npass)
                    folder=private/f"shader-{si:03d}";folder.mkdir(mode=0o700)
                    results=[];blocks=[]
                    for i,pair in enumerate(pairs):
                        p=folder/f"pass-{i:03d}";p.mkdir(mode=0o700)
                        result,block,audit=diagnose_and_probe(pair,passes,tables[0],p,program_dirs)
                        if audit is not None:audits.append(audit)
                        results.append(result)
                        if block is not None:blocks.append(block)
                    state="pass_blocked"
                    if len(blocks)==npass:
                        try:
                            text=w.attach(layout,blocks)
                            target=folder/"candidate.shader";target.write_text(text,encoding="utf-8")
                            need(target.read_text(encoding="utf-8")==text)
                            state="all_passes_candidate_compiled"
                        except Exception:state="wrapper_attachment_blocked"
                    groups.append((results,state,props["original_authored_property_count"]))
            q.update(d.summarize(groups))
            q.update(summarize_probes(audits,q["original_pass_first_failure_phases"]))
        q["private_scratch_removed"]=not private.exists();need(q["private_scratch_removed"])
    finally:
        a.ex.verify_original(args.source,subset)
        q.update(source_unchanged=True,verified_source_owners=1,verified_source_bytes=pin["bytes"])
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CB_COUNTERFACTUAL",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="cb_counterfactual_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CB_COUNTERFACTUAL "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
