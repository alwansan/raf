"""A/B exporter source correction: add the exact missing provider, not guessed GUIDs.
Private source identities join distinct exports; original source bytes and strict B46 remain unchanged.
"""
import argparse,contextlib,json,shutil,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_rank2_b46_recovery import audit as previous
from tools.gt_rank2_b46_streaming import audit as streaming
from tools.gt_top_resource_closure import prestage

HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-streaming-parts-actual-47308882086.json")
SIZE=388054288
need=old.need

def stage_snapshot(root,records):
    rows={}
    for p in sorted((root/"Raft_Data").rglob("*")):
        zip2.safe(p)
        if not p.is_file():continue
        rel=p.relative_to(root).as_posix()
        need(rel in records,"unknown_staged_file")
        rec=records[rel]
        need(zip2.fingerprint(p)==(rec[1],rec[2]),"staged_original_SHA")
        rows[rel]=[rec[1],rec[2]]
    need(0<len(rows)<=134,"staged_population")
    return rows

def registry(project):
    files,dirs=old.reg.physical_entries(project/"Assets")
    result={}
    for meta in sorted(files):
        if not meta.name.lower().endswith(".meta"):continue
        need(meta.name.endswith(".meta"),"meta_suffix")
        data=old.reg.read(meta);guid,folder=old.reg.meta_identity(data)
        target=meta.with_name(meta.name[:-5])
        need(guid not in result and guid not in old.reg.RESERVED_META_GUIDS,"meta_collision")
        need((folder and target in dirs) or (not folder and target in files),"meta_target")
        result[guid]=(target,data,folder)
    return result

def missing_source_slots(project,missing,by_ptr,by_guid,materials,src):
    result=set();cache={}
    for (rel,di,si,fid,guid,kind),n in sorted(missing.items()):
        need(n==1,"slot_multiplicity")
        ptr=(fid,guid,kind)
        label,tex=old.category(ptr,by_ptr,by_guid)
        need(tex is not None and tex["exportable"],"missing_trace")
        if rel not in cache:cache[rel]=old.material_slots(project,rel)
        doc=cache[rel][di]
        need(old.prove_slot(src,materials,doc,si,tex,ptr),"original_slot_join")
        m=materials[(doc[0],doc[1])]
        need(len(m)==1,"material_trace")
        key=(*old.row_source(m[0]),doc[2][si][0],tex["class_id"],*old.row_source(tex))
        need(key not in result,"source_slot_alias")
        result.add(key)
    return result

def source_partition(rows):
    return Counter(x[3] for x in rows),len({x[3:] for x in rows})

def missing_diff(before,after):
    return {"retained_missing_source_slots":len(before&after),"removed_missing_source_slots":len(before-after),
            "new_missing_source_slots":len(after-before)}

def check_b_slot(row,src,project,meta,by_ptr,by_guid,materials,reverse,cache,targets):
    mo,mid,prop,cls,to,tid=row
    candidates=reverse.get((mo,mid),[])
    if len(candidates)!=1:return "material_trace_unresolved"
    m=candidates[0];fid,guid,_=old.row_pointer(m)
    entry=meta.get(guid)
    if entry is None or entry[2] or entry[0].suffix.lower()!=".mat":return "material_document_unresolved"
    rel=entry[0].relative_to(project).as_posix()
    if rel not in cache:cache[rel]=old.material_slots(project,rel)
    docs=[d for d in cache[rel] if d[:2]==(fid,guid)]
    if len(docs)!=1:return "material_document_unresolved"
    d=docs[0];positions=[i for i,(name,_) in enumerate(d[2]) if name==prop]
    if len(positions)!=1:return "property_unresolved"
    i=positions[0];ptr=d[2][i][1][0]
    label,tex=old.category(ptr,by_ptr,by_guid)
    if tex is None or not tex["exportable"] or tex["class_id"]!=cls or old.row_source(tex)!=(to,tid):return "texture_source_identity_unresolved"
    if not old.prove_slot(src,materials,d,i,tex,ptr):return "source_property_or_uv_drift"
    entry=meta.get(ptr[1])
    if entry is None:return "still_missing_guid"
    if entry[2]:return "target_type_unresolved"
    if ptr not in targets:
        try:targets[ptr]=old.reg.is_texture(entry[0],entry[1],ptr[0])
        except old.reg.GuardError:targets[ptr]=False
    return "exact_source_slot_resolved" if targets[ptr] else "target_type_unresolved"

def prepare(a,out):
    old.history()
    h=old.load(HISTORY);o=h["observed"]
    need(h["actual_run"]==47308882086 and h["conclusion"]=="success" and h["private_cleanup_success"],"prior_receipt")
    need(o["provider_groups"]==1 and o["provider_mapping"]==[dict(eligible_slots=559,eligible_targets=283,provider_bytes=SIZE,slots=559,targets=283)]
         and o["decoded_bc_chains"]==32 and o["decoded_mip_levels"]==343,"prior_recovery")
    records=zip2.manifest(a.manifest.parent)
    approved=streaming.staged_plan(old.load(a.plan),records,a.original)
    out["phase"]="baseline"
    missing=old.census.census(a.project,set())
    need(old.census.summary(missing,set())==o["baseline"],"baseline_drift")
    try:old.reg.audit(a.project)
    except old.reg.GuardError as e:need(str(e)=="missing_texture_guid","baseline_guard")
    else:raise ValueError("unexpected_baseline_success")
    w,b=old.load(a.w1),old.load(a.b02);ptr,guid,mats=old.trace_indexes(w,b)
    src=old.probe.Source(a)
    need(src.records==records,"manifest_drift")
    rows=missing_source_slots(a.project,missing,ptr,guid,mats,src)
    classes,count=source_partition(rows)
    need(len(rows)==563 and count==287 and classes[28]==559,"source_missing_partition")
    targets={(x[4],x[5]) for x in rows if x[3]==28}
    need(len(targets)==283,"source_texture_count")
    providers=set()
    for key in sorted(targets):
        obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False)
        tex,name=old.closure.source_adapter(tree,obj)
        reason,_=previous.descriptor(tree,tex,name,records,a.original)
        need(reason=="provider_over_cap" and name not in approved,"descriptor_drift")
        rec=records[prestage.exact_rel(name)]
        need(rec[1]==SIZE,"provider_size_drift")
        label,data=streaming.stream_candidate(tree,tex,name,{name:(rec[1],rec[2])},records)
        need(label=="eligible_streaming" and data is not None,"descriptor_admission")
        providers.add(name)
    need(len(providers)==1,"provider_identity")
    name=next(iter(providers));rel=prestage.exact_rel(name);rec=records[rel]
    need(not (a.original/rel).exists(),"provider_already_staged")
    out["phase"]="source_snapshot"
    before=stage_snapshot(a.original,records)
    need(rel not in before,"provider_already_staged")
    need(not a.packet.exists() and not a.packet.is_symlink(),"private_packet_exists")
    out["phase"]="stage_exact_provider"
    acquisition=prestage.Source(a);acquisition.acquire(name)
    need(acquisition.total==SIZE and acquisition.staged=={rel},"new_provider_scope")
    after=stage_snapshot(a.original,records)
    need(after=={**before,rel:[rec[1],rec[2]]},"source_population_drift")
    need(shutil.disk_usage(a.original).free>=6*1024**3,"private_export_disk")
    packet=dict(schema=1,run=a.run,export_instance=w["export_instance"],slots=[list(x) for x in sorted(rows)],source_before=before,source_after=after,provider=rel)
    with a.packet.open("x",encoding="utf-8") as f:json.dump(packet,f,separators=(",",":"))
    out.update(status="PREPARED_B46_EXACT_PROVIDER_REEXPORT",phase="complete",baseline_source_slots=563,baseline_texture2d_targets=283,
        baseline_texture2d_slots=559,baseline_other_slots=4,added_provider_bytes=SIZE,added_providers=1,all_previous_source_files_unchanged=True)

def verify(a,out):
    out["phase"]="authenticate_source"
    packet=old.load(a.packet)
    need(packet["schema"]==1 and packet["run"]==a.run,"packet_run")
    before={tuple(x) for x in packet["slots"]}
    classes,targets=source_partition(before)
    need(len(before)==563 and targets==287 and classes[28]==559,"packet_population")
    records=zip2.manifest(a.manifest.parent)
    rel=packet["provider"];rec=records[rel]
    need(rec[1]==SIZE and packet["source_after"]=={**packet["source_before"],rel:[rec[1],rec[2]]}
         and rel not in packet["source_before"],"packet_source")
    need(stage_snapshot(a.original,records)==packet["source_after"],"source_drift")
    out["phase"]="new_export_source_join"
    w,b=old.load(a.w1),old.load(a.b02)
    need(w["export_instance"]!=packet["export_instance"],"distinct_export_required")
    ptr,guid,mats=old.trace_indexes(w,b)
    src=old.probe.Source(a);need(src.records==records,"manifest_drift")
    meta=registry(a.project);reverse=defaultdict(list)
    for group in mats.values():
        for m in group:reverse[old.row_source(m)].append(m)
    cache={};texture_cache={};perclass=defaultdict(Counter)
    resolved=set()
    for row in sorted(before):
        try:status=check_b_slot(row,src,a.project,meta,ptr,guid,mats,reverse,cache,texture_cache)
        except Exception:status="private_slot_check_inconclusive"
        perclass[row[3]][status]+=1
        if status=="exact_source_slot_resolved":resolved.add(row)
    out.update(distinct_export_instances=True,source_slot_results_by_class=[dict(class_id=k,counts=dict(v)) for k,v in sorted(perclass.items())],
        exact_resolved_texture2d_slots=sum(x[3]==28 for x in resolved),exact_resolved_other_slots=sum(x[3]!=28 for x in resolved),
        exact_resolved_texture2d_targets=len({x[3:] for x in resolved if x[3]==28}),
        exact_fully_resolved_texture2d_targets=len({x[3:] for x in before if x[3]==28}-{x[3:] for x in before-resolved if x[3]==28}))
    out["phase"]="new_missing_set"
    missing=old.census.census(a.project,set())
    after=missing_source_slots(a.project,missing,ptr,guid,mats,src)
    out.update(after_missing=old.census.summary(missing,set()),**missing_diff(before,after))
    out["phase"]="strict_B46"
    try:
        audit=old.reg.audit(a.project)
        out.update(full_export_b46_pass=True,b46_resolved_slots=audit["resolved_local_texture_refs"])
    except old.reg.GuardError as e:
        out.update(full_export_b46_pass=False,b46_error="missing_texture_guid" if str(e)=="missing_texture_guid" else "other_strict_guard_failure")
    need(stage_snapshot(a.original,records)==packet["source_after"],"source_drift")
    out.update(status="OBSERVED_B46_EXACT_PROVIDER_REEXPORT",phase="complete",source_unchanged=True,
        all_texture2d_slots_restored=out["exact_resolved_texture2d_slots"]==559 and out["exact_fully_resolved_texture2d_targets"]==283,
        no_new_missing_source_slots=out["new_missing_source_slots"]==0)

class Controls(unittest.TestCase):
    def test_source_partition(self):
        rows={("owner",1,"p",28,"texture",1),("owner",2,"p",28,"texture",1),("owner",2,"q",89,"texture",2)}
        self.assertEqual(source_partition(rows),(Counter({28:2,89:1}),2))
    def test_diff(self):
        self.assertEqual(missing_diff({1,2},{2,3}),dict(retained_missing_source_slots=1,removed_missing_source_slots=1,new_missing_source_slots=1))
    def test_empty_diff(self):
        self.assertEqual(missing_diff({1,2},set()),dict(retained_missing_source_slots=0,removed_missing_source_slots=2,new_missing_source_slots=0))
    def test_snapshot(self):
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/"Raft_Data").mkdir();p=root/"Raft_Data/a.resS";p.write_bytes(b"x")
            rec={"Raft_Data/a.resS":("plain",1,hashlib.sha256(b"x").hexdigest())}
            self.assertEqual(stage_snapshot(root,rec),{"Raft_Data/a.resS":[1,rec["Raft_Data/a.resS"][2]]})
            p.write_bytes(b"y")
            with self.assertRaises(ValueError):stage_snapshot(root,rec)
    def test_unknown_stage(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/"Raft_Data").mkdir();(root/"Raft_Data/a").write_bytes(b"x")
            with self.assertRaises(ValueError):stage_snapshot(root,{})
    def test_missing_material(self):
        self.assertEqual(check_b_slot(("o",1,"p",28,"t",2),None,None,{}, {},{}, {},{}, {},{}),"material_trace_unresolved")
    def test_distinct_class_targets(self):
        self.assertEqual(source_partition({("o",1,"p",28,"t",2),("o",1,"q",89,"t",2)})[1],2)

def main():
    p=argparse.ArgumentParser();p.add_argument("phase",choices=("prepare","verify"))
    for n in ("original","manifest","project","w1","b02","plan","packet","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_EXACT_PROVIDER_REEXPORT",phase="start",production=False,device=False,XAPK=False,
        guard_relaxed=False,unity=False,full_export_b46_pass=False,native_mip_install_verified=False,texture_pixel_parity_verified=False,
        original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/("gt-b46-provider-export-"+a.phase+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (prepare if a.phase=="prepare" else verify)(a,out)
    except Exception:pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_PROVIDER_EXPORT "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"] in ("PREPARED_B46_EXACT_PROVIDER_REEXPORT","OBSERVED_B46_EXACT_PROVIDER_REEXPORT") else 2
if __name__=="__main__":raise SystemExit(main())
