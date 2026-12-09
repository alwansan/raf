"""Integrate all 89 newly classified material resources and all 34585 cohort
renderer references in a single private corrected export. Authenticate exactly
the same seven previously used providers; no other payload expansion.
Textures: physical PNG closure for all 188, bounded sampled pixels only.
Not full texture closure of all 450 materials; not runtime or production.
"""
import unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_residual_three_material_closure as residual
from tools.white_mesh_batch import wm01_unified_renderer_slot_closure as unified

prior=residual.prior;dep=prior.dep;tx=prior.tx;need=prior.need;load=prior.load
redirect=unified.redirect
STATUS="OBSERVED_WM01_UNIFIED_NEW_SET_RESOURCE_CLOSURE"

def history():
    residual.history();unified.history()
    p=load(Path("clients/WHITE_MESH/actual-48246979383.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48246979383,148107765853,"0c0f46bf62f65361b79e7e309fc639079a07e5c6","success",96,16))
    need(q["status"]==unified.STATUS and q["source_rehash_gate_passed"] and q["unified_same_export"] and q["unified_all_cohort_slots_closed"] and q["unified_inventory_unchanged"])
    need((q["unified_same_export_material_bodies"],q["unified_exact_renderers"],q["unified_exact_slots"])==(450,31837,34585))
    p=load(Path("clients/WHITE_MESH/actual-48240324992.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48240324992,148085520986,"da21d62f49fbb6a60d5037debf56a57c08fa670d","success",74,16))
    need(q["status"]==residual.STATUS and q["source_rehash_gate_passed"] and q["residual_three_material_closures_verified"] and q["residual_all_pixels_verified"])
    need((q["untested_material_physical_closure"],q["untested_material_closed_source_slots"],q["residual_distinct_referenced_textures"])==(3,18,7))

def select(refs,cats,slots,physical,storage,dependencies,pins,missing):
    textured={k for k in refs if refs[k]};empty=set(refs)-textured
    need((len(refs),len(textured),len(empty),sum(slots[k] for k in textured),sum(slots[k] for k in empty))==(89,73,16,2194,53))
    need(missing in empty and slots[missing]==13 and set(dependencies)=={k for k in textured if cats[k] in dep.CATS[:2]})
    extra=textured-set(dependencies);need(len(extra)==3 and sum(slots[k] for k in extra)==18 and all(cats[k]==dep.CATS[2] for k in extra))
    used=set().union(*refs.values());need(set(physical)==set(storage)==used and len(used)==188)
    need(Counter(physical.values())=={"png_importer":16,"no_registered_guid":172})
    need(all(storage[k][0] in prior.audit.READY|{"stream_not_in_export_input"} for k in used))
    need(all(storage[k][0]=="stream_not_in_export_input" for k in used if physical[k]=="no_registered_guid"))
    required={storage[k][1] for k in used if storage[k][0]=="stream_not_in_export_input"}
    need(required==set(pins) and len(required)==7 and sum(pins.values())==3858934672)
    return textured,empty,required

def observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,chosen,rows,summary,progress,dependencies,pins,*,context):
    ctx_source,ctx_project,ctx_w,t,ctx_key,matches,hits,details,names,flags,passes,projection,ctx_progress=context
    need(ctx_source is source and ctx_project==project and ctx_w is w and ctx_key==key and ctx_progress is progress)
    need(all(summary.get(k)==v for k,v in prior.EXPECTED.items()))
    missing_set=set(matches)-set(details["exact"]);need(len(missing_set)==1)
    missing=next(iter(missing_set))
    # Reauthenticate actual baseline class21 redirect and both source aliases.
    base=redirect.audit.inspect(source,project,w,t,key,matches,hits,details,names,flags,passes,projection,progress)
    need(base["redirect_distinct_source_material_aliases"]==2 and base["redirect_renderer"]["exact_engine_reference_slots"]==13 and base["textureless_physical_closure_exact"]==15)
    ptr=details["targets"][(21,*missing)][1]
    aliases=set()
    for r in w["objects"]:
        if r.get("class_id")!=21:continue
        try:
            if tx.prior.graph.pointer(r["export"])==ptr:aliases.add(tx.prior.graph.identity(r["source"]))
        except Exception:continue
    need(missing in aliases and len(aliases)==2);other=next(iter(aliases-{missing}))
    textured,empty,required=select(refs,cats,slots,physical,storage,dependencies,pins,missing)
    need(all(pins[n]==source.records["Raft_Data/"+n][1] for n in required))
    o.update(integrated_baseline_redirect_authenticated=True,integrated_exact_provider_union=True)
    def verify(new_source,new_project,ww,bb,tt,key2,matptr,complete,refs2,slots2,tested,samples,trace,ix,out,phase):
        need(key2==key and refs2 is refs and slots2 is slots and complete==set(refs) and len(matptr)==89)
        need(len(complete&textured)==73 and len(complete&empty)==16)
        need(out["untested_material_edges_exact"]==out["untested_material_physical_closure"]==89 and out["untested_material_closed_source_slots"]==2247)
        target=(21,*missing);delta=redirect.verify_trace_delta(redirect.trace_rows(w),redirect.trace_rows(ww),target)
        other_info,other_ptr,_=tx.join.inspect_targets(ww,{(21,*other)})[(21,*other)]
        need(other_info["classification"]=="engine_redirect" and other_ptr==ptr)
        stats=Counter(matching_renderer_slots=34585);new_details={}
        phase["phase"]="integrated_same_export_all_450_materials"
        prior.census.export_audit(new_project,ww,tt,key,matches,hits,stats,phase,new_details)
        need(stats["material_export_body_exact"]==stats["material_unique_export_trace"]==450 and stats["material_export_trace_unproved"]==stats["renderer_slots_without_exact_material_export"]==0)
        need(set(new_details["exact"])==set(matches) and all(new_details["exact"][k]==v for k,v in matptr.items()))
        tree,env,ts=dep.source_refs(new_source,missing);need(not ts and len(env)==9)
        fid,g,kind=matptr[missing];need(fid==2100000 and str(kind)=="2")
        body=tx.resources.document(ix[g][0],fid,21);typed=tx.candidate.typed_material(body)
        need(redirect.scalar_gate(tree,typed)==5)
        r=unified.inspect(new_project,ww,tt,matches,hits,new_details,phase)
        need(r["unified_all_cohort_slots_closed"] and r["unified_exact_slots"]==34585)
        need(out["contrast_selected_after_png_importer"]==172 and out["contrast_present_control_after_png_importer"]==16 and out.get("contrast_absent_control_targets",0)==0)
        # Distinguish complete physical closure from the bounded pixel sample.
        out.update(r,integrated_same_export=True,integrated_new_material_closures=89,integrated_textured_material_closures=73,integrated_textureless_material_closures=16,integrated_new_material_source_slots=2247,integrated_texture_identities_present=188,integrated_original_redirect_body_restored=True,integrated_other_alias_unchanged=True,integrated_other_material_shader_trace_signatures_unchanged=delta,integrated_all_top_pixels_verified=False,integrated_full_game_verified=False,integrated_production_admitted=False)
    prior.observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,required,set(refs),summary,progress,integrated_material=missing,integrated_hook=verify)

def finalize(a,o):
    need(o["integrated_same_export"] and o["unified_same_export"] and o["unified_all_cohort_slots_closed"] and o["integrated_new_material_closures"]==89 and o["integrated_texture_identities_present"]==188)
    need(o["untested_both_inputs_rehashed"] and o["untested_both_exports_unchanged"])

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        refs={k:{k} for k in range(73)}
        for k in range(73,89):refs[k]=set()
        refs[0].update(range(73,188))
        cats={k:dep.CATS[0] if k<70 or k>=73 else dep.CATS[2] for k in refs}
        slots=Counter({k:0 for k in refs});slots.update({0:2176,70:18,73:13,74:40})
        physical={k:"png_importer" if k<16 else "no_registered_guid" for k in range(188)}
        names=list("abcdefg");storage={k:("stream_not_in_export_input",names[k%7],1) for k in physical}
        pins=dict.fromkeys(names,1);pins["a"]=3858934666
        return refs,cats,slots,physical,storage,set(range(70)),pins,73
    def test_exact_scope(self):
        a=self.fixture();x,y,z=select(*a);self.assertEqual((len(x),len(y),len(z)),(73,16,7))
    def test_unneeded_provider_rejected(self):
        a=list(self.fixture());a[6]["h"]=1
        with self.assertRaises(ValueError):select(*a)
    def test_textured_redirect_rejected(self):
        a=list(self.fixture());a[-1]=0
        with self.assertRaises(ValueError):select(*a)

if __name__=="__main__":raise SystemExit(prior.main(context_partition_hook=observe,history_hook=history,status=STATUS,finalize_hook=finalize,marker="WM01_UNIFIED_NEW_SET_RESOURCE_CLOSURE"))
