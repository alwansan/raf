"""Independent aggregate verification of authored Android layer attachment.
Bounded tar parsing only; no extraction or external asset data.
"""
import argparse,hashlib,io,json,re,subprocess,tarfile,tempfile,unittest
from pathlib import Path
MAX_TAR=32*1024*1024
MARKERS=("a0","b0","a1")
def need(ok):
    if not ok:raise ValueError("android_layer_contract")
def digest(b):return hashlib.sha256(b).hexdigest()
def read_tar(path):
    need(path.is_file() and 0<path.stat().st_size<MAX_TAR)
    result={};total=0
    with tarfile.open(path,mode="r:") as t:
        for m in t:
            name=m.name.removeprefix("./")
            if m.isdir() and name in (".",""):continue
            need(m.isfile() and not m.islnk() and not m.issym() and name not in result and re.fullmatch(r"receipt\.json|capture-error|(?:a0|b0|a1)-[0-9]{1,3}\.(?:json|vert\.spv|frag\.spv)",name) is not None and 0<m.size<=2*1024*1024)
            total+=m.size;need(total<MAX_TAR and len(result)<128)
            f=t.extractfile(m);need(f is not None);b=f.read(m.size+1);need(len(b)==m.size);result[name]=b
    return result
def receipt(files,run):
    r=json.loads(files["receipt.json"]);need(r["run_id"]==run and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe" and r["android_player"] and r["linear"])
    rows=r["rows"];need([x["marker"] for x in rows]==list(MARKERS) and all(0<x["covered"]<=1024 and x["correct"]==x["covered"] and x["unexpected"]==0 and re.fullmatch(r"[0-9a-f]{64}",x["sha256"]) for x in rows))
    need(len({x["covered"] for x in rows})==1 and rows[0]["sha256"]==rows[2]["sha256"]!=rows[1]["sha256"])
    return rows
def observe(files,validate):
    need("capture-error" not in files)
    rows=[];expected={"receipt.json"};all_draws=0
    for name,b in sorted(files.items()):
        if name=="receipt.json" or not name.endswith(".json"):continue
        r=json.loads(b);stem=name[:-5];marker=stem.split("-")[0]
        need(r["schema"]==1 and r["marker"]==marker and marker in MARKERS and type(r["count"]) is int and type(r["instances"]) is int)
        expected.add(name);all_draws+=1
        # Never identify a pipeline from its color alone.
        for ext in ("vert.spv","frag.spv"):
            if stem+"."+ext in files:expected.add(stem+"."+ext)
        if r["kind"]!="draw_indexed" or r["count"]!=3 or r["instances"]!=1:continue
        need(r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v,f=files[stem+".vert.spv"],files[stem+".frag.spv"]
        validate(v,0);validate(f,4)
        rows.append((marker,digest(v),digest(f)))
    need(set(files)==expected and 3<=all_draws<=40 and len(rows)==3 and set(x[0] for x in rows)==set(MARKERS))
    ordered=[next(x for x in rows if x[0]==m) for m in MARKERS]
    need(ordered[0][1:]==ordered[2][1:] and ordered[0][2]!=ordered[1][2])
    return dict(all_observed_draws=all_draws,matched_canary_draws=3,vertex_modules_equal_all=len({x[1] for x in ordered})==1,fragment_module_a_rollback_exact=True,fragment_module_b_distinct=True,unique_fragment_modules=2,unique_vertex_modules=len({x[1] for x in ordered}))
def validate(b,model):
    from struct import unpack_from
    need(len(b)>=20 and len(b)%4==0 and unpack_from("<I",b)[0]==0x07230203)
    # OpEntryPoint execution models are checked independently of layer entry strings.
    i=5;models=set();n=len(b)//4
    while i<n:
        w=unpack_from("<I",b,i*4)[0];wc=w>>16;op=w&65535;need(wc>0 and i+wc<=n)
        if op==15:need(wc>=4);models.add(unpack_from("<I",b,(i+1)*4)[0])
        i+=wc
    need(models=={model})
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"stage.spv";p.write_bytes(b);r=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(p)],capture_output=True,timeout=15);need(r.returncode==0)
def verify(baseline,observed,run):
    a=receipt(baseline,run);b=receipt(observed,run);need(set(baseline)=={"receipt.json"} and a==b)
    return dict(status="OBSERVED_ANDROID_LAYER_CANARY",run_id=run,baseline_observed_pixels=sum(x["covered"] for x in a),layer_baseline_frames_exact=True,authored_a_b_a_exact=True,**observe(observed,validate),original_assets_loaded=False,original_engine_routes_verified=False,game_runtime=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_unique(self):
        f={"receipt.json":b"{}"}
        for i,m in enumerate(MARKERS):
            k=m+"-"+str(i);f[k+".json"]=json.dumps(dict(schema=1,marker=m,count=3,instances=1,kind="draw_indexed",complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main")).encode();f[k+".vert.spv"]=b"v";f[k+".frag.spv"]=b"b" if m=="b0" else b"a"
        q=observe(f,lambda *_:None);self.assertEqual(q["matched_canary_draws"],3)
        f["a1-2.frag.spv"]=b"x"
        with self.assertRaises(ValueError):observe(f,lambda *_:None)
    def test_capture_error(self):
        with self.assertRaises(ValueError):observe({"capture-error":b"failed"},lambda *_:None)
    def test_tar_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.tar"
            with tarfile.open(p,"w") as t:
                x=tarfile.TarInfo("../bad");x.size=1;t.addfile(x,io.BytesIO(b"x"))
            with self.assertRaises(ValueError):read_tar(p)
def main():
    p=argparse.ArgumentParser();p.add_argument("--baseline",type=Path,required=True);p.add_argument("--observed",type=Path,required=True);p.add_argument("--run-id",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",original_assets_loaded=False,game_runtime=False,XAPK=False)
    try:
        first=read_tar(a.baseline);second=read_tar(a.observed);o.update(baseline_file_count=len(first),observed_file_count=len(second),baseline_receipt_present="receipt.json" in first,observed_receipt_present="receipt.json" in second,capture_error_present="capture-error" in second)
        o.update(verify(first,second,a.run_id))
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="android_layer_contract" if str(e)=="android_layer_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ANDROID_LAYER_CANARY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ANDROID_LAYER_CANARY" else 2
if __name__=="__main__":raise SystemExit(main())
