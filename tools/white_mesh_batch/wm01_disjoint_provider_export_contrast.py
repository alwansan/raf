"""Disjoint additional provider export contrast; never re-acquire the first provider.

Select an exact bounded subset of the seven remaining absent providers from
the freshly authenticated baseline. No production install or combined closure.
"""
import functools,itertools,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_single_provider_export_contrast as single
audit=single.audit;need=single.need;load=single.load
STATUS="OBSERVED_WM01_DISJOINT_PROVIDER_EXPORT_CONTRAST"

def history():
    single.history()
    p=load(Path("clients/WHITE_MESH/actual-48196640600.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48196640600,147938054289,"a93270a31d5143eb97c262da7ff90e2f93923539","success",67,16))
    need(q["status"]==single.STATUS and q["source_rehash_gate_passed"] and q["contrast_input_single_addition"] and q["contrast_both_export_inventories_unchanged"])
    need((q["contrast_added_provider_after_png_importer"],q["contrast_absent_control_after_no_registered_guid"],q["contrast_present_control_after_png_importer"],q["contrast_material_physical_closure"],q["contrast_pixel_exact_materials"],q["contrast_pixel_newly_restored_targets"])==(263,623,141,86,4,12))
    need(q["contrast_material_installation_admitted"] is q["game_runtime"] is False)

def choose(first,refs,slots,states,physical,records,cap):
    need(type(cap) is int and 0<cap<=audit.MAX_PROVIDER)
    remaining=sorted({v[1] for v in states.values() if v[0]=="stream_not_in_export_input"}-{first})
    need(0<len(remaining)<=7)
    by_provider={p:{k for k,v in states.items() if v[0]=="stream_not_in_export_input" and v[1]==p} for p in remaining}
    sizes={p:records["Raft_Data/"+p][1] for p in remaining}
    # Enumerate at most 127 subsets; maximize original renderer-slot reach
    # of independently closed materials, then restored targets, then size.
    candidates=[]
    for n in range(1,len(remaining)+1):
        for providers in itertools.combinations(remaining,n):
            size=sum(sizes[p] for p in providers)
            if size>cap:continue
            targets=set().union(*(by_provider[p] for p in providers))
            if any(physical[k]!="no_registered_guid" for k in targets):continue
            rows={mk for mk,keys in refs.items() if keys&targets and all(physical[k] in ("no_registered_guid","png_importer") and (states[k][0] in audit.READY or k in targets) for k in keys)}
            if not rows:continue
            candidates.append((-sum(slots[k] for k in rows),-len(targets),size,providers,rows,targets))
    need(bool(candidates))
    _,_,_,providers,rows,targets=min(candidates,key=lambda c:c[:4])
    return set(providers),rows,targets

def main():
    history()
    # Reuse the exact tested acquisition, identity join, pixel selection and
    # final rehash. The batch policy changes only private selection.
    original=single.contrast
    single.contrast=functools.partial(original,batch_plan=choose)
    single.STATUS=STATUS
    try:return single.main()
    finally:single.contrast=original;single.STATUS="OBSERVED_WM01_SINGLE_PROVIDER_EXPORT_CONTRAST"

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_disjoint_budget_and_closure(self):
        states={"a":("stream_not_in_export_input","first",1),"b":("stream_not_in_export_input","p",2),"c":("stream_not_in_export_input","q",3),"d":("stream_export_input_verified","old",4)}
        phy={"a":"no_registered_guid","b":"no_registered_guid","c":"no_registered_guid","d":"png_importer"}
        refs={1:{"a","b"},2:{"b","d"},3:{"c"},4:{"b","c"}}
        slots={1:1000,2:10,3:20,4:100}
        rec={"Raft_Data/p":("single",8),"Raft_Data/q":("single",5)}
        self.assertEqual(choose("first",refs,slots,states,phy,rec,10),({"q"},{3},{"c"}))
        self.assertEqual(choose("first",refs,slots,states,phy,rec,13),({"p","q"},{2,3,4},{"b","c"}))
        with self.assertRaises(ValueError):choose("first",refs,slots,states,phy,rec,4)
    def test_exact_multiple_additions(self):
        before={"a":(1,"a")};pins={"p":("single",2,"p"),"q":("single",3,"q")}
        after=dict(before,p=(2,"p"),q=(3,"q"))
        self.assertTrue(single.verify_additions(before,after,pins))
        for v in (dict(after,x=(1,"x")),dict(before,p=(2,"p")),dict(after,a=(1,"b"))):
            with self.assertRaises(ValueError):single.verify_additions(before,v,pins)
    def test_multi_provider_transition(self):
        old={1:"no_registered_guid",2:"no_registered_guid",3:"no_registered_guid"}
        states={k:("stream_not_in_export_input",n,1) for k,n in enumerate(("p","q","first"),1)}
        r=single.transition(old,{1:"png_importer",2:"png_importer",3:"no_registered_guid"},states,{"p","q"},{1,2})
        self.assertEqual((r["contrast_selected_after_png_importer"],r["contrast_absent_control_after_no_registered_guid"]),(2,1))
        with self.assertRaises(ValueError):single.transition(old,old,states,{"p","q"},{3})

if __name__=="__main__":raise SystemExit(main())
