#!/usr/bin/env python3
"""Drive one authored fixture tap only. All logs/coordinates stay private."""
import json
import os
import re
import subprocess
import time
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
from clients.IN_GAME_PROOF.menu_route_receipt import guest_receipt
from clients.IN_GAME_PROOF.touch_menu_receipt import classify,focus_exact,png_size,uptime_ms
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from menu_progression_receipt import classify as progression
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"click-dispatch"))
from pointer_dispatch_receipt import classify as pointer_dispatch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"receiver-entry"))
from receiver_entry_receipt import classify as receiver_entry
from pointer_lineage_receipt import classify as pointer_lineage

PKG="com.alwansan.raft.proofcanary"
ADB=["adb","-s","emulator-5554"]

def adb(*args,timeout=20):
    p=subprocess.run(ADB+list(args),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode: raise RuntimeError("adb_phase_failed")
    return p.stdout

def pid():
    p=adb("shell","pidof",PKG,timeout=8).decode("ascii",errors="ignore").strip()
    return int(p) if re.fullmatch(r"[1-9][0-9]*",p) else None

def focus():
    return focus_exact(adb("shell","dumpsys","window",timeout=10).decode(errors="replace"),PKG)

def messages(log,live,run):
    rows=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or int(m[1])!=live or m[2].strip()!="Unity":continue
        v=m[3].strip()
        if v.startswith(("RAFT_TOUCH_FIXTURE_","RAFT_PRIVATE_TOUCH_SAMPLE")):rows.append(v)
    return rows

def negative_controls(rows,run):
    phases=[];neg=[];blocked=[0,0]
    for v in rows:
        m=re.fullmatch(r"RAFT_TOUCH_FIXTURE_PHASE run="+run+r" state=(OVERLAY|DISABLED|OPEN) calls=0 fixture_only=true",v)
        if m:
            phases.append(m[1]);continue
        m=re.fullmatch(r"RAFT_TOUCH_FIXTURE_NEGATIVE run="+run+r" state=(OVERLAY|DISABLED) binding=true top_hit=(OVERLAY|BUTTON) interactable=(true|false) fixture_only=true",v)
        if m:
            neg.append(tuple(m.groups()));continue
        if v.startswith("RAFT_TOUCH_FIXTURE_PHASE ") or v.startswith("RAFT_TOUCH_FIXTURE_NEGATIVE "):return False
        if v.startswith("RAFT_TOUCH_FIXTURE_CALL ") or v.startswith("RAFT_TOUCH_FIXTURE_RESULT "):return False
        if v.startswith("RAFT_PRIVATE_TOUCH_SAMPLE "):
            if phases==["OVERLAY"] or phases==["OVERLAY","DISABLED"]:
                if not v.endswith("state=BLOCKED"):return False
                blocked[len(phases)-1]+=1
    return phases==["OVERLAY","DISABLED","OPEN"] and neg==[("OVERLAY","OVERLAY","true"),("DISABLED","BUTTON","false")] and min(blocked)>=2

def main():
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    mode=os.environ["PROOF_FIXTURE_MODE"]
    if mode not in ("effect","no_effect"):raise RuntimeError("fixture_mode")
    if not RUN.fullmatch(run):raise RuntimeError("run_identity")
    if os.environ.get("GITHUB_REPOSITORY")!="alwansan/raf" or os.environ.get("GITHUB_REF")!="refs/heads/experiment/raft-in-game-proof":raise RuntimeError("scope")
    d=Path("proof-native-private/touch-guest")
    safe=Path(os.environ["RUNNER_TEMP"])/"touch-safe"
    build=json.loads((safe/"menu-build.json").read_text())
    started=time.monotonic()
    live=None
    attempt=0
    q={}
    # Only the authored APK is present in this workflow. Never fall back to
    # guessed positions or a second tap after any dispatch.
    while time.monotonic()-started<190:
        attempt+=1
        try:
            before=pid()
            if before is None or not focus():time.sleep(2);continue
            if live is None:live=before
            if live!=before:raise RuntimeError("fixture_pid_changed")
            screen=d/"display.png"
            screen.write_bytes(adb("exec-out","screencap","-p",timeout=15))
            log=adb("logcat","-d","-v","threadtime",timeout=15).decode(errors="replace")
            (d/"before-tap.log").write_text(log)
            after_focus=focus()
            after=pid()
            t0=time.monotonic()
            now=uptime_ms(adb("shell","cat","/proc/uptime",timeout=8).decode("ascii",errors="ignore"))
            q,point=classify(log,run,before,after,build,png_size(screen),now,after_focus)
            (safe/"point.json").write_text(json.dumps(q,sort_keys=True)+"\n")
            if point is None or not negative_controls(messages(log,live,run),run):
                time.sleep(1);continue
            if pid()!=live or time.monotonic()-t0>0.9:continue
            # This is the sole normal Android input dispatch in the fixture.
            # Do not print its arguments; never retry an uncertain dispatch.
            print("RAFT_INDEPENDENT_TOUCH_POINT "+json.dumps(q,sort_keys=True),flush=True)
            print("RAFT_TOUCH_FIXTURE_DISPATCH run="+run+" admitted=true negative_controls=true attempts=1 fixture_only=true",flush=True)
            try:adb("shell","input","touchscreen","tap",str(point[0]),str(point[1]),timeout=10)
            except Exception:raise RuntimeError("single_tap_transport_failed") from None
            break
        except RuntimeError as e:
            if str(e) in ("fixture_pid_changed","single_tap_transport_failed"):raise
            time.sleep(1)
        except subprocess.TimeoutExpired:
            time.sleep(1)
    else:
        print("RAFT_TOUCH_FIXTURE_NO_POINT "+json.dumps(q,sort_keys=True),flush=True)
        raise RuntimeError("no_fresh_admitted_fixture_point")
    end=time.monotonic()+35
    result=None
    while time.monotonic()<end:
        if pid()!=live:raise RuntimeError("fixture_pid_changed_after_tap")
        log=adb("logcat","-d","-v","threadtime",timeout=15).decode(errors="replace")
        (d/"after-tap.log").write_text(log)
        rows=messages(log,live,run)
        results=[v for v in rows if v.startswith("RAFT_TOUCH_FIXTURE_RESULT ")]
        calls=[v for v in rows if v.startswith("RAFT_TOUCH_FIXTURE_CALL ")]
        if results:
            if len(results)!=1 or calls!=["RAFT_TOUCH_FIXTURE_CALL run="+run+" count=1 exact_argument=true fixture_only=true"]:
                raise RuntimeError("fixture_call_count")
            m=re.fullmatch(r"RAFT_TOUCH_FIXTURE_RESULT run="+run+r" calls=1 wrong_arguments=0 began=([0-9]+) ended=([0-9]+) canceled=0 android=true vulkan=true fixture_only=true",results[0])
            if not m:raise RuntimeError("fixture_result_shape")
            result=(int(m[1]),int(m[2]))
            if result!=(1,1):raise RuntimeError("fixture_touch_phases")
            if pid()!=live:raise RuntimeError("fixture_pid_changed_after_result")
            break
        time.sleep(1)
    if result is None:raise RuntimeError("fixture_result_missing")
    # Check one final settled snapshot; a later duplicate receiver call fails.
    time.sleep(3)
    before=pid()
    log=adb("logcat","-d","-v","threadtime",timeout=15).decode(errors="replace")
    (d/"after-tap.log").write_text(log)
    after=pid()
    if before!=live or after!=live:raise RuntimeError("fixture_pid_changed_final")
    final=guest_receipt(log,run,before,after,build)
    if not final["menu_route_ready_admitted"]:raise RuntimeError("fixture_final_menu_or_fatal")
    rows=messages(log,live,run)
    if [v for v in rows if v.startswith("RAFT_TOUCH_FIXTURE_CALL ")]!=["RAFT_TOUCH_FIXTURE_CALL run="+run+" count=1 exact_argument=true fixture_only=true"]:
        raise RuntimeError("fixture_final_call_count")
    if len([v for v in rows if v.startswith("RAFT_TOUCH_FIXTURE_RESULT ")])!=1:
        raise RuntimeError("fixture_final_result_count")
    proof=progression(log,run,before,after)
    (safe/"progression.json").write_text(json.dumps(proof,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_MENU_PROGRESSION "+json.dumps(proof,sort_keys=True),flush=True)
    if not (proof["admitted"] and proof["ready_count"]==1 and proof["unity_touch_began"] and proof["unity_touch_ended"]
            and proof["began_exact_hit"] and proof["ended_exact_hit"] and not proof["unity_touch_canceled"]
            and proof["after_samples"]>=3 and proof["baseline"]["selectable"]==1
            and not proof["baseline"]["argument_active"] and not proof["original_menu_handler_executed"]
            and not proof["world_entry_verified"]):
        raise RuntimeError("fixture_progression_not_admitted")
    effect=mode=="effect"
    if not (proof["argument_activated"]==effect and proof["selectable_set_changed"]==effect and proof["ui_state_changed"]==effect
            and all(p["selectable"]==(3 if effect else 1) and p["buttons"]==(3 if effect else 1)
                    and p["added"]==(2 if effect else 0) and p["removed"]==0 and p["argument_active"]==effect
                    and p["menu_active"] and p["route_interactable"] for p in proof["after"])):
        raise RuntimeError("fixture_effect_mismatch")
    pointer=pointer_dispatch(log,run,before,after)
    (safe/"pointer-dispatch.json").write_text(json.dumps(pointer,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_POINTER_DISPATCH "+json.dumps(pointer,sort_keys=True),flush=True)
    if not (pointer["admitted"] and pointer["status"]=="POINTER_CACHE_UNSUPPORTED_OR_UNAVAILABLE"
            and all(s["module"]=="OTHER" and not s["cache"] and not s["input_override"] for s in pointer["states"])
            and not pointer["click_dispatch_verified"] and not pointer["original_menu_handler_executed"]):
        raise RuntimeError("fixture_legacy_pointer_not_admitted")
    lineage=pointer_lineage(log,run,before,after)
    (safe/"pointer-lineage.json").write_text(json.dumps(lineage,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_INPUT_LINEAGE "+json.dumps(lineage,sort_keys=True),flush=True)
    if not (lineage["admitted"] and lineage["status"]=="EXACT_INHERITED_PRESS_ELIGIBLE_RELEASED"
            and all(s["lineage"]=="DERIVED_STANDALONE" and s["origin"]=="PLAYER_SCRIPT"
                    and s["process_origin"]=="UGUI" and s["cache_state"]=="READABLE" for s in lineage["states"])
            and not lineage["click_dispatch_verified"] and not lineage["original_menu_handler_executed"]):
        raise RuntimeError("fixture_inherited_cache_not_admitted")
    entry=receiver_entry(log,run,before,after)
    (safe/"receiver-entry.json").write_text(json.dumps(entry,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_RECEIVER_ENTRY "+json.dumps(entry,sort_keys=True),flush=True)
    if not (entry["admitted"] and entry["status"]=="ONE_EXACT_RECEIVER_ENTRY_AFTER_TOUCH_END"
            and entry["other_receiver_entries"]==entry["target_entries"]==entry["exact_after_end"]==1
            and not entry["caller_identity_verified"] and not entry["original_menu_handler_executed"]):
        raise RuntimeError("fixture_receiver_entry_not_admitted")
    # The authored decoy's own marker independently cross-checks that
    # the distinct instance really executed the instrumented method.
    decoy=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if m and int(m[1])==live and m[2].strip()=="Unity" and m[3].strip().startswith("RAFT_RECEIVER_DECOY "):
            decoy.append(m[3].strip())
    if decoy!=["RAFT_RECEIVER_DECOY run="+run+" fixture_only=true"]:
        raise RuntimeError("fixture_decoy_marker")
    receipt=dict(run_id=run,mode=mode,receiver_effect_observed=effect,entry_observed=True,distinct_receiver_rejected=True,fixture_only=True,api=30,requested_gpu="lavapipe",android_observed=True,vulkan_observed=True,
        stable_pid=True,overlay_blocked=True,disabled_blocked=True,point_admitted=True,taps=1,receiver_calls=1,
        exact_argument=True,touch_began=result[0],touch_ended=result[1],touch_canceled=0,original_game=False,
        original_menu_handler_executed=False,world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)
    (safe/"touch-result.json").write_text(json.dumps(receipt,sort_keys=True)+"\n")
    print("RAFT_TOUCH_FIXTURE_PASS "+json.dumps(receipt,sort_keys=True))

if __name__=="__main__":
    try:main()
    except Exception as e:
        code=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r"[a-z_]+",str(e)) else type(e).__name__
        print("RAFT_TOUCH_FIXTURE_DRIVER_FAILURE kind="+code)
        raise SystemExit(1) from None
