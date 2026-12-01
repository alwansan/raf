"""CPU-only private classification of baseline missing Material texture PPtrs.
No asset mutation, guard change, Unity, device run, or private identifiers in output.
Reacquire only the already established export scope; probe at most one new payload.
"""
import argparse,contextlib,json,hashlib,re,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from scripts import verify_exported_material_texture_links as reg
from scripts import b05_verify_material_texenv_bindings as b05
from scripts.t3_same_export_material_texenv import combine_same_export
from scripts.w1_stage_zip2_owners import ZIP2_SHA
from tools.gt_rank2_b46_missing_guid import census
from tools.gt_top_resource_closure import probe,prestage
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_shader_fanout import audit as fanout
import yaml

CLASSES=set(reg.CLASSES)
BASELINE=(287,287,563,172)
STATUS="OBSERVED_B46_MISSING_SOURCE_PROVENANCE"
MAX_TRACE=128*1024**2
MAX_PAYLOAD=32*1024**2
MAX_PROVIDER=256*1024**2
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46650896033.json")

def need(ok,code):
    if not ok:raise ValueError(code)

def load(path):
    need(path.is_file() and not any(p.is_symlink() for p in (path,*path.parents))
         and 0<path.stat().st_size<=MAX_TRACE,"trace_extent")
    with path.open("rb") as f:
        raw=f.read(MAX_TRACE+1)
    need(len(raw)<=MAX_TRACE,"trace_extent")
    return json.loads(raw)

def history():
    h=load(HISTORY);r=h["actual_report"];a=r["missing_guid_comparison"]
    need(h["run"]==46650896033 and h["job"]==142654475452 and h["head"]=="3740fbfb778c003fe5d77cae4fb3c8d4ed828c93"
         and h["conclusion"]=="success" and r["status"]=="OBSERVED_RANK2_B46_MISSING_GUID_ABA"
         and a["outside_selected_baseline_only"] is True and a["installed_missing_identity_multiset_exact"] is True
         and a["restored_missing_identity_multiset_exact"] is True and r["full_export_b46_pass"] is False
         and r["full_original_export_rollback_exact"] is True
         and (a["before"]["missing_distinct_guids"],a["before"]["missing_distinct_typed_targets"],
              a["before"]["missing_slots"],a["before"]["missing_material_files"])==BASELINE,"prior_baseline_receipt")

def row_source(row):
    s=row["source"]
    need(type(s) is dict and set(s)=={"owner","path_id"} and type(s["owner"]) is str
         and bool(s["owner"]) and type(s["path_id"]) is int and s["path_id"]!=0,"trace_source_shape")
    return s["owner"],s["path_id"]

def row_pointer(row):
    p=row["export"]
    need(type(p) is dict and set(p)=={"file_id","guid","type"} and type(p["file_id"]) is int
         and type(p["type"]) is int and 0<=p["type"]<=3 and type(p["guid"]) is str
         and re.fullmatch(r"[0-9a-fA-F]{32}",p["guid"]) is not None,"trace_pointer_shape")
    return p["file_id"],p["guid"].lower(),p["type"]

def trace_indexes(w,b):
    need(type(w.get("objects")) is list and 0<len(w["objects"])<=reg.MAX_EXPORT_ENTRIES,"trace_population")
    base=dict(w,objects=[r for r in w["objects"] if r.get("class_id") in (21,48)])
    combine_same_export(base,b)
    by_ptr=defaultdict(list);by_guid=defaultdict(list);material=defaultdict(list)
    w28=Counter();b28=Counter()
    for r in w["objects"]:
        cls=r.get("class_id")
        need(type(cls) is int and cls in CLASSES|{21,48} and type(r.get("exportable")) is bool
             and type(r.get("collection_type")) is str,"trace_row_shape")
        src=row_source(r);ptr=row_pointer(r)
        if cls==28 and r["exportable"]:w28[(src,ptr)]+=1
        if cls in CLASSES:
            by_ptr[ptr].append(r)
            by_guid[ptr[1]].append(r)
        if cls==21 and r["exportable"]:material[ptr[:2]].append(r)
    for r in b["objects"]:
        b28[(row_source(r),row_pointer(r))]+=1
    need(w28==b28 and bool(w28),"b02_exportable_28_drift")
    return by_ptr,by_guid,material

def category(ptr,by_ptr,by_guid):
    rows=by_ptr.get(ptr,[])
    if len(rows)>1:return "ambiguous_exact_trace",None
    if not rows:
        return ("same_guid_different_pointer" if by_guid.get(ptr[1]) else "no_texture_trace"),None
    row=rows[0]
    prefix="exportable" if row["exportable"] else "nonexportable"
    cls="texture2d" if row["class_id"]==28 else "other_texture"
    return prefix+"_"+cls,row

class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self,node,deep=False):
        out={}
        for k,v in node.value:
            key=self.construct_object(k,deep=deep)
            need(key not in out,"duplicate_yaml_key")
            out[key]=self.construct_object(v,deep=deep)
        return out

def material_slots(project,rel):
    path=project/rel
    text=reg.read(path)
    docs,local=reg.material_docs(text)
    heads=[h for h in reg.HEADER.finditer(text) if int(h[1])==21]
    need(len(heads)==len(docs),"material_doc_identity")
    guid,folder=reg.meta_identity(reg.read(path.with_name(path.name+".meta")))
    need(not folder,"material_meta_identity")
    result=[]
    for h,doc in zip(heads,docs,strict=True):
        node=yaml.load(doc,Loader=UniqueLoader)
        slots=b05.normalize_texenvs(node["Material"]["m_SavedProperties"]["m_TexEnvs"],exported=True)
        # Exact order and complete pointer comparison, not positional source matching.
        normalize=lambda p:(p[0],p[1] or reg.ZERO,p[2] or 0)
        need([v[0] for v in slots.values()]==[normalize(p) for p in reg.texenv(doc)],"material_slot_order_drift")
        result.append((int(h[2]),guid,list(slots.items())))
    return result

def prove_slot(src,matrows,material_doc,slot_index,trace_row,ptr):
    fid,guid,slots=material_doc
    if len(matrows.get((fid,guid),[]))!=1:return False
    material=matrows[(fid,guid)][0]
    owner,pid=row_source(material)
    original=src.obj((owner,pid),"Material").read_typetree()
    before=b05.normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
    name,(saved_ptr,uv)=slots[slot_index]
    if saved_ptr!=ptr or name not in before:return False
    (ofid,opid),old_uv=before[name]
    if not opid or old_uv is None or uv is None or not all(abs(a-b)<=1e-6 for a,b in zip(old_uv,uv,strict=True)):
        return False
    return src.resolve(owner,{"m_FileID":ofid,"m_PathID":opid})==row_source(trace_row)

def classify(missing,by_ptr,by_guid,materials,project,src):
    targets=defaultdict(list)
    for row,n in missing.items():
        targets[row[3:]].append((row,n))
    categories=Counter();slots=Counter();source_exact=Counter();candidates=[]
    cache={}
    for ptr,refs in sorted(targets.items()):
        label,r=category(ptr,by_ptr,by_guid)
        categories[label]+=1;slots[label]+=sum(n for _,n in refs)
        if r is None:continue
        exact=0
        for (rel,di,si,*_),n in refs:
            try:
                if rel not in cache:cache[rel]=material_slots(project,rel)
                if prove_slot(src,materials,cache[rel][di],si,r,ptr):exact+=n
            except Exception:
                # An unverified source join remains unproved; do not expose
                # arbitrary parser paths, identifiers or exception text.
                pass
        source_exact[label]+=exact
        if exact==sum(n for _,n in refs) and r["class_id"]==28:
            candidates.append((label,row_source(r),exact))
    need(sum(categories.values())==len(targets) and sum(slots.values())==sum(missing.values()),"classification_population")
    return dict(target_classes=dict(categories),slot_classes=dict(slots),
                source_slot_exact_by_class=dict(source_exact),
                exact_source_linked_texture2d_candidates=len(candidates)),candidates

def candidate_probe(a,src,candidates):
    # Bounded, deterministic: only already staged source owners/stream files.
    # A descriptor without authenticated bytes never counts as recovery.
    choices=[];unavailable=0
    for label,key,count in candidates:
        try:
            obj=src.obj(key,"Texture2D")
            tree=obj.read_typetree(check_read=False)
            tex,stream=closure.source_adapter(tree,obj)
            n=tree.get("m_CompleteImageSize")
            need(type(n) is int and 0<n<=MAX_PAYLOAD and tex.m_TextureDimension==2 and tex.m_ImageCount==1
                 and tree.get("m_MipsStripped",0) in (0,None),"candidate_shape")
            layout=mip.layout(tex.m_Width,tex.m_Height,tex.m_MipCount,tex.m_TextureFormat)
            need(sum(x[3] for x in layout)==n,"candidate_layout")
            provider_bytes=0
            if stream:
                rec=src.records.get(prestage.exact_rel(stream))
                p=a.original/"Raft_Data"/stream
                need(rec is not None and p.is_file() and not p.is_symlink() and rec[1]<=MAX_PROVIDER
                     and not tex.image_data and tex.m_StreamData.size==n
                     and tex.m_StreamData.offset+n<=rec[1],"candidate_provider")
                provider_bytes=rec[1]
            else:need(len(tex.image_data)==n,"candidate_inline")
            choices.append((provider_bytes,n,key,label,count,layout))
        except Exception:unavailable+=1
    result=dict(eligible_bounded_source_payload_candidates=len(choices),unavailable_or_unsupported_candidates=unavailable,
                first_recoverable_source_class=None,authenticated_candidate_payloads=0,candidate_consumer_slots=0)
    if not choices:return result
    provider_bytes,n,key,label,count,layout=min(choices)
    try:
        tree,tex,raw,kind=closure.payload(a,src,key,acquire=False)
        need(len(raw)==n and sum(x[3] for x in layout)==n,"candidate_payload_length")
        # Reuse exact BC layout validation/decoder on this new source only.
        stats=closure.source_mip_observation(tree,raw)
        need(stats.get("status")=="OBSERVED_BC_CHAIN","candidate_codec")
        hashlib.sha256(raw).digest()  # private only
        result.update(first_recoverable_source_class=label,authenticated_candidate_payloads=1,
                      candidate_consumer_slots=count,candidate_storage="stream" if provider_bytes else "inline",
                      candidate_payload_bytes=n,candidate_bc_chain_verified=True)
    except Exception:
        result["candidate_payload_inconclusive"]=True
    return result

def run(a,out):
    history()
    need(subprocess.check_output(["git","-C",str(a.manifest.parent),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA,"zip2_head")
    out["phase"]="baseline_census"
    missing=census.census(a.project,set())
    s=census.summary(missing,set());out["baseline"]=s
    need((s["missing_distinct_guids"],s["missing_distinct_typed_targets"],s["missing_slots"],s["missing_material_files"])==BASELINE,"baseline_population_drift")
    try:
        reg.audit(a.project)
    except reg.GuardError as e:
        need(str(e)=="missing_texture_guid","different_b46_failure")
    else:raise ValueError("unexpected_full_b46_pass")
    out["full_export_b46_pass"]=False
    out["full_export_b46_error"]="missing_texture_guid"
    out["phase"]="same_instance_trace"
    w,b=load(a.w1),load(a.b02)
    by_ptr,by_guid,mats=trace_indexes(w,b)
    out["same_export_trace_verified"]=True
    src=probe.Source(a)
    out["phase"]="classify"
    result,candidates=classify(missing,by_ptr,by_guid,mats,a.project,src)
    out.update(result)
    out["phase"]="one_source_candidate"
    out.update(candidate_probe(a,src,candidates))
    need(census.census(a.project,set())==missing,"private_export_changed")
    out.update(status=STATUS,phase="complete",missing_multiset_unchanged=True)

SAFE={"trace_extent","prior_baseline_receipt","trace_source_shape","trace_pointer_shape","trace_population",
      "trace_row_shape","b02_exportable_28_drift","classification_population","zip2_head","baseline_population_drift",
      "different_b46_failure","unexpected_full_b46_pass","private_export_changed"}
def main():
    p=argparse.ArgumentParser()
    for name in ("original","manifest","project","w1","b02","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,unity_executed=False,XAPK=False,
             android_device=False,original_payload_exported=False,original_identifiers_exported=False,
             guard_relaxed=False,asset_install_performed=False,white_mesh_repair_verified=False)
    try:
        with (a.out.parent/"gt-b46-provenance-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as e:
        out.update(failure_reason=str(e) if str(e) in SAFE else "private_failure",failure_type=type(e).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_PROVENANCE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
