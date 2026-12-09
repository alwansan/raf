"""Rejoin both observed disjoint batches in one private source export.

Only the exact seven previously authenticated providers may be acquired.
All 188 texture identities and 70 independently planned material rows are
measured; cross-batch materials receive priority for bounded pixel checks.
"""
import unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_untested_remaining_provider_contrast as remaining
prior=remaining.prior;need=prior.need;load=prior.load
STATUS="OBSERVED_WM01_UNTESTED_COMBINED_PROVIDER_CONTRAST"

def history():
    remaining.history()
    p=load(Path("clients/WHITE_MESH/actual-48226485539.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48226485539,148039349468,"66bb8ff08e2d1a5103adc34b584f9cbd84482ba3","success",66,16))
    need(q["status"]==remaining.STATUS and q["source_rehash_gate_passed"] and q["untested_both_inputs_rehashed"] and q["untested_both_exports_unchanged"])
    need((q["untested_selected_provider_count"],q["untested_selected_provider_bytes"],q["contrast_selected_after_png_importer"],q["contrast_absent_control_after_no_registered_guid"],q["contrast_present_control_after_png_importer"],q["untested_material_physical_closure"],q["untested_material_closed_source_slots"],q["remaining_cross_batch_materials"],q["remaining_cross_batch_source_slots"],q["remaining_disjoint_texture_union_observed"])==(4,1774031824,60,112,16,18,248,4,56,172))
    need(q["untested_installation_admitted"] is q["remaining_single_combined_export_verified"] is q["game_runtime"] is False)

def verify_partition(deps,first,rows,pins,slots):
    rest,independent,cross=remaining.partition(deps,first,rows,pins)
    need((len(first),len(rest),sum(pins[n] for n in first),sum(pins[n] for n in rest))==(3,4,2084902848,1774031824))
    need((len(rows),len(independent),len(cross),sum(slots[k] for k in rows),sum(slots[k] for k in independent),sum(slots[k] for k in cross))==(48,18,4,1872,248,56))
    need(len(deps)==70 and sum(slots[k] for k in deps)==2176)
    return rest,cross

def observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,chosen,rows,summary,progress,dependencies,pins):
    need(all(summary.get(k)==v for k,v in prior.EXPECTED.items()))
    rest,cross=verify_partition(dependencies,chosen,rows,pins,slots)
    first_targets={k for k,v in storage.items() if v[0]=="stream_not_in_export_input" and v[1] in chosen}
    remaining_targets={k for k,v in storage.items() if v[0]=="stream_not_in_export_input" and v[1] in rest}
    need(len(first_targets)==112 and len(remaining_targets)==60 and not first_targets&remaining_targets)
    need(first_targets|remaining_targets=={k for k,v in physical.items() if v=="no_registered_guid"})
    prior.observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,set(pins),set(dependencies),summary,progress,combined_cross=cross)
    need(o["contrast_selected_after_png_importer"]==172 and o["contrast_present_control_after_png_importer"]==16 and o.get("contrast_absent_control_targets",0)==0)
    need(o["untested_material_physical_closure"]==70 and o["untested_material_closed_source_slots"]==2176 and o["combined_cross_closed_materials"]==4 and o["combined_cross_closed_slots"]==56)
    o.update(combined_all_texture_identities_present=188,combined_first_batch_materials_rejoined=48,combined_remaining_batch_materials_rejoined=18,combined_cross_batch_materials_rejoined=4,combined_single_export_verified=True)

def main():
    return prior.main(partition_hook=observe,history_hook=history,status=STATUS)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_total(self):
        self.assertEqual(2084902848+1774031824,3858934672)
    def test_wrong_partition_rejected(self):
        with self.assertRaises(ValueError):verify_partition({1:{"a"},2:{"a","b"}},{"a"},{1},{"a":5,"b":6},{1:1,2:1})

if __name__=="__main__":raise SystemExit(main())
