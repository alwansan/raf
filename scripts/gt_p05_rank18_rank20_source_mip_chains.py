#!/usr/bin/env python3
"""P02/P05 original rank18/rank20 BC mip extent and source decode census.

Exact previous source pointers and provider/range evidence replay; no generated
mips, source edits, full export, Unity or device claim.
"""
import argparse,contextlib,hashlib,json,shutil,struct,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import gt_p05_eighteenth_texture_stream_payload_retry as stream
from scripts import gt_p05_twentieth_texture_stream_payload as rank20
from tools.gt_top_engine_cohort_payload import mip_census as mip
need=rank20.need
BASE=rank20.BASE
EXPECTED={18:[2796216,2796216,5592432],20:[349552]}
MAX_CAPTURE=16*1024**2

def receipts():
    stream.previous();rank20.previous()
    a=rank20.receipt("p05-eighteenth-texture-stream-payload-actual-49223785047.json",49223785047,"b57acb509f7ad0e4f90da31502b9d238bc8add43")
    b=rank20.receipt("p05-twentieth-texture-stream-payload-actual-49228974871.json",49228974871,"7313ec0fc74623a4d2d8f1e713336ef034fa5448")
    c=rank20.receipt("p05-rank22-undeclared-color-inf-join-actual-49260476049.json",49260476049,"c4cd7a22d3bb3bf482f902c7f0c9350d2d97e1d8")
    need(c["all_three_material_family_census_completed"] and c["material_declared_partition"]["matched"]==12 and all(x["saved_family_counts"]["texture"]==0 for x in c["anonymous_material_observations"]),"rank22_no_saved_textures")
    for r,q in ((18,a),(20,b)):
        need(q["verified_payload_slots"]==q["verified_texture_pointer_slots"]==len(EXPECTED[r]) and q["verified_payload_bytes"]==sum(EXPECTED[r]) and q["source_stream_files"]==1 and q["source_stream_bytes_verified"]==1779131136 and not q["android_import_or_runtime_binding_verified"],"prior_payload")
        need(sorted(x["payload_bytes"] for x in q["anonymous_slot_rows"] if x["payload_bytes"])==EXPECTED[r] and all(x["texture_class"]=="Texture2D" and x["pointer_state"]=="verified_local" and x["payload_state"]=="stream_original_bytes_verified" for x in q["anonymous_slot_rows"] if x["payload_bytes"]),"prior_slot_rows")
    return {18:a,20:b}

def capture(parts,total,expected,offset,length):
    need(type(offset) is int and type(length) is int and 0<=offset and 0<length<=MAX_CAPTURE and offset+length<=total,"range_bounds")
    full=hashlib.sha256();first=bytearray();pos=0;end=offset+length
    for path in parts:
        with path.open("rb") as f:
            while (block:=f.read(stream.CHUNK)):
                full.update(block);n=len(block);lo=max(pos,offset);hi=min(end,pos+n)
                if lo<hi:first.extend(block[lo-pos:hi-pos])
                pos+=n
    need(pos==total and full.hexdigest()==expected and len(first)==length,"manifest_digest")
    second=bytearray();pos=0
    for path in parts:
        n=path.stat().st_size;lo=max(offset,pos);hi=min(end,pos+n)
        if lo<hi:
            with path.open("rb") as f:
                f.seek(lo-pos);remaining=hi-lo
                while remaining:
                    b=f.read(min(stream.CHUNK,remaining));need(bool(b),"range_short_read")
                    second.extend(b);remaining-=len(b)
        pos+=n
    need(pos==total and len(second)==length and first==second and hashlib.sha256(first).digest()==hashlib.sha256(second).digest(),"range_replay")
    return first,second

def classify(tree,first,second):
    w,h,n,fmt=(tree.get(k) for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
    need(tree.get("m_TextureDimension")==2 and tree.get("m_ImageCount")==1 and tree.get("m_MipsStripped",0) in (None,0),"texture_shape")
    rows=mip.layout(w,h,n,fmt)
    need(len(first)==len(second)==sum(x[3] for x in rows),"chain_extent")
    complete=tree.get("m_CompleteImageSize")
    complete_state="absent" if complete is None else "exact" if type(complete) is int and complete==len(first) else "different"
    cursor=0;levels=[];decoded=0;varying=0
    for i,(mw,mh,off,size) in enumerate(rows):
        # Independent BC block arithmetic from the serialized format/dimensions.
        block=8 if fmt==10 else 16
        independent=((max(1,w//(2**i))+3)//4)*((max(1,h//(2**i))+3)//4)*block
        need(off==cursor and size==independent and mw==max(1,w//(2**i)) and mh==max(1,h//(2**i)),"mip_partition")
        a=bytes(first[off:off+size]);b=bytes(second[off:off+size])
        need(len(a)==len(b)==size and hashlib.sha256(a).digest()==hashlib.sha256(b).digest(),"mip_digest")
        different=mip.decode_level(a,mw,mh,fmt)
        decoded+=1;varying+=int(different);cursor+=size
        levels.append(dict(level=i,width=mw,height=mh,bytes=size,independent_range_digest_equal=True,dds_decode_verified=True,nonconstant=bool(different)))
    need(cursor==len(first) and decoded==n,"mip_coverage")
    return dict(format=fmt,width=w,height=h,mips=n,payload_bytes=len(first),complete_image_size_state=complete_state,decoded_mips=decoded,decoded_lower_mips=decoded-1,nonconstant_mips=varying,levels=levels)

def run(a):
    prior=receipts();observations=[];old_payload=stream.payload
    need(not a.work.exists() and not a.project.exists(),"work_paths")
    a.work.mkdir();a.project.mkdir()
    for rank,fn in ((18,stream.actual),(20,rank20.actual)):
        seen=[]
        def payload(tree,args,pins,staged,spent):
            captured=[]
            def auth(parts,total,digest,offset,length):
                need(not captured and length in EXPECTED[rank],"payload_scope")
                first,second=capture(parts,total,digest,offset,length)
                captured.append(classify(tree,first,second))
                return length
            with patch.object(stream,"authenticate",side_effect=auth):
                row=old_payload(tree,args,pins,staged,spent)
            need(row["payload_state"]=="stream_original_bytes_verified" and len(captured)==1 and captured[0]["payload_bytes"]==row["payload_bytes"],"payload_scope")
            seen.extend(captured)
            return row
        sub=SimpleNamespace(checkout=a.checkout,work=a.work/str(rank),project=a.project/str(rank),out=a.out)
        with patch.object(stream,"payload",side_effect=payload):
            q=fn(sub)
        need(q==prior[rank],"exact_prior_payload_replay")
        need(sorted(x["payload_bytes"] for x in seen)==EXPECTED[rank],"rank_population")
        observations.append(dict(rank=rank,source_bound_slots=len(seen),source_null_slots=q["source_null_slots"],payload_bytes=q["verified_payload_bytes"],exact_prior_payload_replay=True,texture_observations=sorted(seen,key=lambda x:json.dumps(x,sort_keys=True))))
        # No retained second full owner stage; remove disposable private work.
        for p in (sub.work,sub.project):
            if p.exists():shutil.rmtree(p)
    textures=[x for r in observations for x in r["texture_observations"]]
    need(len(textures)==4 and sum(x["payload_bytes"] for x in textures)==11534416,"total_population")
    return dict(status="OBSERVED_P05_RANK18_RANK20_SOURCE_MIP_CHAINS",prior_runs=[49223785047,49228974871,49225136474],rank22_no_saved_textures_verified=True,rows=observations,verified_texture_slots=4,source_null_slots=1,total_payload_bytes=11534416,total_mips=sum(x["mips"] for x in textures),decoded_mips=sum(x["decoded_mips"] for x in textures),decoded_lower_mips=sum(x["decoded_lower_mips"] for x in textures),all_source_mip_extents_verified=True,all_source_mip_dds_decodes_verified=True,independent_range_mip_hashes_verified=True,source_mip_order_runtime_verified=False,export_mip_parity_verified=False,unity_import_verified=False,unity_executed=False,source_identifiers_published=False,source_payloads_published=False,original_pixels_published=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    receipts()
    for fmt in (10,12):
        w,h,n=8,4,4
        data=bytearray()
        for mw,mh,off,size in mip.layout(w,h,n,fmt):
            block=struct.pack("<HHI",0xf800,0,0)
            if fmt==12:block=bytes([127,0])+bytes(6)+block
            data.extend(block*(size//len(block)))
        tree=dict(m_Width=w,m_Height=h,m_MipCount=n,m_TextureFormat=fmt,m_TextureDimension=2,m_ImageCount=1,m_MipsStripped=0,m_CompleteImageSize=len(data))
        out=classify(tree,data,data)
        need(out["decoded_mips"]==4 and out["decoded_lower_mips"]==3 and out["complete_image_size_state"]=="exact","positive_control")
        for bad in (data[:-1],bytes([data[0]^1])+data[1:]):
            try:classify(tree,data,bad)
            except ValueError:pass
            else:raise AssertionError("invalid mip accepted")
        try:classify(dict(tree,m_MipsStripped=1),data,data)
        except ValueError:pass
        else:raise AssertionError("stripped source accepted")
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=[root/"a",root/"b"]
            raw=b"pre"+bytes(data)+b"post";p[0].write_bytes(raw[:11]);p[1].write_bytes(raw[11:])
            x,y=capture(p,len(raw),hashlib.sha256(raw).hexdigest(),3,len(data))
            need(x==y==data,"split_control")
            try:capture(p,len(raw),"0"*64,3,len(data))
            except ValueError:pass
            else:raise AssertionError("wrong provider hash admitted")
    print("GT_P05_RANK18_RANK20_SOURCE_MIP_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank18-rank20-source-mip-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=run(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_RANK20_SOURCE_MIP_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"rank22_no_saved_textures","prior_payload","prior_slot_rows","range_bounds","manifest_digest","range_short_read","range_replay","texture_shape","chain_extent","mip_partition","mip_digest","mip_coverage","work_paths","payload_scope","exact_prior_payload_replay","rank_population","total_population","paths","unsupported_source_mip_descriptor","source_mip_extent_budget","mip_decode_extent_mismatch","decoded_mip_geometry"}
        print("GT_P05_RANK18_RANK20_SOURCE_MIP_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
