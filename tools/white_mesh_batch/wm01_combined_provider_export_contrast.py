"""Combined bounded export closure after all three disjoint provider proofs.

The previous private exports were cleaned, so combined verification requires
restaging exactly the eight already authenticated providers. No repeat of
the three individual contrast runs; one fresh combined export, three
independent capped acquisition batches, and exact source-identity joins.
Pixel sampling is limited to previously cross-batch-dependent materials.
"""
import unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_remaining_provider_export_contrast as third
second=third.second;single=third.single;audit=third.audit;need=third.need;load=third.load
STATUS="OBSERVED_WM01_COMBINED_PROVIDER_EXPORT_CONTRAST"

def history():
    third.history()
    p=load(Path("clients/WHITE_MESH/actual-48199440080.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48199440080,147947660752,"1d842bbf5e37368dcefdaca882dd777dfd1feb4e","success",73,16))
    need(q["status"]==third.STATUS and q["source_rehash_gate_passed"] and q["contrast_input_exact_additions"] and q["contrast_both_export_inventories_unchanged"])
    need((q["contrast_selected_provider_count"],q["contrast_provider_bytes"],q["contrast_added_provider_after_png_importer"],q["contrast_absent_control_after_no_registered_guid"],q["contrast_present_control_after_png_importer"],q["contrast_material_physical_closure"],q["contrast_material_closed_source_slots"],q["contrast_pixel_exact_materials"],q["contrast_pixel_newly_restored_targets"])==(4,third.REMAINING_BYTES,243,643,141,94,634,4,14))
    need(q["contrast_material_installation_admitted"] is q["game_runtime"] is False)

def closure_partition(refs,physical,groups):
    # Independent material closures are disjoint because every one has at
    # least one missing target, and missing targets belong to disjoint groups.
    all_rows=set(refs)
    need(all(group<=all_rows for group in groups))
    independent=set().union(*groups)
    need(len(independent)==sum(map(len,groups)))
    present={k for k,v in refs.items() if all(physical[t]=="png_importer" for t in v)}
    need(not present&independent)
    return present,all_rows-independent-present

def choose(first,first_rows,first_targets,refs,slots,states,physical,records):
    previous,previous_rows,previous_targets=second.choose(first,refs,slots,states,physical,records,third.SECOND_CAP)
    remaining,remaining_rows,remaining_targets=third.choose(first,refs,slots,states,physical,records,third.SECOND_CAP)
    need(len(first_rows)==86 and len(first_targets)==263 and len(previous_rows)==127 and len(previous_targets)==380 and len(remaining_rows)==94 and len(remaining_targets)==243)
    need(sum(slots[k] for k in remaining_rows)==634 and len(previous)==3 and len(remaining)==4)
    groups=[{first},previous,remaining];names=set().union(*groups);need(len(names)==8 and len(names)==sum(map(len,groups)))
    targets=first_targets|previous_targets|remaining_targets
    need(len(targets)==886 and len(targets)==len(first_targets)+len(previous_targets)+len(remaining_targets))
    need(sum(records["Raft_Data/"+p][1] for p in names)==3928964048)
    need(sum(states[k][2] for k in targets)==1240484648)
    need(all(physical[k]=="no_registered_guid" for k in targets))
    present,cross=closure_partition(refs,physical,[first_rows,previous_rows,remaining_rows])
    need(len(present)==47 and len(cross)==2 and len(refs)==356)
    need(all(refs[k]&targets and all(physical[t] in ("png_importer","no_registered_guid") and (states[t][0] in audit.READY or t in targets) for t in refs[k]) for k in cross))
    return groups,set(refs),targets,cross

def main():
    history()
    return single.main(combined_plan=choose,status=STATUS)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_independent_and_cross_partition(self):
        refs={1:{"p"},2:{"q"},3:{"p","q"},4:{"old"}}
        physical={"p":"no_registered_guid","q":"no_registered_guid","old":"png_importer"}
        self.assertEqual(closure_partition(refs,physical,[{1},{2}]),({4},{3}))
        with self.assertRaises(ValueError):closure_partition(refs,physical,[{1},{1,2}])
        with self.assertRaises(ValueError):closure_partition(refs,physical,[{1,4},{2}])
        with self.assertRaises(ValueError):closure_partition(refs,physical,[{5},{2}])

if __name__=="__main__":raise SystemExit(main())
