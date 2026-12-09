"""Final disjoint provider batch for the authenticated 886-target census.

Re-identify the first and second successful provider sets from exact
historical selection rules and aggregate receipts. Never acquire them again.
The remaining four providers fit the existing acquisition cap. Evidence
remains independent across exports, not a single combined project.
"""
import unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_disjoint_provider_export_contrast as second
single=second.single;audit=single.audit;need=single.need;load=single.load
STATUS="OBSERVED_WM01_REMAINING_PROVIDER_EXPORT_CONTRAST"
SECOND_BYTES=2141132912
SECOND_CAP=2147483648
REMAINING_BYTES=1242094800

def history():
    second.history()
    p=load(Path("clients/WHITE_MESH/actual-48198163366.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48198163366,147943283162,"192778b0efad6bf7b1152846c36cf9bb54def968","success",71,16))
    need(q["status"]==second.STATUS and q["source_rehash_gate_passed"] and q["contrast_input_exact_additions"] and q["contrast_both_export_inventories_unchanged"])
    need(q["contrast_prior_provider_excluded"] and q["contrast_prior_targets_excluded"]==263)
    need((q["contrast_selected_provider_count"],q["contrast_provider_bytes"],q["contrast_batch_budget_bytes"],q["contrast_added_provider_after_png_importer"],q["contrast_absent_control_after_no_registered_guid"],q["contrast_present_control_after_png_importer"],q["contrast_material_physical_closure"],q["contrast_material_closed_source_slots"],q["contrast_pixel_exact_materials"],q["contrast_pixel_newly_restored_targets"])==(3,SECOND_BYTES,SECOND_CAP,380,506,141,127,16416,4,12))
    need(q["contrast_material_installation_admitted"] is q["game_runtime"] is False)

def partition(first,prior,states,physical,records,cap):
    need(type(cap) is int and 0<cap<=audit.MAX_PROVIDER)
    missing={k:v[1] for k,v in states.items() if v[0]=="stream_not_in_export_input"}
    providers=set(missing.values())
    need(None not in providers and first in providers and prior and prior<=providers-{first})
    names=providers-{first}-prior
    targets={k for k,p in missing.items() if p in names}
    need(bool(names) and bool(targets) and all(physical[k]=="no_registered_guid" for k in targets))
    need(sum(records["Raft_Data/"+p][1] for p in names)<=cap)
    return names,targets

def choose(first,refs,slots,states,physical,records,cap):
    previous,previous_rows,previous_targets=second.choose(first,refs,slots,states,physical,records,SECOND_CAP)
    need(len(previous)==3 and len(previous_rows)==127 and len(previous_targets)==380)
    need(sum(records["Raft_Data/"+p][1] for p in previous)==SECOND_BYTES)
    need(sum(slots[k] for k in previous_rows)==16416 and sum(states[k][2] for k in previous_targets)==516213600)
    names,targets=partition(first,previous,states,physical,records,cap)
    need(len(names)==4 and len(targets)==243 and not targets&previous_targets)
    need(sum(records["Raft_Data/"+p][1] for p in names)==REMAINING_BYTES)
    need(sum(states[k][2] for k in targets)==351846112)
    rows={mk for mk,keys in refs.items() if keys&targets and all(physical[k] in ("no_registered_guid","png_importer") and (states[k][0] in audit.READY or k in targets) for k in keys)}
    need(bool(rows) and not rows&previous_rows)
    return names,rows,targets

def main():
    history()
    return single.main(batch_plan=choose,status=STATUS)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_partition_excludes_both_prior_sets(self):
        states={1:("stream_not_in_export_input","first",1),2:("stream_not_in_export_input","second",1),3:("stream_not_in_export_input","p",2),4:("stream_not_in_export_input","q",3),5:("stream_export_input_verified","original",4)}
        phy={1:"no_registered_guid",2:"no_registered_guid",3:"no_registered_guid",4:"no_registered_guid",5:"png_importer"}
        rec={"Raft_Data/p":("single",7),"Raft_Data/q":("single",5)}
        self.assertEqual(partition("first",{"second"},states,phy,rec,12),({"p","q"},{3,4}))
        with self.assertRaises(ValueError):partition("first",{"second"},states,phy,rec,11)
        with self.assertRaises(ValueError):partition("first",{"first"},states,phy,rec,12)
        with self.assertRaises(ValueError):partition("first",{"unknown"},states,phy,rec,12)
        with self.assertRaises(ValueError):partition("first",{"second"},states,dict(phy,**{} )|{3:"trace_unproved"},rec,12)

if __name__=="__main__":raise SystemExit(main())
