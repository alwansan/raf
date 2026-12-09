"""Transfer the visually preferred high-use ASTC4 candidate into the actual
same-instance bounded augmented export, not only the reduced 12-file packet.

No production install, full-game closure, runtime or distribution. Preserve
every other asset and every other standalone material texture consumer.
"""
import argparse,json,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_high_use_astc4_native_binding as bind
from tools.white_mesh_batch import wm01_high_use_astc4_android_contrast as visual

mip=bind.mip;need=bind.need;load=bind.load;sha=bind.sha;transfer=bind.transfer
PROJECT=mip.high.single.ROOT/"export"/"ExportedProject"
PLAN=mip.high.ROOT/"astc4-export-transfer-private.json"
STATUS="OBSERVED_WM01_HIGH_USE_ASTC4_AUGMENTED_EXPORT_TRANSFER"

def history():
    visual.history()
    r=load(Path("clients/WHITE_MESH/actual-48273476947.json"));q=r["observation"];d=r["derived"]
    need((r["run_id"],r["job_id"],r["head_sha"],r["conclusion"],r["authored_controls"],r["successful_steps"])==
         (48273476947,148197052254,"154a858fbca13d1f69bab3c6dbdd396193cd19f6","success",142,34))
    need(r["cleanup_success"] and q["status"]==visual.STATUS and q["repeat_rollback_exact"] and q["only_normal_binding_changed"]
         and q["all_views_historical_etc_metrics_exact"] and q["strict_original_geometry_admitted"] and q["source_sampler_exact"])
    need(q["private_frames"]==80 and q["android_layout_observations"]==10 and q["actual_exposed_slots_exact"]==45)
    need(d["compared_view_positions"]==8618 and d["reference"]=="lossless_source_packed_RGBA32")
    need(d["sums"]=={"ETC":{"max_rgb_error_sum":45123,"gt32":184,"covered":8618},
                    "ASTC4_PACKED":{"max_rgb_error_sum":7144,"gt32":3,"covered":8618},
                    "ASTC4_UNPACKED":{"max_rgb_error_sum":6160,"gt32":2,"covered":8618}})
    need(all(x["coverage"]["dual_background_union_mask_equal"] for v in q["views"] for x in v["comparisons"]))
    return "unpacked"

def fingerprint(snap):
    return sha(json.dumps([snap[0],sorted(snap[1])],sort_keys=True,separators=(",",":")).encode())

def identities(run):
    p,g,q,small,_=bind.packet(run);w=load(mip.high.single.ROOT/"w1.json");b=load(mip.high.single.ROOT/"b02.json");t=load(mip.high.single.ROOT/"renderer.json")
    need(w["export_instance"]==b["export_instance"]==t["export_instance"]==p["export_instance"])
    snap=transfer.inventory(PROJECT);files,dirs=snap;idx=transfer.meta_index(PROJECT,files,dirs)
    m=p["material"];tex=next(x for x in p["textures"] if x["guid"]==g)
    need(idx[m["guid"]]==(m["path"],False) and idx[g]==(tex["path"],False))
    # Match original export material and each of its three exact PNG/meta
    # pairs to the source-authenticated reduced packet, not name or GUID alone.
    paths={m["path"],m["path"]+".meta"}|{k for x in p["textures"] for k in (x["path"],x["path"]+".meta")}
    need(len(paths)==8 and all(k in files and k in small[0] and files[k][:2]==small[0][k][:2] for k in paths))
    need(files[m["path"]][1]==m["sha256"])
    return p,g,q,snap,idx

def seal(a,o):
    history();s=load(a.source)
    need(s["run_id"]==a.run_id and s["status"]=="PREPARED_WM01_HIGH_USE_RESTORED_SCENE" and s["source_rehash_gate_passed"]
         and s["contrast_both_export_inventories_unchanged"] and s["contrast_augmented_input_rehashed"])
    need((s["contrast_selected_provider_count"],s["contrast_provider_bytes"],s["contrast_material_closed_source_slots"])==(1,1779131136,5695))
    p,g,q,snap,idx=identities(a.run_id);need(not PLAN.exists())
    (PLAN).write_text(json.dumps(dict(run_id=a.run_id,binding=mip.identity(p),normal_guid=g,inventory_sha256=fingerprint(snap)),sort_keys=True)+"\n")
    o.update(status="SEALED_WM01_HIGH_USE_AUGMENTED_EXPORT",phase="complete",source_identity_exact=True,protected_export_assets=len(snap[0]),
             selected_source_material_slot_exposure=5695,full_game_export_closed=False)

def expected_refs(refs,rel,old,new):
    hits=[k for k in refs if k[0]==rel]
    need(len(hits)==1 and refs[hits[0]]==1 and hits[0][3:]==(2800000,old,3))
    k=hits[0];out=refs.copy();del out[k];out[(*k[:4],new,2)]+=1
    return out

def transaction(a,o):
    need(history()=="unpacked")
    r=load(a.binding);need(r["run_id"]==a.run_id and r["status"]==bind.STATUS and r["exact_compiled_mips"]==22
         and r["candidate_transactions_completed"]==2 and r["exact_rollback"] and r["native_payloads_exact"]==2)
    p,g,q,snap,idx=identities(a.run_id);files,dirs=snap;m=p["material"];plan=load(PLAN)
    need(plan==dict(run_id=a.run_id,binding=mip.identity(p),normal_guid=g,inventory_sha256=fingerprint(snap)))
    n=load(bind.ROOT/"input.json");receipt=load(bind.ROOT/"receipt.json")
    need(n["run_id"]==receipt["run_id"]==a.run_id and receipt["input_sha256"]==sha((bind.ROOT/"input.json").read_bytes()))
    x=n["items"][1];y=receipt["items"][1]
    need(x["label"]==y["label"]=="wm01_astc_1_4" and x["case_index"]==1 and x["bytes"]==1398128
         and x["mips"]==11 and x["sampler"]==q["sampler"] and y["persistent_exact"] is y["geometry_exact"] is y["sampler_exact"] is y["raw_exact"] is True)
    new,asset,meta=bind.prior.check_native(bind.ROOT/"captured"/(x["label"]+".asset"),x,y)
    need(new not in idx and new not in transfer.reg.RESERVED_META_GUIDS)
    o["phase"]="preimage_and_consumers"
    transfer.absence(PROJECT,files,{new});need(transfer.inventory(PROJECT)==snap)
    refs,total=bind.prior.target_occurrences(PROJECT,files,{g,new})
    want=expected_refs(refs,m["path"],g,new)
    before_missing=transfer.census.census(PROJECT,{m["path"]})
    need(not any(k[0]==m["path"] for k in before_missing))
    rel="Assets/Wm01HighUseAstc4_Unpacked.asset";adds={rel:asset,rel+".meta":meta}
    need(not ({k.casefold() for k in adds}&{k.casefold() for k in (*files,*dirs)}))
    mat=transfer.path(PROJECT,m["path"]);before=mat.read_bytes()
    need(sha(before)==m["sha256"]==files[m["path"]][1])
    fixed=bind.binding.patch_one(before,g,new,set(idx))
    o.update(phase="private_transaction",protected_export_assets=len(files),bounded_standalone_texenv_slots=total,
             original_normal_consumer_slots=sum(refs.values()),other_original_normal_consumer_slots=sum(refs.values())-1)
    made=[];changed=False
    try:
        for k,v in adds.items():
            path=transfer.path(PROJECT,k)
            with path.open("xb") as f:made.append(path);f.write(v)
        changed=True;transfer.atomic(mat,fixed,files[m["path"]][2])
        after,d=transfer.inventory(PROJECT)
        need(d==dirs and set(after)==set(files)|set(adds) and all(after[k]==v for k,v in files.items() if k!=m["path"]))
        need(after[m["path"]]==(len(fixed),sha(fixed),files[m["path"]][2]))
        need(all(after[k][:2]==(len(v),sha(v)) for k,v in adds.items()))
        need(transfer.meta_index(PROJECT,after,d)[new]==(rel,False))
        need(transfer.reg.is_texture(PROJECT/rel,transfer.reg.read(PROJECT/(rel+".meta")),2800000))
        actual,nslots=bind.prior.target_occurrences(PROJECT,after,{g,new})
        need(actual==want and nslots==total and transfer.census.census(PROJECT,{m["path"]})==before_missing)
        o.update(native_asset_added=True,native_mips_exact=11,native_payload_bytes=1398128,
                 only_selected_bumpmap_pointer_changed=True,other_assets_unchanged=True,
                 standalone_consumer_multiset_exact=True,selected_missing_multiset_unchanged=True)
    finally:
        if changed:transfer.atomic(mat,before,files[m["path"]][2])
        for path in reversed(made):path.unlink()
        need(transfer.inventory(PROJECT)==snap and bind.prior.target_occurrences(PROJECT,files,{g,new})==(refs,total)
             and transfer.census.census(PROJECT,{m["path"]})==before_missing)
        o["exact_rollback"]=True
    o.update(status=STATUS,phase="complete",selected_candidate="unpacked_ASTC4",selected_materials=1,
             selected_source_material_slot_exposure=5695,full_game_export_closed=False,
             actual_game_import=False,full_game_fanout_verified=False,production_format_admitted=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("seal","verify"))
    for k in ("source","binding","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,
           production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    try:
        if a.mode=="seal":seal(a,o)
        else:transaction(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_HIGH_USE_ASTC4_EXPORT_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]!="INCONCLUSIVE" else 2

class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(history(),"unpacked")
    def test_consumer_preservation(self):
        g="a"*32;n="b"*32
        a=("Assets/a.mat",0,1,2800000,g,3);b=("Assets/b.mat",0,2,2800000,g,3);refs=Counter({a:1,b:1})
        self.assertEqual(expected_refs(refs,a[0],g,n),Counter({(*a[:4],n,2):1,b:1}))
        self.assertEqual(refs,Counter({a:1,b:1}))
        with self.assertRaises(ValueError):expected_refs(Counter({a:2,b:1}),a[0],g,n)
    def test_inventory_commitment(self):
        f={"Assets/a":(2,"a"*64,384)}
        self.assertNotEqual(fingerprint((f,{"Assets"})),fingerprint((f,{"Assets","Assets/f"})))

if __name__=="__main__":raise SystemExit(main())
