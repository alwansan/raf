"""Private exact original-derived BC6H and lossless decoded RGBAHalf candidates.

Modern authored calibration establishes face-major and unsigned format
mapping in Unity 2021.3 only. Original face order, dimension semantics,
shader HDR decode and device support are not established. Preserve raw
compressed bytes and compute half-float channels without quantization.
"""
import argparse,contextlib,hashlib,json,math,re,struct,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_original_bc6h_census as bc
from tools.white_mesh_batch import wm01_cubemap_layout as layout
from tools.gt_top_engine_mip_import.audit import source_sampler
prior=bc.prior
ROOT=Path("wm01-cubemap-native-private")
W=128;N=8
need=bc.need
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text())
def history():
    original=layout.history()
    r=load(Path("clients/WHITE_MESH/actual-47605124011.json"));q=r["observation"]
    need(r["run_id"]==47605124011 and r["job_id"]==145942484817 and r["head_sha"]=="b53f920264be655b7b885dc0d25aa38143b08562" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_AUTHORED_BC6H_CUBEMAP_LAYOUT" and q["editor_format_unsigned"] is q["editor_linear_format"] is q["asset_bundle_face_mip_order_equal"] is True)
    for k in ("asset","bundle"):
        a=q[k];need(a["authored_face_mip_slices_exact"]==48 and a["serialized_order"]=="face_major" and a["raw_format"]==24 and a["raw_color_space"]==0 and a["raw_dimension"]==4)
    need(original["source_descriptor"]["texture_dimension_raw"]==2 and q["original_metadata_compatible"]==dict(color_space=True,dimension=False,format=True))
    return original
def decode_level(raw,w,decoder):
    need(type(w) is int and 0<w<=W and len(raw)==((w+3)//4)**2*16)
    blocks=(w+3)//4;out=bytearray(w*w*8);n=0
    for by in range(blocks):
        for bx in range(blocks):
            start=(by*blocks+bx)*16;b=raw[start:start+16]
            need(bc.mode(b) in bc.MODES)
            values,exact=decoder(b,False);need(exact and len(values)==48)
            for y in range(4):
                for x in range(4):
                    px,py=bx*4+x,by*4+y
                    if px>=w or py>=w:continue
                    rgb=values[(y*4+x)*3:(y*4+x)*3+3]
                    need(all(math.isfinite(v) and v>=0 for v in rgb))
                    p=struct.pack("<4e",*rgb,1.)
                    need(struct.unpack("<4e",p)==(*rgb,1.))
                    off=(py*w+px)*8;out[off:off+8]=p;n+=1
    need(n==w*w);return bytes(out)
def candidate(raw,decoder):
    sizes=bc.extent(W,N);need(len(raw)==6*sum(sizes)==131232)
    items=[];off=0
    for f in range(6):
        for m,n in enumerate(sizes):
            block=raw[off:off+n];off+=n;w=max(1,W>>m);half=decode_level(block,w,decoder)
            items.append((f,m,block,half))
    need(off==len(raw) and len(items)==48)
    return items
def stage(a,o):
    h=history();need(ROOT.is_dir() and not (ROOT/"input.json").exists() and re.fullmatch(r"[0-9]+-[0-9]+",a.run_id))
    rawbox=[];samplerbox=[];decoder=bc.Decoder(a.decoder)
    olddesc=prior.descriptor;oldobserve=prior.observe_payload
    def desc(d):
        try:sampler=source_sampler(d)
        except Exception:sampler=None
        samplerbox.append(sampler);return olddesc(d)
    def observe(public,raw,levels):
        rawbox.append(raw);return oldobserve(public,raw,levels)
    # Reproduce the already accepted block census, capturing the same bytes
    # only in the runner's private memory.
    prior.descriptor=desc;prior.observe_payload=observe
    proof={}
    try:bc.run(a,proof)
    finally:prior.descriptor=olddesc;prior.observe_payload=oldobserve
    need(proof["status"]=="OBSERVED_ORIGINAL_BC6H_BLOCK_CENSUS" and proof["bc6h"]==h["bc6h"] and proof["source_descriptor"]==h["source_descriptor"] and proof["provider_authenticated_and_rehashed"] is True)
    need(len(rawbox)==len(samplerbox)==1)
    rows=candidate(rawbox[0],decoder.decode)
    manifest=dict(run_id=a.run_id,sampler_observed=samplerbox[0] is not None,sampler=samplerbox[0],items=[])
    for kind,fmt,pos in (("bc6h",24,2),("rgba_half",17,3)):
        data=b"".join(row[pos] for row in rows)
        slices=[len(row[pos]) for row in rows];name="wm01_cube_"+kind
        need(len(data)==sum(slices) and len(slices)==48 and len(data)<=2*1024**2)
        (ROOT/(name+".raw")).write_bytes(data)
        manifest["items"].append(dict(label=name,format=fmt,file=name+".raw",bytes=len(data),sha256=sha(data),slices=slices))
    (ROOT/"input.json").write_text(json.dumps(manifest,sort_keys=True)+"\n")
    o.update(status="PREPARED_PRIVATE_CUBEMAP_CANDIDATES",phase="complete",source_owners_rehashed=True,provider_rehashed=True,exact_historical_bc6h_census=True,
        candidate_faces=6,candidate_mips=8,bc6h_bytes=manifest["items"][0]["bytes"],rgba_half_bytes=manifest["items"][1]["bytes"],
        decoded_rgb_half_exact=True,alpha_one_authored=True,original_sampler_observed=manifest["sampler_observed"],face_major_candidate=True,unsigned_candidate=True)

def read_payload(x,d,n):
    raw=d.get("image data",d.get("m_ImageData"));sd=d.get("m_StreamData",{})
    if type(sd) is dict and type(sd.get("size")) is int and sd["size"]>0:
        need((raw is None or len(raw)==0) and sd["size"]==n and type(sd["offset"]) is int and sd["offset"]>=0)
        from UnityPy.helpers.ResourceReader import get_resource_data
        return bytes(get_resource_data(sd["path"],x.assets_file,sd["offset"],sd["size"]))
    need(isinstance(raw,(list,bytes,bytearray)));return bytes(raw)
def inspect(path,item,sampler):
    import UnityPy
    need(path.is_file() and 0<path.stat().st_size<=8*1024**2)
    objects=list(UnityPy.load(str(path)).objects);need(0<len(objects)<=16)
    cubes=[x for x in objects if x.type.name=="Cubemap"]
    names={x.read_typetree(check_read=False)["m_Name"]:x for x in cubes}
    need(set(names)=={r["label"] for r in item} and len(cubes)==len(item))
    results=[]
    for row in item:
        x=names[row["label"]];d=x.read_typetree(check_read=False)
        need([d[k] for k in ("m_Width","m_Height","m_MipCount","m_ImageCount","m_TextureFormat","m_ColorSpace","m_TextureDimension")]==[W,W,N,6,row["format"],0,4])
        raw=read_payload(x,d,row["bytes"]);expected=(ROOT/row["file"]).read_bytes()
        need(len(raw)==len(expected)==row["bytes"] and sha(expected)==row["sha256"])
        off=0;matches=0
        for n in row["slices"]:
            matches+=raw[off:off+n]==expected[off:off+n];off+=n
        need(off==len(raw) and matches==48 and raw==expected)
        if sampler is not None:need(source_sampler(d)==sampler)
        results.append(dict(format=row["format"],payload_bytes=len(raw),face_mip_slices_exact=matches,source_sampler_exact=sampler is not None))
    return results

def verify(a,o):
    history();p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    need(r["run_id"]==p["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    need(r["unity_version"]=="2021.3.45f2" and r["android_target"] is r["private_guard"] is True)
    o["editor_phase"]=r["phase"] if r["phase"] in ("entry","create","persist","bundle","cleanup","complete") else "unknown"
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text().strip())==0 and r["native_assets_removed"] is True)
    items=p["items"];need(len(items)==len(r["items"])==2 and [x["format"] for x in items]==[24,17])
    for x,y in zip(items,r["items"],strict=True):
        need(x["label"]==y["label"] and y["initial_slices"]==y["reloaded_slices"]==48 and y["sampler_exact"] is True)
    sampler=p["sampler"] if p["sampler_observed"] else None
    o["phase"]="native_assets"
    o["assets"]=[inspect(ROOT/(x["label"]+".asset"),[x],sampler)[0] for x in items]
    o["phase"]="android_bundle"
    path=ROOT/"bundle"/"wm01-cube-candidates";need(path.stat().st_size==r["bundle_bytes"])
    o["bundle"]=inspect(path,items,sampler)
    o.update(status="OBSERVED_PRIVATE_ORIGINAL_DERIVED_CUBEMAP_CANDIDATES",phase="complete",native_asset_face_mip_slices_exact=96,android_bundle_face_mip_slices_exact=96,
        candidate_face_major=True,candidate_unsigned=True,original_sampler_observed=p["sampler_observed"],
        candidate_raw_compressed_bytes_exact=True,decoded_rgba_half_bytes_exact=True,actual_android_target_bundle=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","decoder","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,original_face_order_verified=False,
        original_signedness_verified=False,original_dimension_semantics_verified=False,original_shader_hdr_decode_verified=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_CUBEMAP_NATIVE_CANDIDATES "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_crop_and_half(self):
        def d(b,signed):
            self.assertFalse(signed);return tuple(float(i%4) for i in range(48)),True
        raw=decode_level(bytes(16),2,d);self.assertEqual(len(raw),32)
        self.assertEqual(struct.unpack("<4e",raw[:8]),(0.,1.,2.,1.))
        self.assertEqual(struct.unpack("<4e",raw[8:16]),(3.,0.,1.,1.))
        self.assertEqual(struct.unpack("<4e",raw[16:24]),(0.,1.,2.,1.))
        with self.assertRaises(ValueError):decode_level(bytes([19])+bytes(15),1,d)
    def test_extent(self):
        def d(b,signed):return (.5,)*48,True
        rows=candidate(bytes(131232),d);self.assertEqual(len(rows),48)
        self.assertEqual(sum(len(r[2]) for r in rows),131232)
        self.assertEqual(sum(len(r[3]) for r in rows),6*sum(max(1,128>>m)**2*8 for m in range(8)))
        with self.assertRaises(ValueError):candidate(bytes(131231),d)
if __name__=="__main__":raise SystemExit(main())
