"""Independent authored sentinel differential, aggregate diagnostics only."""
import json,re,sys
from pathlib import Path
import terrain_cohort_binary as b
LABELS=("empty","matched","sentinel_first","sentinel_last","empty_restored")
ORDERS=((),(0,1),(2,0),(0,2),())
FALSE=("original_source_read","production_integration","device","XAPK","public_setter_used")
DEPS=("import","saved","reload")
PHASES={"start","environment","guard","author_textures","author_meta","rollback","complete",*LABELS}
ERRORS={"","InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException","DecoderFallbackException"}
def need(ok):
    if not ok:raise ValueError("sentinel_contract")
def enum(x,allowed):return x if type(x) is str and x in allowed else "unknown"
def join_ptr(p,ext,t,mode):
    need(type(p) is dict and set(p)=={"m_FileID","m_PathID"})
    f,i=p["m_FileID"],p["m_PathID"];need(type(f) is int and type(i) is int and 0<f<=len(ext) and i==2800000)
    x=ext[f-1];raw=getattr(x,"guid",None);typ=getattr(x,"type",None)
    need(type(raw) is bytes and len(raw)==16 and type(typ) is int and typ==3)
    idx=[i for i,g in enumerate(t) if b.encoded(g,mode)==raw];need(len(idx)==1)
    return idx[0]
def binary_proto(data,ext,t,mode):
    need(type(data) is dict and type(data.get("m_DetailDatabase")) is dict and type(ext) is list and len(ext)<=128)
    db=data["m_DetailDatabase"];rows=db.get("m_DetailPrototypes")
    need(type(rows) in (tuple,list) and len(rows)==2 and all(type(r) is dict and "prototypeTexture" in r for r in rows))
    need([join_ptr(r["prototypeTexture"],ext,t,mode) for r in rows]==[0,1]);return db
def preload(db,ext,t,mode,wanted):
    if "m_PreloadTextureAtlasData" not in db:return dict(state="field_absent",rows=None,sentinel=None,ordered_equal=False)
    l=db["m_PreloadTextureAtlasData"]
    if type(l) not in (list,tuple) or len(l)>16:return dict(state="shape_unproven",rows=None,sentinel=None,ordered_equal=False)
    try:ids=tuple(join_ptr(p,ext,t,mode) for p in l)
    except Exception:return dict(state="identity_unproven",rows=len(l),sentinel=None,ordered_equal=False)
    return dict(state="empty" if not ids else "admitted",rows=len(ids),sentinel=2 in ids,ordered_equal=ids==wanted)
def validate(r,run,root,reader=b.read_binary):
    need(type(r) is dict and r.get("run_id")==run and r.get("status")=="OBSERVED_AUTHORED_PRELOAD_SENTINEL_DIFFERENTIAL" and r.get("phase")=="complete" and r.get("failure_category")=="")
    need(all(r.get(k) is False for k in FALSE) and all(r.get(k) is True for k in ("private_guard","synthetic_only","rollback_attempted","rollback_bytes_exact")))
    need(r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2" and type(r.get("terrain_id")) is int and r["terrain_id"]==15600000)
    t=r.get("texture_guids");need(type(t) is list and len(t)==3 and all(b.guid(g) for g in t+[r.get("terrain_guid")]) and len(set(t+[r["terrain_guid"]]))==4)
    phases=r.get("phases");need(type(phases) is list and len(phases)==5)
    q={};mode=None;first=None
    for label,wanted,p in zip(LABELS,ORDERS,phases,strict=True):
        need(type(p) is dict and p.get("label")==label and p.get("blob")==label+".terrain.bytes")
        need(all(p.get(k) is True for k in ("source_yaml_unchanged","meta_exact",*("prototypes_dependency_"+x for x in DEPS))))
        need(all(type(p.get("public_"+k)) is int and p["public_"+k]==2 for k in ("before","after","reloaded")))
        need(all(type(p.get("sentinel_dependency_"+k)) is bool for k in DEPS))
        h=p.get("source_sha256");need(type(h) is str and re.fullmatch("[0-9a-f]{64}",h))
        if label=="empty":first=h
        if label=="empty_restored":need(h==first)
        raw=b.bounded(root/p["blob"],32*1024**2)
        need(type(p.get("bytes")) is int and len(raw)==p["bytes"] and b.sha(raw)==p.get("sha256"))
        data,ext=reader(raw,{"file_id":r["terrain_id"]})
        if mode is None:
            valid=[]
            for m in b.MODES:
                try:binary_proto(data,ext,t,m);valid.append(m)
                except Exception:pass
            need(len(valid)==1);mode=valid[0]
        db=binary_proto(data,ext,t,mode)
        q[label]=dict(public_prototype_rows=2,source_preload_rows=len(wanted),
            sentinel_dependency={k:p["sentinel_dependency_"+k] for k in DEPS},
            saved_preload=preload(db,ext,t,mode,wanted))
    # Baselines contain no sentinel in the declared preload list; check
    # the control, but do not turn dependency presence into loaded semantics.
    need(not any(q[k]["sentinel_dependency"][x] for k in ("empty","matched","empty_restored") for x in DEPS))
    same_input_distinct_order=phases[2]["source_sha256"]!=phases[3]["source_sha256"]
    need(same_input_distinct_order)
    sent=[q[k] for k in ("sentinel_first","sentinel_last")]
    if all(x["saved_preload"]["ordered_equal"] for x in q.values()):
        route="ordered_preload_persisted"
    elif all(x["saved_preload"]["state"]=="empty" for x in q.values()):
        if not any(x["sentinel_dependency"]["import"] for x in sent):route="sentinel_not_observed_on_yaml_import_and_saved_empty"
        elif all(x["sentinel_dependency"]["import"] for x in sent) and not any(x["sentinel_dependency"]["reload"] for x in sent):route="sentinel_dependency_lost_by_save_or_reload"
        else:route="saved_empty_dependency_differential"
    else:route="other_saved_preload_differential"
    return dict(status="OBSERVED_AUTHORED_PRELOAD_SENTINEL_DIFFERENTIAL",diagnostic_complete=True,
        public_prototype_rows_all=10,phases=q,guid_encoding=mode,route=route,
        saved_preload_order_all=all(x["saved_preload"]["ordered_equal"] for x in q.values()),
        runtime_preload_semantics_proven=False,original_source_read=False,production_integration=False,device=False,XAPK=False)
def main():
    root=Path(sys.argv[1]);run=sys.argv[2];outcome=sys.argv[3]
    out=dict(status="INCONCLUSIVE_AUTHORED_PRELOAD_SENTINEL",diagnostic_complete=False,private_guard=False,
        runtime_preload_semantics_proven=False,original_source_read=False,production_integration=False,device=False,XAPK=False)
    try:
        need(b.bounded(root/"editor-output-private",512).decode("ascii").strip()==run);out["private_guard"]=True
        r=json.loads(b.bounded(root/"receipt.json",65536));need(r.get("run_id")==run)
        out["editor_phase"]=enum(r.get("phase"),PHASES);out["editor_failure"]=enum(r.get("failure_category"),ERRORS)
        need(outcome=="success")
        out.update(validate(r,run,root))
    except Exception:out["failure_category"]="sentinel_diagnostic_incomplete"
    print("GT_PRELOAD_SENTINEL "+json.dumps(out,sort_keys=True))
    return 0 if out["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
