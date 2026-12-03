"""Private source-bound layout diagnosis; no production or admission changes."""
import argparse,contextlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import cb_probe as p
cb,d,w,t,gap,r,seq,a,need=p.cb,p.d,p.w,p.t,p.gap,p.r,p.seq,p.a,p.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-cb-probe-actual-47045545774.json"
RECEIPT_SHA="ce58fc171a5f66e7960d9afad68fba75095b135a"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_CB_LAYOUT"
NAMED_STATES=("profile_unproven","other_validation","array_padding_overlap_candidate")
TRIALS=("not_eligible","proof_rejected","unchanged_candidate","compile_failed","validation_failed",
        "reflection_or_offsets_failed","strict_offsets_pass","tool_unproven")
MISSING_STATES=("declared_missing_reflection","not_declared_combined","declaration_ambiguous")
def retained():
    plan=p.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47045545774 and h["job"]==144044285649 and h["conclusion"]=="success"
        and h["new_controls_passed"]==10 and q["status"]==p.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["cb_first_failure_categories"]=={"combined":{"buffer_lookup_missing":1},"named":{"named_validation":3}}
        and q["cb_failures_with_any_strict_offset_counterfactual"]=={}
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["counterfactuals_admitted"]==0 and q["shader_program_parity_proven"] is False)
    return plan

def layout_state(profile):
    fields=("validator_overlap_pair_reflection_matches","validator_overlap_previous_original_array",
        "validator_overlap_current_synthetic_padding","compiled_synthetic_padding_within_original_array_span",
        "compiled_member_offsets_differ_original","compiled_array_strides_differ_original",
        "compiled_array_element_counts_differ_original")
    if type(profile) is not dict or any(type(profile.get(k)) is not int or profile[k]<0 for k in fields):
        return "profile_unproven"
    # This is an aggregate candidate, not proof of a unique offending block.
    if all(profile[k]>0 for k in fields[:4]) and all(profile[k]==0 for k in fields[4:]):
        return "array_padding_overlap_candidate"
    return "other_validation"

def guarded_trial(bound,stage,buffers):
    try:
        raw=(bound/"resource-bound.hlsl").read_text()
        old=(bound/"named-constant-buffers.hlsl").read_text()
        need(cb.rebind_constant_buffers(raw,buffers)==old)
        try:fixed=cb.rebind_constant_buffers(raw,buffers,original_array_padding_zero=True)
        except ValueError:return "proof_rejected"
        if fixed==old:return "unchanged_candidate"
        folder=bound/"padding-proof-counterfactual";folder.mkdir(mode=0o700)
        source=folder/"candidate.hlsl";source.write_text(fixed)
        binary=folder/"candidate.spv";suffix="vert" if stage==1 else "frag"
        try:d.run_tool(["glslangValidator","-V","-D","-S",suffix,"-e","main","-o",str(binary),str(source)],compiler=True)
        except Exception:return "compile_failed"
        try:d.run_tool(["spirv-val","--target-env","vulkan1.1",str(binary)])
        except Exception:return "validation_failed"
        try:
            data=w.read_reflection(binary)
            need([x.get("name") for x in data["entryPoints"]]==["main"])
            cb.verify_offsets(data,buffers)
        except Exception:return "reflection_or_offsets_failed"
        need((bound/"resource-bound.hlsl").read_text()==raw
             and (bound/"named-constant-buffers.hlsl").read_text()==old)
        return "strict_offsets_pass"
    except Exception:return "tool_unproven"

def named_probe(bound,stage,buffers):
    try:
        profile=json.loads((bound/"original-validator-layout-counts-private.json").read_text())
        state=layout_state(profile)
    except Exception:state="profile_unproven"
    return state,guarded_trial(bound,stage,buffers) if state=="array_padding_overlap_candidate" else "not_eligible"

def missing_state(source,name):
    need(type(source) is str and type(name) is str and re.fullmatch(r"[A-Za-z_]\w*",name) is not None)
    n=len(re.findall(r"(?m)^cbuffer\s+"+re.escape(name)+r"\b",source))
    return "declared_missing_reflection" if n==1 else "not_declared_combined" if n==0 else "declaration_ambiguous"

def missing_probe(private,pair):
    rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
    need(len(rows)==2 and [x["stage"] for x in rows]==[1,0]
         and all((x["subshader"],x["pass"])==(pair["subshader"],pair["pass"]) for x in rows))
    layout=w.paired_uniform_layouts(rows)[0]
    baseline=w.read_reflection(private/"bound-stage-000"/"named-constant-buffers.spv")
    final=w.read_reflection(private/"vs-combined.spv")
    source=(private/"combined.hlsl").read_text()
    raw=(private/"bound-stage-000"/"resource-bound.hlsl").read_text()
    original=rows[0]["source_constant_buffer_layouts"]
    cb.verify_offsets(baseline,original)
    census=cb.original_source_cb_reflection_missing_census(raw,baseline,original)
    need(census["source_cb_missing_reflection_count"]==0)
    names={x.get("name") for x in final.get("ubos",[])}
    findings=[]
    for item in layout:
        name=item["name"];is_global=name=="$Globals"
        if is_global:name=f"gt_vs_raft921_cb{item['source_slot']}_Globals"
        if name not in names:
            findings.append((missing_state(source,name),is_global))
    need(findings)
    return findings

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    failures=[];original=cb.verify_named_constant_buffers
    def observe(bound,stage,buffers,**kwargs):
        try:return original(bound,stage,buffers,**kwargs)
        except Exception as exc:
            failures.append((bound,stage,buffers,p.base_category(exc)))
            raise
    with patch.object(cb,"verify_named_constant_buffers",side_effect=observe):
        result,block=d.diagnose_pass(pair,passes,table,private,program_dirs)
    if result[0]=="parameter_binding":
        if len(failures)!=1 or failures[0][3]!="named_validation":
            return result,block,("named",("profile_unproven","not_eligible"))
        bound,stage,buffers,_=failures[0]
        return result,block,("named",named_probe(bound,stage,buffers))
    if result[0]=="vertex_offsets":
        try:findings=missing_probe(private,pair)
        except Exception:findings=None
        return result,block,("combined",findings)
    return result,block,None

def summarize_probes(audits,phases):
    population=Counter();profiles=Counter();trials=Counter();missing=Counter();globals_count=0;unobserved=0
    for kind,value in audits:
        need(kind in ("named","combined"));population[kind]+=1
        if kind=="named":
            state,trial=value
            need(state in NAMED_STATES and trial in TRIALS
                 and ((state=="array_padding_overlap_candidate")==(trial!="not_eligible")))
            profiles[state]+=1;trials[trial]+=1
        elif value is None:unobserved+=1
        else:
            need(type(value) is list and len(value)>0)
            for state,is_global in value:
                need(state in MISSING_STATES and type(is_global) is bool)
                missing[state]+=1;globals_count+=int(is_global)
    need(population["named"]==phases.get("parameter_binding",0)
         and population["combined"]==phases.get("vertex_offsets",0))
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        cb_layout_probe_population=dict(population),named_validation_layout_states=dict(profiles),
        guarded_padding_counterfactual_states=dict(trials),missing_combined_buffer_states=dict(missing),
        missing_combined_global_buffers=globals_count,missing_combined_passes_unobserved=unobserved,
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
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CB_LAYOUT",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="cb_layout_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CB_LAYOUT "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
