"""Independent read-only saved TerrainData cohort contract (draft).
No original owner access, mutation, or Unity execution. A private guarded
editor capture and independent source/export rehash remain prerequisites.
"""
import contextlib,hashlib,json,os,re
from pathlib import Path
PHASES=("A","B","A_prime")
MODES=("direct","reverse_words","swap_nibbles","reverse_words_swap_nibbles")
MAX=128*1024**2
class Reject(ValueError):pass
def need(ok,why):
    if not ok:raise Reject(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def guid(g):return type(g) is str and re.fullmatch("[0-9a-f]{32}",g) and g!="0"*32
def integer(x):return type(x) is int
def bounded(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"bound")
    b=p.read_bytes();need(0<len(b)<=limit,"bound");return b
def encoded(g,mode):
    need(guid(g) and mode in MODES,"encoding")
    b=bytes.fromhex(g)
    if "swap_nibbles" in mode:b=bytes((x>>4)|((x&15)<<4) for x in b)
    if mode.startswith("reverse_words"):b=b"".join(b[i:i+4][::-1] for i in range(0,16,4))
    return b
def manifest(m):
    need(type(m) is dict and type(m.get("run_id")) is str and
         re.fullmatch("[0-9]+-[0-9]+-[0-9a-f]{40}",m["run_id"]),"run")
    t,d=m.get("textures"),m.get("terrains")
    need(type(t) is list and len(t)==13 and type(d) is list and len(d)==33,"population")
    seen=set()
    for rows in (t,d):
        for i,r in enumerate(rows):
            need(type(r) is dict and integer(r.get("index")) and r["index"]==i and
                 guid(r.get("guid")) and r["guid"] not in seen and
                 integer(r.get("file_id")) and r["file_id"]!=0,"identity")
            seen.add(r["guid"])
    need(all(r["file_id"]==2800000 and type(r.get("selected")) is bool for r in t),"texture_identity")
    selected={i for i,r in enumerate(t) if r["selected"]};need(len(selected)==6,"selected")
    n=pre=hits=nonempty=0;used=set()
    for r in d:
        p,l=r.get("prototype_indices"),r.get("preload_indices")
        need(type(p) is list and type(l) is list and len(p)<=196 and len(l)<=196 and
             all(integer(i) and 0<=i<13 for i in p+l) and p==l,"indices")
        h=sum(i in selected for i in p+l)
        need(integer(r.get("exact_type_tokens")) and r["exact_type_tokens"]==h,"tokens")
        n+=len(p);pre+=len(l);hits+=h;nonempty+=bool(p);used.update(p)
    need((n,pre,hits,nonempty)==(196,196,290,27) and used==set(range(13)),"totals")
    return t,d
def observe(data,ext,t,d,phase,mode):
    need(phase in PHASES and type(ext) is list and len(ext)<=4096,"externals")
    lookup={encoded(r["guid"],mode):r["index"] for r in t};need(len(lookup)==13,"collision")
    need(type(data) is dict and type(data.get("m_DetailDatabase")) is dict,"database")
    db=data["m_DetailDatabase"];p,l=db.get("m_DetailPrototypes"),db.get("m_PreloadTextureAtlasData")
    need(type(p) in (list,tuple) and len(p)==len(d["prototype_indices"]),"prototype_shape")
    # Absence cannot stand in for an explicit empty list.
    need(type(l) in (list,tuple) and len(l)==len(d["preload_indices"]),"preload_shape")
    def resolve(x):
        need(type(x) is dict and set(x)=={"m_FileID","m_PathID"},"pointer")
        f,i=x["m_FileID"],x["m_PathID"]
        need(integer(f) and integer(i) and 0<f<=len(ext) and i==2800000,"file_id")
        e=ext[f-1];g=getattr(e,"guid",None);typ=getattr(e,"type",None)
        need(type(g) is bytes and len(g)==16 and g in lookup and integer(typ) and typ in (2,3),"external")
        return lookup[g],typ
    pp=[]
    for r in p:
        need(type(r) is dict and "prototypeTexture" in r,"prototype_shape")
        pp.append(resolve(r["prototypeTexture"]))
    ll=[resolve(x) for x in l]
    def expected(indices):return [(i,2 if phase=="B" and t[i]["selected"] else 3) for i in indices]
    need(pp==expected(d["prototype_indices"]),"prototype_order_type")
    need(ll==expected(d["preload_indices"]),"preload_order_type")
    return len(pp),len(ll),sum(typ==2 for _,typ in pp+ll)
def read_binary(raw,d):
    import UnityPy
    from UnityPy.files.SerializedFile import SerializedFile
    with open(os.devnull,"w") as q,contextlib.redirect_stdout(q),contextlib.redirect_stderr(q):
        f=UnityPy.load(raw).file
        need(isinstance(f,SerializedFile) and f.unity_version=="2021.3.45f2","binary_version")
        need(isinstance(f.objects,dict) and 0<len(f.objects)<=128,"objects")
        o=f.objects.get(d["file_id"])
        need(o is not None and o.type.value==156 and o.type.name=="TerrainData" and
             sum(x.type.value==156 for x in f.objects.values())==1,"terrain_identity")
        need(getattr(f,"_enable_type_tree",False) is True,"embedded_tree")
        return o.read_typetree(check_read=True),f.externals
def descriptors(r,run,input_hash):
    need(type(r) is dict and r.get("run_id")==run and r.get("input_sha256")==input_hash,"receipt_identity")
    need(r.get("private_guard") is True and r.get("public_setter_used") is False and
         r.get("rollback_bytes_exact") is True and r.get("source_export_rehash_exact") is True and
         r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2","editor_receipt")
    need(all(r.get(k) is False for k in ("device","production_integration","XAPK","full_dependency_closure_proven")),"false_flags")
    phases=r.get("snapshots")
    need(type(phases) is dict and set(phases)==set(PHASES),"phases")
    size=0
    for phase in PHASES:
        rows=phases[phase];need(type(rows) is list and len(rows)==33,"snapshot_count")
        for i,s in enumerate(rows):
            need(type(s) is dict and set(s)=={"index","blob","bytes","sha256"} and
                 integer(s["index"]) and s["index"]==i and s["blob"]==f"{phase}_d{i:02d}.terrain.bytes" and
                 integer(s["bytes"]) and 0<s["bytes"]<=MAX and type(s["sha256"]) is str and
                 re.fullmatch("[0-9a-f]{64}",s["sha256"]),"snapshot_descriptor")
            size+=s["bytes"]
    need(size<=6*1024**3,"snapshot_total");return phases
def verify(root,run,reader=read_binary):
    root=Path(root);need(root.is_dir() and not root.is_symlink(),"private_root")
    need(bounded(root/"editor-output-private",512).decode("ascii").strip()==run,"private_guard")
    raw=bounded(root/"input.json",256*1024);m=json.loads(raw);t,d=manifest(m)
    need(m["run_id"]==run,"run")
    phases=descriptors(json.loads(bounded(root/"cohort-editor-receipt.json",256*1024)),run,sha(raw))
    modes=set(MODES);counts={}
    for phase in PHASES:
        sums=[0,0,0]
        for row,s in zip(d,phases[phase],strict=True):
            raw=bounded(root/s["blob"],MAX)
            need(len(raw)==s["bytes"] and sha(raw)==s["sha256"],"snapshot_hash")
            data,ext=reader(raw,row);ok={}
            for mode in modes:
                try:ok[mode]=observe(data,ext,t,row,phase,mode)
                except Reject:pass
            need(bool(ok),"ordered_links");modes.intersection_update(ok)
            sums=[a+b for a,b in zip(sums,next(iter(ok.values())),strict=True)]
        need(sums==[196,196,290 if phase=="B" else 0],"phase_totals")
        counts[phase]=dict(zip(("prototype_rows","preload_rows","type2_rows"),sums,strict=True))
        if phase=="A":need(len(modes)==1,"baseline_encoding")
    return dict(status="OBSERVED_ORDERED_BINARY_COHORT_ABA",snapshots=99,
        guid_encoding=next(iter(modes)),phase_counts=counts,binary_order_type_proven=True,
        runtime_preload_semantics_proven=False,full_dependency_closure_proven=False,
        production_integration=False,device=False,XAPK=False)
def main():
    import sys
    out=dict(status="INCONCLUSIVE_ORDERED_BINARY_COHORT_ABA",binary_order_type_proven=False,
        runtime_preload_semantics_proven=False,full_dependency_closure_proven=False,
        production_integration=False,device=False,XAPK=False)
    try:out=verify(Path(sys.argv[1]),sys.argv[2])
    except Exception:out["failure_category"]="private_reader_or_contract_rejected"
    print("GT_TERRAIN_COHORT_BINARY "+json.dumps(out,sort_keys=True))
    return 0 if out["binary_order_type_proven"] else 2
if __name__=="__main__":raise SystemExit(main())
