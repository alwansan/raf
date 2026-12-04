"""Exhaustive strict-target census and source-authoritative grid transaction.
The production B46 guard is unchanged. No original asset data or identifiers
are retained in public results. The private export is rolled back exactly.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from tools.gt_rank2_b46_array_grid import audit as grid
from tools.gt_rank2_b46_provider_export import audit as prior

old=prior.old;reg=old.reg;need=old.need
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-array-grid-actual-47311964758.json")
MAX_REPAIR_TARGETS=32
MAX_SOURCE_ARRAY_BYTES=256*1024**2
GUARD_CODES=grid.GUARD_CODES

def scan(project):
    meta=prior.registry(project)
    files,_=reg.physical_entries(project/"Assets")
    refs=defaultdict(list);bad={};checked={};materials={}
    counts=Counter()
    for path in sorted(p for p in files if p.suffix.lower()==".mat"):
        mp=path.with_name(path.name+".meta")
        need(mp in files,"material_meta")
        docs,local=reg.material_docs(reg.read(path))
        rel=path.relative_to(project).as_posix()
        materials[rel]=(zip2.fingerprint(path),zip2.fingerprint(mp))
        for di,doc in enumerate(docs):
            counts["material_documents"]+=1
            for si,(fid,guid,kind) in enumerate(reg.texenv(doc)):
                counts["slots"]+=1
                need(counts["slots"]<=old.census.MAX_SLOTS,"slot_budget")
                if fid==0:
                    need(guid is None or (guid==reg.ZERO and kind==0),"invalid_null")
                    counts["null"]+=1
                elif fid<0:raise ValueError("negative_fid")
                elif guid is None or guid==reg.ZERO:
                    need(kind in (None,0) and local.get(fid) in reg.CLASSES,"invalid_local")
                    counts["embedded"]+=1
                elif guid in reg.BUILTIN:
                    need(kind==0,"invalid_builtin")
                    counts["builtin"]+=1
                else:
                    need(kind in (2,3),"invalid_external")
                    key=(fid,guid,kind);refs[key].append((rel,di,si))
                    if key not in checked:
                        entry=meta.get(guid)
                        if entry is None:reason="missing_texture_guid"
                        elif entry[2]:reason="folder_target"
                        else:
                            try:reason="valid" if reg.is_texture(entry[0],entry[1],fid) else "target_type_rejected"
                            except reg.GuardError as e:reason=str(e) if str(e) in GUARD_CODES else "other_strict_target_error"
                        checked[key]=reason
                    if checked[key]!="valid":bad[key]=checked[key]
                    counts["external"]+=1
    need(counts["material_documents"]>0,"empty_material_population")
    need(sum(map(len,refs.values()))==counts["external"],"external_population")
    need(sum(counts[k] for k in ("null","embedded","builtin","external"))==counts["slots"],"slot_partition")
    return meta,refs,bad,materials,counts

def summary(refs,bad,counts):
    targets=Counter(bad.values());slots=Counter()
    for key,reason in bad.items():slots[reason]+=len(refs[key])
    return dict(material_documents=counts["material_documents"],all_slots=counts["slots"],external_slots=counts["external"],
        external_typed_targets=len(refs),invalid_typed_targets=len(bad),invalid_slots=sum(slots.values()),
        invalid_target_reasons=dict(targets),invalid_slot_reasons=dict(slots))

def source_join(src,project,refs,ptr,by_ptr,by_guid,mats,cache):
    label,trace=old.category(ptr,by_ptr,by_guid)
    if trace is None:return "trace_unresolved",None,0
    cls=trace["class_id"]
    if not trace["exportable"]:return "nonexportable_source",trace,0
    exact=0
    for rel,di,si in refs:
        try:
            if rel not in cache:cache[rel]=old.material_slots(project,rel)
            if old.prove_slot(src,mats,cache[rel][di],si,trace,ptr):exact+=1
        except Exception:pass
    return ("exact_source_join" if exact==len(refs) else "source_join_incomplete"),trace,exact

def array_plan(a,src,ptr,trace,entry):
    fid,g,kind=ptr;path,meta,folder=entry
    if folder or fid!=18700000 or kind not in (2,3) or path.suffix.lower()!=".png":return "unsupported_array_storage",None
    phase="array_source_descriptor_unproven"
    try:
        key=old.row_source(trace)
        tree=src.obj(key,"Texture2DArray").read_typetree(check_read=False)
        descriptor=grid.obs.array_source(tree)
        if descriptor["explicit_empty_stream_and_inline"]:return "original_empty_array",None
        if descriptor["format_enum"] not in (100,101):return "unsupported_array_format",None
        phase="array_payload_unproven"
        source,raw=grid.source_payload(a,src,key)
        phase="array_geometry_unproven"
        atlas=grid.pixels.read_export_png(path)
        rows,cols=grid.geometry(source,atlas.size)
        phase="array_pixels_unproven"
        result=grid.compare_cells(source,raw,atlas,rows,cols)
        need(result["top_layers_exact"]==result["layers"] and result["wrong_orientation_exact"]<result["layers"]
            and (result["layers"]==1 or result["reversed_layers_exact"]<result["layers"]),"source_cell_parity")
        phase="array_grid_unproven"
        mp=path.with_name(path.name+".meta");original=mp.read_bytes()
        need(original.decode("utf-8-sig").replace("\r\n","\n")==meta,"meta_snapshot")
        patched=grid.repair_bytes(original,g,rows,cols)
        return "source_grid_repair_admitted",dict(path=path,meta=mp,original=original,patched=patched,
            png_pin=zip2.fingerprint(path),source_key=key,layers=result["layers"],mips=result["byte_extents"],payload_bytes=len(raw))
    except Exception:return phase,None

def partition(before,after):
    return dict(removed_invalid_targets=len(set(before)-set(after)),retained_invalid_targets=len(set(before)&set(after)),
        new_invalid_targets=len(set(after)-set(before)))

def run(a,out):
    h=old.load(HISTORY);o=h["observed"]
    need(h["actual_run"]==47311964758 and h["conclusion"]=="success" and o["exact_array_slots_resolved"]==4
        and o["layers_exact"]==28 and o["mip_byte_extents"]==308 and o["rollback_verified"]
        and o["after_b46"]=="reference_target_not_verified_texture","prior_grid_receipt")
    verified=old.load(a.verified)
    need(verified["status"]=="OBSERVED_B46_EXACT_PROVIDER_REEXPORT" and verified["all_texture2d_slots_restored"]
        and verified["after_missing"]["missing_slots"]==0,"current_provider_receipt")
    packet=old.load(a.packet);need(packet["run"]==a.run,"packet_run")
    records=zip2.manifest(a.manifest.parent)
    need(prior.stage_snapshot(a.original,records)==packet["source_after"],"source_before")
    w,b=old.load(a.w1),old.load(a.b02)
    need(w["export_instance"]!=packet["export_instance"],"new_export")
    by_ptr,by_guid,mats=old.trace_indexes(w,b)
    src=old.probe.Source(a);need(src.records==records,"manifest_drift")
    out["phase"]="complete_invalid_target_census"
    meta,refs,bad,material_pins,counts=scan(a.project)
    initial_guard,_=grid.guard(a.project)
    need(initial_guard=="reference_target_not_verified_texture" and bad and not any(v=="missing_texture_guid" for v in bad.values()),"baseline_guard")
    out["before"]=summary(refs,bad,counts);out["before_guard"]=initial_guard
    initial4,*_=grid.array_targets(a,packet,w,b,src)
    known={r[1] for r in initial4}
    need(len(known)==4 and known<=set(bad),"known_four_targets")
    out["phase"]="exact_source_classification"
    cache={};categories=Counter();category_slots=Counter();classes=Counter();class_slots=Counter()
    plans={};budget=0;source_exact=0;source_join_status=Counter();source_join_slots=Counter()
    for ptr in sorted(bad):
        n=len(refs[ptr])
        status,trace,exact=source_join(src,a.project,refs[ptr],ptr,by_ptr,by_guid,mats,cache)
        source_exact+=exact;source_join_status[status]+=1;source_join_slots[status]+=n
        cls=trace["class_id"] if trace else 0
        classes[str(cls)]+=1;class_slots[str(cls)]+=n
        label=status
        if status=="exact_source_join":
            if cls==187:
                if len(plans)>=MAX_REPAIR_TARGETS:label="array_batch_budget"
                else:
                    label,plan=array_plan(a,src,ptr,trace,meta[ptr[1]])
                    if plan:
                        if budget+plan["payload_bytes"]>MAX_SOURCE_ARRAY_BYTES:label="array_batch_budget"
                        else:plans[ptr]=plan;budget+=plan["payload_bytes"]
            else:label="other_source_texture_type_rejected"
        categories[label]+=1;category_slots[label]+=n
    need(sum(categories.values())==len(bad) and sum(category_slots.values())==out["before"]["invalid_slots"],"classification_population")
    need(known<=set(plans),"known_grid_repair_drift")
    need(len({p["meta"] for p in plans.values()})==len(plans),"array_meta_alias")
    need(len({p["source_key"] for p in plans.values()})==len(plans),"array_source_alias")
    known_layers=sum(plans[p]["layers"] for p in known);known_mips=sum(plans[p]["mips"] for p in known)
    need((known_layers,known_mips)==(28,308),"known_grid_evidence")
    out.update(source_classes=dict(classes),source_class_slots=dict(class_slots),source_join_targets=dict(source_join_status),
        source_join_slots=dict(source_join_slots),exact_source_joined_slots=source_exact,repair_target_categories=dict(categories),
        repair_slot_categories=dict(category_slots),admitted_array_targets=len(plans),admitted_array_slots=sum(len(refs[p]) for p in plans),
        additional_admitted_array_targets=len(set(plans)-known),additional_admitted_array_slots=sum(len(refs[p]) for p in set(plans)-known),
        exact_top_layers=sum(p["layers"] for p in plans.values()),mip_byte_extents=sum(p["mips"] for p in plans.values()),source_payload_bytes=budget)
    out["phase"]="grid_transaction"
    applied=[]
    try:
        for ptr,p in sorted(plans.items()):
            need(p["meta"].read_bytes()==p["original"],"meta_changed")
            grid.atomic._atomic_replace_bytes(p["meta"],p["patched"],".gt-complete-grid-")
            applied.append(p)
            need(p["meta"].read_bytes()==p["patched"] and zip2.fingerprint(p["path"])==p["png_pin"],"grid_mutation")
            need(reg.is_texture(p["path"],reg.read(p["meta"]),ptr[0]),"strict_target_rejected")
        _,after_refs,after_bad,after_materials,after_counts=scan(a.project)
        need(after_refs==refs and after_materials==material_pins and after_counts==counts,"material_graph_changed")
        need(set(after_bad)==set(bad)-set(plans),"unexplained_target_delta")
        corrected_guard,verified_guard=grid.guard(a.project)
        out.update(after=summary(after_refs,after_bad,after_counts),**partition(bad,after_bad),
            after_guard=corrected_guard,full_export_b46_pass=corrected_guard=="PASS",
            material_bytes_and_references_unchanged=True,known_four_resolved=not (known&set(after_bad)))
        if verified_guard:out["b46_resolved_slots"]=verified_guard["resolved_local_texture_refs"]
        # Also report exact remaining source classes without identifiers.
        remain=Counter();remain_slots=Counter()
        for ptr in after_bad:
            _,r=old.category(ptr,by_ptr,by_guid);cls=str(r["class_id"] if r else 0)
            remain[cls]+=1;remain_slots[cls]+=len(refs[ptr])
        out.update(remaining_source_classes=dict(remain),remaining_source_class_slots=dict(remain_slots))
    finally:
        for p in reversed(applied):grid.atomic._atomic_replace_bytes(p["meta"],p["original"],".gt-complete-grid-rollback-")
        need(all(p["meta"].read_bytes()==p["original"] and zip2.fingerprint(p["path"])==p["png_pin"] for p in plans.values()),"rollback_bytes")
        _,restored_refs,restored_bad,restored_materials,restored_counts=scan(a.project)
        need((restored_refs,restored_bad,restored_materials,restored_counts)==(refs,bad,material_pins,counts)
            and grid.guard(a.project)[0]==initial_guard,"rollback_census")
    need(prior.stage_snapshot(a.original,records)==packet["source_after"],"source_after")
    out.update(status="OBSERVED_B46_COMPLETE_TARGET_TRANSACTION",phase="complete",rollback_verified=True,source_unchanged=True)

class Controls(unittest.TestCase):
    def fixture(self,root):
        import struct
        assets=root/"Assets";assets.mkdir()
        g="a"*32
        # Tiny PNG header is sufficient for B46 geometry but not pixel admission.
        (assets/"array.png").write_bytes(b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",4,8))
        (assets/"array.png.meta").write_text("fileFormatVersion: 2\nguid: "+g+"\nTextureImporter:\n  textureShape: 4\n  flipbookRows: 0\n  flipbookColumns: 0\n")
        mat="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n    - _A:\n        m_Texture: {fileID: 18700000, guid: "+g+", type: 3}\n    - _B:\n        m_Texture: {fileID: 18700000, guid: "+g+", type: 3}\n"
        (assets/"m.mat").write_text(mat)
        (assets/"m.mat.meta").write_text("fileFormatVersion: 2\nguid: "+"b"*32+"\nNativeFormatImporter:\n  mainObjectFileID: 2100000\n")
        return assets
    def test_scan_and_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=self.fixture(root)
            _,refs,bad,pins,c=scan(root)
            self.assertEqual(summary(refs,bad,c)["invalid_slots"],2)
            self.assertEqual(len(bad),1)
            self.assertEqual(grid.guard(root)[0],"reference_target_not_verified_texture")
            mp=a/"array.png.meta";original=mp.read_bytes()
            mp.write_bytes(grid.repair_bytes(original,"a"*32,2,1))
            _,r,b,p,counts=scan(root)
            self.assertEqual((r,b,p,counts),(refs,{},pins,c))
            self.assertEqual(grid.guard(root)[0],"PASS")
            mp.write_bytes(original)
            self.assertEqual(scan(root)[1:],(refs,bad,pins,c))
    def test_absent(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=self.fixture(root)
            (a/"array.png").unlink();(a/"array.png.meta").unlink()
            _,refs,bad,_,c=scan(root)
            self.assertEqual(summary(refs,bad,c)["invalid_target_reasons"],{"missing_texture_guid":1})
    def test_partition(self):
        self.assertEqual(partition({1:"a",2:"b"},{2:"b",3:"c"}),dict(removed_invalid_targets=1,retained_invalid_targets=1,new_invalid_targets=1))
    def test_source_unresolved(self):
        self.assertEqual(source_join(None,None,[],(1,"a"*32,3),{}, {},{},{}),("trace_unresolved",None,0))
    def test_storage_rejection(self):
        self.assertEqual(array_plan(None,None,(2800000,"a"*32,3),None,(Path("x.png"),"",False)),("unsupported_array_storage",None))
    def test_type_false_not_missing(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);a=self.fixture(root)
            _,refs,bad,_,c=scan(root)
            self.assertEqual(summary(refs,bad,c)["invalid_slot_reasons"],{"target_type_rejected":2})

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","packet","verified","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_COMPLETE_TARGET_TRANSACTION",phase="start",production=False,device=False,XAPK=False,
        guard_relaxed=False,unity=False,full_export_b46_pass=False,original_identifiers_exported=False,original_payload_exported=False,
        native_mip_install_verified=False,lower_mip_pixel_parity_verified=False)
    try:
        with (a.out.parent/"gt-b46-complete-targets-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception:pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_COMPLETE_TARGETS "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="OBSERVED_B46_COMPLETE_TARGET_TRANSACTION" else 2
if __name__=="__main__":raise SystemExit(main())
