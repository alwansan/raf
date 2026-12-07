"""Admit native ASTC4x4/6x6 Android bundle serialization for original normals.

Reproduce only the two packed CPU candidates using the already calibrated
encoder and exact per-mip metrics; preserve compressed bytes through a
native Texture2D save/reload and independent Android bundle parser.
No runtime GPU support, sample parity, game repair or production admission.
"""
import argparse,contextlib,json,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_normal_mip as cpu
from tools.white_mesh_batch import wm01_native_normal_chain as native
from tools.white_mesh_batch import wm01_normal_product_metrics as product

need=cpu.need;sha=native.sha;load=native.load
ROOT=Path("wm01-normal-astc-private")
FORMATS={4:48,6:50}

def history():
    prior=cpu.history()
    r=load(Path("clients/WHITE_MESH/actual-47941863214.json"));q=r["observation"]
    need(r["run_id"]==47941863214 and r["job_id"]==147057160231 and r["head_sha"]=="0e4ced51cbfe53b9e405c2ef9986b2b7a66fd1af" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_CPU_ASTC_NORMAL_MIP_CANDIDATES" and q["source_textures"]==4 and q["source_mips"]==41 and q["codec_version"]==cpu.VERSION and q["codec_preset"]=="medium" and q["linear_ldr"] is True)
    rows=[x for x in q["candidates"] if x["mode"]=="packed"]
    need([(x["block"],x["bytes"],x["metrics"]["product_green_max_gt_32_over_255"]) for x in rows]==[(4,3233216,3),(6,1451104,1501)])
    need(len(q["cases"])==4 and q["historical_etc_metrics"]==prior["source_packed_vs_android_etc_total"])
    return q

def extent(w,h,b):
    need(type(w) is type(h) is int and 0<w<=4096 and 0<h<=4096 and b in FORMATS)
    return ((w+b-1)//b)*((h+b-1)//b)*16

def capture_chain(data,w,h,n,b,exe,work):
    # Reuse the previously tested encoder/decoder function unmodified.
    # Intercept only its strict ASTC file parser to retain the validated blocks.
    original=cpu.parse_astc;blocks=[]
    def capture(raw,mw,mh,block):
        need(block==b)
        result=original(raw,mw,mh,block);need(len(result)==extent(mw,mh,b))
        blocks.append(result);return result
    cpu.parse_astc=capture
    try:q=cpu.compare_chain(data,data,w,h,n,b,exe,work)
    finally:cpu.parse_astc=original
    need(len(blocks)==n and [len(x) for x in blocks]==[x["bytes"] for x in q["rows"]])
    raw=b"".join(blocks);need(len(raw)==q["bytes"])
    return raw,q

def stage(a,o):
    old=history();need(not ROOT.exists() and a.exe.is_absolute() and a.exe.is_file())
    need(subprocess.check_output(["dpkg-query","-W","-f=${Version}","astcenc"],text=True).strip()==cpu.VERSION)
    s=load(a.stage)
    need(s["status"]=="PREPARED_FIRST_COHORT_NATIVE_NORMAL_CHAIN" and s["source_owners_rehashed"] is True and s["new_sample_input_rehashed"] is True and s["historical_first_cohort_selection_reproduced"] is True)
    packet=load(native.ROOT/"input.json");need(len(packet["items"])==8 and packet["run_id"]==a.run_id)
    ROOT.mkdir(mode=0o700);items=[];rows=[]
    with tempfile.TemporaryDirectory(prefix="wm01-astc-bundle-",dir=a.out.parent) as d:
        work=Path(d);o["calibration"]=cpu.calibration(str(a.exe),work)
        need(o["calibration"]==old["calibration"])
        for i,(w,h,n) in enumerate(cpu.SHAPES):
            o["phase"]="case_"+str(i)
            x,packed=cpu.private_chain(packet,i,"packed",native.ROOT,a.run_id)
            for b in cpu.BLOCKS:
                expected=[v for v in old["cases"][i]["encoded"] if v["mode"]=="packed" and v["block"]==b];need(len(expected)==1)
                raw,q=capture_chain(packed,w,h,n,b,str(a.exe),work)
                need(dict(mode="packed",block=b,**q)==expected[0])
                label=f"wm01_astc_{i}_{b}";file=label+".astcbin"
                (ROOT/file).write_bytes(raw)
                sizes=[extent(max(1,w>>j),max(1,h>>j),b) for j in range(n)]
                need(sum(sizes)==len(raw))
                items.append(dict(case_index=i,block=b,format=FORMATS[b],label=label,file=file,width=w,height=h,mips=n,bytes=len(raw),sha256=sha(raw),level_bytes=sizes,sampler=x["sampler"]))
                rows.append(dict(case_index=i,block=b,mips=n,bytes=len(raw),historical_cpu_metrics_exact=True))
            need(cpu.private_chain(packet,i,"packed",native.ROOT,a.run_id)[1]==packed)
    need(len(items)==8 and sum(x["mips"] for x in items)==82 and sum(x["bytes"] for x in items)==4684320)
    (ROOT/"input.json").write_text(json.dumps(dict(run_id=a.run_id,items=items),sort_keys=True)+"\n")
    o.update(status="PREPARED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE",phase="complete",rows=rows,textures=8,mips=82,compressed_bytes=4684320,source_stage_replayed=True,historical_cpu_metrics_exact=True)

def verify(a,o):
    history()
    stage=load(a.stage);need(stage["status"]=="PREPARED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE" and stage["historical_cpu_metrics_exact"] is True)
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    o.update(editor_status=r["status"],editor_phase=r["phase"],editor_rows=len(r["items"]),editor_failure_category=r.get("failure_category",""))
    need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["android_target"] is r["private_guard"] is r["native_assets_removed"] is r["bundle_built"] is True)
    need(int((ROOT/"editor-exit-code").read_text().strip())==0 and len(p["items"])==len(r["items"])==8)
    for x,y in zip(p["items"],r["items"],strict=True):
        need(x["label"]==y["label"] and y["persistent_exact"] is y["geometry_exact"] is y["sampler_exact"] is y["raw_exact"] is True)
    o["phase"]="independent_android_bundle"
    import UnityPy
    bundle=ROOT/"bundle"/"wm01-astc-controls";raw=bundle.read_bytes()
    need(0<len(raw)==r["bundle_bytes"]<=128*1024**2 and sha(raw)==r["bundle_sha256"])
    objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=64)
    tex=[x for x in objects if x.type.name=="Texture2D"];need(len(tex)==8)
    named={x.read_typetree()["m_Name"]:x for x in tex};need(set(named)=={x["label"] for x in p["items"]})
    resolver=native.bundles.Resolver(objects);addresses=set()
    for owner in (x for x in objects if x.type.name=="AssetBundle"):
        for entry in owner.read_typetree()["m_Container"]:
            k,v=entry if isinstance(entry,(list,tuple)) else (entry["first"],entry["second"])
            label=Path(k).stem.lower();need(label in named and label not in addresses)
            target=resolver.ptr(owner,v["asset"],"Texture2D");need(native.bundles.objkey(target)==native.bundles.objkey(named[label]));addresses.add(label)
    need(addresses==set(named))
    rows=[]
    for x in p["items"]:
        need(x["format"]==FORMATS[x["block"]] and x["file"]==x["label"]+".astcbin")
        expected=(ROOT/x["file"]).read_bytes();need(len(expected)==x["bytes"] and sha(expected)==x["sha256"])
        obj=named[x["label"]];t=obj.read_typetree(check_read=False);data=bytes(obj.read().get_image_data())
        dims=(t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],t["m_ColorSpace"])
        sizes=[extent(max(1,x["width"]>>j),max(1,x["height"]>>j),x["block"]) for j in range(x["mips"])]
        need(sizes==x["level_bytes"] and sum(sizes)==len(data)==len(expected))
        levels=0;offset=0
        for n in sizes:levels+=data[offset:offset+n]==expected[offset:offset+n];offset+=n
        row=dict(case_index=x["case_index"],block=x["block"],mips=x["mips"],bytes=x["bytes"],
            geometry_format_space_exact=dims==(x["width"],x["height"],x["mips"],x["format"],0),
            sampler_exact=native.base.source_sampler(t)==x["sampler"],payload_exact=data==expected,levels_exact=levels)
        rows.append(row)
        need(row["geometry_format_space_exact"] and row["sampler_exact"] and row["payload_exact"] and levels==x["mips"])
    need(sum(x["mips"] for x in rows)==82 and sum(x["bytes"] for x in rows)==4684320)
    o.update(status="OBSERVED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE",phase="complete",measurement_complete=True,rows=rows,
        textures=8,levels_exact=82,sampler_exact_textures=8,payload_exact_textures=8,compressed_bytes=4684320,
        android_bundle_serialization_verified=True,historical_cpu_metrics_exact=True)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_format_and_extent(self):
        self.assertEqual(FORMATS,{4:48,6:50})
        self.assertEqual(extent(1,1,4),16)
        self.assertEqual(extent(7,5,6),32)
        self.assertEqual(sum(extent(max(1,w>>j),max(1,h>>j),b) for w,h,n in cpu.SHAPES for j in range(n) for b in FORMATS),4684320)
        with self.assertRaises(ValueError):extent(1,1,5)
    def test_capture_rejects_inconsistent_blocks_and_restores_parser(self):
        original=cpu.compare_chain;parser=cpu.parse_astc
        cpu.compare_chain=lambda *a:{"rows":[],"bytes":0}
        try:
            with self.assertRaises(ValueError):capture_chain(bytes(4),1,1,1,4,"unused",Path("."))
            self.assertIs(cpu.parse_astc,parser)
        finally:cpu.compare_chain=original

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("out","stage","exe"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    need(a.out is not None and a.stage is not None)
    o=dict(status="INCONCLUSIVE",phase="history",measurement_complete=False,game_runtime=False,physical_phone=False,
        white_mesh_repair_verified=False,android_gpu_support_verified=False,filtered_sample_equivalence_verified=False,
        production_format_admitted=False,original_payload_exported=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            if a.mode=="stage":stage(a,o)
            else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_NORMAL_BUNDLE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]!="INCONCLUSIVE" and o["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
