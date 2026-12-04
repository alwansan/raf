"""Apply verified source-authoritative array grid fixes to the FULL private export.
Only commit the transaction if the unmodified whole-export B46 guard passes.
The caller owns the disposable export; original data and report identifiers stay private.
"""
import argparse,contextlib,json,unittest,tempfile
from collections import Counter
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_zip2_export_resources as resources
from tools.gt_rank2_b46_complete_targets import audit as complete
from tools.gt_rank2_b46_array_grid import audit as grid
from tools.gt_rank2_b46_provider_export import audit as prior
old=prior.old;need=old.need
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-complete-targets-actual-47313381368.json")
MAX_TARGETS=64
MAX_BYTES=256*1024**2

def source_snapshot(a,records):
    names=resources.choose(records,"full")
    need(len(names)==134 and sum(records[n][1] for n in names)==7532909297,"full_source_population")
    managed=sorted((a.original/"Raft_Data/Managed").glob("*.dll"))
    need(len(managed)==151 and all(x.name!="PlayFab_o.dll" for x in managed),"managed_population")
    names+=["Raft_Data/Managed/"+x.name for x in managed]
    result={}
    for n in names:
        rec=records[n]
        need(zip2.fingerprint(a.original/n)==(rec[1],rec[2]),"source_SHA")
        result[n]=[rec[1],rec[2]]
    return result

def inventory(project):
    files,dirs=old.reg.physical_entries(project/"Assets")
    return ({p.relative_to(project).as_posix():list(zip2.fingerprint(p)) for p in sorted(files)},
            sorted(p.relative_to(project).as_posix() for p in dirs))

def commit_candidate(a,out):
    h=old.load(HISTORY);o=h["observed"]
    need(h["actual_run"]==47313381368 and h["conclusion"]=="success" and o["full_export_b46_pass"]
         and o["admitted_array_targets"]==5 and o["exact_top_layers"]==30,"prior_bounded_receipt")
    records=zip2.manifest(a.manifest.parent)
    out["phase"]="full_source_authentication"
    source_pins=source_snapshot(a,records)
    w,b=old.load(a.w1),old.load(a.b02)
    bp,bg,mats=old.trace_indexes(w,b)
    src=old.probe.Source(a);need(src.records==records,"manifest")
    out["phase"]="full_export_census"
    meta,refs,bad,material_pins,counts=complete.scan(a.project)
    out["before"]=complete.summary(refs,bad,counts)
    before_guard,_=grid.guard(a.project)
    out["before_guard"]=before_guard
    need(len(bad)<=MAX_TARGETS,"invalid_target_budget")
    before,dirs=inventory(a.project)
    out["full_export_asset_files"]=len(before)
    out["phase"]="source_join_and_repair_plan"
    cache={};plans={};categories=Counter();slots=Counter();classes=Counter();exact=0;total=0
    for ptr in sorted(bad):
        n=len(refs[ptr])
        status,t,x=complete.source_join(src,a.project,refs[ptr],ptr,bp,bg,mats,cache)
        exact+=x
        cls=t["class_id"] if t else 0;classes[str(cls)]+=1
        label=status
        if status=="exact_source_join":
            if cls==187 and ptr[1] in meta and bad[ptr]=="target_type_rejected":
                label,p=complete.array_plan(a,src,ptr,t,meta[ptr[1]])
                if p:
                    if total+p["payload_bytes"]<=MAX_BYTES:
                        plans[ptr]=p;total+=p["payload_bytes"]
                    else:label="source_budget"
            else:label="other_strict_target_failure"
        categories[label]+=1;slots[label]+=n
    need(len({p["meta"] for p in plans.values()})==len(plans),"array_meta_alias")
    need(len({p["source_key"] for p in plans.values()})==len(plans),"array_source_alias")
    out.update(invalid_source_classes=dict(classes),exact_source_joined_slots=exact,repair_target_categories=dict(categories),
        repair_slot_categories=dict(slots),admitted_array_targets=len(plans),admitted_array_slots=sum(len(refs[x]) for x in plans),
        exact_top_layers=sum(p["layers"] for p in plans.values()),mip_byte_extents=sum(p["mips"] for p in plans.values()),
        authenticated_array_bytes=total)
    out["phase"]="full_export_transaction"
    applied=[];committed=False
    try:
        expected=dict(before)
        for ptr,p in sorted(plans.items()):
            need(p["meta"].read_bytes()==p["original"],"meta_drift")
            grid.atomic._atomic_replace_bytes(p["meta"],p["patched"],".gt-full-array-grid-")
            applied.append(p)
            need(old.reg.is_texture(p["path"],old.reg.read(p["meta"]),ptr[0]),"strict_target")
            rel=p["meta"].relative_to(a.project).as_posix()
            expected[rel]=list(zip2.fingerprint(p["meta"]))
        _,rr,bb,mm,cc=complete.scan(a.project)
        need(rr==refs and mm==material_pins and cc==counts,"material_graph_changed")
        need(set(bb)==set(bad)-set(plans),"unexplained_target_delta")
        state,result=grid.guard(a.project)
        out.update(after=complete.summary(rr,bb,cc),after_guard=state,**complete.partition(bad,bb))
        need(inventory(a.project)==(expected,dirs),"unexpected_export_mutation")
        need(source_snapshot(a,records)==source_pins,"source_drift")
        out.update(source_unchanged=True,material_bytes_unchanged=True,all_other_asset_bytes_unchanged=True)
        if state=="PASS" and not bb:
            need(result is not None,"strict_guard")
            with a.state.open("x") as f:json.dump(dict(schema=1,run=a.run,source=source_pins,assets=expected,dirs=dirs,
                result=result,changed_metas=len(plans)),f,separators=(",",":"))
            committed=True
            out.update(status="PASS_FULL_PRIVATE_EXPORT_B46_CORRECTION",full_export_b46_pass=True,corrected_export_retained=True,
                strict_resolved_slots=result["resolved_local_texture_refs"],changed_meta_files=len(plans))
        else:
            out.update(status="OBSERVED_FULL_EXPORT_B46_REMAINING_BLOCKERS",full_export_b46_pass=False,corrected_export_retained=False)
    finally:
        if not committed:
            for p in reversed(applied):grid.atomic._atomic_replace_bytes(p["meta"],p["original"],".gt-full-grid-rollback-")
            need(inventory(a.project)==(before,dirs),"rollback_inventory")
            need(grid.guard(a.project)[0]==before_guard,"rollback_guard")
            out["rollback_verified"]=True
    out["phase"]="complete"

def verify(a,out):
    state=old.load(a.state)
    need(state["schema"]==1 and state["run"]==a.run,"private_state")
    need(source_snapshot(a,zip2.manifest(a.manifest.parent))==state["source"],"source_drift")
    need(inventory(a.project)==(state["assets"],state["dirs"]),"retained_export_drift")
    guard,result=grid.guard(a.project)
    need(guard=="PASS" and result==state["result"],"strict_guard_drift")
    out.update(status="PASS_FULL_PRIVATE_EXPORT_B46_HANDOFF",phase="complete",full_export_b46_pass=True,
        original_graphics_files_verified=134,original_managed_providers_verified=151,
        full_export_asset_files=len(state["assets"]),changed_meta_files=state["changed_metas"],
        material_documents=result["material_objects"],texture_slots=result["texture_slots"],
        external_resolved_slots=result["resolved_local_texture_refs"],retained_export_reverified=True,source_unchanged=True)

class Controls(unittest.TestCase):
    def test_inventory_detects_changes(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"Assets").mkdir();f=p/"Assets/a";f.write_bytes(b"a")
            before=inventory(p);f.write_bytes(b"b");self.assertNotEqual(before,inventory(p))
            f.write_bytes(b"a");self.assertEqual(before,inventory(p))
    def test_inventory_detects_added_files(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/"Assets").mkdir();before=inventory(p)
            (p/"Assets/a").write_bytes(b"a");self.assertNotEqual(before,inventory(p))

def main():
    p=argparse.ArgumentParser();p.add_argument("phase",choices=("apply","verify"))
    for n in ("original","manifest","project","w1","b02","state","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_FULL_EXPORT_B46_CORRECTION",phase="start",production=False,unity=False,device=False,XAPK=False,
        full_export_b46_pass=False,guard_relaxed=False,original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/("gt-full-b46-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (commit_candidate if a.phase=="apply" else verify)(a,out)
    except Exception:pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_FULL_B46 "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"] in ("PASS_FULL_PRIVATE_EXPORT_B46_CORRECTION","PASS_FULL_PRIVATE_EXPORT_B46_HANDOFF","OBSERVED_FULL_EXPORT_B46_REMAINING_BLOCKERS") else 2
if __name__=="__main__":raise SystemExit(main())
