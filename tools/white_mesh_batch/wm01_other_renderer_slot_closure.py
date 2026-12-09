"""Resolve the actual 118 non-MeshRenderer /132 source-slot lineage gap.

The previous renderer trace only admitted classes 23,33,43. Extend the private
trace, rejoin all six supported classes and read only the previously unobserved
renderer documents. Preserve the historical mesh gate; do not claim full-game
fanout, prefab order, shader runtime, or pixels. Aggregate-only receipts.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_cohort_renderer_slot_projection as prior
from tools.white_mesh_batch import wm01_textureless_redirect_contrast as redirect

census=prior.census;tx=prior.tx;need=prior.need;load=prior.load;fanout=prior.fanout
STATUS="OBSERVED_WM01_OTHER_RENDERER_SLOT_CLOSURE"
CLASSES=prior.CLASSES
MAX_TOTAL=256*1024**2
REASONS=("trace_missing","trace_ambiguous","trace_invalid","trace_alias","file_unproved","document_unproved","budget_deferred")

def history():
    prior.history();redirect.history()
    p=load(Path("clients/WHITE_MESH/actual-48128770565.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48128770565,147698925921,"eaf2028ecf74b94b4c27d589a7352c98263cc767","success",51))
    need(q["status"]=="OBSERVED_BOUNDED_COHORT_RENDERER_SLOT_PROJECTION" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["matching_mesh_renderers"],q["matching_other_renderers"],q["matching_renderer_slots"],q["renderer_trace_unproved_objects"],q["renderer_trace_unproved_slots"],q["exact_slots"],q["unproved_material_slots"],q["mismatched_slots"],q["unsupported_renderer_class_slots"])==(31719,118,34585,118,132,34440,13,0,0))
    p=load(Path("clients/WHITE_MESH/actual-48243181641.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48243181641,148095056568,"e0fe1c18fc25a6cedb0777554a00cf9ac5f890ae","success",82,16))
    need(q["status"]==redirect.STATUS and q["source_rehash_gate_passed"] and q["redirect_contrast_exact_material_bodies"]==450 and q["redirect_contrast_renderer"]["exact_physical_reference_slots"]==13)
    need(q["game_runtime"] is q["redirect_contrast_production_admitted"] is False)

def trace_index(t,wanted):
    hits=defaultdict(list);reverse=defaultdict(set)
    for r in t["objects"]:
        k=(r["class_id"],*tx.prior.graph.identity(r["source"]))
        try:p=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
        except Exception:p=None
        if k in wanted:hits[k].append(p)
        if p is not None:reverse[p].add(k)
    good={};bad={}
    for k in wanted:
        a=hits[k]
        if not a:bad[k]="trace_missing"
        elif len(a)!=1:bad[k]="trace_ambiguous"
        elif a[0] is None:bad[k]="trace_invalid"
        elif reverse[a[0]]!={k}:bad[k]="trace_alias"
        else:good[k]=a[0]
    need(set(good)|set(bad)==set(wanted) and not set(good)&set(bad))
    return good,bad

def inspect(project,w,t,key,matches,hits,stats,details,progress):
    history()
    need(w["export_instance"]==t["export_instance"] and (len(matches),len(details["exact"]),len(hits),stats["matching_renderer_slots"])==(450,449,31837,34585))
    exact=details["exact"];missing=set(matches)-set(exact);need(len(missing)==1)
    mesh={(23,*k) for k,(cls,row) in hits.items() if cls=="MeshRenderer"}
    wanted={(CLASSES[cls],*k):row for k,(cls,row) in hits.items() if cls!="MeshRenderer"}
    need(len(mesh)==31719 and len(wanted)==118 and sum(map(len,wanted.values()))==132 and all(k[0]!=23 for k in wanted))
    # In the historical trace the unresolved Material was fully accounted for
    # in the MeshRenderer population. No redirect acceptance in this test.
    need(all(mk in exact for row in wanted.values() for _,mk in row))
    progress["phase"]="extended_renderer_lineage_join"
    good,bad=trace_index(t,mesh|set(wanted))
    need(mesh<=set(good))
    classes={v:k for k,v in CLASSES.items()};counts=defaultdict(Counter);groups=defaultdict(dict);total=0
    def add(k,label,n):counts[k[0]][label]+=n
    for k,row in wanted.items():
        add(k,"source_objects",1);add(k,"source_slots",len(row))
        if k in bad:add(k,bad[k]+"_slots",len(row));continue
        owner,fid=good[k];need(fid not in groups[owner]);groups[owner][fid]=(k,row)
        add(k,"unique_trace_objects",1);add(k,"unique_trace_slots",len(row))
    snap=tx.transfer.inventory(project);ix=tx.resources.file_index(project,set(groups))
    progress["phase"]="extended_renderer_exact_slot_projection"
    files=0
    for owner,rows in sorted(groups.items()):
        def gap(label):
            for k,row in rows.values():add(k,label+"_slots",len(row))
        try:
            p=ix[owner][0];need(p.suffix.lower() in (".unity",".prefab",".asset"))
            size=p.stat().st_size;limit=tx.join.LIMIT if p.suffix.lower()==".unity" else fanout.MAX_FILE
            need(0<size<=limit)
            if size>MAX_TOTAL-total:gap("budget_deferred");continue
            if size>fanout.MAX_FILE:
                read,n=tx.join.safe_scene_reader(p);need(n==size and n<=MAX_TOTAL-total)
                raw=read(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            else:raw=fanout.snapshot(p,min(fanout.MAX_FILE,MAX_TOTAL-total))
            need(len(raw)==size);total+=size
            observed=prior.read_projection(raw,owner,{fid:(k[0],row) for fid,(k,row) in rows.items()},exact)
        except Exception:gap("file_unproved");continue
        files+=1
        for fid,(k,row) in rows.items():
            if fid not in observed:add(k,"document_unproved_slots",len(row));continue
            q=observed[fid];add(k,"documents_read",1);add(k,"exact_projection_objects",int(q["projection_exact"]))
            for label in ("exact_slots","mismatched_slots","unproved_material_slots","unexpected_known_cohort_slots","invalid_actual_slots","wrong_cohort_pointer_type_slots"):add(k,label,q[label])
    sums=Counter()
    for c,q in counts.items():
        need(q["source_slots"]==sum(q[r+"_slots"] for r in REASONS)+q["exact_slots"]+q["mismatched_slots"]+q["unproved_material_slots"])
        sums.update(q)
    need(sums["source_objects"]==118 and sums["source_slots"]==132 and total<=MAX_TOTAL and tx.transfer.inventory(project)==snap)
    closed=(sums["exact_slots"]==132 and sums["exact_projection_objects"]==118 and not any(sums[k] for k in ("unexpected_known_cohort_slots","invalid_actual_slots","wrong_cohort_pointer_type_slots")))
    # census.merge_inspection accepts scalars only. Emit bounded JSON as a
    # private aggregate field, decode after the inherited rehash gate.
    out=dict(other_renderer_classes=len(counts),other_renderer_source_objects=118,other_renderer_source_slots=132,other_renderer_exact_slots=sums["exact_slots"],other_renderer_exact_objects=sums["exact_projection_objects"],other_renderer_all_slots_closed=closed,other_renderer_mesh_unique_traces_preserved=31719,other_renderer_yaml_files_read=files,other_renderer_yaml_bytes_read=total,other_renderer_inventory_unchanged=True,other_renderer_additional_providers_acquired=False,other_renderer_full_order_verified=False,other_renderer_summary_json=json.dumps({"counts":dict(sums),"classes":[dict(renderer=classes[c],**q) for c,q in sorted(counts.items())]},sort_keys=True))
    return out

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);captured.update(census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["other_renderer_inventory_unchanged"])
        captured["other_renderer_summary"]=json.loads(captured.pop("other_renderer_summary_json"))
        o.update(captured,status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_OTHER_RENDERER_SLOT_CLOSURE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_trace_alias_and_missing(self):
        from unittest.mock import patch
        k=(137,"a",1);alias=(199,"b",2);good=(96,"c",3);missing=(120,"d",4)
        t={"objects":[{"class_id":x[0],"source":x[1:],"export":p} for x,p in ((k,("g",1)),(alias,("g",1)),(good,("h",2)))]}
        with patch.object(tx.prior.graph,"identity",lambda x:x),patch.object(tx.prior.graph,"pointer",lambda x:x),patch.object(tx.prior.census,"export_key",lambda x:x):
            a,b=trace_index(t,{k,good,missing})
        self.assertEqual(a,{good:("h",2)});self.assertEqual(b,{k:"trace_alias",missing:"trace_missing"})
    def test_trace_ambiguous_even_identical(self):
        from unittest.mock import patch
        k=(137,"a",1);r={"class_id":137,"source":k[1:],"export":("g",1)}
        with patch.object(tx.prior.graph,"identity",lambda x:x),patch.object(tx.prior.graph,"pointer",lambda x:x),patch.object(tx.prior.census,"export_key",lambda x:x):
            a,b=trace_index({"objects":[r,r]},{k})
        self.assertEqual(a,{});self.assertEqual(b,{k:"trace_ambiguous"})

if __name__=="__main__":raise SystemExit(main())
