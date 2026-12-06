"""Private Android Vulkan cubemap explicit-LOD oracle, source-derived candidate only."""
import argparse,base64,json,math,struct,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_cubemap_native_candidates as native
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar
need=native.need
ROOT=native.ROOT
def history():
    native.history()
    r=native.load(Path("clients/WHITE_MESH/actual-47605982153.json"))
    need(r["run_id"]==47605982153 and r["job_id"]==145944571304 and r["head_sha"]=="51f8d17d8d25f74966440aee69f401cf221cfcd6" and r["conclusion"]=="success")
    v=r["observation"]["verify"]
    need(v["status"]=="OBSERVED_PRIVATE_ORIGINAL_DERIVED_CUBEMAP_CANDIDATES" and v["android_bundle_face_mip_slices_exact"]==96 and v["original_sampler_observed"] is True)
    return v
def once(s,a,b):
    need(s.count(a)==1);return s.replace(a,b,1)
def stage_player(project,transport):
    history()
    p=project/"Assets/Editor/Wm01RuntimePlayerBuild.cs"
    s=p.read_text()
    s=once(s,"PlayerSettings.colorSpace=ColorSpace.Linear;",'''PlayerSettings.SetMobileMTRendering(BuildTargetGroup.Android,false);PlayerSettings.graphicsJobs=false;
     Need(!PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android)&&!PlayerSettings.graphicsJobs);
     PlayerSettings.colorSpace=ColorSpace.Linear;''')
    p.write_text(s)
    src=Path("tools/white_mesh_batch/wm01_android_lifecycle_nodraw_transport.sh").read_text()
    src=once(src,"remote=files/wm01-layer-capture",'''phase=cube_input
adb shell run-as "$pkg" mkdir -p files/wm01-cube-input
for f in bundle input.json;do
  test -f "$priv/$f"
  timeout 30 adb shell -T "run-as $pkg sh -c 'umask 077; cat > files/wm01-cube-input/$f'" <"$priv/$f"
  timeout 30 adb exec-out run-as "$pkg" cat "files/wm01-cube-input/$f" >"$priv/$f.roundtrip"
  cmp -s "$priv/$f" "$priv/$f.roundtrip"
  rm -f "$priv/$f.roundtrip"
done
remote=files/wm01-layer-capture''')
    src=once(src,'assert r["android_player"] is True and r["linear"] is True and r["no_draw_control"] is True\nassert type(r["explicit_draw_count"]) is int and r["explicit_draw_count"]==0 and type(r["authored_gpu_resource_count"]) is int and r["authored_gpu_resource_count"]==0\nprint("WM01_NODRAW_RECEIPT=PASS explicit_draws=0 authored_gpu_resources=0")',
        '''assert r["android_player"] is True and r["linear"] is True and r["graphics_multi_threaded"] is False
assert r["authored_control_pass"] is True and r["bundle_sha_exact"] is True and r["half_supported"] is True
assert type(r["bc6h_supported"]) is bool and len(r["rows"])==(3 if r["bc6h_supported"] else 2)
print("WM01_CUBE_GUEST_RECEIPT=PASS")''')
    transport.write_text(src)
def prepare(guest,run):
    history();p=native.load(ROOT/"input.json")
    need(p["run_id"]==run and p["sampler_observed"] is True)
    raw=(ROOT/"bundle/wm01-cube-candidates").read_bytes()
    q=dict(run_id=run,bundle_sha256=native.sha(raw),sampler=p["sampler"],items=p["items"])
    (guest/"bundle").write_bytes(raw);(guest/"input.json").write_text(json.dumps(q,sort_keys=True)+"\n")
def centers(raw):
    need(len(raw)==1048560)
    off=0;rows=[]
    for f in range(6):
        for m in range(8):
            w=max(1,128>>m);n=w*w*8;data=raw[off:off+n];off+=n
            xy=sorted({(w-1)//2,w//2})
            rows.append([struct.unpack_from("<4e",data,(y*w+x)*8) for y in xy for x in xy])
    need(off==len(raw) and len(rows)==48);return rows
def close(a,b):
    return all(math.isfinite(x) and math.isfinite(y) and abs(x-y)<=max(1e-6,abs(y)*1e-5) for x,y in zip(a,b))
def compare(raw,oracle):
    need(len(raw)==48*16 and len(oracle)==48)
    values=list(struct.iter_unpack("<4f",raw));need(all(math.isfinite(x) for v in values for x in v))
    return dict(samples=48,exact_center_candidates=sum(v in candidates for v,candidates in zip(values,oracle)),
        tolerance_center_candidates=sum(any(close(v,c) for c in candidates) for v,candidates in zip(values,oracle)),
        alpha_one=sum(v[3]==1 for v in values))
def verify(guest,run,outcome):
    h=history();p=native.load(guest/"input.json");need(p["run_id"]==run)
    f=read_tar(guest/"baseline.tar");need(set(f)=={"receipt.json"} and f["receipt.json"]==(guest/"baseline-receipt.tmp").read_bytes())
    r=json.loads(f["receipt.json"]);need(r["run_id"]==run and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["input_sha256"]==native.sha((guest/"input.json").read_bytes()))
    need(r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["device_family"]=="lavapipe" and r["android_player"] is r["linear"] is r["authored_control_pass"] is r["bundle_sha_exact"] is True and r["graphics_multi_threaded"] is False)
    need(type(r["bc6h_supported"]) is bool and r["half_supported"] is True)
    expected=["half_a","bc6h_b","half_a2"] if r["bc6h_supported"] else ["half_a","half_a2"]
    need([x["label"] for x in r["rows"]]==expected)
    half=(ROOT/"wm01_cube_rgba_half.raw").read_bytes();need(native.sha(half)==p["items"][1]["sha256"])
    oracle=centers(half);raw={}
    for x in r["rows"]:
        need(x["raw_storage_exact"] is x["sampler_restored"] is x["format_exact"] is True)
        b=base64.b64decode(x["raw_base64"],validate=True);need(len(b)==768);raw[x["label"]]=b
    need(raw["half_a"]==raw["half_a2"])
    half_result=compare(raw["half_a"],oracle);need(half_result["tolerance_center_candidates"]==48 and half_result["alpha_one"]==48)
    result=dict(status="OBSERVED_ANDROID_CUBEMAP_SAMPLE_CANDIDATES",half_samples=half_result,bc6h_supported=r["bc6h_supported"],bc6h_samples=None,
        half_rollback_exact=True,authored_18_face_mip_control_pass=True,exact_guest_storage=True,source_sampler_restored=True,clean_exit=outcome=="success")
    if r["bc6h_supported"]:
        result["bc6h_samples"]=compare(raw["bc6h_b"],oracle)
        a=list(struct.iter_unpack("<4f",raw["half_a"]));b=list(struct.iter_unpack("<4f",raw["bc6h_b"]))
        result["same_coordinate_exact"]=sum(x==y for x,y in zip(a,b));result["same_coordinate_tolerance"]=sum(close(x,y) for x,y in zip(a,b))
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-player","prepare","verify"))
    for k in ("project","transport","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="stage-player":stage_player(a.project,a.transport);return 0
    if a.mode=="prepare":prepare(a.guest,a.run_id);return 0
    o=dict(status="INCONCLUSIVE",game_runtime=False,physical_phone=False,original_face_order_verified=False,original_signedness_verified=False,original_shader_hdr_decode_verified=False,white_mesh_repair_verified=False,XAPK=False)
    try:o.update(verify(a.guest,a.run_id,a.outcome))
    except Exception as e:o.update(failure_type=type(e).__name__)
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_CUBE_VULKAN_SAMPLE "+json.dumps(o,sort_keys=True))
    return 0 if o.get("clean_exit") is True else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_centers(self):
        v=struct.pack("<4e",.5,.25,.75,1)
        q=centers(v*(1048560//8));self.assertEqual(len(q),48)
        b=struct.pack("<4f",.5,.25,.75,1)*48;self.assertEqual(compare(b,q)["exact_center_candidates"],48)
        self.assertEqual(compare(bytes(768),q)["tolerance_center_candidates"],0)
    def test_stage(self):
        import tempfile,shutil
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);ed=p/"Assets/Editor";ed.mkdir(parents=True)
            shutil.copyfile("tools/white_mesh_batch/Wm01RuntimePlayerBuild.cs",ed/"Wm01RuntimePlayerBuild.cs")
            stage_player(p,p/"transport.sh")
            self.assertIn("files/wm01-cube-input", (p/"transport.sh").read_text())
if __name__=="__main__":raise SystemExit(main())
