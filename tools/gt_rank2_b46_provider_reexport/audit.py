"""One exact original resource provider intervention; fresh before/after private exports.
No changes to production exporter, B46 guard, original serialized owners or game.
"""
import argparse, contextlib, hashlib, json, os, shutil, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_top_resource_closure import prestage
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_rank2_b46_missing_guid import census
from scripts import verify_exported_material_texture_links as reg

PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-first-failure-actual-49022844960.json")
MAX_PROVIDER=2*1024**3
MAX_CAPTURE=128*1024**2
RESERVE=5*1024**3
MAX_RANGES=124
FLAGS=dict(guard_relaxed=False,production=False,game=False,device=False,XAPK=False,unity_executed=False,original_payload_exported=False,original_identifiers_exported=False,asset_install_performed=False,white_mesh_repair_verified=False)

def need(ok,code):
    if not ok:raise ValueError(code)

def canonical(q):
    return "sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def choose(groups,records,free):
    """Select one provider, maximize verified slot coverage under explicit bounds."""
    options=[]
    for name,rows in groups.items():
        rec=records[name];size=rec[1]
        if not 0<size<=MAX_PROVIDER or free<2*size+RESERVE:continue
        chosen=[];total=0
        for row in sorted(rows,key=lambda x:(-x[1],x[2],x[0])):
            if len(chosen)<MAX_RANGES and total+row[2]<=MAX_CAPTURE:
                chosen.append(row);total+=row[2]
        if chosen:options.append((sum(r[1] for r in chosen),len(chosen),-size,name,chosen))
    if not options:return None,[]
    _,_,_,name,rows=max(options,key=lambda r:r[:4])
    return name,rows

def descriptor(tex,tree,name,rec):
    n=tree.get("m_CompleteImageSize")
    need(type(n) is int and 0<n<=old.MAX_PAYLOAD and tex.m_TextureDimension==2 and tex.m_ImageCount==1
         and tree.get("m_MipsStripped",0) in (0,None),"provider_shape")
    layout=mip.layout(tex.m_Width,tex.m_Height,tex.m_MipCount,tex.m_TextureFormat)
    need(sum(x[3] for x in layout)==n,"provider_layout")
    off=tex.m_StreamData.offset
    need(name and rec is not None and not tex.image_data and type(off) is int and off>=0
         and tex.m_StreamData.size==n and off+n<=rec[1],"provider_extent")
    return n,off,layout

def selftest():
    a=("owner",1);b=("owner",2);c=("owner",3)
    records={"a":("plain",100,"x"),"b":("plain",200,"x")}
    groups={"a":[(a,2,16,0),(b,4,16,16)],"b":[(c,7,16,0)]}
    assert choose(groups,records,RESERVE+400)[0]=="b"
    assert choose(groups,records,RESERVE+200)[0]=="a"
    assert choose(groups,records,RESERVE+199)==(None,[])
    assert choose({"a":[(a,1,MAX_CAPTURE+1,0)]},records,RESERVE+200)==(None,[])
    assert choose({"a":[((str(i),i),1,8,i*8) for i in range(130)]},records,RESERVE+200)[1].__len__()==124
    t=SimpleNamespace(m_TextureDimension=2,m_ImageCount=1,m_Width=4,m_Height=4,m_MipCount=1,m_TextureFormat=10,image_data=b"",m_StreamData=SimpleNamespace(offset=92,size=8))
    tree=dict(m_CompleteImageSize=8,m_MipsStripped=0)
    assert descriptor(t,tree,"a",records["a"])[:2]==(8,92)
    for off in (-1,93):
        t.m_StreamData.offset=off
        try:descriptor(t,tree,"a",records["a"])
        except ValueError as e:assert str(e)=="provider_extent"
        else:raise AssertionError("extent_negative")
    t.m_StreamData.offset=92;t.image_data=b"bad"
    try:descriptor(t,tree,"a",records["a"])
    except ValueError as e:assert str(e)=="provider_extent"
    else:raise AssertionError("inline_negative")
    print("GT_B46_PROVIDER_REEXPORT_AUTHORED_CONTROLS_PASS=9")

def index(project):
    files,dirs=reg.physical_entries(project/"Assets");out={}
    for meta in files:
        if meta.suffix!=".meta":continue
        text=reg.read(meta);g,folder=reg.meta_identity(text);p=meta.with_suffix("")
        need(g not in out and g not in reg.RESERVED_META_GUIDS and ((folder and p in dirs) or (not folder and p in files)),"provider_registry")
        out[g]=(p,text,folder)
    return out

def missing_edges(project,missing,by_ptr,mats,src):
    cache={};edges=Counter()
    for (rel,di,si,*p),n in missing.items():
        if rel not in cache:cache[rel]=old.material_slots(project,rel)
        doc=cache[rel][di];fid,guid,slots=doc;ptr=tuple(p)
        mr=mats.get((fid,guid),[]);tr=by_ptr.get(ptr,[])
        need(len(mr)==len(tr)==1 and tr[0]["exportable"] and old.prove_slot(src,mats,doc,si,tr[0],ptr),"provider_missing_edge")
        name,(saved,uv)=slots[si]
        need(saved==ptr and uv is not None,"provider_edge_uv")
        edges[(old.row_source(mr[0]),name,old.row_source(tr[0]),tr[0]["class_id"],tuple(uv))]+=n
    need(sum(edges.values())==sum(missing.values()),"provider_edge_population")
    return edges

def run(a,out):
    prior=json.loads(PRIOR.read_text());before=json.loads(a.baseline_report.read_text())
    need(prior["run"]==49022844960 and prior["artifact_digest_locally_verified"] and prior["independent_aggregate_pass"]
         and canonical(before)==prior["canonical_observed_json_digest"] and before==prior["observed"],"provider_prior_replay")
    need(not a.work.exists(),"provider_fresh_private");a.work.mkdir(mode=0o700)
    before_missing=census.census(a.project,set())
    need(census.summary(before_missing,set())==before["baseline"],"provider_baseline")
    bp,bg,bm=old.trace_indexes(old.load(a.w1),old.load(a.b02))
    # Do not acquire serialized owners opportunistically. Read only the same
    # authenticated existing scope used by the original proof.
    src=old.probe.Source(a)
    edge0=missing_edges(a.project,before_missing,bp,bm,src)
    info,candidates=old.classify(before_missing,bp,bg,bm,a.project,src)
    need(len(candidates)==283 and sum(x[2] for x in candidates)==559 and len({x[1] for x in candidates})==283,"provider_candidate_population")
    groups=defaultdict(list);data={};rejected=0
    for label,key,count in candidates:
        obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False);tex,name=closure.source_adapter(tree,obj)
        need(name and src.records.get(prestage.exact_rel(name)) is not None,"provider_previous_manifest")
        rel=prestage.exact_rel(name);path=a.original/rel
        need(not path.exists() and not path.is_symlink(),"provider_previous_absence")
        try:n,off,layout=descriptor(tex,tree,name,src.records[rel])
        except ValueError:rejected+=1;continue
        groups[rel].append((key,count,n,off));data[key]=(tree,tex,layout)
    need(sum(len(v) for v in groups.values())+rejected==283,"provider_descriptor_partition")
    chosen,rows=choose(groups,src.records,shutil.disk_usage(a.original).free)
    out.update(prior_exact=True,before_baseline=before["baseline"],source_candidate_count=283,
               source_candidate_slots=559,descriptor_eligible_targets=sum(len(v) for v in groups.values()),
               descriptor_rejected_targets=rejected,eligible_provider_count=len(groups),selected_provider_count=int(chosen is not None),
               selected_targets=len(rows),selected_slots=sum(r[1] for r in rows),selected_capture_bytes=sum(r[2] for r in rows),
               prior_first_failure_local_availability=283)
    if chosen is None:
        out.update(status="OBSERVED_NO_BOUNDED_PROVIDER",phase="complete",reexport_performed=False,provider_hash_verified=False)
        return
    out["phase"]="acquire_exact_provider"
    rec=src.records[chosen];stage=prestage.Source(a)
    name=chosen.split("/")[-1];stage.acquire(name)
    need(stage.staged=={chosen} and stage.total==rec[1],"provider_single_acquisition")
    path=a.original/chosen
    need(zip2.fingerprint(path)==(rec[1],rec[2]),"provider_full_sha")
    ranges=[(i,r[3],r[2]) for i,r in enumerate(rows)]
    raw=mip.capture(path,(rec[1],rec[2]),ranges)
    need(len(raw)==len(rows),"provider_capture_population")
    out.update(provider_hash_verified=True,selected_provider_bytes=rec[1],selected_provider_within_old_candidate_cap=rec[1]<=old.MAX_PROVIDER,
               source_payloads_authenticated=len(raw))
    out["phase"]="fresh_same_scope_export"
    env=dict(os.environ,DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",
             RAFT_PRIVATE_EXPORT_LINEAGE=str(a.work/"w1.json"),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(a.work/"b02.json"),
             RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(a.work/"renderer.json"))
    after_root=a.work/"after"
    with (a.work/"export.log").open("xb") as log:
        cp=subprocess.run(["dotnet",str(a.runner),str(a.original),str(after_root)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=1500)
    need(cp.returncode==0,"provider_reexport_exit")
    after=after_root/"ExportedProject"
    ap,ag,am=old.trace_indexes(old.load(a.work/"w1.json"),old.load(a.work/"b02.json"))
    regidx=index(after);after_missing=census.census(after,set())
    src2=old.probe.Source(a)
    edge1=missing_edges(after,after_missing,ap,am,src2)
    out.update(reexport_performed=True,after_baseline=census.summary(after_missing,set()),
               new_missing_source_slots=sum((edge1-edge0).values()),remaining_old_missing_source_slots=sum((edge1&edge0).values()))
    # Rejoin EVERY old missing slot by exact source material+property+target;
    # never compare GUIDs across fresh exporter instances.
    inv=defaultdict(list)
    for ptr,rr in am.items():
        for r in rr:inv[old.row_source(r)].append(ptr)
    cache={};targetpaths={};resolved=Counter();bad=Counter();unresolved=Counter()
    selected={r[0] for r in rows}
    for edge,n in edge0.items():
        mat,name,key,cls,uv=edge
        need(len(inv[mat])==1,"provider_material_rejoin")
        fid,guid=inv[mat][0];need(guid in regidx and not regidx[guid][2],"provider_material_file")
        p=regidx[guid][0];rel=p.relative_to(after).as_posix()
        if rel not in cache:cache[rel]=old.material_slots(after,rel)
        docs=[x for x in cache[rel] if x[:2]==(fid,guid)]
        need(len(docs)==1,"provider_material_doc")
        doc=docs[0];slots=doc[2];indices=[i for i,(k,v) in enumerate(slots) if k==name]
        need(len(indices)==1,"provider_property_rejoin")
        i=indices[0];ptr,newuv=slots[i][1];tr=ap.get(ptr,[])
        need(len(tr)==1 and old.row_source(tr[0])==key and tr[0]["class_id"]==cls and tr[0]["exportable"]
             and tuple(newuv)==uv and old.prove_slot(src2,am,doc,i,tr[0],ptr),"provider_source_edge_drift")
        if edge1[edge]:
            need(edge1[edge]==n and ptr[1] not in regidx,"provider_missing_identity_drift")
            unresolved[edge]+=n;continue
        if ptr[1] not in regidx or regidx[ptr[1]][2]:
            bad[edge]+=n;continue
        dest,meta,_=regidx[ptr[1]]
        try:verified=reg.is_texture(dest,meta,ptr[0])
        except (reg.GuardError,OSError):verified=False
        if not verified:bad[edge]+=n;continue
        resolved[edge]+=n;targetpaths.setdefault(key,set()).add(dest)
    need(sum(resolved.values())+sum(bad.values())+sum(unresolved.values())==563,"provider_old_slot_partition")
    need(sum(n for e,n in resolved.items() if e[2] in selected)<=out["selected_slots"],"provider_selected_population")
    out.update(old_source_edges_rejoined=563,old_slots_typed_resolved=sum(resolved.values()),old_slots_unverified=sum(bad.values()),
               old_slots_still_missing=sum(unresolved.values()),selected_slots_typed_resolved=sum(n for e,n in resolved.items() if e[2] in selected),
               selected_targets_typed_resolved=len(selected&set(targetpaths)),other_old_slots_typed_resolved=sum(n for e,n in resolved.items() if e[2] not in selected))
    out["phase"]="source_mip_and_export_pixel_comparison"
    decoded=lower=exact=diff=unproved=0
    for i,(key,count,n,off) in enumerate(rows):
        tree,tex,layout=data[key];payload=bytes(raw.pop(i))
        stats=mip.observe(payload,layout,tex.m_TextureFormat)
        source=pixels.decode_payload(tex,payload)
        decoded+=1;lower+=stats["decoded_lower_mips"]
        targets=targetpaths.get(key,set())
        if len(targets)!=1 or next(iter(targets)).suffix.lower()!=".png":unproved+=1;continue
        try:
            q=pixels.compare_pixels(source,pixels.read_export_png(next(iter(targets))))
        except (ValueError,OSError):unproved+=1;continue
        if q["rgba8_samples_equal"]:exact+=1
        else:diff+=1
    need(decoded==len(rows) and exact+diff+unproved==decoded,"provider_pixel_partition")
    need(zip2.fingerprint(path)==(rec[1],rec[2]) and census.census(a.project,set())==before_missing,"provider_baseline_unchanged")
    try:reg.audit(after)
    except reg.GuardError as e:
        result="missing_texture_guid" if str(e)=="missing_texture_guid" else "other_guard_rejection"
    else:result="pass"
    out.update(source_top_mips_decoded=decoded,source_lower_mips_decoded=lower,export_png_exact_rgba_targets=exact,
               export_png_different_rgba_targets=diff,export_png_unproved_targets=unproved,baseline_missing_multiset_unchanged=True,
               provider_hash_unchanged=True,after_b46_result=result,status="OBSERVED_ONE_PROVIDER_REEXPORT",phase="complete")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("original","manifest","project","w1","b02","baseline-report","runner","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return 0
    out=dict(status="INCONCLUSIVE",phase="admission",**FLAGS)
    try:
        # No original paths, identifiers, subprocess logs, or exception values in safe output.
        with (a.out.parent/"gt-b46-provider-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as exc:
        label=str(exc)
        out.update(failure_reason=label if label.startswith("provider_") and label.replace("_","").isalnum() and len(label)<100 else "private_failure",failure_type=type(exc).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_PROVIDER_REEXPORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
