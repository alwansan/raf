"""Recover the ten exact terrain preload shader source programs privately.

Use only the authenticated owner containing the two local reference lists.
Recover each distinct stage once and weight results by original pass/slot.
No export replay, shader names, IDs, bytecode, hashes, HLSL or raw logs leave
the disposable runner. Translation is not shader semantic or pixel parity.
"""
import argparse,contextlib,hashlib,json,os,shutil,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import program_gap as gap
from scripts.w1_recover_graphics_programs import translate

r,seq,a,c,need=gap.r,gap.seq,gap.a,gap.c,gap.need
RECEIPT=seq.a.ROOT/"terrain-preload-shader-program-gap-actual-47038329552.json"
RECEIPT_SHA="160995d4d72af81e5e4daf4e7c07267c64db6df4"
TOOLS=("vkd3d-compiler","spirv-val","spirv-cross","glslangValidator")
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_TRANSLATION"
FIELDS=("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")
MAX_PROGRAM=16*1024*1024

def retained():
    plan=gap.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47038329552 and h["job"]==144020062227 and h["conclusion"]=="success"
         and h["new_controls_passed"]==10 and q["status"]==gap.PASS
         and q["source_shader_documents"]==q["source_subshaders"]==10
         and q["source_passes"]==17 and q["source_stage_slots"]==34
         and q["source_stage_slot_counts"]=={"progVertex":17,"progFragment":17}
         and q["source_stage_link_states"]=={"linked_exact_stage_dxbc":34}
         and q["distinct_linked_stage_dxbc"]==27
         and q["source_program_table_states"]=={"d3d11_table_observed":10}
         and q["export_shader_states"]=={"dummy_with_linked_source_program":10}
         and q["source_unchanged"] is q["protected_export_rehash"] is True
         and q["shader_program_parity_proven"] is q["source_export_program_equivalence_proven"] is False)
    return plan

def key_for(stage,code):
    need(type(stage) is int and stage in (0,1) and type(code) is bytes and 0<len(code)<=MAX_PROGRAM)
    return stage,hashlib.sha256(code).digest()

def collect(tree,codes):
    # Exact same parser and table contract as the successful gap audit.
    _,slots,_=gap.source_slots(tree)
    need(gap.platform_budget(tree).count(4)==1)
    tables=[gap.records(s) for p,s in gap.decoded_platforms(tree) if p==4]
    need(len(tables)==1)
    pairs=[];weighted=Counter()
    subs=tree["m_ParsedForm"]["m_SubShaders"]
    for sub in subs:
        for p in sub["m_Passes"]:
            group=[]
            for name,stage in (("progVertex",1),("progFragment",0)):
                stage_keys=[]
                for _,_,meta in gap.stage_variants(p[name]):
                    code,_=gap.linked_program(meta,tables[0],stage)
                    k=key_for(stage,code)
                    need(k not in codes or codes[k]==code)
                    codes[k]=code;weighted[k]+=1;stage_keys.append(k)
                group.append(tuple(stage_keys))
            pairs.append(tuple(group))
    need(sum(weighted.values())==len(slots)
         and len(codes)<=27 and sum(map(len,codes.values()))<=128*1024*1024)
    return pairs,weighted

def result_state(result):
    need(type(result) is dict and all(type(result.get(k)) is bool for k in FIELDS))
    v,h,t=(result[k] for k in FIELDS)
    need(not h or v);need(not t or h)
    if t:return "roundtrip_vulkan11_valid"
    if h:return "hlsl_roundtrip_unproven"
    if v:return "spirv_valid_hlsl_unproven"
    return "spirv_translation_or_validation_unproven"

def run_programs(codes):
    need(len(codes)==27 and all(key_for(k[0],v)==k for k,v in codes.items()))
    need(all(shutil.which(t) for t in TOOLS))
    results={}
    with tempfile.TemporaryDirectory(prefix="gt-terrain-private-translation-") as tmp:
        for k,code in sorted(codes.items()):
            try:
                result=translate(code,k[0],Path(tmp))
                need(result.get("dxbc_sha256")==k[1].hex() and result.get("stage")==k[0])
                results[k]=result_state(result)
            except Exception:
                results[k]="translation_tool_or_result_unproven"
    return results

def summarize(codes,weights,pairs,results):
    need(len(codes)==27 and set(codes)==set(weights)==set(results) and sum(weights.values())==34)
    need(len(pairs)==17 and all(type(x) is tuple and len(x)==2 for x in pairs))
    check=Counter()
    pass_states=Counter();layout=Counter();unique=Counter();weighted=Counter()
    by_stage={0:Counter(),1:Counter()}
    for k,state in results.items():
        need(state in ("roundtrip_vulkan11_valid","hlsl_roundtrip_unproven","spirv_valid_hlsl_unproven",
                       "spirv_translation_or_validation_unproven","translation_tool_or_result_unproven"))
        unique[state]+=1;weighted[state]+=weights[k];by_stage[k[0]][state]+=1
    for vs,fs in pairs:
        need(all(k in codes and k[0]==1 for k in vs) and all(k in codes and k[0]==0 for k in fs))
        check.update(vs);check.update(fs)
        if len(vs)==len(fs)==1:
            layout["one_vertex_one_fragment"]+=1
            pass_states["both_stages_roundtrip_valid" if all(results[k]=="roundtrip_vulkan11_valid" for k in vs+fs)
                        else "one_or_both_stages_unproven"]+=1
        else:
            layout["other_stage_population"]+=1;pass_states["pairing_not_admitted"]+=1
    need(check==weights and sum(unique.values())==27 and sum(weighted.values())==34)
    need(sum(v for k,v in weights.items() if k[0]==1)==sum(v for k,v in weights.items() if k[0]==0)==17)
    return dict(source_shader_documents=10,source_passes=17,source_stage_slots=34,
                distinct_linked_stage_programs=27,distinct_programs_attempted=27,
                unique_program_recovery_states=dict(unique),weighted_original_slot_recovery_states=dict(weighted),
                vertex_unique_program_states=dict(by_stage[1]),fragment_unique_program_states=dict(by_stage[0]),
                source_pass_stage_population=dict(layout),source_pass_pair_recovery_states=dict(pass_states),
                all_distinct_programs_roundtrip_valid=unique["roundtrip_vulkan11_valid"]==27,
                all_source_pass_stage_pairs_roundtrip_valid=pass_states["both_stages_roundtrip_valid"]==17,
                interstage_interface_parity_proven=False,shader_program_parity_proven=False,
                shaderlab_installed=False,private_output_published=False)

def compare(args,q):
    import UnityPy
    counts,rows,catalog,_=retained()
    need(counts[seq.PROVIDER]==2)
    pin=rows[seq.PROVIDER]
    subset={seq.PROVIDER:pin}
    a.ex.verify_original(args.source,subset)
    try:
        q["phase"]="private_source_stage_selection"
        codes={};weights=Counter();pairs=[]
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            env=UnityPy.load(str(args.source/"Raft/Raft_Data"/seq.PROVIDER))
            anchor=r.local_anchor(seq.observe(env,seq.PROVIDER,catalog,counts[seq.PROVIDER]))
            need(len(anchor)==10)
            for ident in anchor:
                obj=env.file.objects.get(ident)
                need(obj is not None and seq.d.prior.native_id(obj,ident,seq.a.TARGET))
                tree=obj.read_typetree(check_read=True);need(type(tree) is dict)
                pp,ww=collect(tree,codes);pairs.extend(pp);weights.update(ww)
                del tree
            del env
        need(len(codes)==27 and len(pairs)==17 and sum(weights.values())==34)
        q["phase"]="private_program_translation"
        results=run_programs(codes)
        q.update(summarize(codes,weights,pairs,results))
    finally:
        a.ex.verify_original(args.source,subset)
        q.update(source_unchanged=True,verified_source_owners=1,verified_source_bytes=pin["bytes"])
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_TRANSLATION",phase="retained",diagnostic_complete=False,
        actual_export=False,strict_acceptance_changed=False,original_terrain_links_loaded=False,
        shader_program_parity_proven=False,full_dependency_closure_proven=False,
        shaderlab_installed=False,private_output_published=False,production_integration=False,device=False,unity=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="source_linkage_or_translation_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_TRANSLATION "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
