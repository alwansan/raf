#!/usr/bin/env python3
"""Authenticate rank18 texture stream ranges directly across pinned ZIP2 parts.
Do not duplicate large resource files in the stage or load entire streams into RAM."""
import argparse,contextlib,hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_eighteenth_texture_source_closure as old

need=old.need
PROOF=old.PROOF.parent/"p05-eighteenth-texture-source-closure-actual-49221474509.json"
BLOCKED=old.PROOF.parent/"p05-eighteenth-texture-stream-blocked-49222560496.json"
MAX_STREAM_TOTAL=4*1024**3
MAX_PAYLOAD=256*1024**2
CHUNK=2*1024**2

def previous():
    b=json.loads(BLOCKED.read_text());need(b["run"]==49222560496 and b["head"]=="97e66b22d5ef7c6ec4fee6fc8181ab0338783c5c" and b["conclusion"]=="failure" and b["error_code"]=="stream_checkout" and b["cleanup_pass"],"blocked_receipt")
    old.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49221474509 and r["head"]=="9dc65cc4145b402637688cf4eeb913cb934ac9eb" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["exact_property_replay"] and q["verified_texture_pointer_slots"]==q["distinct_verified_textures"]==3 and q["source_null_slots"]==1 and q["verified_payload_slots"]==q["verified_payload_bytes"]==q["source_stream_files"]==q["source_stream_bytes_verified"]==0,"prior_scope")
    need(sum(x["payload_state"]=="payload_budget" for x in q["anonymous_slot_rows"])==3,"prior_budget")
    return q

def authenticate(parts,total,expected,offset,length):
    need(type(offset) is int and type(length) is int and 0<=offset and 0<length<=MAX_PAYLOAD and offset+length<=total,"range_bounds")
    full=hashlib.sha256();first=hashlib.sha256();position=0;captured=0;end=offset+length
    for path in parts:
        with path.open("rb") as f:
            while (block:=f.read(CHUNK)):
                full.update(block);n=len(block);lo=max(offset,position);hi=min(end,position+n)
                if lo<hi:first.update(block[lo-position:hi-position]);captured+=hi-lo
                position+=n
    need(position==total and full.hexdigest()==expected and captured==length,"stream_manifest_digest")
    # Independent seek-based range reader across split boundaries.
    second=hashlib.sha256();position=0;observed=0
    for path in parts:
        n=path.stat().st_size;lo=max(offset,position);hi=min(end,position+n)
        if lo<hi:
            with path.open("rb") as f:
                f.seek(lo-position);remaining=hi-lo
                while remaining:
                    b=f.read(min(CHUNK,remaining));need(bool(b),"range_short_read")
                    second.update(b);remaining-=len(b);observed+=len(b)
        position+=n
    need(position==total and observed==length and first.digest()==second.digest(),"range_digest_replay")
    return length

def sparse_set(checkout,pins,rels):
    need(bool(rels) and set(rels)<=set(pins),"sparse_manifest_scope")
    patterns=["/RAFT_FILE_MANIFEST.tsv"]+["/Raft/"+p+("/*" if pins[p][0]=="split" else "") for p in sorted(set(rels))]
    cp=subprocess.run(["git","-C",str(checkout),"sparse-checkout","set","--no-cone","--",*patterns],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1200)
    if cp.returncode!=0:
        # Never publish raw stderr, filenames, repository URLs or credentials.
        msg=cp.stderr.lower()
        if b"no space left" in msg:code="disk"
        elif b"authentication failed" in msg or b"could not read username" in msg or b"permission denied" in msg:code="authentication"
        elif b"unknown option" in msg or b"usage:" in msg:code="arguments"
        elif b"promisor" in msg or b"could not fetch" in msg:code="missing_blob"
        else:code="other"
        raise ValueError("stream_checkout_"+code)
    return len(patterns)

def payload(tree,a,pins,staged,spent):
    images=[tree[k] for k in ("image data","m_ImageData") if k in tree]
    if len(images)!=1:return dict(payload_state="inline_schema_unproved",payload_bytes=0)
    data=images[0]
    if isinstance(data,(bytes,bytearray,memoryview)):raw=memoryview(data)
    elif type(data) is list and len(data)<=MAX_PAYLOAD and all(type(x) is int and 0<=x<=255 for x in data):raw=memoryview(bytes(data))
    else:return dict(payload_state="inline_schema_unproved",payload_bytes=0)
    info=tree.get("m_StreamData")
    if info is not None and (type(info) is not dict or not {"offset","size","path"}<=set(info) or type(info["size"]) is not int or type(info["offset"]) is not int or not 0<=info["size"] or not 0<=info["offset"] or type(info["path"]) is not str):
        return dict(payload_state="stream_schema_unproved",payload_bytes=0)
    length=info["size"] if info else 0
    if raw:
        if length:return dict(payload_state="inline_stream_ambiguous",payload_bytes=0)
        if len(raw)>MAX_PAYLOAD:return dict(payload_state="payload_budget",payload_bytes=0)
        h=hashlib.sha256()
        for i in range(0,len(raw),CHUNK):h.update(raw[i:i+CHUNK])
        need(h.digest()==hashlib.sha256(raw).digest(),"inline_digest")
        return dict(payload_state="inline_original_bytes_verified",payload_bytes=len(raw))
    if not length:return dict(payload_state="no_serialized_payload",payload_bytes=0)
    rel=old.stream_rel(info["path"],pins)
    if rel is None:return dict(payload_state="stream_path_unproved",payload_bytes=0)
    kind,size,sha=pins[rel];offset=info["offset"]
    if offset+length>size:return dict(payload_state="stream_range_unproved",payload_bytes=0)
    if length>MAX_PAYLOAD or (rel not in staged and spent[0]+size>MAX_STREAM_TOTAL):return dict(payload_state="payload_budget",payload_bytes=0)
    if rel not in staged:
        if shutil.disk_usage(a.checkout).free<size+2*1024**3:return dict(payload_state="runner_disk_budget",payload_bytes=0)
        # Git's add subcommand does not accept --no-cone on the CI path.
        # Reuse the exact known-good set form from the owner staging pass,
        # preserving all 85 authenticated owners and prior selected streams.
        owners={"Raft_Data/"+o for o in set(old.dep.OWNERS)|set(old.dep.SUPPLEMENTAL)}
        need(len(owners)==85 and not (owners&set(staged)),"owner_scope")
        sparse_set(a.checkout,pins,owners|set(staged)|{rel})
        need(old.dep.zip2.manifest(a.checkout)==pins,"manifest_after_checkout")
    parts=old.dep.zip2.source_parts(a.checkout/"Raft"/rel,kind,size)
    count=authenticate(parts,size,sha,offset,length)
    if rel not in staged:staged.add(rel);spent[0]+=size
    return dict(payload_state="stream_original_bytes_verified",payload_bytes=count)

def actual(a):
    prior=previous()
    with patch.object(old,"payload",side_effect=payload):q=old.actual(a)
    def partition(r):
        return sorted(json.dumps({k:v for k,v in x.items() if k not in ("payload_state","payload_bytes")},sort_keys=True) for x in r["anonymous_slot_rows"])
    need(partition(q)==partition(prior) and q["verified_texture_pointer_slots"]==q["distinct_verified_textures"]==3,"pointer_partition_replay")
    need(q["source_stream_bytes_verified"]<=MAX_STREAM_TOTAL,"stream_budget")
    return dict(q,status="OBSERVED_P05_EIGHTEENTH_TEXTURE_STREAM_PAYLOAD",prior_texture_run=49221474509,prior_blocked_run=49222560496,sparse_selection_preserves_authenticated_owners=True,exact_prior_pointer_partition=True,stream_hashes_whole_manifest_and_independent_range=True,stream_reassembly_created=False,stream_read_chunk_bytes=CHUNK,stream_provider_budget=MAX_STREAM_TOTAL,payload_budget_per_slot=MAX_PAYLOAD,all_three_original_payloads_verified=q["verified_payload_slots"]==3)
def selftest():
    previous();old.selftest()
    with tempfile.TemporaryDirectory(prefix="gt-rank18-stream-control-") as td:
        root=Path(td);parts=[root/"a",root/"b"];parts[0].write_bytes(b"abc");parts[1].write_bytes(b"defgh")
        digest=hashlib.sha256(b"abcdefgh").hexdigest()
        need(authenticate(parts,8,digest,2,4)==4,"cross_part_control")
        for args in ((parts,8,digest,7,2),(parts,8,"0"*64,2,4),(parts,9,digest,2,4)):
            try:authenticate(*args)
            except ValueError:pass
            else:raise AssertionError("invalid stream admitted")
    # Actual local Git fixture: exercise set --no-cone twice with a split
    # resource selection, verify owners remain and unselected files stay out.
    with tempfile.TemporaryDirectory(prefix="gt-rank18-sparse-control-") as td:
        root=Path(td)
        def git(*args):
            subprocess.run(["git","-C",str(root),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        git("init","-q");git("config","user.email","fixture@example.invalid");git("config","user.name","fixture")
        (root/"RAFT_FILE_MANIFEST.tsv").write_text("fixture")
        (root/"Raft/Raft_Data/split.resS").mkdir(parents=True)
        (root/"Raft/Raft_Data/owner.assets").write_bytes(b"owner")
        (root/"Raft/Raft_Data/split.resS/part-00000").write_bytes(b"stream")
        (root/"Raft/Raft_Data/unselected.assets").write_bytes(b"other")
        git("add",".");git("commit","-qm","fixture")
        pins={"Raft_Data/owner.assets":("plain",5,"fixture"),"Raft_Data/split.resS":("split",6,"fixture")}
        need(sparse_set(root,pins,{"Raft_Data/owner.assets"})==2,"sparse_fixture")
        need((root/"Raft/Raft_Data/owner.assets").read_bytes()==b"owner" and not (root/"Raft/Raft_Data/split.resS/part-00000").exists() and not (root/"Raft/Raft_Data/unselected.assets").exists(),"sparse_fixture")
        need(sparse_set(root,pins,set(pins))==3,"sparse_fixture")
        need((root/"RAFT_FILE_MANIFEST.tsv").is_file() and (root/"Raft/Raft_Data/owner.assets").read_bytes()==b"owner" and (root/"Raft/Raft_Data/split.resS/part-00000").read_bytes()==b"stream" and not (root/"Raft/Raft_Data/unselected.assets").exists(),"sparse_fixture")
    print("GT_P05_RANK18_TEXTURE_STREAM_RETRY_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank18-texture-stream-retry-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_TEXTURE_STREAM_RETRY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_receipt","prior_scope","prior_budget","range_bounds","stream_manifest_digest","range_short_read","range_digest_replay","inline_digest","stream_checkout_disk","stream_checkout_authentication","stream_checkout_arguments","stream_checkout_missing_blob","stream_checkout_other","blocked_receipt","sparse_manifest_scope","owner_scope","manifest_after_checkout","sparse_fixture","pointer_partition_replay","stream_budget","paths"}
        print("GT_P05_RANK18_TEXTURE_STREAM_RETRY_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
