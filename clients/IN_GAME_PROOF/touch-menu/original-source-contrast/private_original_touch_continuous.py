#!/usr/bin/env python3
"""Single ordinary Android tap in the private original game CI guest.

The exact runtime point classifier was exercised in real API30 Vulkan fixture
48578758975. No direct listener invocation, scene load, guessed coordinates,
system UI changes or second dispatch. This is transport, not handler proof.
"""
import argparse
import json
import os
import re
import subprocess
import time
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import RUN
from clients.IN_GAME_PROOF.scene_watch_receipt import classify as scene_classify
from clients.IN_GAME_PROOF.touch_menu_receipt import classify,focus_exact,png_size,uptime_ms
from continuous_runtime import bounded_read,barrier_exact,prefix_exact
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from menu_progression_receipt import classify as progress_classify
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"pointer-original"))
from pointer_original_gate import pre_gate as pointer_pre_gate
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"receiver-original"))
from receiver_original_gate import pre_gate as receiver_pre_gate
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"input-source-explicit"))
from source_receipt import os_match,transport_receipt
from source_gate import pre_gate as source_pre_gate

PKG="com.alwansan.raft.androidtest"
ADB=["adb","-s","emulator-5554"]

def adb(*args,timeout=20):
    p=subprocess.run(ADB+list(args),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode:raise RuntimeError("adb_phase_failed")
    return p.stdout

def pid():
    p=adb("shell","pidof",PKG,timeout=8).decode("ascii",errors="ignore").strip()
    return int(p) if re.fullmatch(r"[1-9][0-9]*",p) else None

def focus():
    return focus_exact(adb("shell","dumpsys","window",timeout=10).decode(errors="replace"),PKG)

def admit(point,watch,initial,before,after,build,obb,platform,run):
    return (type(initial) is int and initial>0 and initial==before==after and point.get("run_id")==run
            and all(point.get(k) is True for k in ("menu_route_ready","pid_stable","foreground_exact",
                "stable_two_samples","dimensions_exact","fresh","touch_point_admitted"))
            and not point.get("input_injected") and not point.get("original_menu_handler_executed")
            and all(watch.get(k) is True for k in ("admitted","pid_stable","android_observed","vulkan_observed"))
            and watch.get("target_scene_seen") is False and watch.get("peak_target_scenes")==0
            and watch.get("fatal_count")==0
            and build.get("run_id")==run and build.get("exact_touch_annotation") is True
            and obb.get("run_id")==run and obb.get("api")==30 and obb.get("original_obb_staged") is True
            and obb.get("guest_sha_exact") is True and obb.get("shell_uid_restored") is True
            and obb.get("policy_changed") is False and obb.get("stages_passed")==21
            and platform.get("android_api")==30 and platform.get("installed_primary_abi")=="arm64-v8a"
            and platform.get("guest_primary_abi")=="x86_64" and platform.get("requested_gpu")=="lavapipe"
            and platform.get("package_rehash_exact") is True)

def pre_history_gate(early,full,run,pid,finished):
    return (finished is False and type(pid) is int and pid>0 and
            barrier_exact(full,run,0,False) and prefix_exact(early,full,pid))

def progress_gate(q,build,run):
    idle=q.get("last_idle")
    return (build.get("run_id")==run and build.get("exact_progression_annotation") is True
            and q.get("run_id")==run and q.get("admitted") is True
            and q.get("ready_count")==1 and q.get("idle_samples",0)>=1
            and q.get("status")=="NO_UNITY_TOUCH_BEGIN_OBSERVED"
            and q.get("baseline") is None and not q.get("after")
            and q.get("unity_touch_began") is False and q.get("unity_touch_ended") is False
            and q.get("unity_touch_canceled") is False
            and isinstance(idle,dict) and all(idle.get(k) is True for k in
                ("menu_loaded","menu_active","route_alive","route_active","route_interactable","receiver_active")))

def receipt(run,status,dispatches,success,point,watch,history_verified=False,progress_verified=False):
    return dict(run_id=run,status=status,fixture_only=False,original_game=True,
                point_admitted=bool(point and point.get("touch_point_admitted")),
                pre_scene_watch_admitted=bool(watch and watch.get("admitted")),
                pre_vulkan_observed=bool(watch and watch.get("vulkan_observed")),
                pre_target_scene_seen=watch.get("target_scene_seen") if watch else None,
                dispatch_attempts=dispatches,tap_transport_success=success,
                pre_touch_history_verified=history_verified,pre_touch_progression_verified=progress_verified,progression_fixture_run=48669217101,retention_fixture_run=48625170786,
                input_injected=success,original_menu_handler_executed=False,
                world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,
                white_mesh_repair_verified=False,fixture_run=48578758975)

def main():
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    if not RUN.fullmatch(run):raise RuntimeError("run_identity")
    if os.environ.get("GITHUB_REPOSITORY")!="alwansan/raf" or os.environ.get("GITHUB_REF")!="refs/heads/experiment/raft-in-game-proof":
        raise RuntimeError("scope")
    case=os.environ["RAFT_SOURCE_CASE"]
    if case not in ("touch","mouse"):raise RuntimeError("source_case")
    base=Path("proof-native-private")
    root=base/"source-cases"/case
    safe=Path(os.environ["RUNNER_TEMP"])/"wm01-scope-safe"/case
    if (base/"run-id").read_text().strip()!=run or (base/"touch-route-opt-in").read_text().strip()!=run or (base/"menu-progression-opt-in").read_text().strip()!=run or (base/"pointer-dispatch-opt-in").read_text().strip()!=run or (base/"receiver-entry-opt-in").read_text().strip()!=run:
        raise RuntimeError("opt_in")
    d=root/"original-touch"
    d.mkdir(mode=0o700)
    stream=root/"continuous"
    if not (stream/"selected.log").is_file() or (stream/"capture.json").exists():raise RuntimeError("continuous_not_live")
    # One immutable private dispatch ledger prevents repeat even after uncertain transport.
    ledger=d/"dispatch-attempt"
    menu=json.loads((safe/"menu-build-safe.json").read_text())
    build=json.loads((safe/"touch-build-safe.json").read_text())
    progression_build=json.loads((safe/"progression-build-safe.json").read_text())
    pointer_build=json.loads((safe/"pointer-build-safe.json").read_text())
    receiver_build=json.loads((safe/"receiver-build-safe.json").read_text())
    obb=json.loads((safe/"obb-stage-safe.json").read_text())
    platform=json.loads((safe/"guest-environment-safe.json").read_text())
    start=time.monotonic()
    live=None;point_q=None;watch=None;status="NO_ADMITTED_ORIGINAL_TOUCH_POINT";dispatches=0;success=False
    history_verified=False;progress_verified=False;pointer_verified=False;receiver_verified=False
    source=dict(run_id=run,trial=case,instrumentation_transport_verified=False,android_recent_source_exact=False,dispatch_attempts=0,synthetic_source=True,physical_device_tested=False,original_game=True)
    while time.monotonic()-start<360:
        if (stream/"capture.json").exists():
            status="CONTINUOUS_CAPTURE_ENDED_BEFORE_TOUCH";break
        try:
            before=pid()
            if before is None:time.sleep(2);continue
            if live is None:live=before
            if live!=before:status="ORIGINAL_PID_CHANGED_BEFORE_TOUCH";break
            if not focus():time.sleep(2);continue
            # Observe the OS queue before the latest fresh point candidate.
            os_before=adb("shell","dumpsys","input",timeout=12).decode(errors="replace")
            screen=d/"display.png"
            screen.write_bytes(adb("exec-out","screencap","-p",timeout=15))
            log=adb("logcat","-d","-v","threadtime",timeout=15).decode(errors="replace")
            (d/"before-touch.log").write_text(log)
            focused=focus()
            after=pid()
            t0=time.monotonic()
            now=uptime_ms(adb("shell","cat","/proc/uptime",timeout=8).decode("ascii",errors="ignore"))
            point_q,xy=classify(log,run,before,after,menu,png_size(screen),now,focused)
            watch=scene_classify(log,run,before,after)
            (safe/"touch-point-safe.json").write_text(json.dumps(point_q,sort_keys=True)+"\n")
            (safe/"pre-touch-scene-safe.json").write_text(json.dumps(watch,sort_keys=True)+"\n")
            if after!=live:status="ORIGINAL_PID_CHANGED_BEFORE_TOUCH";break
            if watch["admitted"] and watch["target_scene_seen"]:
                status="ORIGINAL_TARGET_SCENE_ALREADY_OBSERVED";break
            if watch["fatal_count"]:status="ORIGINAL_FATAL_BEFORE_TOUCH";break
            if xy is None or not admit(point_q,watch,live,before,after,build,obb,platform,run):
                time.sleep(1);continue
            # Require the complete same-PID proof prefix to be present in the
            # live collector, not merely a successful logcat dump. A newer
            # blocked/moved sample also vetoes this prospective input.
            full=bounded_read(stream/"selected.log")
            if not pre_history_gate(log,full,run,live,(stream/"capture.json").exists()):
                status="CONTINUOUS_PREFIX_NOT_ADMITTED";time.sleep(.2);continue
            stream_point,stream_xy=classify(full,run,before,after,menu,png_size(screen),now,focused)
            stream_watch=scene_classify(full,run,before,after)
            if stream_xy!=xy or not admit(stream_point,stream_watch,live,before,after,build,obb,platform,run):
                status="CONTINUOUS_POINT_NOT_ADMITTED";time.sleep(.2);continue
            progress=progress_classify(full,run,before,after)
            (safe/"pre-touch-menu-progression-safe.json").write_text(json.dumps(progress,sort_keys=True)+"\n")
            if not progress_gate(progress,progression_build,run):
                status="PRE_TOUCH_PROGRESSION_NOT_ADMITTED";time.sleep(.2);continue
            pointer=pointer_pre_gate(full,run,before,after,pointer_build)
            (safe/"pre-touch-pointer-safe.json").write_text(json.dumps(pointer,sort_keys=True)+"\n")
            if not pointer["admitted"]:
                status="PRE_TOUCH_POINTER_NOT_ADMITTED";time.sleep(.2);continue
            receiver=receiver_pre_gate(full,run,before,after,receiver_build)
            (safe/"pre-touch-receiver-safe.json").write_text(json.dumps(receiver,sort_keys=True)+"\n")
            if not receiver["admitted"]:
                status="PRE_TOUCH_RECEIVER_NOT_ADMITTED";time.sleep(.2);continue
            if not source_pre_gate(full,run,live):
                status="PRE_SOURCE_WITNESS_NOT_ADMITTED";time.sleep(.2);continue
            source_build=json.loads((safe/"source-build-safe.json").read_text())
            if not (source_build.get("run_id")==run and source_build.get("exact_source_annotation") is True):
                status="SOURCE_BUILD_NOT_ADMITTED";break
            if pid()!=live:status="ORIGINAL_PID_CHANGED_BEFORE_TOUCH";break
            if (stream/"capture.json").exists():status="CONTINUOUS_CAPTURE_ENDED_BEFORE_TOUCH";break
            if time.monotonic()-t0>0.9:continue
            # Retain the actual admitted stream prefix privately, once only.
            # It is rechecked against the completed stream after END.
            (d/"admitted-prefix.log").write_text(full)
            point_q,watch=stream_point,stream_watch
            (safe/"touch-point-safe.json").write_text(json.dumps(point_q,sort_keys=True)+"\n")
            (safe/"pre-touch-scene-safe.json").write_text(json.dumps(watch,sort_keys=True)+"\n")
            # A fresh, exact run-bound point is used only on the disposable guest.
            # No coordinates or raw screen/log data enter the safe receipt.
            if time.monotonic()-t0>0.9:continue
            if (stream/"capture.json").exists():status="CONTINUOUS_CAPTURE_ENDED_BEFORE_TOUCH";break
            (d/"point-identity.json").write_text(json.dumps(dict(xy=list(xy),size=list(png_size(screen))))+"\n")
            with ledger.open("x") as f:f.write(run+" "+case+"\n")
            history_verified=True;progress_verified=True;pointer_verified=True;receiver_verified=True
            dispatches=1
            print("RAFT_ORIGINAL_SOURCE_DISPATCH run="+run+" trial="+case+" admitted=true attempts=1 original_game=true",flush=True)
            source["dispatch_attempts"]=1
            try:
                started=time.monotonic()
                raw=adb("shell","am","instrument","-w","-e","run",run,"-e","trial",case,
                    "-e","x",str(xy[0]),"-e","y",str(xy[1]),
                    "com.alwansan.raft.sourceinjector/.SourceInstrumentation",timeout=40).decode(errors="replace")
                tr=transport_receipt(raw)
                source.update(instrumentation_receipt=tr,instrumentation_transport_verified=tr["verified"])
                after_queue=adb("shell","dumpsys","input",timeout=12).decode(errors="replace")
                elapsed=int((time.monotonic()-started)*1000)
                source.update(os_match(os_before,after_queue,xy,"TOUCHSCREEN" if case=="touch" else "MOUSE",elapsed))
                success=bool(tr["verified"])
                status="ORIGINAL_SOURCE_TRANSPORT_SUCCESS" if success else "ORIGINAL_SOURCE_TRANSPORT_UNADMITTED"
            except Exception:
                status="ORIGINAL_SOURCE_TRANSPORT_UNCERTAIN"
            break
        except (RuntimeError,subprocess.TimeoutExpired):
            time.sleep(1)
    q=receipt(run,status,dispatches,success,point_q,watch,history_verified,progress_verified)
    q.update(pre_touch_pointer_verified=pointer_verified,pointer_fixture_run=48705615412,pre_touch_receiver_verified=receiver_verified,receiver_fixture_run=48710946885)
    (safe/"touch-dispatch-safe.json").write_text(json.dumps(q,sort_keys=True)+"\n")
    (d/"pid.json").write_text(json.dumps({"pid":live})+"\n")
    q["trial"]=case
    (safe/"touch-dispatch-safe.json").write_text(json.dumps(q,sort_keys=True)+"\n")
    (safe/"source-transport-safe.json").write_text(json.dumps(source,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_ORIGINAL_SOURCE_TRANSPORT "+json.dumps(source,sort_keys=True))
    print("RAFT_INDEPENDENT_ORIGINAL_TOUCH "+json.dumps(q,sort_keys=True))
    # A rejected gate is valid diagnostic evidence; an uncertain tap is never retried.
    # The original guest observer still classifies subsequent ordinary runtime.

class Controls(unittest.TestCase):
    run_id="123-1"
    def args(self):
        r=self.run_id
        return dict(point=dict(run_id=r,menu_route_ready=True,pid_stable=True,foreground_exact=True,stable_two_samples=True,
            dimensions_exact=True,fresh=True,touch_point_admitted=True,input_injected=False,original_menu_handler_executed=False),
            watch=dict(admitted=True,pid_stable=True,android_observed=True,vulkan_observed=True,target_scene_seen=False,peak_target_scenes=0,fatal_count=0),
            initial=321,before=321,after=321,build=dict(run_id=r,exact_touch_annotation=True),
            obb=dict(run_id=r,api=30,original_obb_staged=True,guest_sha_exact=True,shell_uid_restored=True,policy_changed=False,stages_passed=21),
            platform=dict(android_api=30,installed_primary_abi="arm64-v8a",guest_primary_abi="x86_64",requested_gpu="lavapipe",package_rehash_exact=True),run=r)
    def test_valid(self):self.assertTrue(admit(**self.args()))
    def test_point(self):
        for key in ("menu_route_ready","pid_stable","foreground_exact","stable_two_samples","dimensions_exact","fresh","touch_point_admitted"):
            a=self.args();a["point"][key]=False;self.assertFalse(admit(**a))
        for key in ("input_injected","original_menu_handler_executed"):
            a=self.args();a["point"][key]=True;self.assertFalse(admit(**a))
    def test_runtime(self):
        for key in ("admitted","pid_stable","android_observed","vulkan_observed"):
            a=self.args();a["watch"][key]=False;self.assertFalse(admit(**a))
        for key,value in (("target_scene_seen",True),("peak_target_scenes",1),("fatal_count",1)):
            a=self.args();a["watch"][key]=value;self.assertFalse(admit(**a))
    def test_pid(self):
        for key in ("initial","before","after"):
            a=self.args();a[key]=999;self.assertFalse(admit(**a))
    def test_build(self):
        a=self.args();a["build"]["exact_touch_annotation"]=False;self.assertFalse(admit(**a))
    def test_run(self):
        for key in ("build","point","obb"):
            a=self.args();a[key]["run_id"]="123-2";self.assertFalse(admit(**a))
    def test_obb(self):
        for key,value in (("original_obb_staged",False),("guest_sha_exact",False),("shell_uid_restored",False),("policy_changed",True),("stages_passed",20),("api",35)):
            a=self.args();a["obb"][key]=value;self.assertFalse(admit(**a))
    def test_platform(self):
        for key,value in (("android_api",35),("guest_primary_abi","arm64-v8a"),("installed_primary_abi","x86_64"),("requested_gpu","swiftshader"),("package_rehash_exact",False)):
            a=self.args();a["platform"][key]=value;self.assertFalse(admit(**a))
    def test_no_claim(self):
        a=self.args();q=receipt(self.run_id,"ORIGINAL_TOUCH_TRANSPORT_SUCCESS",1,True,a["point"],a["watch"])
        self.assertEqual(q["dispatch_attempts"],1);self.assertTrue(q["tap_transport_success"])
        for k in ("original_menu_handler_executed","world_entry_verified","actual_gpu_draw_verified","pixel_proof","white_mesh_repair_verified"):self.assertFalse(q[k])
    def test_pre_history(self):
        early="12-10 19:00:00.001 321 322 I Unity : RAFT_PROOF_SCENE_WATCH_READY run=123-1 android=true vulkan=true\n"
        # The actual barrier prefix is fixed by the tested collector.
        from continuous_runtime import PREFIX,TAG
        begin="12-10 19:00:00.001 42 43 I "+TAG+" : "+PREFIX+" run=123-1 phase=BEGIN seq=0\n"
        self.assertTrue(pre_history_gate(early,begin+early,self.run_id,321,False))
        for e,f,p,s in ((early,begin,321,False),(early,early,321,False),
                         (early,begin+early,999,False),(early,begin+early,321,True),
                         (early,begin.replace("123-1","123-2")+early,321,False),
                         (early,begin+begin+early,321,False)):
            self.assertFalse(pre_history_gate(e,f,self.run_id,p,s))
    def test_history_claim(self):
        a=self.args();q=receipt(self.run_id,"ORIGINAL_TOUCH_TRANSPORT_SUCCESS",1,True,a["point"],a["watch"],True)
        self.assertTrue(q["pre_touch_history_verified"])
        self.assertFalse(q["world_entry_verified"] or q["white_mesh_repair_verified"])
    def test_progression_gate(self):
        q=dict(run_id=self.run_id,admitted=True,ready_count=1,idle_samples=2,status="NO_UNITY_TOUCH_BEGIN_OBSERVED",
            baseline=None,after=[],unity_touch_began=False,unity_touch_ended=False,unity_touch_canceled=False,
            last_idle=dict(menu_loaded=True,menu_active=True,route_alive=True,route_active=True,route_interactable=True,receiver_active=True))
        b=dict(run_id=self.run_id,exact_progression_annotation=True)
        self.assertTrue(progress_gate(q,b,self.run_id))
        for k,v in (("admitted",False),("ready_count",2),("idle_samples",0),("unity_touch_began",True),("unity_touch_ended",True),("unity_touch_canceled",True),("baseline",{}),("run_id","123-2")):
            self.assertFalse(progress_gate(dict(q,**{k:v}),b,self.run_id))
        self.assertFalse(progress_gate(dict(q,last_idle=dict(q["last_idle"],route_interactable=False)),b,self.run_id))
        self.assertFalse(progress_gate(q,dict(b,exact_progression_annotation=False),self.run_id))
        self.assertFalse(progress_gate(q,dict(b,run_id="123-2"),self.run_id))
    def test_uncertain(self):
        q=receipt(self.run_id,"ORIGINAL_TOUCH_TRANSPORT_UNCERTAIN",1,False,None,None)
        self.assertEqual(q["dispatch_attempts"],1);self.assertFalse(q["tap_transport_success"])
        self.assertFalse(q["original_menu_handler_executed"])

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    a=parser.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2)
    else:
        try:main()
        except Exception as e:
            code=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r"[a-z_]+",str(e)) else type(e).__name__
            print("RAFT_ORIGINAL_TOUCH_DRIVER_FAILURE kind="+code)
            raise SystemExit(1) from None
