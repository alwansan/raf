"""Full source-bound WM01 resource closure in one corrected export.

Combine ONLY the nine previously authenticated stream providers for the
356 old novel and 89 new saved-set materials. Rejoin the five historical
reference materials independently; reject any unknown resource scope.
All 450 material bodies/texture edges and 34585 renderer positions must
agree within the same private export. No runtime or production admission.
"""
import unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_unified_new_set_resource_closure as integrated

prior=integrated.prior;dep=prior.dep;tx=prior.tx;need=prior.need;load=prior.load
audit=prior.audit;single=prior.single;unified=integrated.unified;redirect=integrated.redirect
STATUS="OBSERVED_WM01_FULL_COHORT_RESOURCE_CLOSURE"
TOTAL_BYTES=3938953056

def history():
    integrated.history()
    p=load(Path("clients/WHITE_MESH/actual-48248451240.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48248451240,148112632930,"de3b0f40b4beb171294dcbe73576f7f20eaca1b7","success",100,16))
    need(q["status"]==integrated.STATUS and q["source_rehash_gate_passed"] and q["integrated_same_export"] and q["unified_all_cohort_slots_closed"])
    need((q["integrated_new_material_closures"],q["integrated_new_material_source_slots"],q["integrated_texture_identities_present"],q["untested_selected_provider_count"],q["untested_selected_provider_bytes"])==(89,2247,188,7,3858934672))
    need(q["untested_both_inputs_rehashed"] and q["untested_both_exports_unchanged"] and q["integrated_production_admitted"] is False)
    p=load(Path("clients/WHITE_MESH/actual-48201022030.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48201022030,147953063254,"3a2065c54ed9112b86c79040221e425aed4cb8e2","success",75,16))
    need(q["status"]=="OBSERVED_WM01_COMBINED_PROVIDER_EXPORT_CONTRAST" and q["source_rehash_gate_passed"] and q["inventory_unchanged"] and q["contrast_combined_all_materials_closed"] and q["contrast_combined_all_targets_present"])
    need((q["contrast_material_physical_closure"],q["contrast_material_closed_source_slots"],q["audit_texture_targets"],q["contrast_added_provider_after_png_importer"],q["contrast_present_control_after_png_importer"],q["contrast_selected_provider_count"],q["contrast_provider_bytes"])==(356,31991,1027,886,141,8,3928964048))
    need(q["game_runtime"] is False)

def partition_materials(matches,new,known,slots):
    old=set(matches)-set(new)-set(known)
    need(set(new)<=set(matches) and set(known)<=set(matches) and not set(new)&set(known))
    need((len(matches),len(old),len(new),len(known),sum(slots[k] for k in old),sum(slots[k] for k in new),sum(slots[k] for k in known))==(450,356,89,5,31991,2247,347))
    return old

def plan(old_keys,new_keys,known_keys,physical,storage,sizes):
    all_keys=old_keys|new_keys|known_keys
    need(len(old_keys)==1027 and len(new_keys)==188 and len(old_keys&new_keys)==6)
    need(1209<=len(all_keys)<=1329 and set(physical)==set(storage)==all_keys)
    need(Counter(physical[k] for k in old_keys)=={"png_importer":141,"no_registered_guid":886})
    need(Counter(physical[k] for k in new_keys)=={"png_importer":16,"no_registered_guid":172})
    need(all(physical[k]=="no_registered_guid" for k in old_keys&new_keys))
    need(all(v in ("png_importer","no_registered_guid") for v in physical.values()))
    need(all(v[0] in audit.READY|{"stream_not_in_export_input"} for v in storage.values()))
    need(all(storage[k][0]=="stream_not_in_export_input" for k in all_keys if physical[k]=="no_registered_guid"))
    def providers(keys):return {storage[k][1] for k in keys if storage[k][0]=="stream_not_in_export_input"}
    old,new,known=providers(old_keys),providers(new_keys),providers(known_keys)
    union=old|new
    need(known<=union and union==set(sizes) and len(old)==8 and len(new)==7 and len(old&new)==6 and len(union)==9)
    need(all(type(v) is int and 0<v<=prior.overlap.CAP for v in sizes.values()))
    need((sum(sizes[k] for k in old),sum(sizes[k] for k in new),sum(sizes[k] for k in old&new),sum(sizes.values()))==(3928964048,3858934672,3848945664,TOTAL_BYTES))
    return union

def observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,chosen,rows,summary,progress,dependencies,pins,*,context):
    ctx_source,ctx_project,ctx_w,t,ctx_key,matches,hits,details,names,flags,passes,projection,ctx_progress=context
    need(ctx_source is source and ctx_project==project and ctx_w is w and ctx_key==key and ctx_progress is progress)
    need(all(summary.get(k)==v for k,v in prior.EXPECTED.items()))
    known={r[0] for r in details["known_ordered"]}
    old=partition_materials(matches,set(refs),known,slots)
    missing_set=set(matches)-set(details["exact"]);need(len(missing_set)==1)
    missing=next(iter(missing_set))
    base=redirect.audit.inspect(source,project,w,t,key,matches,hits,details,names,flags,passes,projection,progress)
    need(base["redirect_distinct_source_material_aliases"]==2 and base["redirect_renderer"]["exact_engine_reference_slots"]==13 and base["textureless_physical_closure_exact"]==15)
    ptr=details["targets"][(21,*missing)][1];aliases=set()
    for r in w["objects"]:
        if r.get("class_id")!=21:continue
        try:
            if tx.prior.graph.pointer(r["export"])==ptr:aliases.add(tx.prior.graph.identity(r["source"]))
        except Exception:continue
    need(len(aliases)==2 and missing in aliases);other=next(iter(aliases-{missing}))
    textured,empty,new_providers=integrated.select(refs,cats,slots,physical,storage,dependencies,pins,missing)
    need(all(pins[n]==source.records["Raft_Data/"+n][1] for n in new_providers))
    progress["phase"]="full_cohort_rejoin_reference_materials_and_old_saved_sets"
    all_refs=dict(refs)
    for mk in sorted(old|known):
        tree,env,ts=dep.source_refs(source,mk)
        need(source.resolve(mk[0],tree["m_Shader"])==key)
        all_refs[mk]=ts
    need(set(all_refs)==set(matches))
    def keys(materials):return set().union(*(all_refs[k] for k in materials))
    old_keys,new_keys,known_keys=keys(old),keys(refs),keys(known)
    all_keys=old_keys|new_keys|known_keys
    o.update(full_baseline_materials=450,full_baseline_old_novel_materials=356,full_baseline_new_materials=89,full_baseline_reference_materials=5,full_baseline_texture_targets=len(all_keys),full_baseline_reference_texture_targets=len(known_keys),full_baseline_reference_only_texture_targets=len(known_keys-(old_keys|new_keys)))
    need(len(old_keys)==1027 and len(new_keys)==188 and len(old_keys&new_keys)==6 and 1209<=len(all_keys)<=1329)
    folder=source.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    b=load(tx.ROOT/"b02.json");need(w["export_instance"]==b["export_instance"]==t["export_instance"])
    progress["phase"]="full_cohort_unique_texture_trace"
    trace,rejected=single.trace_map(w,b,all_keys,staged)
    o["full_baseline_texture_trace_rejected"]=len(rejected)
    need(not rejected and len(trace)==len(all_keys))
    snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap)
    ix=tx.resources.file_index(project,{p[1] for p in trace.values()})
    full_physical={k[1:]:audit.physical_state(p[1],p,idx,ix,tx.transfer.reg) for k,p in trace.items()}
    o["full_baseline_texture_physical_counts"]=dict(Counter(full_physical.values()))
    need(all(full_physical[k]==v for k,v in physical.items()))
    progress["phase"]="full_cohort_manifest_provider_union"
    cache={};full_storage={}
    def provider(name,pin):
        if name not in cache:cache[name]=audit.provider_state(folder,name,pin)
        return cache[name]
    for i,k in enumerate(sorted(all_keys)):
        if i%64==0:progress["full_cohort_texture_descriptors_completed"]=i
        full_storage[k]=audit.payload_state(source.obj(k,"Texture2D").read(),source.records,provider)
    o["full_baseline_texture_storage_counts"]=dict(Counter(v[0] for v in full_storage.values()))
    need(all(full_storage[k]==v for k,v in storage.items()))
    for n,v in cache.items():need(audit.provider_state(folder,n,source.records["Raft_Data/"+n])==v)
    def providers(keys):return {full_storage[k][1] for k in keys if full_storage[k][0]=="stream_not_in_export_input"}
    names_all=providers(all_keys)
    o["full_baseline_reference_outside_historical_providers"]=len(providers(known_keys)-(providers(old_keys)|providers(new_keys)))
    sizes={n:source.records["Raft_Data/"+n][1] for n in names_all}
    required=plan(old_keys,new_keys,known_keys,full_physical,full_storage,sizes)
    need(providers(new_keys)==new_providers and tx.transfer.inventory(project)==snap)
    full_cats=dep.categories(matches,names,passes)
    need(set(full_cats)==set(all_refs) and all(full_cats[k]==v for k,v in cats.items()))
    missing_count=sum(v=="no_registered_guid" for v in full_physical.values());present_count=len(all_keys)-missing_count
    o.update(full_exact_nine_provider_union=True,full_provider_bytes=sum(sizes.values()),full_baseline_missing_texture_targets=missing_count,full_baseline_present_texture_targets=present_count)
    def verify(new_source,new_project,ww,bb,tt,key2,matptr,complete,refs2,slots2,tested,samples,trace2,ix2,out,phase):
        need(key2==key and refs2 is all_refs and slots2 is slots and complete==set(all_refs) and len(matptr)==450)
        need((len(complete&old),len(complete&set(refs)),len(complete&known))==(356,89,5))
        need(out["untested_material_edges_exact"]==out["untested_material_physical_closure"]==450 and out["untested_material_closed_source_slots"]==34585)
        need(len(trace2)==len(all_keys))
        target=(21,*missing);delta=redirect.verify_trace_delta(redirect.trace_rows(w),redirect.trace_rows(ww),target)
        other_info,other_ptr,_=tx.join.inspect_targets(ww,{(21,*other)})[(21,*other)]
        need(other_info["classification"]=="engine_redirect" and other_ptr==ptr)
        stats=Counter(matching_renderer_slots=34585);new_details={}
        phase["phase"]="full_cohort_same_export_all_materials_and_renderers"
        prior.census.export_audit(new_project,ww,tt,key,matches,hits,stats,phase,new_details)
        need(stats["material_export_body_exact"]==stats["material_unique_export_trace"]==450 and stats["material_export_trace_unproved"]==stats["renderer_slots_without_exact_material_export"]==0)
        need(new_details["exact"]==matptr)
        tree,env,ts=dep.source_refs(new_source,missing);need(not ts and len(env)==9)
        fid,g,kind=matptr[missing];need(fid==2100000 and str(kind)=="2")
        body=tx.resources.document(ix2[g][0],fid,21);typed=tx.candidate.typed_material(body)
        need(redirect.scalar_gate(tree,typed)==5)
        r=unified.inspect(new_project,ww,tt,matches,hits,new_details,phase)
        need(r["unified_all_cohort_slots_closed"] and r["unified_exact_slots"]==34585)
        need(out["contrast_selected_after_png_importer"]==missing_count and out["contrast_present_control_after_png_importer"]==present_count and out.get("contrast_absent_control_targets",0)==0)
        out.update(r,full_cohort_same_export=True,full_cohort_physical_png_closure_verified=True,full_cohort_material_closures=450,full_cohort_old_novel_material_closures=356,full_cohort_new_material_closures=89,full_cohort_reference_material_closures=5,full_cohort_texture_identities_present=len(all_keys),full_cohort_other_material_shader_trace_signatures_unchanged=delta,full_cohort_other_alias_unchanged=True,full_cohort_all_pixels_verified=False,full_cohort_mip_sampler_verified=False,full_cohort_runtime_verified=False,full_cohort_production_admitted=False)
    prior.observe(a,o,key,source,project,w,all_refs,full_cats,slots,full_physical,full_storage,required,set(all_refs),summary,progress,integrated_material=missing,integrated_hook=verify,integrated_full_scope=True)

def finalize(a,o):
    need(o["full_cohort_same_export"] and o["full_cohort_physical_png_closure_verified"] and o["full_cohort_material_closures"]==450 and o["unified_all_cohort_slots_closed"] and o["unified_exact_slots"]==34585)
    need(o["untested_both_inputs_rehashed"] and o["untested_both_exports_unchanged"] and o["untested_selected_provider_count"]==9 and o["untested_selected_provider_bytes"]==TOTAL_BYTES)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_partition(self):
        m=set(range(450));new=set(range(356,445));known=set(range(445,450))
        slots=Counter({0:31991,356:2247,445:347})
        self.assertEqual(partition_materials(m,new,known,slots),set(range(356)))
        with self.assertRaises(ValueError):partition_materials(m,new,known|{0},slots)
    def fixture(self):
        old=set(range(1027));new=set(range(141,147))|set(range(1027,1209));known={0,1209}
        physical={k:("png_importer" if k<141 or 1027<=k<1043 or k==1209 else "no_registered_guid") for k in old|new|known}
        storage={}
        for k,v in physical.items():
            if v=="png_importer":storage[k]=("inline_bounded",None,1)
            elif k in old:storage[k]=("stream_not_in_export_input","abcdefgh"[(k-141)%8],1)
            else:storage[k]=("stream_not_in_export_input","abcdefi"[(k-1043)%7],1)
        sizes={k:600000000 for k in "abcde"};sizes.update(f=848945664,g=40009192,h=40009192,i=9989008)
        return old,new,known,physical,storage,sizes
    def test_provider_union(self):
        self.assertEqual(plan(*self.fixture()),set("abcdefghi"))
    def test_unknown_provider_rejected(self):
        q=list(self.fixture());q[3][1209]="no_registered_guid";q[4][1209]=("stream_not_in_export_input","j",1);q[5]["j"]=1
        with self.assertRaises(ValueError):plan(*q)
    def test_missing_texture_alias_overlap_rejected(self):
        q=list(self.fixture());q[3][141]="png_importer"
        with self.assertRaises(ValueError):plan(*q)

if __name__=="__main__":raise SystemExit(prior.main(context_partition_hook=observe,history_hook=history,status=STATUS,finalize_hook=finalize,marker="WM01_FULL_COHORT_RESOURCE_CLOSURE"))
