"""Distinguish reflection/read failures from real combined interface drift.
CPU-only counterfactual: preserve original varying locations, never install.
No raw identifiers, shader source, locations, names or exception text emitted.
"""
import argparse,contextlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import wrapper_diagnose as d
w,t,gap,r,seq,a,need=d.w,d.t,d.gap,d.r,d.seq,d.a,d.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-wrapper-diagnose-actual-47043154016.json"
RECEIPT_SHA="fc61b2df946c4d94e638ea8ace2eedca386d15ce"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_INTERFACE_COUNTERFACTUAL"
SIDES=("mesh_inputs","vertex_outputs","fragment_inputs","fragment_outputs","pair")
STATES=("equal","relocation_only","missing_locations","extra_locations","type_or_array_drift","mixed_location_drift")
OUTCOMES=("reflection_read_unproven","reflection_schema_unproven","strict_compare_error_without_map_drift",
          "strict_compare_now_passes","other_interface_drift","location_counterfactual_pass",
          "location_counterfactual_blocked")
def retained():
    plan=d.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47043154016 and h["job"]==144036283151 and h["conclusion"]=="success"
        and h["new_controls_passed"]==14 and q["status"]==d.PASS
        and q["source_shader_documents"]==10 and q["source_passes"]==17
        and q["distinct_private_programs_staged"]==27 and q["independently_bound_stages"]==28
        and q["validated_entrypoints_before_first_failure"]==26 and q["source_bound_candidates"]==0
        and q["original_pass_first_failure_phases"]=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1}
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["shader_program_parity_proven"] is False)
    return plan

def map_state(actual,expected,subset=False):
    if subset:actual={k:v for k,v in actual.items() if k in expected}
    if actual==expected:return "equal"
    missing=set(expected)-set(actual);extra=set(actual)-set(expected)
    mismatch=any(actual[k]!=expected[k] for k in set(actual)&set(expected))
    if not subset and Counter(actual.values())==Counter(expected.values()) and (missing or extra or mismatch):
        return "relocation_only"
    if mismatch:return "type_or_array_drift"
    if missing and extra:return "mixed_location_drift"
    if missing:return "missing_locations"
    return "extra_locations"

def classify_maps(vs,fs,bvs,bfs,mesh):
    vi=w.interface(vs,"inputs");vo=w.interface(vs,"outputs")
    fi=w.interface(fs,"inputs");fo=w.interface(fs,"outputs")
    return (map_state(vi,w.interface(mesh,"inputs")),
            map_state(vo,w.interface(bvs,"outputs")),
            map_state(fi,w.interface(bfs,"inputs")),
            map_state(fo,w.interface(bfs,"outputs")),
            map_state(vo,fi,subset=True))

def eligible(states):
    return (len(states)==5 and states[0]==states[3]=="equal"
        and all(s in ("equal","relocation_only") for s in states[1:3])
        and "relocation_only" in states[1:3])

def explicit_stage(private,bound,pair,program_dirs,layouts,index):
    stage=("vs","fs")[index]
    source=w.rebind_constant_buffers((bound/"resource-bound.hlsl").read_text(),layouts[index])
    if index==0:
        source,_=w.restore_vertex_inputs(source,(program_dirs[pair["vs"]["program_ref"]]/"source.dxbc").read_bytes())
    source=w.pin_varying_locations(source,1-index)
    source,n=re.subn(r"\bmain(?=\s*\()","gt_"+stage+"_main",source);need(n==1)
    source=w.unity_resource_bindings(source,stage)
    # Ensure the only stage-source difference is retention of exact location attributes.
    need(w.unity_varying_semantics(source)==w.stage_source(private,bound,pair,program_dirs,layouts,index))
    return source

def probe(pair,private,program_dirs):
    vs,fs=private/"bound-stage-000",private/"bound-stage-001"
    try:
        reflected=[w.read_reflection(x) for x in (private/"vs-combined.spv",private/"fs-combined.spv",
                   vs/"varying-bound.spv",fs/"varying-bound.spv",vs/"mesh-input-bound.spv")]
    except Exception:return ("reflection_read_unproven",None)
    try:states=classify_maps(*reflected)
    except Exception:return ("reflection_schema_unproven",None)
    try:
        w.compare_interfaces(*reflected)
    except Exception:strict=False
    else:strict=True
    if strict:return ("strict_compare_now_passes",states)
    if all(s=="equal" for s in states):return ("strict_compare_error_without_map_drift",states)
    if not eligible(states):return ("other_interface_drift",states)
    try:
        rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(rows)==2 and [row["stage"] for row in rows]==[1,0])
        need(all((row["subshader"],row["pass"])==(pair["subshader"],pair["pass"]) for row in rows))
        layouts=w.paired_uniform_layouts(rows)
        v=explicit_stage(private,vs,pair,program_dirs,layouts,0)
        f=explicit_stage(private,fs,pair,program_dirs,layouts,1)
        source=w.combine_stages(v,f)
        folder=private/"cpu-location-counterfactual";folder.mkdir(mode=0o700)
        result=w.final_pair(source,folder,layouts,vs,fs)
        need(result["entrypoints"]==2)
        # CPU-only attribute candidate; never use as ShaderLab or as an admission.
        return ("location_counterfactual_pass",states)
    except Exception:return ("location_counterfactual_blocked",states)

def summarize_probes(audits,phases):
    need(len(audits)==phases.get("pair_interface",0) and 0<=len(audits)<=17)
    outcomes=Counter();sides={s:Counter() for s in SIDES}
    for outcome,states in audits:
        need(outcome in OUTCOMES)
        if states is None:need(outcome in OUTCOMES[:2])
        else:
            need(outcome not in OUTCOMES[:2] and len(states)==5 and all(x in STATES for x in states))
            if outcome.startswith("location_counterfactual"):need(eligible(states))
            for side,state in zip(SIDES,states,strict=True):sides[side][state]+=1
        outcomes[outcome]+=1
    measured=sum(sides[SIDES[0]].values())
    need(all(sum(x.values())==measured for x in sides.values()))
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        pair_interface_failures_probed=len(audits),pair_interface_maps_observed=measured,
        interface_probe_outcomes=dict(outcomes),interface_side_state_counts={k:dict(v) for k,v in sides.items()},
        cpu_location_counterfactual_attempts=outcomes["location_counterfactual_pass"]+outcomes["location_counterfactual_blocked"],
        cpu_location_counterfactual_passes=outcomes["location_counterfactual_pass"],
        cpu_attribute_candidates_admitted_to_shaderlab=0,shader_program_parity_proven=False)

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
                        result,block=d.diagnose_pass(pair,passes,tables[0],p,program_dirs)
                        if result[0]=="pair_interface":audits.append(probe(pair,p,program_dirs))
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
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_INTERFACE_COUNTERFACTUAL",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="interface_probe_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_INTERFACE_COUNTERFACTUAL "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
