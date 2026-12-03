"""Source-read-proven array padding experiment, with full CPU pair verification.
No source mutation, validator waiver, Unity import or production admission.
"""
import argparse,contextlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import validator_stage_local as v
lp,p,cb,d,w,t,gap,r,seq,a,need=v.lp,v.p,v.cb,v.d,v.w,v.t,v.gap,v.r,v.seq,v.a,v.need
ip=v.ip
RECEIPT=seq.a.ROOT/"terrain-preload-shader-validator-stage-local-actual-47048111448.json"
RECEIPT_SHA="eec2e9dda3e80485c428b3838dbba2e972f10af3"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_PADDING_PAIR"
PROOF_ERRORS={
 "original_array_padding_source_full_vector_read_unproven":"full_vector_read",
 "original_array_padding_source_swizzle_unverifiable":"unverified_swizzle",
 "original_array_padding_source_constant_reserved_component_read":"constant_reserved_read",
 "original_array_padding_dynamic_read_not_proven":"dynamic_read_unproven",
 "original_array_padding_unparsed_raw_read":"unparsed_read",
}
STAGE_STATES=set(lp.TRIALS)|{"not_eligible"}
PAIR_STATES={"not_attempted","binding_or_source_contract_blocked","stage_local_strict_pair_blocked","stage_local_strict_pair_pass"}
def retained():
    plan=v.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47048111448 and h["job"]==144052854216 and h["conclusion"]=="success"
        and h["new_controls_passed"]==12 and q["status"]==v.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["named_validator_header_categories"]=={"member_overlap":3}
        and q["named_numeric_profiles_observed"]==3
        and q["named_numeric_profile_totals"]["compiled_synthetic_padding_within_original_array_span"]==12
        and q["named_numeric_profile_totals"]["compiled_member_offsets_differ_original"]==0
        and q["stage_local_strict_pair_passes"]==1
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["counterfactuals_admitted"]==0 and q["shader_program_parity_proven"] is False)
    return plan

def eligible(category,stats):
    return (category=="member_overlap" and stats is not None and v.numeric_profile(stats)==stats
        and stats["compiled_synthetic_padding_within_original_array_span"]>0
        and stats["compiled_member_offsets_match_original"]>0
        and all(stats[k]==0 for k in ("compiled_member_offsets_differ_original",
            "compiled_array_strides_differ_original","compiled_array_element_counts_differ_original")))
    # The gate establishes an opportunity, not the exact offending member.
    # Existing source-read proof still decides whether zero substitution is allowed.

def proof_category(exc):
    if type(exc) is ValueError and len(exc.args)==1 and type(exc.args[0]) is str:
        return PROOF_ERRORS.get(exc.args[0],"other_proof_failure")
    return "other_proof_failure"

def explicit_source(private,bound,pair,program_dirs,layouts,index,affected_stage):
    if 1-index!=affected_stage:
        return ip.explicit_stage(private,bound,pair,program_dirs,layouts,index)
    stage=("vs","fs")[index]
    raw=(bound/"resource-bound.hlsl").read_text()
    source=cb.rebind_constant_buffers(raw,layouts[index],original_array_padding_zero=True)
    need(source!=cb.rebind_constant_buffers(raw,layouts[index]))
    if index==0:
        source,_=w.restore_vertex_inputs(source,(program_dirs[pair["vs"]["program_ref"]]/"source.dxbc").read_bytes())
    source=w.pin_varying_locations(source,1-index)
    source,n=re.subn(r"\bmain(?=\s*\()","gt_"+stage+"_main",source);need(n==1)
    return w.unity_resource_bindings(source,stage)

def full_pair(pair,passes,table,private,program_dirs,bound,affected_stage,buffers):
    # Re-run the original binder on a fresh private pass. Substitute only the
    # independently compiled, validated, exact-offset candidate for the one
    # proven stage, after matching the entire raw resource input and layout.
    try:
        old=(bound/"resource-bound.hlsl").read_bytes()
        checked=bound/"padding-proof-counterfactual"
        source=checked/"candidate.hlsl";binary=checked/"candidate.spv"
        need(source.is_file() and binary.is_file() and not source.is_symlink() and not binary.is_symlink())
        fresh=private/"padding-full-pair";fresh.mkdir(mode=0o700)
        original=cb.verify_named_constant_buffers;used=0
        def verify(folder,stage,layout,**kwargs):
            nonlocal used
            if stage!=affected_stage:return original(folder,stage,layout,**kwargs)
            need(used==0 and kwargs=={"original_hlsl_offsets":False}
                 and layout==buffers and (folder/"resource-bound.hlsl").read_bytes()==old)
            regenerated=cb.rebind_constant_buffers(old.decode("utf-8"),layout,original_array_padding_zero=True)
            need(regenerated==source.read_text())
            hlsl=folder/"named-constant-buffers.hlsl";hlsl.write_text(regenerated)
            spv=hlsl.with_suffix(".spv");spv.write_bytes(binary.read_bytes())
            d.run_tool(["spirv-val","--target-env","vulkan1.1",str(spv)])
            data=w.read_reflection(spv)
            need([row.get("name") for row in data["entryPoints"]]==["main"])
            count=cb.verify_offsets(data,layout);used+=1;return count
        with patch.object(cb,"verify_named_constant_buffers",side_effect=verify):
            result=w.stage_parameter_records([pair],[],passes,table,fresh,program_dirs)
        need(used==1 and result["original_variant_stages_with_parameter_records"]==2
            and result["named_constant_buffer_candidate_stages_vulkan11_valid"]==2
            and result["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==2
            and result["vertex_variants_with_verified_mesh_inputs"]==1)
        rows=json.loads((fresh/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(rows)==2 and [x["stage"] for x in rows]==[1,0]
             and all((x["subshader"],x["pass"])==(pair["subshader"],pair["pass"]) for x in rows))
        layouts=w.paired_uniform_layouts(rows)
        vs,fs=fresh/"bound-stage-000",fresh/"bound-stage-001"
        vert=explicit_source(fresh,vs,pair,program_dirs,layouts,0,affected_stage)
        frag=explicit_source(fresh,fs,pair,program_dirs,layouts,1,affected_stage)
        joined=v.stage_local_source(vert,frag)
    except Exception:return "binding_or_source_contract_blocked"
    try:
        result=w.final_pair(joined,fresh,layouts,vs,fs)
        need(result["entrypoints"]==2)
        return "stage_local_strict_pair_pass"
    except Exception:return "stage_local_strict_pair_blocked"

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    failures=[];original=cb.verify_named_constant_buffers
    def observe(bound,stage,buffers,**kwargs):
        try:return original(bound,stage,buffers,**kwargs)
        except Exception as exc:
            failures.append((bound,stage,buffers,p.base_category(exc)));raise
    with patch.object(cb,"verify_named_constant_buffers",side_effect=observe):
        result,block=d.diagnose_pass(pair,passes,table,private,program_dirs)
    if result[0]!="parameter_binding":return result,block,None
    audit=("not_eligible","none","not_attempted")
    if len(failures)!=1 or failures[0][3]!="named_validation":
        return result,block,audit
    bound,stage,buffers,_=failures[0]
    category,stats=v.named_probe(bound)
    if not eligible(category,stats):return result,block,audit
    # Ask the same existing strict read-proof helper directly, with no
    # fallback if the original program may read an unnamed reserved lane.
    try:
        raw=(bound/"resource-bound.hlsl").read_text()
        cb.rebind_constant_buffers(raw,buffers,original_array_padding_zero=True)
    except Exception as exc:
        return result,block,("proof_rejected",proof_category(exc),"not_attempted")
    state=lp.guarded_trial(bound,stage,buffers)
    if state!="strict_offsets_pass":
        return result,block,(state,"other_proof_failure" if state=="proof_rejected" else "none","not_attempted")
    pair_state=full_pair(pair,passes,table,private,program_dirs,bound,stage,buffers)
    return result,block,(state,"none",pair_state)

def summarize_probes(audits,phases):
    stages=Counter();proofs=Counter();pairs=Counter()
    need(len(audits)==phases.get("parameter_binding",0))
    for stage,proof,pair in audits:
        need(stage in STAGE_STATES and proof in {"none","other_proof_failure",*PROOF_ERRORS.values()}
            and pair in PAIR_STATES)
        need((proof!="none")==(stage=="proof_rejected"))
        need((pair!="not_attempted")==(stage=="strict_offsets_pass"))
        stages[stage]+=1;pairs[pair]+=1
        if proof!="none":proofs[proof]+=1
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        padding_probe_population=len(audits),padding_named_stage_states=dict(stages),
        padding_read_proof_rejection_categories=dict(proofs),padding_full_pair_states=dict(pairs),
        padding_strict_full_pair_passes=pairs["stage_local_strict_pair_pass"],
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
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_PADDING_PAIR",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="padding_pair_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_PADDING_PAIR "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
