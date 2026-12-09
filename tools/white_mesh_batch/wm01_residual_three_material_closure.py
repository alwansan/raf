"""Verify the three previously excluded textured source materials, now covered
under the expanded 692-key projection hypothesis. Acquire only the exact union
of their absent manifest-pinned providers. Textureless rows are reported
separately. No shader installation, Unity player, game or phone claims.
"""
import unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_untested_combined_provider_contrast as combined
prior=combined.prior;dep=prior.dep;audit=prior.audit;need=prior.need;load=prior.load
STATUS="OBSERVED_WM01_RESIDUAL_THREE_MATERIAL_CLOSURE"

def history():
    combined.history()
    p=load(Path("clients/WHITE_MESH/actual-48227895031.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48227895031,148044086279,"79486ce9bd7f5b5c12a135dd0cd3ff32f2a42d92","success",69,16))
    need(q["status"]==combined.STATUS and q["source_rehash_gate_passed"] and q["combined_single_export_verified"] and q["untested_both_inputs_rehashed"] and q["untested_both_exports_unchanged"])
    need((q["combined_all_texture_identities_present"],q["untested_material_physical_closure"],q["untested_material_closed_source_slots"],q["overlap_excluded_no_candidate_materials"])==(188,70,2176,3))
    need(q["untested_installation_admitted"] is q["game_runtime"] is False)
    p=load(Path("clients/WHITE_MESH/actual-48232697511.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48232697511,148060207882,"af9cd467962b48595671bb484951e39c98ae4820","success",64,16))
    need(q["status"]=="OBSERVED_WM01_EXPANDED_692_MATERIAL_PROJECTION" and q["source_rehash_gate_passed"] and q["inventory_unchanged"] and q["expanded_projection_candidate_keys"]==692)
    c=q["expanded_projection_counts"];t=q["expanded_projection_transitions"]
    k=dep.CATS[2]+"__"+dep.CATS[1]
    need((t[k+"_materials"],t[k+"_slots"],t[k+"_exact_export_materials"])==(5,30,5))
    need(c.get("expanded_"+dep.CATS[2]+"_materials",0)==0 and c.get("any_regression_materials",0)==0)
    need(q["expanded_projection_hypothesis_only"] and q["expanded_projection_actual_engine_route_verified"] is q["expanded_projection_installation_admitted"] is False)

def select(refs,cats,slots,physical,storage,eligible,pins):
    need(set(refs)<=set(cats) and set(physical)==set(storage))
    old={k for k in refs if cats[k]==dep.CATS[2]}
    textured={k for k in old if refs[k]};empty=old-textured
    need((len(old),sum(slots[k] for k in old),len(textured),sum(slots[k] for k in textured),len(empty),sum(slots[k] for k in empty))==(5,30,3,18,2,12))
    need(not old&set(eligible))
    used=set().union(*(refs[k] for k in textured));need(bool(used) and used<=set(storage))
    need(all(physical[k] in ("png_importer","no_registered_guid") and storage[k][0] in audit.READY|{"stream_not_in_export_input"} for k in used))
    need(all(storage[k][0]=="stream_not_in_export_input" for k in used if physical[k]=="no_registered_guid"))
    required={storage[k][1] for k in used if storage[k][0]=="stream_not_in_export_input"}
    need(bool(required) and required<=set(pins) and any(physical[k]=="no_registered_guid" for k in used))
    return textured,empty,used,required

def observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,chosen,rows,summary,progress,dependencies,pins):
    need(all(summary.get(k)==v for k,v in prior.EXPECTED.items()))
    need((len(refs),len(physical),len(dependencies),sum(slots[k] for k in dependencies),len(pins),sum(pins.values()),summary["overlap_excluded_no_candidate_materials"])==(89,188,70,2176,7,3858934672,3))
    textured,empty,used,required=select(refs,cats,slots,physical,storage,dependencies,pins)
    need(all(pins[n]==source.records["Raft_Data/"+n][1] for n in required))
    o.update(residual_old_missing_materials=5,residual_old_missing_source_slots=30,residual_textured_materials=3,residual_textured_source_slots=18,residual_textureless_materials=2,residual_textureless_source_slots=12,residual_distinct_referenced_textures=len(used),residual_required_provider_count=len(required),residual_required_provider_bytes=sum(pins[n] for n in required),residual_unneeded_provider_count=len(pins)-len(required),residual_unneeded_provider_bytes=sum(pins[n] for n in set(pins)-required),residual_exact_dependency_union=True,residual_projection_only=True)
    prior.observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,required,textured,summary,progress,residual_scope=True)
    need(o["untested_material_edges_exact"]==o["untested_material_physical_closure"]==3 and o["untested_material_closed_source_slots"]==18)
    need(o.get("untested_material_edges_unproved",0)==0)
    need(o["contrast_selected_after_png_importer"]==o["untested_selected_missing_targets"] and o["contrast_present_control_after_png_importer"]==16)
    need(o.get("contrast_absent_control_after_no_registered_guid",0)==172-o["untested_selected_missing_targets"])
    need(o.get("contrast_absent_control_targets",0)==172-o["untested_selected_missing_targets"])
    o.update(residual_three_material_closures_verified=True,residual_all_pixels_verified=o["untested_pixel_exact_materials"]==3,residual_same_export_as_previous_70=False)

def finalize(a,o):
    prefix="new_"+dep.CATS[2]
    # Rejoin all three actual baseline descriptor rows and keep the no-texture
    # census separate. Do not convert an aggregate projection into routing proof.
    need((o[prefix+"_descriptor_planning_materials"],o[prefix+"_descriptor_planning_slots"],o[prefix+"_no_nonnull_texture_materials"],o[prefix+"_no_nonnull_texture_slots"])==(3,18,2,12))
    need((o[prefix+"_material_physical_closure_exact"],o[prefix+"_material_physical_closure_exact_slots"])==(2,12))
    need(o["residual_three_material_closures_verified"])
    o.update(residual_baseline_textureless_physical_closure_count=2,residual_baseline_textureless_source_slots=12,residual_actual_engine_route_verified=False,residual_production_admitted=False)

def main():
    return prior.main(partition_hook=observe,history_hook=history,status=STATUS,finalize_hook=finalize)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        refs={0:{10},1:{11},2:{10,12},3:set(),4:set(),5:{13}}
        cats={k:dep.CATS[2] if k<5 else dep.CATS[0] for k in refs}
        slots=Counter({0:4,1:6,2:8,3:5,4:7,5:100})
        physical={10:"no_registered_guid",11:"no_registered_guid",12:"png_importer",13:"no_registered_guid"}
        storage={10:("stream_not_in_export_input","a",16),11:("stream_not_in_export_input","b",16),12:(next(iter(audit.READY)),None,16),13:("stream_not_in_export_input","c",16)}
        return refs,cats,slots,physical,storage,{5},{ "a":100,"b":200,"c":300}
    def test_minimal_union_excludes_unrelated_provider(self):
        self.assertEqual(select(*self.fixture()),({0,1,2},{3,4},{10,11,12},{"a","b"}))
    def test_no_implicit_missing_provider(self):
        args=list(self.fixture());args[-1]={"a":100,"c":300}
        with self.assertRaises(ValueError):select(*args)
    def test_no_overlap_with_verified_materials(self):
        args=list(self.fixture());args[-2]={0,5}
        with self.assertRaises(ValueError):select(*args)
    def test_wrong_slot_count_rejected(self):
        args=list(self.fixture());args[2][0]=3
        with self.assertRaises(ValueError):select(*args)

if __name__=="__main__":raise SystemExit(main())
