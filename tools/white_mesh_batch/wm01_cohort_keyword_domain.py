"""Bounded source-keyword coverage for 450 exact-source shader consumers.
Reconstruct exact original pairs and existing 40 diagnostic witnesses only.
Saved keyword projections are explicit hypotheses, NOT engine-selected keys.
Publish aggregate counts only, no source material names/keys or shader bytes.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_exact_source_shader_consumers as census

tx=census.tx;need=tx.need;load=tx.load
ORIGINAL=(80,156,32,80,40,120,16)
DIAGNOSTIC=(16,0,0,16,8,0,0)
MODES=("saved_union_pass_used","raw_flag0_pass_used","raw_flag1_pass_used","all_pass_used_axes","positive_saved_subset")

def history():
    census.history()
    p=load(Path("clients/WHITE_MESH/actual-48128770565.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48128770565,147698925921,"eaf2028ecf74b94b4c27d589a7352c98263cc767","success",51))
    need(q["status"]=="OBSERVED_BOUNDED_COHORT_RENDERER_SLOT_PROJECTION" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["matching_source_materials"],q["material_export_body_exact"],q["exact_slots"],q["mismatched_slots"],q["renderer_trace_unproved_slots"],q["unproved_material_slots"])==(450,449,34440,0,132,13))
    need(q["unproved_material_classification"]=="engine_redirect" and not q["production_admitted"])

def classify(want,original,diag,scope,mode):
    need(not original&diag and mode in MODES)
    if mode=="positive_saved_subset":
        match=lambda k:(want&scope)<=k
    else:
        match=lambda k:k&scope==want&scope
    a=sum(match(k) for k in original);b=sum(match(k) for k in diag)
    return a,b

def measure(matches,hits,exact,known_ordered,names,flags,passes):
    need(len(names)==len(flags)==len(set(names)) and set(flags)<={0,1})
    universe=set(names);idx={n:i for i,n in enumerate(names)}
    slot_counts=Counter(k for _,row in hits.values() for _,k in row)
    need(set(slot_counts)<=set(matches) and set(exact)<=set(matches))
    known={tuple(r[2]) for r in known_ordered}
    groups=defaultdict(list);out=Counter()
    for k,s in matches.items():
        if s is None:
            out["keyword_unreadable_materials"]+=1;out["keyword_unreadable_slots"]+=slot_counts[k];continue
        need(type(s) is tuple and len(s)==len(set(s)) and all(type(x) is str for x in s))
        groups[s].append(k)
    material_axes={idx[n] for s in groups for n in s if n in idx}
    out["distinct_saved_keyword_sets"]=len(groups)
    out["distinct_declared_keyword_projections"]=len({frozenset(idx[n] for n in s if n in idx) for s in groups})
    out["material_saved_union_declared_axes"]=len(material_axes)
    out["known_five_distinct_saved_sets"]=len(known)
    for s,keys in groups.items():
        want=frozenset(idx[n] for n in s if n in idx)
        n=len(keys);slots=sum(slot_counts[k] for k in keys);nx=sum(k in exact for k in keys)
        out["keyword_readable_materials"]+=n;out["keyword_readable_slots"]+=slots
        if set(s)-universe:
            out["saved_undeclared_keyword_materials"]+=n;out["saved_undeclared_keyword_slots"]+=slots
        if s in known:
            out["known_five_saved_set_materials"]+=n;out["known_five_saved_set_slots"]+=slots
            out["known_five_saved_set_exact_export_materials"]+=nx
        else:
            out["new_saved_set_materials"]+=n;out["new_saved_set_slots"]+=slots
        for mode in MODES:
            all_candidate=True;all_original=True;any_diag_only=False
            for pi,(original,diag,used) in enumerate(passes):
                scopes={"saved_union_pass_used":material_axes&used,"raw_flag0_pass_used":{i for i in used if flags[i]==0},"raw_flag1_pass_used":{i for i in used if flags[i]==1},"all_pass_used_axes":used,"positive_saved_subset":used}
                a,b=classify(want,original,diag,scopes[mode],mode)
                category="original_compatible" if a else ("diagnostic_only" if b else "no_candidate")
                prefix=f"{mode}_pass{pi}_{category}"
                out[prefix+"_materials"]+=n;out[prefix+"_slots"]+=slots
                all_candidate=all_candidate and bool(a+b);all_original=all_original and bool(a);any_diag_only=any_diag_only or (not a and bool(b))
                if a+b==1:out[f"{mode}_pass{pi}_single_projected_key_materials"]+=n
            category="all_passes_original_compatible" if all_original else ("all_passes_with_diagnostic_only" if all_candidate and any_diag_only else "at_least_one_pass_no_candidate")
            out[mode+"_"+category+"_materials"]+=n;out[mode+"_"+category+"_slots"]+=slots
            out[mode+"_"+category+"_exact_export_materials"]+=nx
    for mode in MODES:
        cats=("all_passes_original_compatible","all_passes_with_diagnostic_only","at_least_one_pass_no_candidate")
        for suffix,total in (("materials",out["keyword_readable_materials"]),("slots",out["keyword_readable_slots"]),("exact_export_materials",len(exact&{k for ks in groups.values() for k in ks}) if isinstance(exact,set) else sum(k in exact for ks in groups.values() for k in ks))):
            need(sum(out[mode+"_"+c+"_"+suffix] for c in cats)==total)
        for pi in range(len(passes)):
            for suffix,total in (("materials",out["keyword_readable_materials"]),("slots",out["keyword_readable_slots"])):
                need(sum(out[f"{mode}_pass{pi}_{c}_{suffix}"] for c in ("original_compatible","diagnostic_only","no_candidate"))==total)
    need(out["keyword_readable_materials"]+out["keyword_unreadable_materials"]==len(matches))
    need(out["keyword_readable_slots"]+out["keyword_unreadable_slots"]==sum(slot_counts.values()))
    return dict(out)

def inspect(project,w,t,key,matches,hits,stats,details,progress,*,projection_hook=None,stage_hook=None,program_hook=None):
    history()
    need((len(matches),len(hits),stats["matching_renderer_slots"],len(details["exact"]))==(450,31837,34585,449))
    from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain
    from tools.white_mesh_batch import wm01_preserved_consumer_interface as interface
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
    progress["phase"]="same_shader_keyword_table"
    src=details["source"];known=details["known_ordered"]
    need(len(known)==5 and all(r[1]==key and matches[r[0]]==r[2] for r in known))
    shader=src.obj(key,"Shader").read_typetree();parsed=shader["m_ParsedForm"];names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    need(len(names)==len(set(names))==len(flags)==37 and Counter(flags)=={0:27,1:10})
    tables=[records(parts) for platform,parts in decoded_platforms(shader) if platform==4];need(len(tables)==1)
    private={};distinct,routes=domain.programs.gather(parsed,tables[0],private,variants=stage_variants,permutation=variant_key,linker=linked_program)
    need(len(routes)==7 and private["multi_program_pairs"]==524)
    pair=[frozenset(i for i,n in enumerate(names) if n in known[j][2]) for j in (0,4)]
    passes=[]
    progress["phase"]="exact_original_and_existing_diagnostic_key_reconstruction"
    for pi,(v,f,p,ov,of) in enumerate(routes):
        decode=lambda k:frozenset(domain.route.keyword_key(k,len(names)))
        original={decode(k) for k in p}
        diagnostic={decode(fk) for vk,fk in interface.select_witnesses(v,f,p,pair,len(names))}
        need(len(original)==len(p)==ORIGINAL[pi] and len(diagnostic)==DIAGNOSTIC[pi] and not original&diagnostic)
        used=set().union(*original,*diagnostic)
        passes.append((original,diagnostic,used))
    progress["phase"]="material_keyword_projection"
    out=measure(matches,hits,details["exact"],known,names,flags,passes)
    need(out["keyword_readable_materials"]+out.get("keyword_unreadable_materials",0)==450)
    if projection_hook is not None:projection_hook(src,project,w,t,key,matches,hits,details,names,flags,passes,out,progress)
    if stage_hook is not None:stage_hook(matches,hits,details,names,flags,passes,routes,out,progress)
    if program_hook is not None:program_hook(parsed,tables[0],distinct,matches,hits,details,names,flags,passes,routes,out,progress)
    return dict(out,source_keyword_axes=37,reconstructed_original_keys=524,reconstructed_existing_diagnostic_keys=40,projection_passes=7,raw_flag_semantics_verified=False,actual_engine_selected_route_verified=False,keyword_projection_only=True,material_installation_admitted=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,full_game_fanout_verified=False,production_admitted=False,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(census.observe(src,chosen,result,inspect));result["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True and captured["keyword_projection_only"])
        result.update(captured,status="OBSERVED_BOUNDED_COHORT_KEYWORD_DOMAIN_PROJECTION",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_COHORT_KEYWORD_DOMAIN "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_projection_distinguishes_diag_and_external(self):
        a={frozenset({0,2})};b={frozenset({1,2})}
        self.assertEqual(classify({1},a,b,{0,1},"saved_union_pass_used"),(0,1))
        self.assertEqual(classify({1},a,b,{0,1,2},"all_pass_used_axes"),(0,0))
        self.assertEqual(classify({1},a,b,{0,1,2},"positive_saved_subset"),(0,1))
    def test_weighted_material_accounting(self):
        a,b,c=("a",1),("a",2),("a",3)
        matches={a:("A",),b:("B","UNKNOWN"),c:None}
        hits={("x",1):("MeshRenderer",[(0,a),(1,b),(2,c)]),("x",2):("MeshRenderer",[(0,a)])}
        out=measure(matches,hits,{a:(2100000,"1"*32,"2")},[(a,None,("A",))],["A","B"],[0,1],[({frozenset({0})},{frozenset({1})},{0,1})])
        self.assertEqual((out["keyword_readable_materials"],out["keyword_readable_slots"],out["keyword_unreadable_slots"],out["saved_undeclared_keyword_materials"]),(2,3,1,1))
        self.assertEqual(out["saved_union_pass_used_all_passes_original_compatible_slots"],2)
        self.assertEqual(out["saved_union_pass_used_all_passes_with_diagnostic_only_slots"],1)
        self.assertEqual(out["known_five_saved_set_exact_export_materials"],1)

if __name__=="__main__":raise SystemExit(main())
