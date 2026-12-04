"""Allowlisted app lifecycle diagnostics for authored-only Unity guest.
Do not export raw system logs, PID values, paths or exit descriptions.
Absence of an event is not proof of absence of a failure.
"""
import re,json,argparse
from pathlib import Path
PKG="org.raft.qa.wm01native"
MARKERS={"component_awake","start_enter","first_frame","ready_written","ready_write_failed","input_seen","input_missing_or_ambiguous","boot_enter","boot_input","boot_compute","boot_compute_exact","boot_receipt_written","boot_receipt_write_failed","autonomous_selected","autonomous_awake_written","autonomous_awake_failed","autonomous_first_frame_written","autonomous_first_frame_failed","autonomous_before_scene","autonomous_before_scene_written","autonomous_before_scene_failed","gles3_lifecycle_observed","runtime_calibration","runtime_bundle_load","runtime_bundle_loaded","runtime_native_texture","runtime_materials","runtime_transport_control_exact","runtime_mesh_readback","runtime_mesh_bundle_loaded","runtime_mesh_readback_complete","authored_mesh_calibration","authored_mesh_calibration_complete","authored_gpu_mesh","authored_gpu_mesh_complete","authored_loaded_mesh","authored_loaded_mesh_complete","authored_loaded_mesh_draw","authored_loaded_mesh_draw_receipt"}
def classify(log,exitinfo,pidtext):
    pids={int(x) for x in pidtext.split() if x.isdecimal() and int(x)>0}
    pkg=re.escape(PKG)
    # am_proc_start event: [user,pid,uid,processName,hostingType,...]
    for m in re.finditer(r"am_proc_start\s*:\s*\[\d+,(\d+),\d+,"+pkg+r"(?:,[^\n]*)?\]",log):
        pids.add(int(m[1]))
    reasons=[]
    for m in re.finditer(r"\bprocess="+pkg+r"(?=\s).*?\breason=(\d+).*?\bsubreason=(\d+).*?\bstatus=(-?\d+)",exitinfo,re.S):
        vals=tuple(int(x) for x in m.groups())
        if vals not in reasons and all(abs(x)<1000000 for x in vals):reasons.append(vals)
    scoped=[]
    for line in log.splitlines():
        p=re.match(r"^\s*\d\d-\d\d\s+\S+\s+(\d+)\s+\d+\s+",line)
        if (p and int(p[1]) in pids) or PKG in line:scoped.append(line)
    text="\n".join(scoped)
    patterns={"java_fatal":r"FATAL EXCEPTION|AndroidRuntime.*(?:Exception|Error):",
              "native_signal":r"Fatal signal \d+|signal \d+ \(SIG",
              "native_loader":r"UnsatisfiedLinkError|dlopen failed|couldn't find .*\.so",
              "vulkan_init":r"(?:Vulkan|vkCreateInstance|vkCreateDevice).*(?:failed|unsupported|error|incompatible)",
              "unity_graphics_init":r"(?:graphics device|GfxDevice|graphics API).*(?:failed|unsupported|error|unable)",
              "unity_activity_finish":r"am_finish_activity|Finishing activity",
              "process_death":r"am_proc_died|Process .* has died",
              "anr":r"am_anr|ANR in"}
    return dict(markers=[m for m in re.findall(r"WM01_PHASE:([a-z_]+)",text) if m in MARKERS],
        app_process_observed=bool(pids),app_exit_records=[dict(reason=a,subreason=b,status=c) for a,b,c in reasons],
        app_scoped_log_lines=len(scoped),categories=sorted(k for k,v in patterns.items() if re.search(v,text,re.I)),
        global_fatal_exception_seen=bool(re.search(r"FATAL EXCEPTION",log)),global_native_signal_seen=bool(re.search(r"Fatal signal",log)))
def classify_lifecycle(activity,window,surface,power):
    pkg=re.escape(PKG)
    exact_pkg=rf"(?<![A-Za-z0-9_.]){pkg}(?![A-Za-z0-9_.])"
    def scoped_lines(source,pattern):
        return any(re.search(pattern,l,re.I) and re.search(exact_pkg,l) for l in source.splitlines())
    return dict(activity_snapshot_observed=bool(re.search(r"ActivityRecord|ResumedActivity",activity)),
        window_snapshot_observed=bool(re.search(r"mCurrentFocus|mFocusedApp|Window #",window)),
        surface_snapshot_observed=bool(re.search(r"Surface|Layer|Display",surface)),
        power_snapshot_observed=bool(re.search(r"mWakefulness|Display Power",power)),
        target_activity_resumed_observed=scoped_lines(activity,r"(?:topResumedActivity|mResumedActivity|ResumedActivity)\s*[:=]"),
        target_window_focus_observed=scoped_lines(window,r"mCurrentFocus\s*[:=]"),
        target_surface_observed=scoped_lines(surface,r"SurfaceView|BLAST|Surface"),
        display_awake_observed=bool(re.search(r"mWakefulness\s*=\s*Awake\b|Display Power: state=ON\b",power)))
def guest_vulkan_report(features,vkjson):
    # Feature flags and device names from Android's reports, not a Unity GPU receipt.
    fields=set(l.strip().split("=")[0] for l in features.splitlines())
    families=set();valid=False;devices=0
    try:
        root=json.loads(vkjson)
        valid=isinstance(root,(dict,list))
        def walk(x):
            nonlocal devices
            if type(x) is dict:
                name=x.get("deviceName")
                if type(name) is str and name:
                    devices+=1
                    if "swiftshader" in name.lower():families.add("swiftshader")
                    elif "llvmpipe" in name.lower() or "lavapipe" in name.lower():families.add("lavapipe")
                    else:families.add("other")
                for v in x.values():walk(v)
            elif type(x) is list:
                for v in x:walk(v)
        walk(root)
    except (ValueError,RecursionError):valid=False;devices=0;families=set()
    return dict(vulkan_version_feature="feature:android.hardware.vulkan.version" in fields,
        vulkan_level_feature="feature:android.hardware.vulkan.level" in fields,
        vkjson_parsed=valid,vkjson_device_name_fields=devices,vkjson_device_families=sorted(families))
def transport_scope(mode,markers,input_published,boot_receipt,actual_receipt):
    """A missing marker is unknown after input publication, not a negative proof."""
    if mode not in {"boot","control","actual","mesh"}:raise ValueError("unknown transport mode")
    loaded=False if mode not in {"actual","mesh"} or not input_published else (True if "runtime_bundle_loaded" in markers else None)
    return dict(transport_mode=mode,receipt_pulled=boot_receipt if mode=="boot" else actual_receipt,
                actual_runtime_receipt_pulled=actual_receipt if mode in {"control","actual","mesh"} else False,
                original_assets_loaded=loaded,original_mesh_bundle_loaded=(False if mode!="mesh" or not input_published else (True if "runtime_mesh_bundle_loaded" in markers else None)))
def main():
    p=argparse.ArgumentParser();p.add_argument("private",type=Path);p.add_argument("phase");p.add_argument("exit",type=int);p.add_argument("gpu",choices=("lavapipe","swiftshader"));p.add_argument("--mode",choices=("boot","control","actual","mesh"),default="boot");a=p.parse_args()
    def read(name):
        f=a.private/name
        return f.read_text(errors="replace")[-8*1024*1024:] if f.is_file() else ""
    r=classify(read("guest-private.log"),read("exit-info-private.log"),read("pid-history-private.log")+" "+read("pid-private.log"))
    r.update(classify_lifecycle(read("activity-private.log"),read("window-private.log"),read("surface-private.log"),read("power-private.log")))
    r.update(guest_vulkan_report(read("features-private.log"),read("vkjson-private.log")))
    api=lambda s:int(s.strip()) if s.strip() in {"30","35"} else None
    sha=read("apk-sha256").strip()
    r.update(phase=a.phase,exit=a.exit,requested_emulator_gpu=a.gpu,
        requested_android_api=api(read("requested-android-api")),observed_android_api=api(read("observed-android-api")),
        apk_sha256=sha if re.fullmatch(r"[0-9a-f]{64}",sha) else None,
        internal_before_scene_hash_verified=(a.private/"before-scene-verified").is_file(),
        autonomous_embedded_input_admitted=(a.private/"autonomous-input-admitted").is_file(),run_as_admitted=(a.private/"run-as-admitted").is_file(),
        internal_awake_hash_verified=(a.private/"awake-verified").is_file(),internal_first_frame_hash_verified=(a.private/"first-frame-verified").is_file(),
        process_alive=bool(re.fullmatch(r"\s*\d+(?:\s+\d+)*\s*",read("pid-private.log"))),
        launcher_resolved=(a.private/"launcher-resolved").is_file(),ready_pulled=(a.private/"ready").is_file(),
        input_published=(a.private/"input-published").is_file())
    r.update(transport_scope(a.mode,r["markers"],r["input_published"],(a.private/"boot-receipt.json").is_file(),(a.private/"receipt.json").is_file()))
    (a.private/"boot-diagnostic-safe.json").write_text(json.dumps(r,sort_keys=True)+"\n")
    print("WM01_AUTHORED_PLAYER_BOOT_DIAGNOSTIC "+json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
