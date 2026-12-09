"""Restore only the four remaining providers of the untested saved-set scope.
Prove disjoint texture coverage and separate cross-batch material dependencies.
The first batch is not acquired again. All source identities stay private.
"""
import unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_untested_bounded_provider_contrast as prior
need=prior.need;load=prior.load
STATUS="OBSERVED_WM01_UNTESTED_REMAINING_PROVIDER_CONTRAST"
REMAINING_BYTES=1774031824

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48225049374.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48225049374,148034579632,"383a399accacbfbfead2dc85125e3e51eee9e53c","success",62,16))
    need(q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["untested_both_inputs_rehashed"] and q["untested_both_exports_unchanged"])
    need((q["untested_selected_provider_count"],q["untested_selected_provider_bytes"],q["contrast_selected_after_png_importer"],q["contrast_absent_control_after_no_registered_guid"],q["contrast_present_control_after_png_importer"],q["untested_material_physical_closure"],q["untested_material_closed_source_slots"],q["untested_pixel_exact_materials"])==(3,2084902848,112,60,16,48,1872,4))
    need(q["untested_installation_admitted"] is q["game_runtime"] is False)

def partition(deps,first,first_rows,pins):
    need(bool(first) and first<=set(pins) and all(v<=set(pins) for v in deps.values()))
    remaining=set(pins)-first
    need(bool(remaining))
    need(first_rows=={k for k,v in deps.items() if v<=first})
    rows={k for k,v in deps.items() if v<=remaining}-first_rows
    cross=set(deps)-rows-first_rows
    need(not first_rows&rows and not first_rows&cross and not rows&cross)
    need(all(deps[k]&first and deps[k]&remaining for k in cross))
    need(all(deps[k] and deps[k]<=remaining for k in rows))
    return remaining,rows,cross

def observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,chosen,rows,summary,progress,dependencies,pins):
    need(all(summary.get(k)==v for k,v in prior.EXPECTED.items()))
    rest,independent,cross=partition(dependencies,chosen,rows,pins)
    need(len(rest)==4 and sum(pins[n] for n in rest)==REMAINING_BYTES)
    need(len(dependencies)==70 and sum(slots[k] for k in dependencies)==2176)
    need(len(rows)==48 and sum(slots[k] for k in rows)==1872)
    need(len(independent)+len(cross)==22 and sum(slots[k] for k in independent|cross)==304)
    before={k for k,v in storage.items() if v[0]=="stream_not_in_export_input" and v[1] in chosen}
    targets={k for k,v in storage.items() if v[0]=="stream_not_in_export_input" and v[1] in rest}
    need(len(before)==112 and len(targets)==60 and not before&targets)
    need(before|targets=={k for k,v in physical.items() if v=="no_registered_guid"})
    used=set().union(*(refs[k] for k in independent));used_count=len(used&targets)
    o.update(remaining_prior_batch_excluded=True,remaining_independent_materials=len(independent),remaining_independent_source_slots=sum(slots[k] for k in independent),remaining_cross_batch_materials=len(cross),remaining_cross_batch_source_slots=sum(slots[k] for k in cross),remaining_union_planned_materials=70,remaining_union_planned_source_slots=2176)
    prior.observe(a,o,key,source,project,w,refs,cats,slots,physical,storage,rest,independent,summary,progress,disjoint_plan=(len(independent),sum(slots[k] for k in independent),4,60,used_count))
    need(o["contrast_selected_after_png_importer"]==60 and o["contrast_absent_control_after_no_registered_guid"]==112 and o["contrast_present_control_after_png_importer"]==16)
    o.update(remaining_disjoint_texture_union_observed=172,remaining_prior_texture_count=112,remaining_single_combined_export_verified=False)

def main():
    return prior.main(partition_hook=observe,history_hook=history,status=STATUS)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_partition_free_rows_not_double_counted(self):
        d={0:set(),1:{"a"},2:{"b"},3:{"a","b"}}
        self.assertEqual(partition(d,{"a"},{0,1},{"a":5,"b":6}),({"b"},{2},{3}))
    def test_prior_rows_must_rejoin(self):
        with self.assertRaises(ValueError):partition({1:{"a"},2:{"b"}},{"a"},set(),{"a":5,"b":6})
    def test_byte_budget(self):
        self.assertEqual(3858934672-2084902848,REMAINING_BYTES)
        self.assertLess(REMAINING_BYTES,prior.overlap.CAP)

if __name__=="__main__":raise SystemExit(main())
