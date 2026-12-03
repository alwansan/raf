"""Classify retained pair interface differences and test guarded dead-interface cleanup.
Only bounded CPU tools and exact original offsets, bindings and interfaces.
"""
import argparse,contextlib,json,os,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import register_retention as rr
fr,pr,pp,p,cb,d,w,t,gap,r,seq,a,need=rr.fr,rr.pr,rr.pp,rr.p,rr.cb,rr.d,rr.w,rr.t,rr.gap,rr.r,rr.seq,rr.a,rr.need
ip=pr.v.ip
RECEIPT=seq.a.ROOT/"terrain-preload-shader-register-retention-actual-47053318835.json"
RECEIPT_SHA="76fc4dae168f824856b89c12f960ef0e37f75950"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_RETAINED_INTERFACE"
MODES=("affected_no_optimization","both_no_optimization")
SIDES=("mesh_inputs","vertex_outputs","fragment_inputs","fragment_outputs")
STATES=set(ip.STATES)
TRIALS={"not_eligible","tool_unavailable","cleanup_failed","validation_failed",
        "reflection_or_contract_failed","strict_pair_pass","unobserved"}
def retained():
    plan=rr.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47053318835 and h["job"]==144070416713 and h["conclusion"]=="success"
        and h["plan_run"]==47053318776 and h["new_controls_passed"]==12 and q["status"]==rr.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["register_retention_matrices_observed"]==3
        and all(q["register_retention_mode_phases"][k]=={"pair_interface":3} for k in MODES)
        and q["register_retention_strict_pair_passes"]==q["counterfactuals_admitted"]==0
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["shader_program_parity_proven"] is False)
    return plan

def classify(vs,fs,bvs,bfs,mesh):
    pairs=((w.interface(vs,"inputs"),w.interface(mesh,"inputs")),
           (w.interface(vs,"outputs"),w.interface(bvs,"outputs")),
           (w.interface(fs,"inputs"),w.interface(bfs,"inputs")),
           (w.interface(fs,"outputs"),w.interface(bfs,"outputs")))
    states=tuple(ip.map_state(x,y) for x,y in pairs)
    # An exact subset proof: no missing expected location or changed type/shape.
    safe=all(all(x.get(k)==v for k,v in y.items()) for x,y in pairs)
    return states,safe

def eligible(states,safe):
    return (safe is True and len(states)==4 and all(x in ("equal","extra_locations") for x in states)
            and "extra_locations" in states)

def strict_pair(data,layouts,bvs,bfs,mesh):
    need(len(data)==len(layouts)==2)
    n=0
    for i,(stage,entry) in enumerate((("vs","gt_vs_main"),("fs","gt_fs_main"))):
        need([x["name"] for x in data[i]["entryPoints"]]==[entry])
        n+=w.offsets(data[i],layouts[i],stage)
        rr.exact_register_map(data[i],layouts[i],stage)
    result=w.compare_interfaces(*data,bvs,bfs,mesh)
    return dict(result,entrypoints=2,reflected_original_offsets=n)

def cleanup(folder,layouts,refs):
    import subprocess
    try:
        help_=subprocess.run(["spirv-opt","--help"],capture_output=True,timeout=15,check=False)
        need(help_.returncode==0 and all(x in help_.stdout for x in
            (b"--preserve-bindings",b"--eliminate-dead-code-aggressive",b"--remove-unused-interface-variables")))
    except Exception:return "tool_unavailable",None
    data=[]
    for stage in ("vs","fs"):
        src=folder/(stage+"-combined.spv");dst=folder/(stage+"-cleanup.spv")
        try:
            d.run_tool(["spirv-opt","--target-env=vulkan1.1","--preserve-bindings",
                        "--eliminate-dead-code-aggressive","--remove-unused-interface-variables",
                        str(src),"-o",str(dst)])
        except Exception:return "cleanup_failed",None
        try:d.run_tool(["spirv-val","--target-env","vulkan1.1",str(dst)])
        except Exception:return "validation_failed",None
        try:data.append(w.read_reflection(dst))
        except Exception:return "reflection_or_contract_failed",None
    try:return "strict_pair_pass",strict_pair(data,layouts,*refs)
    except Exception:return "reflection_or_contract_failed",None

def inspect(source,folder,layouts,vs,fs,affected):
    try:
        pinned=rr.pin_pair(source,layouts)
        refs=(w.read_reflection(vs/"varying-bound.spv"),w.read_reflection(fs/"varying-bound.spv"),
              w.read_reflection(vs/"mesh-input-bound.spv"))
    except Exception:return {},None
    outcomes={};success=None
    for mode in MODES:
        dest=folder/("retained-interface-"+mode)
        phase,result=fr.final_attempt(pinned,dest,layouts,vs,fs,mode,affected)
        if phase[0] not in ("pair_interface","strict_pair_pass"):
            outcomes[mode]=(None,"unobserved");continue
        try:
            data=[w.read_reflection(dest/(stage+"-combined.spv")) for stage in ("vs","fs")]
            for i,stage in enumerate(("vs","fs")):rr.exact_register_map(data[i],layouts[i],stage)
            states,safe=classify(*data,*refs)
        except Exception:
            outcomes[mode]=(None,"unobserved");continue
        if result is not None:
            try:success=strict_pair(data,layouts,*refs)
            except Exception:outcomes[mode]=(states,"reflection_or_contract_failed");continue
            outcomes[mode]=(states,"strict_pair_pass");break
        if not eligible(states,safe):
            outcomes[mode]=(states,"not_eligible");continue
        trial,success=cleanup(dest,layouts,refs)
        outcomes[mode]=(states,trial)
        if success is not None:break
    return outcomes,success

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    audit=[];original=pr.probe
    def observe(pair,passes,table,private,program_dirs,bound,stage,buffers):
        def intercept(source,folder,layouts,vs,fs):
            need(not audit)
            outcomes,success=inspect(source,folder,layouts,vs,fs,stage)
            audit.append(outcomes)
            if success is None:raise ValueError("retained_interface_strict_pair_blocked")
            return success
        with patch.object(w,"final_pair",side_effect=intercept):
            return original(pair,passes,table,private,program_dirs,bound,stage,buffers)
    with patch.object(pr,"probe",side_effect=observe):
        result,block,prior=pr.diagnose_and_probe(pair,passes,table,private,program_dirs)
    if prior is None:return result,block,None
    need(len(audit)<=1)
    return result,block,(prior[3],audit[0] if audit else {})

def summarize_probes(audits,phases):
    need(len(audits)==phases.get("parameter_binding",0))
    sides={k:{side:Counter() for side in SIDES} for k in MODES}
    trials={k:Counter() for k in MODES};pairs=Counter();observed=Counter()
    for pair,outcomes in audits:
        need(pair in pp.PAIR_STATES and set(outcomes)<=set(MODES));pairs[pair]+=1
        if not outcomes:
            need(pair in ("not_attempted","binding_or_source_contract_blocked"));continue
        need(list(outcomes) in ([MODES[0]],list(MODES)))
        won=False
        for mode,(states,trial) in outcomes.items():
            need(not won and trial in TRIALS)
            if states is None:need(trial=="unobserved")
            else:
                need(len(states)==4 and all(x in STATES for x in states))
                observed[mode]+=1
                for side,state in zip(SIDES,states,strict=True):sides[mode][side][state]+=1
            if trial=="strict_pair_pass":won=True
            trials[mode][trial]+=1
        need(won==(pair=="stage_local_strict_pair_pass"))
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        retained_interface_probe_population=len(audits),retained_interface_maps_observed=dict(observed),
        retained_interface_side_states={k:{s:dict(x) for s,x in v.items()} for k,v in sides.items()},
        retained_interface_trial_states={k:dict(x) for k,x in trials.items()},
        retained_interface_pair_states=dict(pairs),retained_interface_strict_pair_passes=pairs["stage_local_strict_pair_pass"],
        counterfactuals_admitted=0,shader_program_parity_proven=False)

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
    parser=argparse.ArgumentParser();parser.add_argument("--source",type=Path,required=True);parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_RETAINED_INTERFACE",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="retained_interface_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_RETAINED_INTERFACE "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
