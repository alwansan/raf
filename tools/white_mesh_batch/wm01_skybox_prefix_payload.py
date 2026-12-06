"""Authenticate original stream bytes for the five corroborated prefix candidates.

The full script layout is still unproved. Resolve the exact same two-reader
prefix on both instances and same typed object identities, then acquire each
stream provider sequentially from pinned ZIP2. No source images, property
names, payload hashes, provider names or raw buffers are published.
"""
import argparse,contextlib,json,struct,tempfile,unittest
from collections import Counter,defaultdict
from io import BytesIO
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_script_pointer_prefix as prefix
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_top_engine_mip_import.audit import source_sampler
from tools.gt_top_resource_closure.prestage import stream_name
from scripts import gt_zip2_payloads as zip2

need=prefix.need
BLOCK={10:8,12:16,25:16}
MAX_TOTAL=64*1024**2

def history():
    prefix.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47634315545.json").read_text());q=r["observation"]
    need(r["run_id"]==47634315545 and r["job_id"]==146033801050 and r["head_sha"]=="ee9c65f6d35237c4367f1b870f93d6c7d2453288" and r["conclusion"]=="success")
    need(q["full_script_layout_verified"] is False and q["prefix_only_diagnostic"] is True)
    need(q["prefix_asset_metadata"]["distinct_prefix_candidate_assets"]==5 and q["prefix_asset_metadata"]["states"]=={"strict_metadata_read":5})
    for x in q["script_layout"]["instances"]:
        p=x["prefix"];need(p["prefix_children"]==13 and p["prefix_bytes"]==140 and p["both_prefix_raw_roundtrips_exact"] is p["header_exact"] is p["target_pointer_values_agree"] is True)
    for dim,n in (("texture2D",3),("textureCube",2)):
        need(q["prefix_candidate_groups"][dim]["counts"]["inputs_with_two_agreeing_typed_prefix_candidates"]==n)
    return q

def agreed(candidates):
    need(len(candidates)==5)
    keys={}
    for prop,rows in candidates.items():
        need(len(rows)==2 and rows[0][0]==rows[1][0] and rows[0][0] in ("typed_Texture2D","typed_Cubemap") and rows[0][1] is not None and rows[0][1]==rows[1][1])
        keys[prop]=(rows[0][0].removeprefix("typed_"),rows[0][1])
    need(len({k for _,k in keys.values()})==5 and Counter(t for t,_ in keys.values())=={"Texture2D":3,"Cubemap":2})
    return keys

def levels(w,h,n,fmt):
    need(all(type(v) is int for v in (w,h,n,fmt)) and 0<w<=4096 and 0<h<=4096 and 0<n<=max(w,h).bit_length() and fmt in BLOCK)
    out=[]
    for i in range(n):
        x,y=max(1,w>>i),max(1,h>>i)
        out.append((x,y,((x+3)//4)*((y+3)//4)*BLOCK[fmt]))
    return out

def descriptor(t,kind):
    w,h,n,fmt=(t[k] for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
    rows=levels(w,h,n,fmt);faces=6 if kind=="Cubemap" else 1
    need(kind in ("Texture2D","Cubemap") and (faces==1 or w==h))
    need(t["m_ImageCount"]==faces)
    sd=t["m_StreamData"];off,size=sd["offset"],sd["size"];name=stream_name(sd["path"],off,size)
    need(name and 0<size<=MAX_TOTAL)
    raw=t.get("image data",t.get("m_ImageData",b""))
    need(raw is None or len(raw)==0)
    face_bytes=sum(r[2] for r in rows);complete=t["m_CompleteImageSize"]
    need(size==faces*face_bytes and complete in (size,face_bytes))
    cs=t.get("m_ColorSpace");need(type(cs) is int and cs in (0,1))
    sampler=None
    try:sampler=source_sampler(t)
    except Exception:pass
    return dict(kind=kind,fmt=fmt,width=w,height=h,mips=n,faces=faces,levels=rows,raw_dimension=t.get("m_TextureDimension"),color_space=cs,sampler=sampler,
        complete_image_size_relation="total" if complete==size else "one_face",name=name,offset=off,size=size)

def decode_rgba(raw,w,h,fmt):
    from PIL import Image
    need(len(raw)==levels(w,h,1,fmt)[0][2])
    fourcc={10:b"DXT1",12:b"DXT5",25:b"DX10"}[fmt]
    header=(b"DDS "+struct.pack("<7I",124,0x00081007,h,w,len(raw),0,1)+bytes(44)
        +struct.pack("<8I",32,4,int.from_bytes(fourcc,"little"),0,0,0,0,0)+struct.pack("<5I",0x1000,0,0,0,0))
    need(len(header)==128)
    # DXGI BC7_UNORM for byte-level decoder; no source sRGB conversion implied.
    if fmt==25:header+=struct.pack("<5I",98,3,0,1,0)
    with Image.open(BytesIO(header+raw)) as im:
        rgba=im.convert("RGBA");need(rgba.size==(w,h));return rgba.tobytes(),rgba.getextrema()

def observe(raw,item):
    need(type(raw) is bytes and len(raw)==item["size"])
    off=0;varying=0;nonblack=0;nonopaque=0;decoded=0;invalid_bc7=0
    # Face-major candidate only: historical authored Unity calibration does
    # not establish source face order/orientation. Preserve all raw bytes.
    for face in range(item["faces"]):
        for w,h,n in item["levels"]:
            block=raw[off:off+n];off+=n
            if item["fmt"]==25:invalid_bc7+=sum(block[i]==0 for i in range(0,len(block),16))
            rgba,extrema=decode_rgba(block,w,h,item["fmt"]);need(len(rgba)==w*h*4)
            varying+=any(lo!=hi for lo,hi in extrema);nonblack+=any(hi>0 for lo,hi in extrema[:3]);nonopaque+=extrema[3][0]<255;decoded+=1
    need(off==len(raw))
    return dict(kind=item["kind"],format=item["fmt"],width=item["width"],height=item["height"],mips=item["mips"],faces=item["faces"],
        bytes=len(raw),decoded_candidate_slices=decoded,nonconstant_slices=varying,nonblack_slices=nonblack,nonopaque_slices=nonopaque,
        bc7_reserved_mode_blocks=invalid_bc7,source_sampler_admitted=item["sampler"] is not None,color_space_raw=item["color_space"],dimension_raw=item["raw_dimension"],
        complete_image_size_relation=item["complete_image_size_relation"],source_face_order_verified=False,source_sampling_verified=False)

def capture(a,ctx,candidates,o):
    g,chosen,chains,owner,owners,file=ctx
    keys=agreed(candidates);records=zip2.manifest(a.manifest.parent);items={};requests=defaultdict(list)
    o["payload_phase"]="strict_descriptors"
    for i,(prop,(kind,(n,pid))) in enumerate(sorted(keys.items())):
        need(n in owners)
        obj=file(n).objects.get(pid);need(obj is not None and obj.type.name==kind)
        item=descriptor(obj.read_typetree(check_read=True),kind)
        name,off,size=item["name"],item["offset"],item["size"]
        rec=records.get("Raft_Data/"+name);need(rec is not None and off+size<=rec[1])
        requests[name].append((i,off,size));items[i]=item
    need(len(items)==5 and 1<=len(requests)<=5 and sum(x["size"] for x in items.values())<=MAX_TOTAL)
    need(Counter(str(x["fmt"]) for x in items.values())=={"10":2,"12":2,"25":1})
    o["stream_payload"]={"descriptors_admitted":5,"providers_planned":len(requests),"provider_bytes_planned":sum(records["Raft_Data/"+n][1] for n in requests),
        "candidate_bytes_planned":sum(x["size"] for x in items.values()),"providers_authenticated":0,"provider_bytes_authenticated":0,"assets_completed":0,"rows":[]}
    q=o["stream_payload"]
    for name,req in sorted(requests.items()):
        o["payload_phase"]="authenticate_provider"
        with tempfile.TemporaryDirectory(prefix="wm01-skybox-stream-",dir=a.out.parent) as td:
            p=Path(td);progress={};root=direct.acquire_streams(a,p,records,{name},progress)
            pin=tuple(records["Raft_Data/"+name][1:])
            need(progress["stream_providers_authenticated"]==1 and progress["stream_provider_bytes_authenticated"]==pin[0])
            o["payload_phase"]="capture_and_decode"
            data=mip.capture(root/name,pin,req)
            for i,_,size in req:
                raw=bytes(data.pop(i));need(len(raw)==size)
                q["rows"].append(observe(raw,items[i]));del raw
            need(not data and zip2.fingerprint(root/name)==pin)
            q["providers_authenticated"]+=1;q["provider_bytes_authenticated"]+=pin[0];q["assets_completed"]=len(q["rows"])
    need(q["providers_authenticated"]==q["providers_planned"] and q["provider_bytes_authenticated"]==q["provider_bytes_planned"] and q["assets_completed"]==5)
    q["rows"].sort(key=lambda x:(x["kind"],x["format"],x["width"],x["mips"]))
    q["candidate_bytes_authenticated"]=sum(x["bytes"] for x in q["rows"])
    q["decoded_candidate_slices"]=sum(x["decoded_candidate_slices"] for x in q["rows"])
    q["all_candidate_ranges_authenticated"]=True
    o["payload_phase"]="complete"

def run(a,o):
    old=history();original=prefix.metadata
    def hook(ctx,candidates):
        q=original(ctx,candidates);need(q==old["prefix_asset_metadata"])
        capture(a,ctx,candidates,o)
        return q
    prefix.metadata=hook
    try:prefix.run(a,o)
    finally:prefix.metadata=original
    need(o["status"]=="OBSERVED_SKYBOX_SCRIPT_POINTER_PREFIX" and o["prefix_candidate_groups"]==old["prefix_candidate_groups"] and o["payload_phase"]=="complete")
    o.update(status="OBSERVED_SKYBOX_PREFIX_CANDIDATE_PAYLOADS",prefix_candidate_payloads_authenticated=True,
        original_texture_ownership_verified=False,original_texture_payload_verified=False,full_script_layout_verified=False,source_face_order_verified=False,
        runtime_sample_verified=False)
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","out","exe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",phase="failed_private_contract",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_PREFIX_PAYLOAD "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_PREFIX_CANDIDATE_PAYLOADS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_block_extents(self):
        self.assertEqual(levels(4,4,3,10),[(4,4,8),(2,2,8),(1,1,8)])
        self.assertEqual(levels(4,4,3,25),[(4,4,16),(2,2,16),(1,1,16)])
    def test_authored_decoder_routes(self):
        for fmt,raw in ((10,bytes(8)),(12,bytes(16)),(25,b"\x40"+bytes(15))):
            rgba,e=decode_rgba(raw,4,4,fmt);self.assertEqual(len(rgba),64)
            self.assertTrue(all(lo==hi for lo,hi in e))
    def test_disagreement_stops(self):
        c={str(i):[(("typed_Texture2D" if i<3 else "typed_Cubemap"),("a",i),False)]*2 for i in range(5)}
        self.assertEqual(len(agreed(c)),5)
        c["0"][1]=("typed_Texture2D",("b",0),False)
        with self.assertRaises(ValueError):agreed(c)
if __name__=="__main__":raise SystemExit(main())
