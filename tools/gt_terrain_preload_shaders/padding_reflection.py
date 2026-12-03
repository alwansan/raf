"""Diagnose strict reflection after source-read-proven padding correction.
Original admission stays blocked. Only private corrected HLSL is tested.
"""
import argparse,contextlib,json,os,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import padding_pair as pp
p,lp,v,cb,d,w,t,gap,r,seq,a,need=pp.p,pp.lp,pp.v,pp.cb,pp.d,pp.w,pp.t,pp.gap,pp.r,pp.seq,pp.a,pp.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-padding-pair-actual-47049349692.json"
RECEIPT_SHA="98a849f977ee90c4806c269ea50cae1b22bfe375"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_PADDING_REFLECTION"
MODES=("no_optimization","hlsl_offsets_no_optimization")
CAUSES=set(p.BASE_STATES)|{"entrypoint_mismatch","reflection_unavailable","strict_offsets_pass","trial_unproven"}
CENSUS_FIELDS=("source_cb_missing_reflection_count","source_cb_missing_reflection_with_raw_reads",
               "source_cb_missing_reflection_without_raw_reads","source_cb_unparsed_access_count")
PAIR_STATES=pp.PAIR_STATES
def retained():
    plan=pp.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47049349692 and h["job"]==144057026186 and h["conclusion"]=="success"
        and h["new_controls_passed"]==12 and q["status"]==pp.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["padding_named_stage_states"]=={"reflection_or_offsets_failed":3}
        and q["padding_read_proof_rejection_categories"]=={}
        and q["padding_full_pair_states"]=={"not_attempted":3}
        and q["padding_strict_full_pair_passes"]==q["counterfactuals_admitted"]==0
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["shader_program_parity_proven"] is False)
    return plan

def reflection_cause(reflection,buffers):
    if type(reflection) is not dict:return "reflection_unavailable"
    try:
        if [x.get("name") for x in reflection.get("entryPoints",[])]!=["main"]:
            return "entrypoint_mismatch"
        cb.verify_offsets(reflection,buffers)
    except Exception as exc:return p.base_category(exc)
    return "strict_offsets_pass"

def census(raw,reflection,buffers):
    try:
        counts=cb.original_source_cb_reflection_missing_census(raw,reflection,buffers)
        result={k:counts[k] for k in CENSUS_FIELDS}
        need(all(type(x) is int and x>=0 for x in result.values()))
        need(result[CENSUS_FIELDS[0]]==result[CENSUS_FIELDS[1]]+result[CENSUS_FIELDS[2]])
        return result
    except Exception:return None

def probe(pair,passes,table,private,program_dirs,bound,stage,buffers):
    category,stats=v.named_probe(bound)
    if not pp.eligible(category,stats):return ("trial_unproven",None,{},"not_attempted")
    status=lp.guarded_trial(bound,stage,buffers)
    if status!="reflection_or_offsets_failed":return ("trial_unproven",None,{},"not_attempted")
    folder=bound/"padding-proof-counterfactual";source=folder/"candidate.hlsl";binary=folder/"candidate.spv"
    raw=(bound/"resource-bound.hlsl").read_text()
    need(source.read_text()==cb.rebind_constant_buffers(raw,buffers,original_array_padding_zero=True))
    need(source.read_text()!=cb.rebind_constant_buffers(raw,buffers))
    d.run_tool(["spirv-val","--target-env","vulkan1.1",str(binary)])
    try:reflection=w.read_reflection(binary)
    except Exception:reflection=None
    cause=reflection_cause(reflection,buffers)
    counts=census(raw,reflection,buffers) if reflection is not None else None
    modes={}
    chosen=None
    options=private/"corrected-padding-options";options.mkdir(mode=0o700)
    for name in MODES:
        modes[name]=p.run_mode(source,options,stage,"main",name,lambda ref:cb.verify_offsets(ref,buffers))
        if modes[name]=="strict_offsets_pass" and chosen is None:chosen=name
    pair_state="not_attempted"
    if chosen is not None:
        # Keep default trial unchanged. Copy only the strictly checked
        # counterfactual into a fresh scratch tree for the full-pair helper.
        alt=private/"checked-corrected-input";alt.mkdir(mode=0o700)
        (alt/"resource-bound.hlsl").write_text(raw)
        dest=alt/"padding-proof-counterfactual";dest.mkdir(mode=0o700)
        (dest/"candidate.hlsl").write_bytes(source.read_bytes())
        (dest/"candidate.spv").write_bytes((options/(chosen+".spv")).read_bytes())
        pair_state=pp.full_pair(pair,passes,table,private,program_dirs,alt,stage,buffers)
    return cause,counts,modes,pair_state

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    failures=[];original=cb.verify_named_constant_buffers
    def observe(bound,stage,buffers,**kwargs):
        try:return original(bound,stage,buffers,**kwargs)
        except Exception as exc:
            failures.append((bound,stage,buffers,p.base_category(exc)));raise
    with patch.object(cb,"verify_named_constant_buffers",side_effect=observe):
        result,block=d.diagnose_pass(pair,passes,table,private,program_dirs)
    if result[0]!="parameter_binding":return result,block,None
    audit=("trial_unproven",None,{},"not_attempted")
    if len(failures)==1 and failures[0][3]=="named_validation":
        bound,stage,buffers,_=failures[0]
        try:audit=probe(pair,passes,table,private,program_dirs,bound,stage,buffers)
        except Exception:pass
    return result,block,audit

def summarize_probes(audits,phases):
    causes=Counter();totals=Counter();counts_observed=0
    modes={k:Counter() for k in MODES};pairs=Counter();full_options=0
    need(len(audits)==phases.get("parameter_binding",0))
    for cause,counts,options,pair in audits:
        need(cause in CAUSES and pair in PAIR_STATES)
        need(set(options)==set(MODES) or (cause=="trial_unproven" and not options))
        need(all(x in p.MODE_STATES for x in options.values()))
        need((pair!="not_attempted")==("strict_offsets_pass" in options.values()))
        causes[cause]+=1;pairs[pair]+=1
        for k,x in options.items():modes[k][x]+=1
        full_options+=int(bool(options))
        if counts is not None:
            need(set(counts)==set(CENSUS_FIELDS) and all(type(x) is int and x>=0 for x in counts.values()))
            need(counts[CENSUS_FIELDS[0]]==counts[CENSUS_FIELDS[1]]+counts[CENSUS_FIELDS[2]])
            totals.update(counts);counts_observed+=1
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        corrected_padding_probe_population=len(audits),corrected_reflection_causes=dict(causes),
        corrected_raw_load_censuses_observed=counts_observed,corrected_raw_load_census_totals=dict(totals),
        corrected_option_passes_probed=full_options,corrected_option_states={k:dict(x) for k,x in modes.items()},
        corrected_full_pair_states=dict(pairs),corrected_strict_full_pair_passes=pairs["stage_local_strict_pair_pass"],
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
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_PADDING_REFLECTION",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="padding_reflection_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_PADDING_REFLECTION "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
