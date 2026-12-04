"""Select one exact missing Texture2D provider from immutable ZIP2.
Capture bounded original byte ranges directly across numbered ZIP2 parts
while hashing the complete logical provider; never reconstruct it on disk.
No original identifiers, payloads, B46 admission change or installation.
"""
import argparse,contextlib,hashlib,json,shutil,subprocess,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_zip2_payloads as zip2
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_rank2_b46_recovery import audit as previous
from tools.gt_rank2_b46_streaming import audit as streaming
from tools.gt_top_resource_closure import prestage,sparse_checkout

HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/b46-streaming-actual-47307240128.json")
need=old.need
RESERVE=3*1024**3
CHUNK=2*1024**2
CATEGORIES=("eligible","provider_outside_budget","decode_pixel_budget")

def capture_parts(source,rec,rows,*,chunk=CHUNK):
    kind,size,sha=rec
    need(kind in ("plain","split") and type(size) is int and 0<size<=streaming.MAX_PROVIDER,"provider_extent")
    need(type(chunk) is int and 0<chunk<=CHUNK,"chunk_budget")
    need(0<len(rows)<=streaming.MAX_TARGETS,"target_budget")
    requests=[(i,r["offset"],r["size"]) for i,r in enumerate(rows)]
    need(all(type(o) is int and type(n) is int and 0<n<=old.MAX_PAYLOAD and 0<=o<=size-n for _,o,n in requests),"range_extent")
    need(sum(n for _,_,n in requests)<=streaming.MAX_CAPTURE,"capture_budget")
    parts=zip2.source_parts(source,kind,size)
    buffers={i:bytearray() for i,_,_ in requests}
    digest=hashlib.sha256();pos=0
    for part_index,path in enumerate(parts):
        expected=size if kind=="plain" else min(zip2.PART_SIZE,size-part_index*zip2.PART_SIZE)
        f,actual=pixels.regular_open(path)
        with f:
            need(actual==expected,"part_extent")
            read=0
            while read<expected:
                b=f.read(min(chunk,expected-read))
                need(bool(b),"part_truncated")
                end=pos+len(b);read+=len(b);digest.update(b)
                for i,o,n in requests:
                    lo,hi=max(pos,o),min(end,o+n)
                    if lo<hi:buffers[i].extend(b[lo-pos:hi-pos])
                pos=end
            need(read==expected and not f.read(1),"part_length_drift")
    need(pos==size and digest.hexdigest()==sha,"logical_provider_SHA")
    need(all(len(buffers[i])==n for i,_,n in requests),"range_capture_length")
    return buffers

def choose_group(groups,records):
    choices=[]
    for name,rows in groups.items():
        selected=streaming.select(rows)
        if not selected:continue
        rec=records[prestage.exact_rel(name)]
        need(old.MAX_PROVIDER<rec[1]<=streaming.MAX_PROVIDER,"provider_selection_budget")
        choices.append((name,selected,rec))
    if not choices:return None
    # Highest actual missing-consumer coverage within the bounded batch.
    return min(choices,key=lambda x:(-sum(r["slots"] for r in x[1]),-len(x[1]),x[2][1],x[0]))

def acquire(a,name,rec,batch):
    rel=prestage.exact_rel(name);root=a.manifest.parent
    need(zip2.manifest(root).get(rel)==rec,"provider_manifest")
    need(not (a.original/rel).exists(),"provider_unexpected_already_staged")
    need(shutil.disk_usage(root).free>=2*rec[1]+RESERVE,"private_disk_budget")
    try:
        sparse_checkout.select_provider(root,rel,rec[0])
        need(zip2.manifest(root).get(rel)==rec,"selected_manifest_drift")
        return capture_parts(root/"Raft"/rel,rec,batch)
    finally:
        p=subprocess.run(["git","-C",str(root),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=600,check=False)
        need(p.returncode==0,"sparse_cleanup")
        need(not (root/"Raft"/rel).exists(),"selected_provider_not_removed")

def decode_chain(raw,layout,fmt):
    result=old.mip.observe(raw,layout,fmt)
    need(result["mips"]==len(layout) and result["decoded_lower_mips"]==len(layout)-1,"mip_decode_population")
    w,h,off,n=layout[0]
    need(off==0,"top_mip_offset")
    old.mip.decode_level(bytes(raw[:n]),w,h,fmt)
    return len(layout)

def run(a,out):
    old.history()
    h=old.load(HISTORY);o=h["observed"]
    need(h["actual_run"]==47307240128 and h["conclusion"]=="success" and h["private_cleanup_success"],"prior_receipt")
    need(o["target_categories"]["outside_previously_staged_plan"]==283 and o["slot_categories"]["outside_previously_staged_plan"]==559
         and o["authenticated_payloads"]==0 and o["source_unchanged"] and o["missing_multiset_unchanged"],"prior_mapping")
    prior=old.load(previous.HISTORY)["actual_report"]
    records=zip2.manifest(a.manifest.parent)
    approved=streaming.staged_plan(old.load(a.plan),records,a.original)
    out["phase"]="baseline"
    missing=old.census.census(a.project,set())
    baseline=old.census.summary(missing,set())
    need(baseline==o["baseline"],"baseline_drift")
    try:old.reg.audit(a.project)
    except old.reg.GuardError as e:need(str(e)=="missing_texture_guid","guard_changed")
    else:raise ValueError("unexpected_guard_success")
    out["baseline"]=baseline
    ptr,guid,mats=old.trace_indexes(old.load(a.w1),old.load(a.b02))
    src=old.probe.Source(a);need(src.records==records,"manifest_drift")
    joined,candidates=old.classify(missing,ptr,guid,mats,a.project,src)
    need(all(joined[k]==prior[k] for k in ("target_classes","slot_classes","source_slot_exact_by_class","exact_source_linked_texture2d_candidates")),"source_join_drift")
    need(len(candidates)==283 and sum(x[2] for x in candidates)==559 and len({x[1] for x in candidates})==283,"source_join_population")
    out["phase"]="new_provider_mapping"
    targets=Counter({k:0 for k in CATEGORIES});slots=Counter({k:0 for k in CATEGORIES})
    lanes=defaultdict(lambda:[0,0,0,0])
    groups=defaultdict(list)
    for label,key,count in candidates:
        obj=src.obj(key,"Texture2D");tree=obj.read_typetree(check_read=False)
        tex,name=old.closure.source_adapter(tree,obj)
        reason,_=previous.descriptor(tree,tex,name,records,a.original)
        need(reason=="provider_over_cap" and name not in approved,"prior_descriptor_drift")
        rel=prestage.exact_rel(name);rec=records[rel]
        need(not (a.original/rel).exists(),"prior_provider_staging_drift")
        lanes[name][0]+=1;lanes[name][1]+=count
        category,data=streaming.stream_candidate(tree,tex,name,{name:(rec[1],rec[2])},records)
        category={"eligible_streaming":"eligible","outside_streaming_budget":"provider_outside_budget","decode_pixel_budget":"decode_pixel_budget"}[category]
        targets[category]+=1;slots[category]+=count
        if data:
            provider,off,n,fmt,layout=data
            lanes[name][2]+=1;lanes[name][3]+=count
            groups[name].append(dict(key=key,offset=off,size=n,fmt=fmt,layout=layout,slots=count))
    need(sum(targets.values())==283 and sum(slots.values())==559,"population")
    out.update(same_export_trace_verified=True,target_categories=dict(targets),slot_categories=dict(slots),
        provider_groups=len(lanes),provider_mapping=sorted([dict(provider_bytes=records[prestage.exact_rel(n)][1],targets=v[0],slots=v[1],eligible_targets=v[2],eligible_slots=v[3]) for n,v in lanes.items()],
            key=lambda r:(r["provider_bytes"],r["targets"],r["slots"])))
    selected=choose_group(groups,records)
    if selected:
        name,batch,rec=selected
        out.update(selected_provider_bytes=rec[1],selected_targets=len(batch),selected_slots=sum(r["slots"] for r in batch),selected_payload_bytes=sum(r["size"] for r in batch))
        out["phase"]="acquire_and_capture"
        raw=acquire(a,name,rec,batch)
        out.update(authenticated_providers=1,provider_bytes_hashed=rec[1],authenticated_payloads=len(raw),selected_provider_checkout_removed=True)
        out["phase"]="decode"
        decoded=decoded_slots=mips=0
        for i,r in enumerate(batch):
            need(len(raw[i])==r["size"],"range_extent")
            try:
                levels=decode_chain(raw[i],r["layout"],r["fmt"])
                decoded+=1;decoded_slots+=r["slots"];mips+=levels
            except Exception:pass
        del raw
        out.update(decoded_bc_chains=decoded,decoded_consumer_slots=decoded_slots,decoded_mip_levels=mips,
            all_selected_payloads_decoded=decoded==len(batch))
    out["phase"]="rehash"
    for owner in src.cache:
        rec=records["Raft_Data/"+owner]
        need(zip2.fingerprint(a.original/"Raft_Data"/owner)==(rec[1],rec[2]),"owner_drift")
    need(zip2.manifest(a.manifest.parent)==records and old.census.census(a.project,set())==missing,"source_or_export_drift")
    out.update(status="OBSERVED_B46_NEW_PROVIDER_PART_CAPTURE",phase="complete",source_owners_rehashed=len(src.cache),
        source_unchanged=True,missing_multiset_unchanged=True)

class Controls(unittest.TestCase):
    def fixture(self,root,data):
        p=root/"provider";p.mkdir()
        for i in range(0,len(data),16):(p/f"part-{i//16:05d}").write_bytes(data[i:i+16])
        return p,("split",len(data),hashlib.sha256(data).hexdigest())
    def test_cross_part(self):
        with tempfile.TemporaryDirectory() as td,patch.object(zip2,"PART_SIZE",16):
            data=bytes(range(37));p,rec=self.fixture(Path(td),data)
            r=capture_parts(p,rec,[dict(offset=12,size=12),dict(offset=29,size=8)],chunk=5)
            self.assertEqual(r[0],data[12:24]);self.assertEqual(r[1],data[29:37])
    def test_plain(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"a";b=b"0123456789";p.write_bytes(b)
            self.assertEqual(capture_parts(p,("plain",10,hashlib.sha256(b).hexdigest()),[dict(offset=2,size=3)],chunk=2)[0],b"234")
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as td,patch.object(zip2,"PART_SIZE",16):
            p,rec=self.fixture(Path(td),bytes(range(37)))
            (p/"part-00002").write_bytes(b"x"*5)
            with self.assertRaises(ValueError):capture_parts(p,rec,[dict(offset=0,size=8)])
    def test_missing_part(self):
        with tempfile.TemporaryDirectory() as td,patch.object(zip2,"PART_SIZE",16):
            p,rec=self.fixture(Path(td),bytes(range(37)))
            (p/"part-00001").unlink()
            with self.assertRaises(ValueError):capture_parts(p,rec,[dict(offset=0,size=8)])
    def test_extra_part(self):
        with tempfile.TemporaryDirectory() as td,patch.object(zip2,"PART_SIZE",16):
            p,rec=self.fixture(Path(td),bytes(range(37)))
            (p/"part-00003").write_bytes(b"x")
            with self.assertRaises(ValueError):capture_parts(p,rec,[dict(offset=0,size=8)])
    def test_range(self):
        with tempfile.TemporaryDirectory() as td,patch.object(zip2,"PART_SIZE",16):
            p,rec=self.fixture(Path(td),bytes(range(37)))
            with self.assertRaises(ValueError):capture_parts(p,rec,[dict(offset=33,size=8)])
    def test_provider_budget(self):
        with self.assertRaises(ValueError):capture_parts(Path("."),("split",streaming.MAX_PROVIDER+1,"0"*64),[dict(offset=0,size=8)])
    def test_select(self):
        size=old.MAX_PROVIDER+1
        rec={"Raft_Data/a.resS":("split",size,"a"*64),"Raft_Data/b.resS":("split",size+1,"b"*64)}
        rows={"a.resS":[dict(key=("a",1),size=8,slots=2)],"b.resS":[dict(key=("b",2),size=8,slots=3)]}
        self.assertEqual(choose_group(rows,rec)[0],"b.resS")
        self.assertIsNone(choose_group({},rec))
    def test_decode_chain(self):
        layout=old.mip.layout(4,4,3,10)
        self.assertEqual(decode_chain(bytes(sum(r[3] for r in layout)),layout,10),3)
    def test_decode_truncated(self):
        layout=old.mip.layout(4,4,3,10)
        with self.assertRaises(ValueError):decode_chain(bytes(8),layout,10)
    def test_no_reconstruction(self):
        with tempfile.TemporaryDirectory() as td,patch.object(zip2,"PART_SIZE",16):
            root=Path(td);p,rec=self.fixture(root,bytes(range(37)))
            capture_parts(p,rec,[dict(offset=0,size=8)])
            self.assertEqual(list(root.iterdir()),[p])

def main():
    p=argparse.ArgumentParser()
    for n in ("original","manifest","project","w1","b02","plan","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE_B46_NEW_PROVIDER_PART_CAPTURE",phase="start",production=False,device=False,XAPK=False,
        full_export_b46_pass=False,guard_relaxed=False,asset_install_performed=False,original_identifiers_exported=False,
        original_payload_exported=False,reconstructed_provider_written=False,authenticated_providers=0,provider_bytes_hashed=0,
        selected_targets=0,selected_slots=0,selected_payload_bytes=0,authenticated_payloads=0,decoded_bc_chains=0,
        decoded_consumer_slots=0,decoded_mip_levels=0,selected_provider_checkout_removed=False,all_selected_payloads_decoded=False)
    try:
        with (a.out.parent/"gt-b46-streaming-parts-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception:pass
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_B46_STREAMING_PARTS "+json.dumps(out,sort_keys=True),flush=True)
    return 0 if out["status"]=="OBSERVED_B46_NEW_PROVIDER_PART_CAPTURE" else 2
if __name__=="__main__":raise SystemExit(main())
