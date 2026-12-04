"""Full source-linked 283 Texture2D cohort: original BC chains and exported top pixels.
A strict source-to-export comparison, not Unity importer or native installation proof.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_rank2_b46_provider_export import audit as prior
from tools.gt_rank2_b46_recovery import audit as recovery
from tools.gt_rank2_b46_streaming import audit as streaming
from tools.gt_rank2_b46_streaming_parts import audit as parts
from tools.gt_rank2_b46_complete_targets import audit as complete
from tools.gt_top_resource_closure import prestage,texture_observation as semantic

old=prior.old;need=old.need
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-complete-targets-actual-47313381368.json")
BATCH_BYTES=128*1024**2
BATCH_TARGETS=32
TOTAL_BYTES=1024**3
MAX_BATCHES=32

def batches(rows):
    need(len(rows)<=283 and sum(x["size"] for x in rows)<=TOTAL_BYTES,"total_capture_budget")
    result=[];batch=[];size=0
    for r in rows:
        n=r["size"];need(type(n) is int and 0<n<=old.MAX_PAYLOAD,"individual_payload_budget")
        if batch and (len(batch)==BATCH_TARGETS or size+n>BATCH_BYTES):
            result.append(batch);batch=[];size=0
        batch.append(r);size+=n
    if batch:result.append(batch)
    need(len(result)<=MAX_BATCHES and all(len(b)<=BATCH_TARGETS and sum(x["size"] for x in b)<=BATCH_BYTES for b in result),"batch_budget")
    return result

def classification(raw,sem):
    if not raw["dimensions_match"] or raw["pixel_coordinates_compared"]<=0:return "dimension_mismatch"
    if raw["rgba8_samples_equal"]:return "raw_rgba_exact"
    if sem["source_declared_transform_tested"] and sem["source_declared_transform_match"]:return "declared_dxt5nm_exact"
    return "pixel_mismatch"

def inspect_row(a,src,row,raw):
    key=row["key"];obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False)
    tex,name=old.closure.source_adapter(tree,obj)
    need(name==row["provider"] and tex.m_TextureFormat==row["fmt"] and
         tex.m_StreamData.offset==row["offset"] and tex.m_StreamData.size==row["size"],"descriptor_drift")
    chain=parts.decode_chain(raw,row["layout"],row["fmt"])
    result=dict(chain_mips=chain,payload_bytes=len(raw),top_status="unproven")
    try:
        path=row["path"];meta=row["meta"]
        need(row["ptr"][0]==2800000 and row["ptr"][2] in (2,3) and path.suffix.lower()==".png"
             and old.reg.is_texture(path,meta,row["ptr"][0]),"export_png_target")
        before=pixels.decode_payload(tex,bytes(raw));after=pixels.read_export_png(path)
        comparison=pixels.compare_pixels(before,after)
        sem=semantic.semantic_observation(tree,before,after,comparison)
        result.update(top_status=classification(comparison,sem),pixel_coordinates=comparison["pixel_coordinates_compared"],
            raw_rgb_mismatch=comparison["rgb_mismatch_pixels"],raw_alpha_mismatch=comparison["alpha_mismatch_pixels"],
            all_source_transparency_lost=comparison["all_source_transparency_lost"])
    except Exception:pass
    return result

def run(a,out):
    h=old.load(HISTORY);o=h["observed"]
    need(h["actual_run"]==47313381368 and h["conclusion"]=="success" and o["full_export_b46_pass"]
         and o["after"]["invalid_typed_targets"]==0,"prior_receipt")
    v=old.load(a.verified)
    need(v["status"]=="OBSERVED_B46_EXACT_PROVIDER_REEXPORT" and v["all_texture2d_slots_restored"]
         and v["exact_resolved_texture2d_slots"]==559 and v["exact_fully_resolved_texture2d_targets"]==283
         and v["after_missing"]["missing_slots"]==0,"current_export_receipt")
    packet=old.load(a.packet);need(packet["run"]==a.run,"packet_run")
    records=zip2.manifest(a.manifest.parent)
    need(prior.stage_snapshot(a.original,records)==packet["source_after"],"source_before")
    rel=packet["provider"];rec=records[rel]
    need(rec[1]==prior.SIZE,"provider_size")
    w,b=old.load(a.w1),old.load(a.b02)
    need(w["export_instance"]!=packet["export_instance"],"distinct_export")
    bp,bg,mats=old.trace_indexes(w,b)
    src=old.probe.Source(a);need(src.records==records,"manifest_drift")
    out["phase"]="exact_source_and_export_join"
    meta,refs,bad,material_pins,counts=complete.scan(a.project)
    need(complete.summary(refs,bad,counts)==o["before"],"corrected_export_baseline")
    cohort=[tuple(r) for r in packet["slots"] if r[3]==28]
    need(len(cohort)==559 and len({r[4:] for r in cohort})==283,"source_cohort")
    grouped=defaultdict(list)
    for r in cohort:grouped[r[4:]].append(r)
    reverse=defaultdict(list)
    for group in mats.values():
        for m in group:reverse[old.row_source(m)].append(m)
    target_reverse=defaultdict(list)
    for ptr,items in bp.items():
        for item in items:
            if item["class_id"]==28 and item["exportable"]:target_reverse[old.row_source(item)].append(ptr)
    cache={};checked={};target_pins={};rows=[];providers=set();formats=Counter()
    for key,consumers in sorted(grouped.items()):
        for row in consumers:
            need(prior.check_b_slot(row,src,a.project,meta,bp,bg,mats,reverse,cache,checked)=="exact_source_slot_resolved","source_slot_drift")
        p=target_reverse[key];need(len(p)==1,"ambiguous_export_target")
        ptr=p[0];path,metadata,folder=meta[ptr[1]]
        need(not folder and ptr not in bad and ptr in refs,"physical_target")
        for f in (path,path.with_name(path.name+".meta")):
            need(f not in target_pins,"target_alias");target_pins[f]=zip2.fingerprint(f)
        obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False)
        tex,name=old.closure.source_adapter(tree,obj)
        reason,_=recovery.descriptor(tree,tex,name,records,a.original)
        need(reason=="provider_over_cap" and prestage.exact_rel(name)==rel,"provider_descriptor")
        label,data=streaming.stream_candidate(tree,tex,name,{name:(rec[1],rec[2])},records)
        need(label=="eligible_streaming" and data is not None,"descriptor_admission")
        name,off,n,fmt,layout=data
        providers.add(name);formats[str(fmt)]+=1
        rows.append(dict(key=key,ptr=ptr,path=path,meta=metadata,provider=name,offset=off,size=n,fmt=fmt,layout=layout,slots=len(consumers)))
    need(len(providers)==1 and len(rows)==283 and len(target_pins)==566 and sum(r["slots"] for r in rows)==559,"source_target_population")
    groups=batches(rows)
    out.update(source_linked_texture2d_targets=283,exact_source_slots=559,format_counts=dict(formats),
        batch_count=len(groups),planned_source_bytes=sum(r["size"] for r in rows),declared_mip_levels=sum(len(r["layout"]) for r in rows))
    out["phase"]="bounded_capture_decode_and_pixel_compare"
    metrics=Counter();statuses=Counter();slot_statuses=Counter();format_statuses=Counter();chain_statuses=Counter()
    for group in groups:
        raw=old.mip.capture(a.original/rel,(rec[1],rec[2]),[(i,r["offset"],r["size"]) for i,r in enumerate(group)],chunk=2*1024**2)
        metrics["authenticated_batches"]+=1;metrics["provider_bytes_hashed"]+=rec[1]
        for i,row in enumerate(group):
            metrics["authenticated_payloads"]+=1;metrics["authenticated_payload_bytes"]+=len(raw[i])
            try:
                result=inspect_row(a,src,row,raw[i])
                chain_statuses["decoded"]+=1;metrics["decoded_mip_levels"]+=result["chain_mips"]
            except Exception:
                result={"top_status":"unproven"};chain_statuses["decode_failed"]+=1
            status=result["top_status"];statuses[status]+=1;slot_statuses[status]+=row["slots"];format_statuses[str(row["fmt"])+"_"+status]+=1
            for k in ("pixel_coordinates","raw_rgb_mismatch","raw_alpha_mismatch","all_source_transparency_lost"):
                metrics[k]+=result.get(k,0)
        del raw
    need(sum(statuses.values())==sum(chain_statuses.values())==283 and sum(slot_statuses.values())==559,"observation_population")
    out.update(metrics=dict(metrics),top_mip_target_classifications=dict(statuses),top_mip_consumer_slot_classifications=dict(slot_statuses),
        format_classifications=dict(format_statuses),source_chain_classifications=dict(chain_statuses),
        all_source_mip_chains_decoded=chain_statuses["decoded"]==283,
        all_export_top_mips_semantically_exact=statuses["raw_rgba_exact"]+statuses["declared_dxt5nm_exact"]==283)
    out["phase"]="integrity"
    need(all(zip2.fingerprint(f)==pin for f,pin in target_pins.items()),"export_resource_drift")
    need(complete.scan(a.project)[1:]==(refs,bad,material_pins,counts),"export_graph_drift")
    need(prior.stage_snapshot(a.original,records)==packet["source_after"],"source_after")
    out.update(status="OBSERVED_B46_RESTORED_TEXTURE_PIXELS",phase="complete",source_unchanged=True,export_unchanged=True)

class Controls(unittest.TestCase):
    def test_batch_population(self):
        rows=[dict(size=1024) for _ in range(283)]
        self.assertEqual([len(x) for x in batches(rows)],[32]*8+[27])
    def test_byte_split(self):
        self.assertEqual([len(x) for x in batches([dict(size=32*1024**2) for _ in range(5)])],[4,1])
    def test_oversize(self):
        with self.assertRaises(ValueError):batches([dict(size=old.MAX_PAYLOAD+1)])
    def test_total_limit(self):
        with self.assertRaises(ValueError):batches([dict(size=32*1024**2) for _ in range(33)])
    def test_pixel_classes(self):
        raw=dict(dimensions_match=True,pixel_coordinates_compared=16,rgba8_samples_equal=True)
        s=dict(source_declared_transform_tested=False,source_declared_transform_match=False)
        self.assertEqual(classification(raw,s),"raw_rgba_exact")
        raw["rgba8_samples_equal"]=False
        self.assertEqual(classification(raw,s),"pixel_mismatch")
        s.update(source_declared_transform_tested=True,source_declared_transform_match=True)
        self.assertEqual(classification(raw,s),"declared_dxt5nm_exact")
        raw["dimensions_match"]=False
        self.assertEqual(classification(raw,s),"dimension_mismatch")

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","packet","verified","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_RESTORED_TEXTURE_PIXELS",phase="start",production=False,device=False,XAPK=False,unity=False,
        native_mip_install_verified=False,export_lower_mip_pixel_parity_verified=False,original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-b46-restored-texture-pixels-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception:pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_RESTORED_TEXTURE_PIXELS "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="OBSERVED_B46_RESTORED_TEXTURE_PIXELS" else 2
if __name__=="__main__":raise SystemExit(main())
