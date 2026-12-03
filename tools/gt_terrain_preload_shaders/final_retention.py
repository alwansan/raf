"""Localize final corrected pair failure and test bounded retention options.
Only strict original offsets, validation and interfaces count as CPU success.
No ShaderLab admission, raw output, or production changes.
"""
import argparse,contextlib,json,os,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import padding_reflection as pr
pp,p,cb,d,w,t,gap,r,seq,a,need=pr.pp,pr.p,pr.cb,pr.d,pr.w,pr.t,pr.gap,pr.r,pr.seq,pr.a,pr.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-padding-reflection-actual-47050652230.json"
RECEIPT_SHA="1f5e3f6a70b14eb20e6f3ee2c21683aed9c888fa"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_FINAL_RETENTION"
MODES=("default","affected_no_optimization","both_no_optimization","both_hlsl_offsets_no_optimization")
PHASES={stage+"_"+phase for stage in ("vertex","fragment") for phase in ("compile","validate","reflection","offsets")}
PHASES|={"pair_interface","strict_pair_pass","source_contract","not_needed"}
CAUSES=set(p.BASE_STATES)|{"none","fixed_phase_failure","entrypoint_mismatch"}
def retained():
    plan=pr.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47050652230 and h["job"]==144061435988 and h["conclusion"]=="success"
        and h["new_controls_passed"]==12 and q["status"]==pr.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["corrected_reflection_causes"]=={"missing_block":3}
        and q["corrected_option_states"]=={k:{"strict_offsets_pass":3} for k in pr.MODES}
        and q["corrected_raw_load_census_totals"]["source_cb_missing_reflection_with_raw_reads"]==14
        and q["corrected_raw_load_census_totals"]["source_cb_unparsed_access_count"]==0
        and q["corrected_full_pair_states"]=={"stage_local_strict_pair_blocked":3}
        and q["corrected_strict_full_pair_passes"]==q["counterfactuals_admitted"]==0
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["shader_program_parity_proven"] is False)
    return plan

def flags(mode,stage,affected):
    need(mode in MODES and stage in (0,1) and affected in (0,1))
    if mode=="default" or (mode=="affected_no_optimization" and stage!=affected):return []
    if mode=="both_hlsl_offsets_no_optimization":return ["--hlsl-offsets","-Od"]
    return ["-Od"]

def final_attempt(source,folder,layouts,vs,fs,mode,affected):
    folder.mkdir(mode=0o700)
    hlsl=folder/"combined.hlsl";hlsl.write_text(source,encoding="utf-8")
    reflected=[];n=0;phase="source_contract";cause="fixed_phase_failure"
    try:
        for i,(stage,suffix,macro,entry,label) in enumerate(
                (("vs","vert","VERTEX","gt_vs_main","vertex"),("fs","frag","FRAGMENT","gt_fs_main","fragment"))):
            binary=folder/(stage+"-combined.spv")
            phase=label+"_compile"
            d.run_tool(["glslangValidator","-V","-D","--target-env","vulkan1.1",
                "--auto-map-bindings",*flags(mode,1-i,affected),"-S",suffix,"-e",entry,
                "-DSHADER_STAGE_"+macro+"=1","-o",str(binary),str(hlsl)],compiler=True)
            phase=label+"_validate"
            d.run_tool(["spirv-val","--target-env","vulkan1.1",str(binary)])
            phase=label+"_reflection";data=w.read_reflection(binary)
            if [r["name"] for r in data["entryPoints"]]!=[entry]:
                return (phase,"entrypoint_mismatch"),None
            phase=label+"_offsets"
            try:n+=w.offsets(data,layouts[i],stage)
            except Exception:
                return (phase,p.final_offset_category(data,layouts[i],stage)),None
            reflected.append(data)
        phase="pair_interface"
        result=w.compare_interfaces(*reflected,w.read_reflection(vs/"varying-bound.spv"),
            w.read_reflection(fs/"varying-bound.spv"),w.read_reflection(vs/"mesh-input-bound.spv"))
        need(hlsl.read_text()==source)
        return ("strict_pair_pass","none"),dict(result,entrypoints=2,reflected_original_offsets=n)
    except Exception:
        return (phase,cause),None

def final_matrix(source,folder,layouts,vs,fs,affected):
    outcomes={};success=None
    for mode in MODES:
        if success is not None:
            outcomes[mode]=("not_needed","none");continue
        state,result=final_attempt(source,folder/("final-retention-"+mode),layouts,vs,fs,mode,affected)
        outcomes[mode]=state
        if result is not None:success=result
    return outcomes,success

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    audit=[];original=pr.probe
    def observe(pair,passes,table,private,program_dirs,bound,stage,buffers):
        def intercept(source,folder,layouts,vs,fs):
            need(not audit)
            outcomes,success=final_matrix(source,folder,layouts,vs,fs,stage)
            audit.append(outcomes)
            if success is None:raise ValueError("final_retention_strict_pair_blocked")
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
    counts={k:Counter() for k in MODES};causes={k:Counter() for k in MODES}
    states=Counter();first_success=Counter();observed=0
    for pair,outcomes in audits:
        need(pair in pp.PAIR_STATES)
        states[pair]+=1
        if not outcomes:
            need(pair in ("not_attempted","binding_or_source_contract_blocked"));continue
        need(set(outcomes)==set(MODES));observed+=1;winner=None
        for mode in MODES:
            phase,cause=outcomes[mode]
            need(phase in PHASES and cause in CAUSES)
            need((phase=="not_needed")==(winner is not None))
            need((cause=="none")== (phase in ("strict_pair_pass","not_needed")))
            counts[mode][phase]+=1;causes[mode][cause]+=1
            if phase=="strict_pair_pass":winner=mode;first_success[mode]+=1
        need((winner is not None)==(pair=="stage_local_strict_pair_pass"))
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        final_retention_probe_population=len(audits),final_retention_matrices_observed=observed,
        final_retention_mode_phases={k:dict(x) for k,x in counts.items()},
        final_retention_mode_causes={k:dict(x) for k,x in causes.items()},
        final_retention_pair_states=dict(states),final_retention_first_success_modes=dict(first_success),
        final_retention_strict_pair_passes=sum(first_success.values()),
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
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_FINAL_RETENTION",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="final_retention_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_FINAL_RETENTION "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
