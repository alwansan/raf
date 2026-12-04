"""Private source-exact BC3 array bytes and independent bounded GPU oracle.

Two phases: inventory pinned serialized owners, then checkout ONLY stream
providers discovered in typed original array records. All actual bytes,
coordinates, metadata and expected colors remain in the private directory.
Only aggregate counters may be published. No exporter/managed build needed.
"""
import argparse,contextlib,gc,hashlib,json,math,os,re,unittest
from pathlib import Path
from collections import Counter
from scripts import gt_zip2_payloads as zip2
from scripts import gt_bc3_array_layout as bc3
from scripts import gt_compare_original_bc3_to_flipbook_pixels as layout
from scripts import gt_particle108_source_pixel_parity as pixels
from tools.gt_top_resource_closure import texture_observation as obs,prestage
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
need=direct.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
MAX_BYTES=32*1024*1024
TOTAL=72702656
def sha(raw):return hashlib.sha256(raw).hexdigest()
def save(path,raw):
    with path.open("xb") as f:f.write(raw)
def jwrite(path,q):save(path,json.dumps(q,separators=(",",":")).encode("utf8"))
def source_record(tree,known):
    d=obs.array_source(tree);w,h,depth,m=(d[k] for k in ("width","height","depth","mipcount"));fmt=d["format_enum"]
    need(fmt in (100,101) and 0<w<=4096 and 0<h<=4096 and 0<depth<=52 and 0<m<=13,"source_geometry")
    size=bc3.array_payload_bytes(w,h,depth,m,fmt);need(0<size<=MAX_BYTES,"source_extent")
    raw=tree.get("m_ImageData",tree.get("image data"))
    if raw is None:raw=b""
    need(isinstance(raw,(bytes,bytearray,list,tuple)) and len(raw)<=MAX_BYTES,"source_inline_type")
    raw=bytes(raw)
    if "m_ImageData" in tree and "image data" in tree:need(bytes(tree["m_ImageData"])==bytes(tree["image data"]),"source_inline_alias")
    stream=tree.get("m_StreamData");need(type(stream) is dict,"source_stream")
    name=prestage.stream_name(stream.get("path"),stream.get("offset"),stream.get("size"))
    rel=None
    if name is None:need(len(raw)==size,"inline_extent")
    else:
        rel=prestage.exact_rel(name);rec=known.get(rel)
        need(not raw and rec is not None and stream["size"]==size and stream["offset"]+size<=rec[1],"stream_extent")
    return dict(width=w,height=h,depth=depth,mips=m,format=fmt,rawBytes=size,provider=rel,offset=stream["offset"]),raw
def prerequisites():
    x=json.loads((BASE/"original-array-material-probe-actual-47404026833.json").read_text())
    y=json.loads((BASE/"full-b46-native-linear-persistence-actual-47336551524.json").read_text())
    need(x["actual_run"]==47404026833 and x["conclusion"]=="success" and x["observed"]["all_source_property_probe_edges_passed"] is True and x["observed"]["matched_channels"]==672,"prior_binding")
    need(y["actual_run"]==47336551524 and y["conclusion"]=="success" and y["independent"]["native_persistent_asset_verified"] is True and y["source"]["source_payload_bytes"]==TOTAL,"prior_native")
def inventory(a,out):
    import UnityPy
    prerequisites()
    p=a.private.resolve();root=p/"source-owners";need(p.is_dir() and not root.exists(),"private_path")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="source_owners";q=zip2.stage(a.zip2,root,names,byte_budget=zip2.MAX_BYTES)
    need(q["files_selected"]==82 and q["original_bytes_verified"]==819595355,"source_owners")
    out["phase"]="source_array_inventory";index,materials,objects,arrays=direct.scan_owners(root,known)
    counts,edges=direct.partition(index,materials);groups,states=direct.shader_scope(index,edges)
    need(objects==1209137 and len(materials)==1556 and sum(counts.values())==10246 and arrays==9 and len(edges)==28 and len(groups)==5 and not states and len({e[0] for e in edges})==24,"source_scope")
    keys=sorted({e[2] for e in edges});need(len(keys)==9,"source_array_count")
    rows=[];providers=set()
    for owner in sorted({k[0] for k in keys}):
        env=UnityPy.load(str(root/"Raft"/("Raft_Data/"+owner)));f=env.file
        for key in (k for k in keys if k[0]==owner):
            obj=f.objects.get(key[1]);need(obj is not None and obj.type.name=="Texture2DArray","typed_source_array")
            d,raw=source_record(obj.read_typetree(check_read=False),known);i=len(rows);d["index"]=i;rows.append(d)
            if raw:
                d["inlineSha"]=sha(raw);save(p/("array-%02d.raw"%i),raw)
            if d["provider"]:providers.add(d["provider"])
        del f,env;gc.collect()
    need(len(rows)==9 and sum(x["depth"] for x in rows)==52 and sum(x["depth"]*x["mips"] for x in rows)==572 and sum(x["rawBytes"] for x in rows)==TOTAL and Counter(x["format"] for x in rows)=={100:5,101:4},"source_array_geometry")
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
    jwrite(p/"source-array-plan.json",rows)
    # Only constrained generic provider filenames from the pinned manifest,
    # not proprietary object names or any byte content, enter checkout inputs.
    need(len(providers)<=9 and all(re.fullmatch(r"Raft_Data/[A-Za-z0-9_.-]+\.(resS|resource)",x) for x in providers),"provider_checkout_scope")
    if providers:
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as f:
            f.write("has_providers=true\nsparse<<GT_PROVIDER_END\n/RAFT_FILE_MANIFEST.tsv\n")
            for rel in sorted(providers):f.write("/Raft/"+rel+"\n")
            f.write("GT_PROVIDER_END\n")
    else:
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as f:f.write("has_providers=false\n")
    out.update(status="INVENTORIED_ORIGINAL_ARRAY_GPU_SOURCE",phase="complete",source_unchanged=True,arrays=9,layers=52,extents=572,raw_bytes=TOTAL,inline_arrays=sum(not x["provider"] for x in rows),streamed_arrays=sum(bool(x["provider"]) for x in rows),provider_count=len(providers))
def coordinates(w,h):
    # Corners, center, quarter-grid and first/last block boundary. Unique
    # deterministic points; small mips are fully covered by deduplication.
    xs=sorted({0,w-1,w//2,w//4,(3*w)//4,min(3,w-1),min(4,w-1)})
    ys=sorted({0,h-1,h//2,h//4,(3*h)//4,min(3,h-1),min(4,h-1)})
    return [(x,y) for y in ys for x in xs]
def srgb(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def reference(rgba,is_srgb):
    values=[c/255 for c in rgba]
    return [srgb(c) if is_srgb and i<3 else c for i,c in enumerate(values)]
def finalize(a,out):
    prerequisites()
    p=a.private.resolve();rows=json.loads((p/"source-array-plan.json").read_text());need(len(rows)==9,"plan")
    known=zip2.manifest(a.zip2);root=p/"source-owners";need(direct.verify_staged(root,known)==819595355,"source_unchanged")
    providers=sorted({r["provider"] for r in rows if r["provider"]})
    proot=p/"source-providers";out["phase"]="source_providers"
    if providers:
        need(zip2.manifest(a.providers)==known,"provider_manifest")
        q=zip2.stage(a.providers,proot,providers,byte_budget=zip2.MAX_BYTES);need(q["files_selected"]==len(providers),"provider_count")
    out["phase"]="private_pixel_oracle";total=0;extents=0;sample_count=0;config=[]
    for i,row in enumerate(rows):
        need(row["index"]==i,"array_index");rel=row["provider"];rawpath=p/("array-%02d.raw"%i)
        if rel:
            rec=known[rel];raw=pixels.verified_range(proot/"Raft"/rel,(rec[1],rec[2]),row["offset"],row["rawBytes"]);save(rawpath,raw)
        else:
            raw=rawpath.read_bytes();need(sha(raw)==row["inlineSha"],"inline_stage_identity")
        need(len(raw)==row["rawBytes"],"raw_size")
        w,h,d,m=(row[k] for k in ("width","height","depth","mips"));cursor=0;samples=[]
        for layer in range(d):
            for mip in range(m):
                off,sz=layout.mip_range(w,h,d,m,layer,mip,"slice_major");need(off==cursor and off+sz<=len(raw),"mip_extent");cursor+=sz;extents+=1
                mw,mh=max(1,w>>mip),max(1,h>>mip)
                img=layout.dds_bc3(raw[off:off+sz],mw,mh)
                for x,y in coordinates(mw,mh):
                    rgba=img.getpixel((x,y));samples.append(dict(x=x,y=y,layer=layer,mip=mip,expected=reference(rgba,row["format"]==100),alternate=reference(rgba,row["format"]!=100)))
        need(cursor==len(raw) and 0<len(samples)<=52*13*49,"sample_scope")
        q={k:row[k] for k in ("index","width","height","depth","mips","format","rawBytes")};q.update(rawSha=sha(raw),samples=samples)
        config.append(q);total+=len(raw);sample_count+=len(samples)
    need(total==TOTAL and extents==572 and 572<=sample_count<=572*49,"full_scope")
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    for rel in providers:need(zip2.fingerprint(proot/"Raft"/rel)==(known[rel][1],known[rel][2]),"provider_rehash")
    jwrite(p/"array-gpu-plan.json",dict(schema=1,arrays=config))
    out.update(status="STAGED_ORIGINAL_ARRAY_GPU_SOURCE",phase="complete",arrays=9,layers=52,extents=572,raw_bytes=TOTAL,samples=sample_count,providers=len(providers),source_unchanged=True)
class Controls(unittest.TestCase):
    def test_small(self):self.assertEqual(coordinates(1,1),[(0,0)])
    def test_bounds(self):
        for w,h in ((2,3),(16,4),(1024,1024)):
            p=coordinates(w,h);self.assertTrue(len(p)==len(set(p))<=49 and all(0<=x<w and 0<=y<h for x,y in p))
    def test_gamma(self):
        a=reference((128,64,255,32),True);b=reference((128,64,255,32),False);self.assertAlmostEqual(a[0],.2158605,places=6);self.assertEqual(a[3],b[3]);self.assertEqual(a[2],b[2])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("inventory","finalize"))
    for k in ("zip2","private","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--providers",type=Path);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_GPU_SOURCE",phase="start",original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/("source-"+a.mode+".log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            (inventory if a.mode=="inventory" else finalize)(a,out)
    except Exception:out["rejection"]="private_source_contract"
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print("GT_ORIGINAL_ARRAY_GPU_SOURCE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
