"""B46 recovery via a separate bounded sequential hash-and-range lane.
No legacy provider-limit change, new provider checkout, GUID install or guard waiver.
Read only exact pre-staged manifest providers referenced by authenticated missing slots.
"""
import argparse,contextlib,json,subprocess,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_rank2_b46_recovery import audit as previous
from tools.gt_top_resource_closure import prestage

HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-descriptor-recovery-actual-47305714507.json")
SCOPE=previous.SCOPE
MAX_CAPTURE=128*1024**2
MAX_TARGETS=32
MAX_PIXELS=16*1024**2
MAX_PROVIDER=2*1024**3
SIZES=(95361248,538497440,1779131136)
need=old.need

def staged_plan(plan,records,root):
    need(isinstance(plan,dict) and plan["additional_bytes"]==2413553920 and len(plan["streams"])==4,"plan_population")
    approved={}
    sizes=[]
    meshes=0
    target_count=0
    for row in plan["streams"]:
        need(set(row)=={"name","size","sha","requests"},"plan_schema")
        name=row["name"];rel=prestage.exact_rel(name)
        need(name not in approved and records.get(rel) is not None,"plan_identity")
        rec=records[rel]
        need((row["size"],row["sha"])==(rec[1],rec[2]),"plan_manifest")
        path=root/rel;zip2.safe(path)
        need(path.is_file() and path.stat().st_size==rec[1],"plan_staged_extent")
        if row["requests"]:
            sizes.append(rec[1]);target_count+=len(row["requests"])
            approved[name]=(rec[1],rec[2])
        else:need(rec[1]==96576,"mesh_stream_extent");meshes+=1
    need(sorted(sizes)==list(SIZES) and meshes==1 and target_count==42,"plan_stream_population")
    return approved

def stream_candidate(tree,tex,name,approved,records):
    """No descriptor relaxation: caller first requires legacy provider_over_cap."""
    need(name is not None and not tex.image_data,"stream_only")
    rec=records.get(prestage.exact_rel(name))
    need(rec is not None and rec[1]>old.MAX_PROVIDER,"legacy_provider_limit")
    if name not in approved:return "outside_previously_staged_plan",None
    need(approved[name]==(rec[1],rec[2]),"provider_pin")
    if not 0<rec[1]<=MAX_PROVIDER:return "outside_streaming_budget",None
    if tex.m_Width*tex.m_Height>MAX_PIXELS:return "decode_pixel_budget",None
    n=tree["m_CompleteImageSize"];off=tex.m_StreamData.offset
    need(type(n) is int and 0<n<=old.MAX_PAYLOAD and type(off) is int and 0<=off<=rec[1]-n and tex.m_StreamData.size==n,"capture_extent")
    layout=old.mip.layout(tex.m_Width,tex.m_Height,tex.m_MipCount,tex.m_TextureFormat)
    need(sum(v[3] for v in layout)==n,"capture_layout")
    return "eligible_streaming",(name,off,n,tex.m_TextureFormat,layout)

def select(rows):
    """Stable largest consumer coverage first, bounded total bytes and target count."""
    remaining=MAX_CAPTURE;out=[]
    for row in sorted(rows,key=lambda x:(-x["slots"],x["size"],x["key"])):
        if len(out)>=MAX_TARGETS:break
        if row["size"]>remaining:continue
        out.append(row);remaining-=row["size"]
    return out

def capture_group(path,pin,rows):
    need(0<pin[0]<=MAX_PROVIDER and 0<len(rows)<=MAX_TARGETS,"capture_group")
    requests=[(i,r["offset"],r["size"]) for i,r in enumerate(rows)]
    need(sum(n for _,_,n in requests)<=MAX_CAPTURE and all(0<n<=old.MAX_PAYLOAD for _,_,n in requests),"capture_budget")
    raw=old.mip.capture(path,pin,requests,chunk=2*1024**2)
    need(set(raw)==set(range(len(rows))),"capture_population")
    return raw

def run(a,out):
    old.history()
    history=old.load(HISTORY);h=history["observed"]
    need(history["actual_run"]==47305714507 and history["conclusion"]=="success" and h["source_unchanged"] and h["missing_multiset_unchanged"],"prior_receipt")
    need(h["target_categories"]["provider_over_cap"]==283 and h["slot_categories"]["provider_over_cap"]==559 and sum(h["target_categories"].values())==283 and sum(h["slot_categories"].values())==559,"prior_partition")
    prior=old.load(previous.HISTORY)["actual_report"]
    scope=old.load(SCOPE)
    need(tuple(scope["analysis"]["texture_provider_sizes_bytes"])==SIZES,"prior_provider_scope")
    records=zip2.manifest(a.manifest.parent)
    need(subprocess.check_output(["git","-C",str(a.manifest.parent),"rev-parse","HEAD"],text=True).strip()==old.ZIP2_SHA,"zip2_head")
    approved=staged_plan(old.load(a.plan),records,a.original)
    out["phase"]="baseline"
    missing=old.census.census(a.project,set())
    baseline=old.census.summary(missing,set())
    need(baseline==h["baseline"],"baseline_drift")
    try:old.reg.audit(a.project)
    except old.reg.GuardError as e:need(str(e)=="missing_texture_guid","guard_changed")
    else:raise ValueError("unexpected_guard_success")
    out["baseline"]=baseline
    ptr,guid,mats=old.trace_indexes(old.load(a.w1),old.load(a.b02))
    src=old.probe.Source(a);need(src.records==records,"manifest_drift")
    joined,candidates=old.classify(missing,ptr,guid,mats,a.project,src)
    need(all(joined[k]==prior[k] for k in ("target_classes","slot_classes","source_slot_exact_by_class","exact_source_linked_texture2d_candidates")),"source_join_drift")
    need(len(candidates)==283 and sum(x[2] for x in candidates)==559,"source_join_population")
    need(len({x[1] for x in candidates})==len(candidates),"source_target_alias")
    out["phase"]="descriptor_mapping"
    counts=Counter({k:0 for k in ("eligible_streaming","outside_previously_staged_plan","outside_streaming_budget","decode_pixel_budget")})
    slot_counts=Counter({k:0 for k in counts})
    lanes=defaultdict(lambda:[0,0])
    rows=[]
    for label,key,count in candidates:
        obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False)
        tex,name=old.closure.source_adapter(tree,obj)
        reason,_=previous.descriptor(tree,tex,name,records,a.original)
        need(reason=="provider_over_cap","legacy_partition_drift")
        category,data=stream_candidate(tree,tex,name,approved,records)
        counts[category]+=1;slot_counts[category]+=count
        if name in approved:
            lanes[name][0]+=1;lanes[name][1]+=count
        if data:
            provider,off,n,fmt,layout=data
            rows.append(dict(key=key,provider=provider,offset=off,size=n,fmt=fmt,layout=layout,slots=count))
    need(sum(counts.values())==283 and sum(slot_counts.values())==559,"descriptor_partition")
    out.update(same_export_trace_verified=True,legacy_over_cap_targets=283,legacy_over_cap_slots=559,
        target_categories=dict(counts),slot_categories=dict(slot_counts),
        staged_provider_mapping=sorted([dict(provider_bytes=approved[n][0],targets=v[0],slots=v[1]) for n,v in lanes.items()],key=lambda r:r["provider_bytes"]))
    chosen=select(rows)
    out.update(selected_targets=len(chosen),selected_slots=sum(r["slots"] for r in chosen),selected_payload_bytes=sum(r["size"] for r in chosen))
    need(len(chosen)<=MAX_TARGETS and sum(r["size"] for r in chosen)<=MAX_CAPTURE,"batch_budget")
    out["phase"]="capture_and_decode"
    groups=defaultdict(list)
    for r in chosen:groups[r["provider"]].append(r)
    captured=decoded=decoded_slots=mips=0;provider_count=0;scanned_bytes=0
    for name,batch in sorted(groups.items()):
        pin=approved[name]
        path=a.original/prestage.exact_rel(name)
        # Digest and range capture in the same bounded sequential read.
        raw=capture_group(path,pin,batch);provider_count+=1;scanned_bytes+=pin[0]
        captured+=len(raw)
        for i,r in enumerate(batch):
            need(len(raw[i])==r["size"],"payload_size")
            try:
                observation=old.mip.observe(raw[i],r["layout"],r["fmt"])
                need(isinstance(observation,dict),"decode_result")
                decoded+=1;decoded_slots+=r["slots"];mips+=len(r["layout"])
            except Exception:pass
        del raw
    out.update(authenticated_providers=provider_count,provider_bytes_hashed=scanned_bytes,
        authenticated_payloads=captured,decoded_bc_chains=decoded,decoded_consumer_slots=decoded_slots,decoded_mip_levels=mips)
    out["phase"]="rehash"
    for owner in src.cache:
        rec=records["Raft_Data/"+owner]
        need(zip2.fingerprint(a.original/"Raft_Data"/owner)==(rec[1],rec[2]),"owner_drift")
    need(zip2.manifest(a.manifest.parent)==records and old.census.census(a.project,set())==missing,"source_or_export_drift")
    out.update(status="OBSERVED_B46_STREAMING_SOURCE_CHAINS",phase="complete",source_owners_rehashed=len(src.cache),
        missing_multiset_unchanged=True,source_unchanged=True,all_selected_payloads_decoded=bool(chosen) and decoded==len(chosen))

class Controls(unittest.TestCase):
    def row(self,k,size,slots):
        return dict(key=("owner",k),size=size,slots=slots)
    def test_bounded_selection(self):
        rows=[self.row(i,old.MAX_PAYLOAD,2) for i in range(40)]
        result=select(rows)
        self.assertEqual(len(result),4)
        self.assertEqual(sum(x["size"] for x in result),MAX_CAPTURE)
    def test_target_bound(self):
        self.assertEqual(len(select([self.row(i,8,1) for i in range(40)])),MAX_TARGETS)
    def test_priority(self):
        self.assertEqual(select([self.row(1,8,1),self.row(2,16,2)])[0]["key"],("owner",2))
    def test_capture(self):
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fixture";data=bytes(range(40));p.write_bytes(data)
            pin=(len(data),hashlib.sha256(data).hexdigest())
            r=capture_group(p,pin,[{"offset":2,"size":8},{"offset":6,"size":8}])
            self.assertEqual(r[0],data[2:10]);self.assertEqual(r[1],data[6:14])
    def test_bad_digest(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fixture";p.write_bytes(b"x"*16)
            with self.assertRaises(ValueError):capture_group(p,(16,"0"*64),[{"offset":0,"size":8}])
    def test_range(self):
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fixture";p.write_bytes(b"x"*16)
            with self.assertRaises(ValueError):capture_group(p,(16,hashlib.sha256(b"x"*16).hexdigest()),[{"offset":12,"size":8}])
    def test_symlink(self):
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fixture";p.write_bytes(b"x"*16);q=Path(td)/"link";q.symlink_to(p)
            with self.assertRaises(ValueError):capture_group(q,(16,hashlib.sha256(b"x"*16).hexdigest()),[{"offset":0,"size":8}])
    def test_no_plan(self):
        tex=previous.Controls().texture()
        rec={"Raft_Data/a.resS":("plain",old.MAX_PROVIDER+1,"a"*64)}
        self.assertEqual(stream_candidate({"m_CompleteImageSize":8},tex,"a.resS",{},rec),("outside_previously_staged_plan",None))
    def test_exact_plan(self):
        tex=previous.Controls().texture()
        rec={"Raft_Data/a.resS":("plain",old.MAX_PROVIDER+1,"a"*64)}
        self.assertEqual(stream_candidate({"m_CompleteImageSize":8},tex,"a.resS",{"a.resS":(old.MAX_PROVIDER+1,"a"*64)},rec)[0],"eligible_streaming")

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","plan","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_STREAMING_SOURCE_CHAINS",phase="start",production=False,device=False,XAPK=False,
        full_export_b46_pass=False,guard_relaxed=False,asset_install_performed=False,new_provider_acquisition=False,
        original_identifiers_exported=False,original_payload_exported=False)
    try:
        with (a.out.parent/"gt-b46-streaming-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception:pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_STREAMING "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="OBSERVED_B46_STREAMING_SOURCE_CHAINS" else 2
if __name__=="__main__":raise SystemExit(main())
