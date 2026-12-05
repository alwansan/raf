"""Bounded priority recovery of original programs behind expanded dummy shaders.

Select exact complete pass cohorts by original renderer-slot weight, not names
or export GUID across runs. Already-proved baseline Shader48 excluded. If no
whole pass fits, choose original pairs without inventing a missing stage.
Translation/ABI are isolated host proof, never an actual game shader claim.
"""
import argparse,contextlib,json,tempfile,unittest,hashlib
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import shader_translation as tr
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts import gt_zip2_payloads as zip2

MAX_PROGRAMS=256
MAX_ROWS=512
MAX_CODE_BYTES=96*1024**2
MAX_PASSES=4
# The prior selector caps are frozen for deterministic receipt replay.
# The residual selection is a single, separately bounded full inventory.
MAX_REMAINING_PROGRAMS=512
MAX_REMAINING_ROWS=512
MAX_REMAINING_PASSES=29
MAX_COMBINED=256
def need(ok,code):gate.need(ok,code)

def selection(cohort,weights):
    # cohort maps shader -> (rows,codes,pairs). Select at most four entire
    # source pass populations, including unpaired stages. No stage is inferred.
    selected={};allcodes={};seen_passes=0;rows_count=0;byte_count=0
    for key in sorted(cohort,key=lambda k:(-weights[k],k)):
        rows,codes,pairs=cohort[key]
        scopes=sorted({r[:2] for r in rows})
        for scope in scopes:
            local={r for r in rows if r[:2]==scope}
            if not any(v in local and f in local for v,f in pairs):continue
            ids={rows[r][2] for r in local}
            new={x:codes[x] for x in ids if x not in allcodes}
            need(all(x not in allcodes or allcodes[x]==codes[x] for x in ids),"priority_program_identity")
            n=sum(map(len,new.values()))
            if seen_passes==MAX_PASSES or rows_count+len(local)>MAX_ROWS or len(allcodes)+len(new)>MAX_PROGRAMS or byte_count+n>MAX_CODE_BYTES:continue
            selected.setdefault(key,set()).update(local);allcodes.update(new);seen_passes+=1;rows_count+=len(local);byte_count+=n
    mode="whole_source_passes"
    if not selected:
        mode="bounded_exact_pairs"
        for key in sorted(cohort,key=lambda k:(-weights[k],k)):
            rows,codes,pairs=cohort[key]
            for v,f in sorted(pairs,key=lambda z:tuple(str(x) for k in z for x in k)):
                local={v,f};ids={rows[r][2] for r in local}
                new={x:codes[x] for x in ids if x not in allcodes}
                n=sum(map(len,new.values()))
                if rows_count+2>MAX_ROWS or len(allcodes)+len(new)>MAX_PROGRAMS or byte_count+n>MAX_CODE_BYTES:continue
                need(not (local&selected.get(key,set())),"priority_pair_alias")
                selected.setdefault(key,set()).update(local);allcodes.update(new);rows_count+=2;byte_count+=n
            if selected:break
    need(selected and 0<len(allcodes)<=MAX_PROGRAMS and rows_count<=MAX_ROWS and byte_count<=MAX_CODE_BYTES,"priority_selection")
    need({cohort[k][0][r][2] for k,rs in selected.items() for r in rs}==set(allcodes),"priority_code_partition")
    return selected,allcodes,mode,seen_passes

def remaining_cohort(cohort,chosen):
    # Remove all rows belonging to prior selected source pass scopes.
    # Keep stage/program identities private, and count shared program bytes separately.
    result={}
    for k,(rows,codes,pairs) in cohort.items():
        excluded={r[:2] for r in chosen.get(k,set())}
        remaining={r:v for r,v in rows.items() if r[:2] not in excluded}
        if not remaining:continue
        ids={v[2] for v in remaining.values()}
        result[k]=(remaining,{i:codes[i] for i in ids},[(v,f) for v,f in pairs if v in remaining and f in remaining])
    return result

def full_remaining(cohort):
    chosen={};codes={};scopes=0;rows_count=0
    for k,(rows,local,pairs) in sorted(cohort.items()):
        need(rows and all(v in rows and f in rows for v,f in pairs),"remaining_pair_scope")
        chosen[k]=set(rows);scopes+=len({r[:2] for r in rows});rows_count+=len(rows)
        for ident in {v[2] for v in rows.values()}:
            need(ident in local and (ident not in codes or codes[ident]==local[ident]),"remaining_program_identity")
            codes[ident]=local[ident]
    need(0<rows_count<=MAX_REMAINING_ROWS and 0<len(codes)<=MAX_REMAINING_PROGRAMS and 0<scopes<=MAX_REMAINING_PASSES and sum(map(len,codes.values()))<=MAX_CODE_BYTES,"remaining_budget")
    return chosen,codes,scopes

def translated(codes,root):
    root.mkdir(mode=0o700)
    dirs={k:root/("program-%03d"%i) for i,k in enumerate(sorted(codes))}
    def one(k):
        try:
            dirs[k].mkdir(mode=0o700);need(hashlib.sha256(codes[k]).hexdigest()==k[1],"priority_program_hash")
            return k,tr.state_of(abi.translate(codes[k],k[0],dirs[k]),k,codes[k])
        except Exception:return k,tr.STATES[4]
    with ThreadPoolExecutor(max_workers=2) as workers:results=dict(workers.map(one,sorted(codes)))
    need(set(results)==set(codes),"priority_translation_partition")
    return dirs,results

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"priority_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"]
    need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"priority_instance")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(keys)==11,"priority_scope")
    bindings={}
    for k,t,ext in payload.source_trees(root,known,mats):
        need(t is not None,"priority_material_tree")
        s=resolve_pointer(k[1],ext,t["m_Shader"]);bindings[k]=(48,*s) if s else None
    _,weights,unresolved=shader.consumer_weights(plan["origin_edges"],mats,bindings,keys)
    maps,bad,aliases=link.target_maps(((mt,{48}),),keys);kinds=shader.trace_kind(mt,keys,maps)
    paths=probe.file_index(project,{v[0] for k,v in maps.items() if k not in aliases})
    previous={(48,*row["shader"]) for row in old["rows"]}
    need(len(previous)==1,"priority_baseline_scope")
    cohort={};trees={};stats=Counter();dummy_weight=0
    out["phase"]="exact_dummy_identity"
    for k,t,_ in payload.source_trees(root,known,keys):
        need(t is not None,"priority_shader_tree")
        if k not in maps or k in aliases:stats["non_native_trace"]+=1;continue
        g,fid=maps[k];path,meta=paths[g]
        need(shader.importer_state(path,meta,fid,kinds[k]),"priority_shader_importer")
        q=closure.inspect_text(t["m_ParsedForm"],native.snapshot(path,32*1024**2).decode("utf-8-sig"))
        if q["shader_export_classification"]!="DUMMY_SHADERLAB_EXPORT":stats["not_dummy"]+=1;continue
        dummy_weight+=weights[k];stats["dummy"]+=1
        if k in previous:stats["prior_baseline_shader_excluded"]+=1;continue
        sub,n,rows,codes,pairs=direct.program_inventory(t)
        tables=[abi.records(parts) for platform,parts in abi.decoded_platforms(t) if platform==4]
        need(len(tables)==1,"priority_program_table")
        cohort[k]=(rows,codes,pairs);trees[k]=(t["m_ParsedForm"],tables[0])
    need(stats["dummy"]==8 and dummy_weight==9090 and cohort,"priority_dummy_scope")
    previous_actual=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-shader-priority-recovery-actual-47488588727.json").read_text())
    o=previous_actual["observed"]
    need(previous_actual["actual_run"]==47488588727 and o["source_unchanged"] is True and o["complete_selected_pass_abi_count"]==4 and o["stage_abi_states"]=={"complete":74} and o["combined_pair_counts"]=={"attempted":8,"exact_pair_cpu_vulkan_interface":8},"next_prior_receipt")
    prior_chosen,prior_codes,prior_mode,prior_passes=selection(cohort,weights)
    need(prior_mode=="whole_source_passes" and prior_passes==o["selected_whole_source_passes"]==4 and sum(map(len,prior_chosen.values()))==o["selected_stage_rows"]==74 and len(prior_codes)==o["selected_programs"]==58 and sum(map(len,prior_codes.values()))==o["selected_program_bytes"]==249164 and len(prior_chosen)==o["selected_shaders"]==1 and sum(weights[k] for k in prior_chosen)==o["source_shader_renderer_weight"]==5883,"next_prior_selection_drift")
    rest=remaining_cohort(cohort,prior_chosen)
    second_actual=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-shader-next-cohort-actual-47494306452.json").read_text())
    s=second_actual["observed"]
    need(second_actual["actual_run"]==47494306452 and s["source_unchanged"] is True and s["prior_selection_rejoined"] is True and s["complete_selected_pass_abi_count"]==4 and s["stage_abi_states"]=={"complete":74} and s["combined_pair_counts"]=={"attempted":16,"exact_pair_cpu_vulkan_interface":16},"remaining_prior_receipt")
    second,second_codes,second_mode,second_passes=selection(rest,weights)
    need(second_mode=="whole_source_passes" and second_passes==s["selected_whole_source_passes"]==4 and sum(map(len,second.values()))==s["selected_stage_rows"]==74 and len(second_codes)==s["selected_programs"]==58 and sum(map(len,second_codes.values()))==s["selected_program_bytes"]==194624 and len(second)==s["selected_shaders"]==1 and sum(weights[k] for k in second)==s["source_shader_renderer_weight"]==1146 and not(set(second_codes)&set(prior_codes)),"remaining_second_selection_drift")
    residual=remaining_cohort(rest,second)
    chosen,codes,npasses=full_remaining(residual);mode="all_remaining_source_pass_stage_rows"
    need(sum(len(x[0]) for x in cohort.values())==488 and sum(len(x[0]) for x in rest.values())==414 and sum(len(x[0]) for x in residual.values())==340 and len(cohort)==8 and len(rest)==7,"remaining_source_partition")
    all_keys=set(cohort);combined={k:prior_chosen.get(k,set())|second.get(k,set())|chosen.get(k,set()) for k in all_keys}
    need(all(combined[k]==set(cohort[k][0]) and len(combined[k])==len(prior_chosen.get(k,set()))+len(second.get(k,set()))+len(chosen.get(k,set())) for k in all_keys),"remaining_source_partition")
    prior_union=set(prior_codes)|set(second_codes)
    expected_scopes={(k,si,pi) for k in all_keys for si,sub in enumerate(trees[k][0]["m_SubShaders"]) for pi,_ in enumerate(sub["m_Passes"])}
    populated_scopes={(k,*r[:2]) for k in all_keys for r in cohort[k][0]}
    need(populated_scopes<=expected_scopes and len(expected_scopes)==29,"remaining_topology")
    selected_pairs=sum(len(x[2]) for x in residual.values())
    need(selected_pairs<=MAX_COMBINED,"remaining_pair_budget")
    out.update(prior_passes_excluded=prior_passes+second_passes,prior_stage_rows_excluded=148,prior_selection_rejoined=True,prior_distinct_programs=116,shared_programs_with_prior=len(set(codes)&prior_union),new_distinct_programs=len(set(codes)-prior_union),remaining_eligible_stage_rows=340,remaining_shader_count=len(residual),selected_shader_weight_not_additive=True,all_dummy_source_stage_rows=488,all_dummy_distinct_programs=len(set(codes)|prior_union),all_dummy_shaders=len(all_keys),all_dummy_source_passes=len(expected_scopes),all_dummy_passes_with_stage_rows=len(populated_scopes),dummy_passes_without_stage_rows=len(expected_scopes-populated_scopes),selected_exact_source_pairs=selected_pairs,selected_unpaired_stage_rows=340-2*selected_pairs,source_stage_selection_partition_exact=True)
    out.update(phase="translate",dummy_source_shaders=8,dummy_renderer_links=9090,selection_mode=mode,selected_shaders=len(chosen),selected_whole_source_passes=npasses,selected_stage_rows=sum(map(len,chosen.values())),selected_programs=len(codes),selected_program_bytes=sum(map(len,codes.values())),source_shader_renderer_weight=sum(weights[k] for k in chosen),prior_baseline_shader_excluded=stats["prior_baseline_shader_excluded"],source_shader_scope_counts=dict(stats))
    with tempfile.TemporaryDirectory(prefix="expanded-shader-priority-",dir=p) as tmp:
        work=Path(tmp)
        dirs,results=translated(codes,work/"programs")
        out["unique_program_states"]=dict(Counter(results.values()))
        out["phase"]="original_abi_and_exact_pairs"
        terminal=Counter();steps=Counter();pair_states=Counter();combined=Counter();weighted=Counter();complete_passes=0
        for i,k in enumerate(sorted(chosen,key=lambda k:(-weights[k],k))):
            parsed,table=trees[k];rows,allcodes,pairs=cohort[k];local={};cache={};compose_cache={}
            folder=work/("shader-%02d"%i);folder.mkdir(mode=0o700)
            for j,r in enumerate(sorted(chosen[k],key=lambda x:tuple(str(v) for v in x))):
                state=results[rows[r][2]];weighted[state]+=1
                if state==tr.STATES[0]:state,c=abi.occurrence(parsed,table,rows,r,dirs,folder/("occurrence-%04d"%j),cache);steps.update(c)
                else:state="translation_unproven"
                local[r]=state;terminal[state]+=1
            for scope in {r[:2] for r in chosen[k]}:
                wanted={r for r in rows if r[:2]==scope}
                if wanted<=chosen[k] and all(local[r]=="complete" for r in wanted):complete_passes+=1
            for v,f in sorted(pairs,key=lambda z:tuple(str(x) for k in z for x in k)):
                if not {v,f}<=chosen[k]:continue
                try:
                    abi.verify_varyings(allcodes[rows[v][2]],allcodes[rows[f][2]])
                    state="original_varying_match" if local[v]==local[f]=="complete" else "original_varying_match_abi_unproved"
                except Exception:state="original_varying_unproved"
                pair_states[state]+=1
                if state!="original_varying_match" or combined["attempted"]>=MAX_COMBINED:continue
                combined["attempted"]+=1
                try:
                    _,text,original=ab.pair_sources(parsed,table,rows,v,f,dirs,allcodes,compose_cache)
                    spans,_=pin.combined_pin_spans(text,original)
                    need(len(spans)==sum(map(len,original)),"priority_pair_pin")
                    with tempfile.TemporaryDirectory(prefix="combined-",dir=folder) as d:
                        _,vs,_=pin.compile_one(text,1,Path(d),"expected-vs")
                        _,fs,_=pin.compile_one(text,0,Path(d),"expected-fs")
                    need(set(vs)==original[0] and set(fs)==original[1] and all(vs.get(j)==x for j,x in fs.items()),"priority_pair_interface")
                    combined["exact_pair_cpu_vulkan_interface"]+=1
                except Exception:combined["pair_composition_or_interface_unproved"]+=1
        need(sum(terminal.values())==out["selected_stage_rows"] and sum(weighted.values())==out["selected_stage_rows"],"priority_stage_partition")
        out.update(stage_translation_states=dict(weighted),stage_abi_states=dict(terminal),abi_step_counts=dict(steps),source_pair_states=dict(pair_states),combined_pair_counts=dict(combined),complete_selected_pass_abi_count=complete_passes)
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"priority_source_hash")
    need(sum(pair_states.values())==out["selected_exact_source_pairs"],"remaining_pair_partition")
    out.update(status="OBSERVED_EXPANDED_REMAINING_SHADER_COHORTS",phase="complete",source_unchanged=True,all_remaining_stages_abi_exact=terminal["complete"]==out["selected_stage_rows"],all_remaining_pairs_cpu_vulkan_interface_exact=combined["exact_pair_cpu_vulkan_interface"]==out["selected_exact_source_pairs"],all_dummy_source_stage_abi_exact_across_three_receipts=terminal["complete"]==340,original_runtime_keyword_route_verified=False,actual_unity_import_verified=False)

class Controls(unittest.TestCase):
    def test_residual_keeps_unpaired_pass_and_deduplicates_programs(self):
        a=(48,"a",1);b=(48,"b",2)
        v=(0,0,1,0,0);f=(0,0,0,0,0);v2=(0,1,1,0,0)
        i=(1,"a"*64);j=(0,"b"*64)
        r={v:(None,None,i),f:(None,None,j),v2:(None,None,i)}
        sel,c,n=full_remaining({a:(r,{i:b"a",j:b"b"},[(v,f)]),b:({v2:r[v2]},{i:b"a"},[])})
        self.assertEqual(sel,{a:set(r),b:{v2}})
        self.assertEqual(len(c),2);self.assertEqual(n,3)
        with self.assertRaises(ValueError):full_remaining({a:(r,{i:b"a",j:b"b"},[(v,(0,2,0,0,0))])})
        with self.assertRaises(ValueError):full_remaining({a:(r,{i:b"a",j:b"b"},[]),b:({v2:r[v2]},{i:b"wrong"},[])})

    def test_exclude_full_prior_pass_not_whole_shader(self):
        a=(48,"a",1);b=(48,"b",2)
        v=(0,0,1,0,0);f=(0,0,0,0,0);v2=(0,1,1,0,0);f2=(0,1,0,0,0)
        i=(1,"a"*64);j=(0,"b"*64);q=(1,"c"*64)
        r={v:(None,None,i),f:(None,None,j),v2:(None,None,q),f2:(None,None,j)}
        cohort={a:(r,{i:b"a",j:b"b",q:b"c"},[(v,f),(v2,f2)]),b:({v:r[v],f:r[f]},{i:b"a",j:b"b"},[(v,f)])}
        rest=remaining_cohort(cohort,{a:{v,f}})
        self.assertEqual(set(rest[a][0]),{v2,f2})
        self.assertEqual(set(rest[a][1]),{q,j})
        self.assertEqual(rest[a][2],[(v2,f2)])
        self.assertEqual(rest[b],cohort[b])
        self.assertEqual(set(remaining_cohort(cohort,{a:set(r),b:{v,f}})),set())

    def test_whole_pass_priority(self):
        a=(48,"a",1);b=(48,"b",2);v=(0,0,1,0,0);f=(0,0,0,0,0)
        i=(1,"a"*64);j=(0,"b"*64);r={v:(None,None,i),f:(None,None,j)}
        sel,c,mode,n=selection({a:(r,{i:b"a",j:b"b"},[(v,f)]),b:(r,{i:b"a",j:b"b"},[(v,f)])},{a:5,b:10})
        self.assertEqual(list(sel),[b,a]);self.assertEqual(len(c),2);self.assertEqual(mode,"whole_source_passes");self.assertEqual(n,2)

def main():
    ap=argparse.ArgumentParser()
    for k in ("private","zip2","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_EXPANDED_REMAINING_SHADER_COHORTS",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/"expanded-shader-remaining-cohorts-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("priority_prior","priority_instance","priority_scope","priority_material_tree","priority_baseline_scope","priority_shader_tree","priority_shader_importer","priority_program_table","priority_dummy_scope","priority_selection","priority_code_partition","priority_program_identity","priority_translation_partition","priority_stage_partition","priority_source_hash","next_prior_receipt","next_prior_selection_drift","next_pass_overlap","remaining_prior_receipt","remaining_second_selection_drift","remaining_pair_scope","remaining_program_identity","remaining_budget","remaining_source_partition","remaining_topology","remaining_pair_budget","remaining_pair_partition"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_EXPANDED_REMAINING_SHADER_COHORTS "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
