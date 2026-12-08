"""Independent readback/trace oracle for the authored real CPU Vulkan canary."""
import argparse,json,unittest,tempfile
from pathlib import Path
from tools.white_mesh_batch import wm01_route_specialization_observer as spec
from tools.white_mesh_batch import wm01_fifth_route_capture_contract as contract
from tools.white_mesh_batch import wm01_fifth_ambient_log_recovery as receipts
need=contract.need
PIN="843cf92ac538f98e1f2dcd56386c325f845f5481"
MARKERS=tuple(f"{a}v0{s}" for a in ("a0","b0","a1") for s in ("e0","d","r","e1"))
def history():
    spec.history();p=receipts.read(48076642046,PIN);q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"],p["native_fixture_cases"])==(48076642046,147513275807,"0392196bc34f56de05cefcbf1e6b59eb69494404","success",12,5,12))
    need(p["source_free"] is p["native_fixture_passed"] is p["host_compile_verified"] is p["android_compile_verified"] is p["required_symbols_verified"] is p["artifact"]["log_and_api_metadata_agree"] is True)
    need(q["status"]=="AUTHORED_SPECIALIZATION_OBSERVER_CONTROLS" and q["errors"]==q["failures"]==0)
    need(p["real_vulkan"] is p["actual_guest"] is p["actual_original_specialization_observed"] is False)
def raster(a,b):
    need(a==b and len(a)==12*16*16*4)
    black=bytes((0,0,0,255))*256;red=bytes((255,0,0,255))*256;green=bytes((0,255,0,255))*256
    expected=b"".join(black+z+z+black for z in (red,green,red))
    need(a==expected)
    return dict(paired_frames=12,physical_frames=24,exact_expected_rgba_pixels=12*256,rollback_pixels_exact=True,distinct_specialized_colors=True)
def traces(files,modules):
    w=spec.windows(files,MARKERS)
    pairs=[]
    for a in ("a0","b0","a1"):
        z,p=contract.isolate(w,a+"v0",3)
        need(z["status"]=="ISOLATED_INDEXED_DRAW_PAIR" and z["empty0_draws"]==z["empty1_draws"]==0 and z["draw_window_draws"]==z["repeat_window_draws"]==1)
        pairs.append(p)
    need(len(files)==18 and all(spec.raw_pair(p)==modules for p in pairs))
    need(pairs[0]==pairs[2] and pairs[0]!=pairs[1])
    for i,p in enumerate(pairs):
        v,f=((3,4) if i==1 else (1,2))
        need(p[0][1]==((7,v.to_bytes(4,"little").hex()),) and p[1][1]==((11,f.to_bytes(4,"little").hex()),))
    # Verify raw mapping identity and no unclaimed bytes/padding, independently of signatures.
    for name,data in files.items():
        if not name.endswith(".json"):continue
        d=json.loads(data);need(d["schema"]==2 and d["complete"] is True and d["reason_mask"]==0)
        v,f=((3,4) if d["marker"].startswith("b0") else (1,2))
        need(d["vertex_specialization"]==dict(data_size=8,entries=[[7,4,v.to_bytes(4,"little").hex()]]))
        need(d["fragment_specialization"]==dict(data_size=8,entries=[[11,0,f.to_bytes(4,"little").hex()]]))
    return dict(marker_windows=12,draw_records=6,isolated_arms=3,raw_module_pair_exact_all_arms=True,specialized_pair_a_rollback_exact=True,specialized_pair_b_distinct=True,mapped_values_and_offsets_exact=True,unmapped_padding_not_exported=True,old_schema_gate_not_reused_as_identity=True)
def files(root):
    need(root.is_dir() and not root.is_symlink());out={}
    for p in root.iterdir():
        need(p.is_file() and not p.is_symlink() and p.stat().st_size<=2*1024*1024);out[p.name]=p.read_bytes()
    need(len(out)<=18);return out
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_pixel_parity_and_exact_colors(self):
        black=bytes((0,0,0,255))*256;red=bytes((255,0,0,255))*256;green=bytes((0,255,0,255))*256
        a=b"".join(black+z+z+black for z in (red,green,red))
        self.assertEqual(raster(a,a)["exact_expected_rgba_pixels"],3072)
        for x,y in ((a,a[:-1]),(a[:-1],a[:-1]),(bytes(len(a)),bytes(len(a)))):
            with self.assertRaises(ValueError):raster(x,y)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","verify"));p.add_argument("--out",type=Path,required=True);p.add_argument("--root",type=Path);p.add_argument("--run-id");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,actual_original_specialization_observed=False,actual_guest=False,original_module_identity_verified=False,original_payload_exported=False,production_modified=False,game_runtime=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_SPECIALIZATION_VULKAN_CANARY_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            history();root=a.root;o["phase"]="pixels";o.update(raster((root/"off.rgba").read_bytes(),(root/"on.rgba").read_bytes()))
            o["phase"]="trace";need(files(root/"off")=={})
            modules=tuple(contract.sha((root/n).read_bytes()) for n in ("vert.spv","frag.spv"))
            o.update(traces(files(root/"on"),modules))
            o.update(status="OBSERVED_AUTHORED_SPECIALIZATION_CPU_VULKAN_CANARY",phase="complete",real_vulkan=True,cpu_vulkan=True,authored_only=True)
        except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SPECIALIZATION_VULKAN_CANARY_RECEIPT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("AUTHORED_SPECIALIZATION_VULKAN_CANARY_CONTROLS","OBSERVED_AUTHORED_SPECIALIZATION_CPU_VULKAN_CANARY") else 2
if __name__=="__main__":raise SystemExit(main())
