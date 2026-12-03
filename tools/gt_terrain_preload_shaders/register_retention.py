"""CPU counterfactual: retain authenticated original uniform register mappings.
No guessed descriptor ordinals, no strict acceptance change, no Unity import.
"""
import argparse,contextlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import final_retention as fr
pr,pp,p,cb,d,w,t,gap,r,seq,a,need=fr.pr,fr.pp,fr.p,fr.cb,fr.d,fr.w,fr.t,fr.gap,fr.r,fr.seq,fr.a,fr.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-final-retention-actual-47051915108.json"
RECEIPT_SHA="1c7500b7079be76c9e830cda280029c4024abd10"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_REGISTER_RETENTION"
MODES=("affected_no_optimization","both_no_optimization")
PHASES=fr.PHASES|{"exact_register_map"}
CAUSES=fr.CAUSES|{"original_register_map_mismatch","source_register_contract"}
PREFIX="\n#if defined(SHADER_STAGE_VERTEX) && !defined(SHADER_STAGE_FRAGMENT)\n"
MIDDLE="\n#elif defined(SHADER_STAGE_FRAGMENT) && !defined(SHADER_STAGE_VERTEX)\n"
SUFFIX="\n#else\n#error exact_single_stage_required\n#endif\n"
HEADER=re.compile(r"(?m)^cbuffer ([A-Za-z_]\w*)(?:\s*:\s*register\(b([0-9]+)\))?\s*(?=\{)")
def retained():
    plan=fr.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47051915108 and h["job"]==144065692954 and h["conclusion"]=="success"
        and h["plan_conclusion"]=="failure" and h["plan_failure"]=="unsafe_or_oversized_plan_document"
        and h["new_controls_passed"]==12 and q["status"]==fr.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["final_retention_mode_causes"]["default"]=={"buffer_lookup_missing":3}
        and all(q["final_retention_mode_causes"][k]=={"descriptor_collision":3} for k in fr.MODES[1:])
        and q["final_retention_matrices_observed"]==3 and q["final_retention_strict_pair_passes"]==0
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["counterfactuals_admitted"]==0 and q["shader_program_parity_proven"] is False)
    return plan

def expected_bindings(layout,stage):
    need(stage in ("vs","fs"))
    out={}
    for row in layout:
        name=row["name"]
        if name=="$Globals":name=f"gt_{stage}_raft921_cb{row['source_slot']}_Globals"
        binding=row["translated_binding"]
        need(type(name) is str and re.fullmatch(r"[A-Za-z_]\w*",name) is not None
             and type(binding) is int and 0<=binding<=65535 and name not in out
             and binding not in out.values())
        out[name]=binding
    return out

def pin_stage(source,layout,stage):
    expected=expected_bindings(layout,stage)
    matches=list(HEADER.finditer(source))
    names=[m[1] for m in matches]
    need(len(names)==len(set(names)) and set(expected)<=set(names))
    # A previously explicit mapping must already agree with its original.
    occupied={}
    for m in matches:
        name=m[1];slot=m[2]
        if name in expected:
            need(slot is None or int(slot)==expected[name])
            slot=expected[name]
        elif slot is not None:slot=int(slot)
        if slot is not None:
            need(slot not in occupied);occupied[slot]=name
    def replace(m):
        name=m[1]
        if name not in expected:return m[0]
        return f"cbuffer {name} : register(b{expected[name]}) "
    pinned=HEADER.sub(replace,source)
    # Only the bounded header text changes; original fields and shader code remain exact.
    need(HEADER.sub(lambda m:"cbuffer "+m[1]+" ",pinned)==HEADER.sub(lambda m:"cbuffer "+m[1]+" ",source))
    return pinned

def pin_pair(source,layouts):
    need(source.startswith(PREFIX) and source.endswith(SUFFIX) and source.count(MIDDLE)==1 and len(layouts)==2)
    v,f=source[len(PREFIX):-len(SUFFIX)].split(MIDDLE)
    pinned=PREFIX+pin_stage(v,layouts[0],"vs")+MIDDLE+pin_stage(f,layouts[1],"fs")+SUFFIX
    need(len(pinned)<=w.MAX_WRAPPER)
    return pinned

def exact_register_map(data,layout,stage):
    expected=expected_bindings(layout,stage)
    rows=data.get("ubos",[])
    need(type(rows) is list)
    slots=[(x["set"],x["binding"]) for x in rows]
    need(len(slots)==len(set(slots)))
    for name,binding in expected.items():
        matches=[x for x in rows if x.get("name")==name]
        need(len(matches)==1 and matches[0]["set"]==0 and matches[0]["binding"]==binding)
    return True

def matrix(source,folder,layouts,vs,fs,affected):
    try:pinned=pin_pair(source,layouts)
    except Exception:return {k:("source_contract","source_register_contract") for k in MODES},None
    outcomes={};success=None
    for mode in MODES:
        if success is not None:
            outcomes[mode]=("not_needed","none");continue
        dest=folder/("register-retention-"+mode)
        state,result=fr.final_attempt(pinned,dest,layouts,vs,fs,mode,affected)
        if result is not None:
            try:
                for index,stage in enumerate(("vs","fs")):
                    exact_register_map(w.read_reflection(dest/(stage+"-combined.spv")),layouts[index],stage)
            except Exception:
                state=("exact_register_map","original_register_map_mismatch");result=None
        outcomes[mode]=state
        if result is not None:success=result
    return outcomes,success

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    audit=[];original=pr.probe
    def observe(pair,passes,table,private,program_dirs,bound,stage,buffers):
        def intercept(source,folder,layouts,vs,fs):
            need(not audit)
            outcomes,success=matrix(source,folder,layouts,vs,fs,stage)
            audit.append(outcomes)
            if success is None:raise ValueError("register_retention_strict_pair_blocked")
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
        register_retention_probe_population=len(audits),register_retention_matrices_observed=observed,
        register_retention_mode_phases={k:dict(x) for k,x in counts.items()},
        register_retention_mode_causes={k:dict(x) for k,x in causes.items()},
        register_retention_pair_states=dict(states),register_retention_first_success_modes=dict(first_success),
        register_retention_strict_pair_passes=sum(first_success.values()),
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
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_REGISTER_RETENTION",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="register_retention_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_REGISTER_RETENTION "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
