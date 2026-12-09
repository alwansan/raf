"""Exact historical texture-provider overlap and bounded acquisition planning.
No private identifiers published; no actual stream acquisition. Candidate
coverage is conditional on a fresh export and exact material/pixel verification.
"""
import itertools,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_untested_saved_set_dependencies as dep
from tools.white_mesh_batch import wm01_single_provider_export_contrast as single

tx=dep.tx;need=dep.need;load=dep.load;audit=dep.audit
STATUS="OBSERVED_WM01_UNTESTED_PROVIDER_OVERLAP"
CAP=2147483648

def history():
    dep.history();single.history()
    p=load(Path("clients/WHITE_MESH/actual-48220158485.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48220158485,148017974649,"080192682d51507472534dd1fd01551c77b6a56f","success",53,16))
    need(q["status"]==dep.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["new_saved_set_scope_materials"],q["new_saved_set_scope_slots"],q["new_source_material_refs_readable"],q["new_distinct_texture_identities"],q["new_shared_prior_texture_identities"],q["new_novel_texture_identities"],q["new_absent_descriptor_providers"],q["new_absent_descriptor_provider_pinned_bytes"])==(89,2247,89,188,6,182,7,3858934672))
    need(q["new_descriptor_only"] and q["new_providers_acquired"] is q["new_production_admitted"] is False)

def choose(dependencies,slots,cats,pins,cap=CAP):
    need(type(cap) is int and 0<cap<=CAP and len(pins)<=8)
    need(set(dependencies)<=set(slots) and set(dependencies)<=set(cats))
    need(all(type(n) is int and n>0 for n in pins.values()))
    need(all(v<=set(pins) and cats[k] in dep.CATS[:2] and type(slots[k]) is int and slots[k]>=0 for k,v in dependencies.items()))
    # Coverage counts only fully closed dependency sets, not partial members.
    names=sorted(pins);best=None
    for size in range(len(names)+1):
        for batch in itertools.combinations(names,size):
            cost=sum(pins[n] for n in batch)
            if cost>cap:continue
            selected=set(batch)
            rows={k for k,v in dependencies.items() if v<=selected}
            score=(-sum(slots[k] for k in rows),-sum(slots[k] for k in rows if cats[k]==dep.CATS[0]),-len(rows),cost,batch)
            if best is None or score<best[0]:best=(score,selected,rows)
    need(best is not None)
    return best[1],best[2]

def complete_weights(dependencies,slots,cats):
    # Renderer Counter has no keys for materials with zero observed slots.
    # Only fill those zeros for identities independently in the source census.
    need(type(slots) is Counter and set(dependencies)<=set(cats))
    need(all(type(n) is int and n>=0 for n in slots.values()))
    return {k:slots[k] for k in dependencies}

def inspect(source,project,w,b,prior,refs,cats,slots,physical,storage,planning,progress,*,selection_hook=None,partition_hook=None):
    need(len(prior)==1027 and len(refs)==89 and len(storage)==188)
    need(set(storage)==set(physical)==set().union(*refs.values()))
    folder=source.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    progress["phase"]="overlap_reidentify_historical_exact_texture_namespace"
    trace,rejected=single.trace_map(w,b,prior,staged)
    need(not rejected and len(trace)==1027)
    snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap)
    ix=tx.resources.file_index(project,{p[1] for p in trace.values()})
    states={k[1:]:audit.physical_state(p[1],p,idx,ix,tx.transfer.reg) for k,p in trace.items()}
    need(Counter(states.values())=={"png_importer":141,"no_registered_guid":886})
    progress["phase"]="overlap_reidentify_eight_historical_provider_descriptors"
    cache={};old_providers=set();old_payload=0
    def provider(name,pin):
        if name not in cache:cache[name]=audit.provider_state(folder,name,pin)
        return cache[name]
    for i,k in enumerate(sorted(k for k,v in states.items() if v=="no_registered_guid")):
        if i%64==0:progress["overlap_prior_descriptors_completed"]=i
        state,name,size=audit.payload_state(source.obj(k,"Texture2D").read(),source.records,provider)
        need(state=="stream_not_in_export_input" and name is not None and size>0)
        old_providers.add(name);old_payload+=size
        if k in storage:need(storage[k]==(state,name,size))
    need(len(old_providers)==8 and old_payload==1240484648)
    need(sum(source.records["Raft_Data/"+n][1] for n in old_providers)==3928964048)
    new_providers={s[1] for s in storage.values() if s[0]=="stream_not_in_export_input"}
    pins={n:source.records["Raft_Data/"+n][1] for n in new_providers}
    need(len(new_providers)==7 and sum(pins.values())==3858934672)
    shared=new_providers&old_providers;novel=new_providers-old_providers
    need(shared|novel==new_providers and not shared&novel)
    need(all(audit.provider_state(folder,n,source.records["Raft_Data/"+n])=="absent" for n in old_providers|new_providers))
    progress["phase"]="overlap_strict_dependency_partition"
    dependencies={}
    need(planning<=set(refs) and planning<=set(cats))
    progress["overlap_planning_rows"]=len(planning)
    for mk in sorted(planning):
        need(refs[mk] and cats[mk] in dep.CATS)
        if cats[mk]==dep.CATS[2]:continue
        progress["phase"]="overlap_check_planning_physical_states"
        need(all(physical[k] in ("png_importer","no_registered_guid") for k in refs[mk]))
        progress["phase"]="overlap_check_planning_storage_states"
        need(all(storage[k][0] in audit.READY|{"stream_not_in_export_input"} for k in refs[mk]))
        # Even present PNGs require verified source payload descriptors.
        deps={storage[k][1] for k in refs[mk] if storage[k][0]=="stream_not_in_export_input"}
        progress["phase"]="overlap_check_absent_guid_descriptors"
        need(all(storage[k][0]=="stream_not_in_export_input" for k in refs[mk] if physical[k]=="no_registered_guid"))
        dependencies[mk]=deps
    all_rows=set(dependencies);free={k for k,v in dependencies.items() if not v}
    history_ready={k for k,v in dependencies.items() if v<=shared}
    progress.update(phase="overlap_complete_slot_weights",overlap_eligible_rows=len(dependencies),overlap_implicit_zero_weight_rows=sum(k not in slots for k in dependencies))
    weights=complete_weights(dependencies,slots,cats)
    need(sum(weights.values())==sum(slots[k] for k in dependencies))
    progress["phase"]="overlap_optimize_full_closures"
    chosen,rows=choose(dependencies,weights,cats,pins)
    progress["phase"]="overlap_aggregate_and_rehash"
    # Record the exact incremental cost separately: historical providers were
    # cleaned after previous jobs, so they are not free downloads.
    new_targets={k for k,s in storage.items() if s[0]=="stream_not_in_export_input" and s[1] in chosen}
    used_targets=set().union(*(refs[k] for k in rows)) if rows else set()
    out=dict(overlap_previous_provider_count=8,overlap_previous_provider_bytes=3928964048,overlap_previous_missing_targets=886,overlap_previous_present_targets=141,overlap_new_provider_count=len(new_providers),overlap_shared_provider_count=len(shared),overlap_shared_provider_bytes=sum(pins[n] for n in shared),overlap_novel_provider_count=len(novel),overlap_novel_provider_bytes=sum(pins[n] for n in novel),overlap_strict_planning_materials=len(all_rows),overlap_strict_planning_slots=sum(slots[k] for k in all_rows),overlap_excluded_no_candidate_materials=sum(cats[k]==dep.CATS[2] for k in planning),overlap_no_acquisition_materials=len(free),overlap_no_acquisition_slots=sum(slots[k] for k in free),overlap_historical_providers_suffice_materials=len(history_ready),overlap_historical_providers_suffice_slots=sum(slots[k] for k in history_ready),overlap_batch_budget_bytes=CAP,overlap_best_batch_provider_count=len(chosen),overlap_best_batch_provider_bytes=sum(pins[n] for n in chosen),overlap_best_batch_novel_provider_count=len(chosen&novel),overlap_best_batch_novel_provider_bytes=sum(pins[n] for n in chosen&novel),overlap_best_batch_materials=len(rows),overlap_best_batch_slots=sum(slots[k] for k in rows),overlap_best_batch_added_materials=len(rows-free),overlap_best_batch_added_slots=sum(slots[k] for k in rows-free),overlap_best_batch_descriptor_targets=len(new_targets&used_targets),overlap_best_batch_missing_physical_targets=sum(physical[k]=="no_registered_guid" for k in new_targets&used_targets),overlap_historical_provider_identity_rejoined=True,overlap_coverage_conditional=True,overlap_provider_acquired=False)
    for cat in dep.CATS[:2]:
        out["overlap_best_batch_"+cat+"_materials"]=sum(cats[k]==cat for k in rows)
        out["overlap_best_batch_"+cat+"_slots"]=sum(slots[k] for k in rows if cats[k]==cat)
    if selection_hook is not None:selection_hook(source,project,w,refs,cats,slots,physical,storage,chosen,rows,out,progress)
    if partition_hook is not None:partition_hook(source,project,w,refs,cats,slots,physical,storage,chosen,rows,out,progress,dependencies,pins)
    need(tx.transfer.inventory(project)==snap)
    return out

def main():
    return dep.main(planning_hook=inspect,extra_history=history,status=STATUS)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_maximum_full_closure_not_partial(self):
        d={1:{"a","b"},2:{"c"},3:set()};slots={1:100,2:60,3:5};cats={k:dep.CATS[0] for k in d}
        self.assertEqual(choose(d,slots,cats,{"a":6,"b":6,"c":10},10),({"c"},{2,3}))
    def test_no_reacquisition_for_free_rows(self):
        self.assertEqual(choose({1:set()},{1:5},{1:dep.CATS[0]},{"a":10},10),(set(),{1}))
    def test_exclude_unsupported_route(self):
        with self.assertRaises(ValueError):choose({1:{"a"}},{1:5},{1:dep.CATS[2]},{"a":10},10)
    def test_counter_zero_weight_materials(self):
        d={1:{"a"},2:set()};slots=Counter({1:5});cats={k:dep.CATS[0] for k in d}
        with self.assertRaises(ValueError):choose(d,slots,cats,{"a":10},10)
        self.assertEqual(choose(d,complete_weights(d,slots,cats),cats,{"a":10},10),({"a"},{1,2}))
        self.assertNotIn(2,slots)
        with self.assertRaises(ValueError):complete_weights({3:set()},slots,cats)
    def test_cost_tiebreak(self):
        self.assertEqual(choose({1:{"a"},2:{"b"}},{1:5,2:5},{1:dep.CATS[0],2:dep.CATS[0]},{"a":9,"b":10},10),({"a"},{1}))

if __name__=="__main__":raise SystemExit(main())
