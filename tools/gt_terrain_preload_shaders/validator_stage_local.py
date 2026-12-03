"""Isolate original validator failures and try stage-local declarations.
Preserve original per-stage layouts and explicit locations, no Unity admission.
Only fixed aggregate counters leave the private temporary directory.
"""
import argparse,contextlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import cb_layout_probe as lp
p,cb,d,w,t,gap,r,seq,a,need=lp.p,lp.cb,lp.d,lp.w,lp.t,lp.gap,lp.r,lp.seq,lp.a,lp.need
ip=p.ip
RECEIPT=seq.a.ROOT/"terrain-preload-shader-cb-layout-probe-actual-47046828559.json"
RECEIPT_SHA="b76d3575d16fbe51af91b38145708fbc59450428"
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_VALIDATOR_STAGE_LOCAL"
PATTERNS=(
    ("member_overlap",r"overlaps previous member|overlap(?:s|ping)? (?:another |a )?member"),
    ("vector_straddle",r"straddl(?:e|es|ing)"),
    ("member_alignment",r"not aligned|alignment requirement|must be aligned|invalid alignment"),
    ("array_stride",r"array[ _-]?stride"),
    ("matrix_stride",r"matrix[ _-]?stride"),
    ("member_order",r"member.*(?:increasing|monotonic|ascending).*offset|offset.*(?:increasing|monotonic|ascending)"),
    ("block_layout_other",r"(?:uniform|storage) buffer layout|block layout|layout rules"),
    ("descriptor",r"descriptor set|binding.*(?:duplicate|collision|conflict)"),
    ("type_or_storage",r"storage class|type mismatch|invalid type|must be of type"),
    ("capability_or_extension",r"requires (?:one of|capability|extension)|capability.*(?:not allowed|required)|extension.*required"),
    ("instruction_or_id",r"invalid (?:opcode|instruction|id)|id.*(?:not defined|already defined)"),
)
CATEGORIES={k for k,_ in PATTERNS}|{"other_validator","log_unproven"}
TRIALS={"stage_local_strict_pair_pass","stage_local_strict_pair_blocked","source_contract_unproven"}
PROFILE_KEYS=("original_source_buffers_checked","compiled_member_offsets_match_original",
 "compiled_member_offsets_differ_original","compiled_array_strides_differ_original",
 "compiled_array_element_counts_differ_original","compiled_members_struct_or_array",
 "compiled_members_matrix","validator_overlap_pair_reflection_matches",
 "validator_overlap_previous_source_field","validator_overlap_current_source_field",
 "validator_overlap_previous_synthetic_padding","validator_overlap_current_synthetic_padding",
 "compiled_synthetic_padding_within_original_array_span",
 "compiled_synthetic_padding_within_original_struct_span","compiled_member_offsets_nonmonotonic")
def retained():
    plan=lp.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47046828559 and h["job"]==144048551049 and h["conclusion"]=="success"
        and h["new_controls_passed"]==12 and q["status"]==lp.PASS
        and q["prior_first_failure_population_reproduced"] is True
        and q["named_validation_layout_states"]=={"other_validation":3}
        and q["guarded_padding_counterfactual_states"]=={"not_eligible":3}
        and q["missing_combined_buffer_states"]=={"declared_missing_reflection":1}
        and q["missing_combined_global_buffers"]==1 and q["missing_combined_passes_unobserved"]==0
        and q["source_unchanged"] is q["private_scratch_removed"] is True
        and q["counterfactuals_admitted"]==0 and q["shader_program_parity_proven"] is False)
    return plan

def validator_category(raw):
    if type(raw) is not bytes or not 0<len(raw)<=65536:return "log_unproven"
    try:text=raw.decode("utf-8")
    except UnicodeError:return "log_unproven"
    # Only diagnostic header; never classify arbitrary shader names/instructions.
    line=next((l.lower() for l in text.splitlines() if re.match(r"^\s*error:",l,re.I)),None)
    if line is None:return "log_unproven"
    for key,pattern in PATTERNS:
        if re.search(pattern,line):return key
    return "other_validator"

def numeric_profile(data):
    if type(data) is not dict or any(type(data.get(k)) is not int or data[k]<0 for k in PROFILE_KEYS):
        return None
    return {k:data[k] for k in PROFILE_KEYS}

def named_probe(bound):
    try:
        path=bound/"original-validator-raw-private.log"
        need(path.is_file() and not path.is_symlink() and path.stat().st_size<=65536)
        category=validator_category(path.read_bytes())
    except Exception:category="log_unproven"
    try:
        path=bound/"original-validator-layout-counts-private.json"
        need(path.is_file() and not path.is_symlink() and path.stat().st_size<=65536)
        stats=numeric_profile(json.loads(path.read_text()))
    except Exception:stats=None
    return category,stats

def stage_local_source(vertex,fragment):
    # Exact text of each stage, no merged declaration, no renaming/material guess.
    for text,entry,other in ((vertex,"gt_vs_main","gt_fs_main"),(fragment,"gt_fs_main","gt_vs_main")):
        need(type(text) is str and 0<len(text)<=w.MAX_WRAPPER
             and not re.search(r"\bSHADER_STAGE_(?:VERTEX|FRAGMENT)\b",text)
             and len(re.findall(r"\b"+entry+r"\s*\(",text))==1
             and not re.search(r"\b"+other+r"\s*\(",text))
    joined=("\n#if defined(SHADER_STAGE_VERTEX) && !defined(SHADER_STAGE_FRAGMENT)\n"+vertex+
        "\n#elif defined(SHADER_STAGE_FRAGMENT) && !defined(SHADER_STAGE_VERTEX)\n"+fragment+
        "\n#else\n#error exact_single_stage_required\n#endif\n")
    need(len(joined)<=w.MAX_WRAPPER)
    return joined

def stage_trial(private,pair,program_dirs):
    try:
        findings=lp.missing_probe(private,pair)
        need(findings==[("declared_missing_reflection",True)])
        rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(rows)==2 and [x["stage"] for x in rows]==[1,0]
             and all((x["subshader"],x["pass"])==(pair["subshader"],pair["pass"]) for x in rows))
        layouts=w.paired_uniform_layouts(rows)
        vs,fs=private/"bound-stage-000",private/"bound-stage-001"
        v=ip.explicit_stage(private,vs,pair,program_dirs,layouts,0)
        f=ip.explicit_stage(private,fs,pair,program_dirs,layouts,1)
        source=stage_local_source(v,f)
        folder=private/"stage-local-cpu-counterfactual";folder.mkdir(mode=0o700)
    except Exception:return "source_contract_unproven"
    try:
        result=w.final_pair(source,folder,layouts,vs,fs)
        need(result["entrypoints"]==2)
        return "stage_local_strict_pair_pass"
    except Exception:return "stage_local_strict_pair_blocked"

def diagnose_and_probe(pair,passes,table,private,program_dirs):
    failures=[];original=cb.verify_named_constant_buffers
    def observe(bound,stage,buffers,**kwargs):
        try:return original(bound,stage,buffers,**kwargs)
        except Exception as exc:
            failures.append((bound,p.base_category(exc)))
            raise
    with patch.object(cb,"verify_named_constant_buffers",side_effect=observe):
        result,block=d.diagnose_pass(pair,passes,table,private,program_dirs)
    if result[0]=="parameter_binding":
        data=named_probe(failures[0][0]) if len(failures)==1 and failures[0][1]=="named_validation" else ("log_unproven",None)
        return result,block,("named",data)
    if result[0]=="vertex_offsets":
        return result,block,("combined",stage_trial(private,pair,program_dirs))
    return result,block,None

def summarize_probes(audits,phases):
    population=Counter();categories=Counter();profiles=Counter();profile_count=0;trials=Counter()
    for kind,value in audits:
        need(kind in ("named","combined"));population[kind]+=1
        if kind=="named":
            category,stats=value
            need(category in CATEGORIES)
            categories[category]+=1
            if stats is not None:
                need(type(stats) is dict and set(stats)==set(PROFILE_KEYS) and numeric_profile(stats)==stats)
                profiles.update(stats);profile_count+=1
        else:
            need(value in TRIALS);trials[value]+=1
    need(population["named"]==phases.get("parameter_binding",0)
         and population["combined"]==phases.get("vertex_offsets",0))
    return dict(prior_first_failure_population_reproduced=phases=={"pair_interface":13,"parameter_binding":3,"vertex_offsets":1},
        validator_stage_local_population=dict(population),named_validator_header_categories=dict(categories),
        named_numeric_profiles_observed=profile_count,named_numeric_profile_totals=dict(profiles),
        stage_local_counterfactual_states=dict(trials),stage_local_strict_pair_passes=trials["stage_local_strict_pair_pass"],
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
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_VALIDATOR_STAGE_LOCAL",phase="retained",
        diagnostic_complete=False,actual_export=False,strict_acceptance_changed=False,
        original_terrain_links_loaded=False,full_dependency_closure_proven=False,
        shader_program_parity_proven=False,shaderlab_installed=False,private_output_published=False,
        production_integration=False,unity=False,device=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="validator_stage_local_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_VALIDATOR_STAGE_LOCAL "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
