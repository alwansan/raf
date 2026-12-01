#!/usr/bin/env python3
"""Public authored Vulkan lifecycle A/B comparison, no original data or Unity."""
import json,os,re,resource,struct,subprocess,tempfile
from pathlib import Path

LAYER="VK_LAYER_GT_fire34_draw_observer"
PATHS={"historical":"/opt/gt-layer","candidate":"/opt/gt-layer-fixed"}
PHASES={"create_instance","physical_device_count","physical_device_list","properties","properties2","features2",
        "device_extension_count","device_extension_list","queue_family_count","queue_family_list","destroy_instance","complete"}
def need(ok,reason):
    if not ok:raise RuntimeError(reason)
def command(cmd,env,root,tag,timeout=60):
    path=root/(tag+".log")
    with path.open("xb") as f:
        try:rc=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout,check=False).returncode
        except subprocess.TimeoutExpired:rc=124
    need(path.stat().st_size<=8*1024*1024,"public_log_extent")
    return (128-rc if rc<0 else rc),path.read_text(errors="replace")
def inserted(log):
    return bool(re.search(r"Insert instance layer\s+"+re.escape(LAYER)+r"\s+\(",log))
def environment(base,arm,capture=None):
    env=base.copy()
    if arm!="baseline":
        env.update(VK_INSTANCE_LAYERS=LAYER,VK_LAYER_PATH=PATHS[arm]+":/usr/share/vulkan/explicit_layer.d:/etc/vulkan/explicit_layer.d")
    if capture is not None:env["GT_LIVE_CAPTURE_DIR"]=str(capture)
    return env
def arm(root,base,name,kind):
    cmd=["/opt/gt-loader-probe"] if kind=="minimal" else ["xvfb-run","-a","vulkaninfo","--summary"]
    rc,raw=command(cmd,environment(base,name),root,name+"-"+kind)
    phases=[p for p in re.findall(r"(?m)^GT_PROBE_PHASE=([a-z0-9_]+)$",raw) if p in PHASES]
    last=phases[-1] if phases else "none"
    cpu="GT_PROBE_CPU=1" in raw.splitlines() if kind=="minimal" else bool(re.search(r"deviceName\s*=\s*llvmpipe",raw,re.I))
    active=inserted(raw);healthy=rc==0 and cpu and (kind=="summary" or last=="complete")
    row=dict(arm=name,command=kind,exit=rc,last_authored_phase=last,layer_inserted=active,healthy=healthy)
    print("GT_FIRE34_LIFECYCLE_ARM "+json.dumps(row,sort_keys=True),flush=True);return row
def raster(root,base,name,vs,fa,fb,data,cap=None):
    cmd=["/opt/gt-loader-raster",str(vs),str(fa),str(vs),str(fb),"15","0","8","19","0","0","1",str(data)]
    rc,raw=command(cmd,environment(base,name,cap),root,name+"-raster")
    lines=[s.split(" ",1)[1] for s in raw.splitlines() if s.startswith("RAFT_W1_RASTER_DIFF ")]
    print("GT_FIRE34_LIFECYCLE_RASTER arm=%s exit=%d layer_inserted=%s aggregate_rows=%d" %(name,rc,str(inserted(raw)).lower(),len(lines)),flush=True)
    need(rc==0 and len(lines)==1 and inserted(raw)==(name!="baseline"),"authored_raster_execution")
    q=json.loads(lines[0])
    need(q["cpu_vulkan"] is True and q["synchronization_validation_enabled"] is True and
         q["android_or_unity_render"] is False and q["vulkan_validation_errors"]==0 and q["nonfinite_components"]==0 and
         q["coverage_mismatch_pixels"]==0 and q["changed_original_pixels"]==q["changed_rebuilt_pixels"]>0 and
         q["alpha_different_pixels"]==q["changed_original_pixels"] and q["within_tolerance"] is False and
         q["private_uniform_bytes_loaded"]==64,"authored_raster_guard")
    return {k:q[k] for k in ("changed_original_pixels","changed_rebuilt_pixels","coverage_mismatch_pixels",
        "original_positive_alpha_pixels","rebuilt_positive_alpha_pixels","alpha_different_pixels","max_color_abs","max_depth_abs")}
def capture_check(cap,vs,fa,fb):
    expected_keys={"schema","marker","kind","count","instances","complete","dynamic_vertex","vertex_entry","fragment_entry","bindings","attributes","bound"}
    records=sorted(cap.glob("preflight-*.json"))
    need(len(records)==2 and not (cap/"capture-error").exists(),"capture_count")
    wanted={"marker"};frags=[];offsets=[]
    for f in records:
        row=json.loads(f.read_text())
        need(set(row)==expected_keys and row["schema"]==1 and row["marker"]=="preflight" and row["kind"]=="draw"
             and row["count"]==3 and row["instances"]==1 and row["complete"] is True and row["dynamic_vertex"] is False
             and row["vertex_entry"]==row["fragment_entry"]=="main" and row["bindings"]==[[0,24,0]]
             and row["attributes"]==[[0,0,109,0],[1,0,103,16]]
             and len(row["bound"])==1 and row["bound"][0][0]==0,"capture_layout")
        offsets.append(row["bound"][0][1]);v=f.with_suffix(".vert.spv");p=f.with_suffix(".frag.spv")
        need(v.read_bytes()==vs.read_bytes(),"capture_vertex_identity")
        frags.append(p.read_bytes());wanted.update((f.name,v.name,p.name))
    need(frags==[fa.read_bytes(),fb.read_bytes()] and offsets==[0,72]
         and {p.name for p in cap.iterdir()}==wanted,"capture_exact_modules_and_files")
    print("GT_FIRE34_LIFECYCLE_CAPTURE=PASS authored_draws=2 exact_vertex_modules=2 exact_fragment_modules=2 layout_and_offsets=true extra_files=0",flush=True)
def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with tempfile.TemporaryDirectory(prefix="gt-public-lifecycle-") as td:
        root=Path(td);runtime=root/"xdg";runtime.mkdir(mode=0o700)
        base=os.environ.copy()
        for k in ("VK_INSTANCE_LAYERS","VK_LAYER_PATH","VK_DRIVER_FILES","GT_LIVE_CAPTURE_DIR"):base.pop(k,None)
        icd="/usr/share/vulkan/icd.d/lvp_icd.x86_64.json";need(Path(icd).is_file(),"cpu_icd")
        base.update(VK_ICD_FILENAMES=icd,XDG_RUNTIME_DIR=str(runtime),VK_LOADER_DEBUG="layer")
        for name in ("historical","candidate"):
            rc,raw=command(["ldd",PATHS[name]+"/libgt_fire34_draw.so"],base,root,name+"-ldd")
            need(rc==0 and "not found" not in raw,"layer_dependency")
        # Exact source-compiled fake downstream controls, independent of driver behavior.
        for name in ("historical","candidate"):
            rc,raw=command(["/opt/gt-contract-"+name],base,root,name+"-contract")
            rows=[s for s in raw.splitlines() if s.startswith("GT_FIRE34_LIFECYCLE_CONTRACT=PASS ")]
            need(rc==0 and len(rows)==1,"lifecycle_contract")
            print(rows[0],flush=True)
        rows={(a,k):arm(root,base,a,k) for a in ("baseline","historical","candidate") for k in ("minimal","summary")}
        need(all(rows["baseline",k]["healthy"] and not rows["baseline",k]["layer_inserted"] for k in ("minimal","summary")),"baseline_inconclusive")
        need(all(rows["historical",k]["exit"]==139 and rows["historical",k]["layer_inserted"] for k in ("minimal","summary"))
             and rows["historical","minimal"]["last_authored_phase"]=="destroy_instance","historical_not_reproduced")
        need(all(rows["candidate",k]["healthy"] and rows["candidate",k]["layer_inserted"] for k in ("minimal","summary")),"candidate_lifecycle_inconclusive")
        print("GT_FIRE34_PUBLIC_LIFECYCLE=OBSERVED_CANDIDATE_TEARDOWN_COMPLETES",flush=True)
        # Retain the original observer's actual authored direct-draw canary.
        vs=Path("/opt/gt-authored/v.spv");fa=Path("/opt/gt-authored/a.spv");fb=Path("/opt/gt-authored/b.spv")
        data=root/"uniform.bin";data.write_bytes(struct.pack("<16f",.5,.75,.25,.5,.25,.5,.75,.5,1.,1.,1.,1.,.25,.75,0.,0.))
        cap=root/"capture";cap.mkdir(mode=0o700);(cap/"marker").write_text("preflight\n")
        q0=raster(root,base,"baseline",vs,fa,fb,data)
        q1=raster(root,base,"candidate",vs,fa,fb,data,cap)
        need(q0==q1,"authored_raster_metrics_changed");capture_check(cap,vs,fa,fb)
        print("GT_FIRE34_PUBLIC_LIFECYCLE_STATUS=OBSERVED_PUBLIC_TEARDOWN_AND_CAPTURE_PARITY cause_in_original_unity_proven=false black_fire_restored=false unity_executed=false original_source_acquired=false production=false android_device=false XAPK=false",flush=True)
if __name__=="__main__":
    try:main()
    except Exception as exc:
        # Only known authored failure categories. Never raw loader output or paths.
        print("GT_FIRE34_PUBLIC_LIFECYCLE_STATUS=INCONCLUSIVE failure_type="+type(exc).__name__+" reason="+(str(exc) if type(exc) is RuntimeError and re.fullmatch(r"[a-z_]+",str(exc)) else "public_probe_failure"),flush=True)
        raise SystemExit(2)
