"""Explicit Android Vulkan Load of actual packed ASTC normal controls.
Require reported compressed-format support and reject silent conversion.
The independent CPU decoded compressed candidate, not the uncompressed
original, is the oracle. No game shading, filtering, or production claim.
"""
import argparse,json,math,shutil,subprocess,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_native_normal_chain as native
from tools.white_mesh_batch import wm01_astc_normal_bundle as astc
from tools.white_mesh_batch import wm01_astc_normal_mip as cpu
from tools.white_mesh_batch import wm01_traced_scene_runtime as traced
from tools.white_mesh_batch import wm01_sample_scene_runtime as runtime
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior
need=native.need;load=native.load;sha=native.sha
ROOT=astc.ROOT
TOLERANCE=1/255+1e-5
def history():
    astc.history();a=load(Path("clients/WHITE_MESH/actual-47943374367.json"));q=a["observation"]
    need(a["run_id"]==47943374367 and a["job_id"]==147062387223 and a["head_sha"]=="fa9f493d2196d0e52b572e4cb665dbd67cb4a2c0" and a["conclusion"]=="success" and a["authored_controls"]==25)
    need(q["status"]=="OBSERVED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE" and q["textures"]==q["payload_exact_textures"]==q["sampler_exact_textures"]==8 and q["levels_exact"]==82 and q["compressed_bytes"]==4684320)
    need([(x["case_index"],x["block"],x["mips"]) for x in q["rows"]]==[(i,b,n) for i,n in enumerate((11,9,11,10)) for b in cpu.BLOCKS])
    need(all(x["geometry_format_space_exact"] is x["payload_exact"] is x["sampler_exact"] is True and x["levels_exact"]==x["mips"] for x in q["rows"]))
def stage_runtime(out):
    history();traced.stage_runtime(out)
    shutil.copyfile(Path("tools/white_mesh_batch/Wm01AstcNormalGpu.cs"),out/prior.PLAYER)
    p=out/prior.TRANSPORT;t=p.read_text()
    t=prior.replace(t,'test -f "$priv/bundle" && test -f "$priv/integrated-bundle" && test -f "$priv/input.json" && test ! -e "$priv/receipt.json"','test -f "$priv/bundle" && test -f "$priv/input.json" && test ! -e "$priv/receipt.json"')
    t=prior.replace(t,'test -f "$priv/mesh-bundle"','test ! -e "$priv/mesh-bundle" && test ! -e "$priv/integrated-bundle"')
    t=prior.replace(t,'assert [a["name"] for a in r["arms"]]==["A","B","A_rollback"] and [a["file"] for a in r["arms"]]==["bundle","integrated-bundle","mesh-bundle"]','assert r["normal_gpu_probe"] is True and len(r["items"])==8')
    t=prior.replace(t,'publish integrated-bundle integrated\npublish mesh-bundle mesh\n','')
    start=t.index("phase=traced_raster_pull\n");end=t.index("phase=ack\n",start);t=t[:start]+t[end:]
    t=prior.replace(t,'four_input_byte_comparisons=all((p/(tag+"-guest-exact")).is_file() for tag in ("bundle","integrated","mesh","input")),\n       raster_pulled=(p/"traced-raster.rgba").is_file())','two_input_byte_comparisons=all((p/(tag+"-guest-exact")).is_file() for tag in ("bundle","input")))')
    t=t.replace('q["four_input_byte_comparisons"]','q["two_input_byte_comparisons"]').replace("WM01_TRACED_GUEST_TRANSPORT ","WM01_NORMAL_GPU_TRANSPORT ")
    p.write_text(t);subprocess.run(["bash","-n",str(p)],check=True)
    print("WM01_ASTC_NORMAL_GPU_STAGE=PASS source_free=true")
def levels(x):
    return [dict(level=i,width=max(1,x["width"]>>i),height=max(1,x["height"]>>i),points=[dict(x=u,y=v) for u,v in native.base.coords(max(1,x["width"]>>i),max(1,x["height"]>>i))]) for i in range(x["mips"])]
def input_packet(p,run,bundle_sha):
    need(p["run_id"]==run and len(p["items"])==8)
    rows=[]
    for x in p["items"]:
        rows.append({k:x[k] for k in ("case_index","block","format","label","width","height","mips","sha256","sampler")}|dict(levels=levels(x)))
    need(sum(x["mips"] for x in rows)==82 and len({x["label"] for x in rows})==8)
    return dict(run_id=run,bundle_sha256=bundle_sha,normal_gpu_probe=True,items=rows)
def calibration():
    return bytes((17+37*x+11*y+53*c)%256 for y in range(4) for x in range(4) for c in range(4))
def compare_samples(values,expected,tolerance=1e-5):
    need(len(values)==len(expected)>0 and len(expected)%4==0)
    bad=0;maxerr=0
    for x,y in zip(values,expected,strict=True):
        need(type(x) in (int,float) and math.isfinite(x) and 0<=x<=1.00001)
        d=abs(x-y/255);bad+=d>tolerance;maxerr=max(maxerr,d)
    return bad,maxerr
def prepare(a):
    history();v=load(a.bundle_verify);need(v["status"]=="OBSERVED_ORIGINAL_PACKED_ASTC_ANDROID_BUNDLE" and v["levels_exact"]==82 and v["payload_exact_textures"]==8 and v["sampler_exact_textures"]==8)
    runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    r=load(ROOT/"receipt.json");p=load(ROOT/"input.json");bundle=ROOT/"bundle"/"wm01-astc-controls";data=bundle.read_bytes()
    need(r["run_id"]==a.run_id and r["bundle_sha256"]==sha(data) and 0<len(data)==r["bundle_bytes"]<=128*1024**2 and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    need(not a.guest.exists());a.guest.mkdir(mode=0o700);(a.guest/"bundle").write_bytes(data)
    q=input_packet(p,a.run_id,sha(data));(a.guest/"input.json").write_text(json.dumps(q,sort_keys=True)+"\n")
    print("WM01_ASTC_NORMAL_GPU_PREPARE=PASS eight_native_controls=true")
def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,actual_game_shader_sampling_verified=False,filtered_sample_equivalence_verified=False,production_format_admitted=False,android_astc_gpu_load_verified=False,original_payload_exported=False,XAPK=False)
    try:
        history();b=runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
        p=load(ROOT/"input.json");q=load(a.guest/"input.json");bundle=a.guest/"bundle";expected=input_packet(p,a.run_id,sha(bundle.read_bytes()));need(q==expected)
        g=load(a.guest/"guest-safe.json");r=load(a.guest/"receipt.json");o["phase"]="guest"
        # Record only bounded diagnostic flags even if runtime rejects a format.
        support=("astc4_texture_supported","astc6_texture_supported","astc4_sample_supported","astc6_sample_supported")
        allowed=("entry","environment","input","calibration","format_support","bundle","native","complete")
        o["guest_phase"]=r.get("phase") if r.get("phase") in allowed else "unknown"
        o["reported_support"]={k:r.get(k) is True for k in support}
        o["guest_rows"]=min(len(r.get("items",[])),8)
        o["guest_failure_category"]=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","UnityException","ArgumentException","NotSupportedException","IOException") else "other_or_none"
        need(g["run_id"]==a.run_id and g["apk_sha256"]==b["apk_sha256"] and g["android_api"]==30 and g["requested_gpu"]=="lavapipe" and g["clean_exit"] is g["layer_disabled_exact"] is g["two_input_byte_comparisons"] is g["process_exit_observed"] is True)
        need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["run_id"]==a.run_id and r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["bundle_sha256"]==q["bundle_sha256"] and r["android_player"] is r["linear"] is r["compute_supported"] is r["bundle_unloaded"] is True and r["graphics_multi_threaded"] is False and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["guest_api"]==30 and r["unity_version"]=="2021.3.45f2")
        o["phase"]="calibration";bad,err=compare_samples(r["calibration"],calibration());o["calibration_points"]=16;o["calibration_mismatch_channels"]=bad;need(bad==0)
        o["phase"]="native_levels";need(all(o["reported_support"].values()) and len(r["items"])==len(p["items"])==8);rows=[]
        for x,y,t in zip(p["items"],q["items"],r["items"],strict=True):
            need(t["label"]==x["label"]==y["label"] and t["geometry_exact"] is t["sampler_exact"] is t["raw_exact"] is True and len(t["levels"])==x["mips"])
            raw=(ROOT/x["file"]).read_bytes();need(sha(raw)==x["sha256"]);off=0;points=0;mismatches=0;maxerr=0
            for spec,actual,n in zip(y["levels"],t["levels"],x["level_bytes"],strict=True):
                need(all(spec[k]==actual[k] for k in ("level","width","height")) and n==astc.extent(spec["width"],spec["height"],x["block"]))
                decoded=cpu.decode_independent(raw[off:off+n],spec["width"],spec["height"],x["block"]).tobytes()
                oracle=bytearray()
                for point in spec["points"]:
                    pos=4*(point["y"]*spec["width"]+point["x"]);oracle.extend(decoded[pos:pos+4])
                d,e=compare_samples(actual["samples"],oracle,TOLERANCE);mismatches+=d;maxerr=max(maxerr,e);points+=len(spec["points"]);off+=n
            need(off==len(raw))
            rows.append(dict(case_index=x["case_index"],block=x["block"],levels=x["mips"],sample_points=points,mismatch_channels=mismatches,max_abs_normalized_error=maxerr))
        o.update(rows=rows,native_textures=8,observed_levels=sum(x["levels"] for x in rows),sample_points=sum(x["sample_points"] for x in rows),mismatch_channels=sum(x["mismatch_channels"] for x in rows),clean_exit=True)
        need(o["observed_levels"]==82 and o["sample_points"]==3880 and o["mismatch_channels"]==0)
        o.update(status="OBSERVED_ASTC_NORMAL_EXPLICIT_GPU_LOAD",phase="complete",explicit_gpu_texel_load_verified=True,android_astc_gpu_load_verified=True,normalized_channel_tolerance=TOLERANCE)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_NORMAL_GPU "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:stage_runtime(Path(d)/"stage")
    def test_compare_samples(self):
        raw=calibration();self.assertEqual(len(raw),64);self.assertEqual(compare_samples([x/255 for x in raw],raw)[0],0)
        a=[x/255 for x in raw];a[3]=0;self.assertEqual(compare_samples(a,raw)[0],1)
    def test_astc_tolerance(self):
        self.assertEqual(compare_samples([1/255,0,0,1],bytes((0,0,0,255)),TOLERANCE)[0],0)
        self.assertEqual(compare_samples([2/255,0,0,1],bytes((0,0,0,255)),TOLERANCE)[0],1)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"))
    for n in ("out","guest","bundle-verify","build","thread","apk"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage":stage_runtime(a.out);return 0
    if a.mode=="prepare":prepare(a);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
