#!/usr/bin/env python3
"""Ordinary Android Home/return lifecycle test for unchanged build 112.
No world creation, guessed game coordinates, privileged access or published images.
"""
import json
import re
import time
import xml.etree.ElementTree as ET

import old_obb_audit as audit
import old_release_startup as startup
import old_release_visual as visual

MENU = "MainMenuScene"
COMPONENT = startup.PACKAGE + "/com.unity3d.player.UnityPlayerActivity"


def admitted_session(records):
    sessions = set()
    for e in records:
        if (e.get("area"), e.get("operation")) == ("startup", "logger.ready"):
            f = startup.fields(e.get("detail",""))
            if f.get("package") == startup.PACKAGE and f.get("version") == startup.READY_VERSION and f.get("unity"):
                sessions.add(e.get("session"))
    sessions.discard(None)
    sessions.discard("")
    return next(iter(sessions)) if len(sessions) == 1 else None


def event_window(records, session, lower, upper=None):
    if not session:
        return []
    return sorted((e for e in records if e.get("session") == session and
                   isinstance(e.get("sequence"),int) and e["sequence"] > lower and
                   (upper is None or e["sequence"] <= upper)), key=lambda e:e["sequence"])


def lifecycle_flags(records):
    return {(e.get("operation"),e.get("detail","").strip().lower()) for e in records
            if e.get("area") == "lifecycle" and e.get("operation") in ("focus","pause")}


def main_frames(records):
    result = set()
    for e in records:
        if (e.get("area"),e.get("operation")) != ("performance","sample"):
            continue
        f = startup.fields(e.get("detail",""))
        if (f.get("scene") == MENU and f.get("frame_window_start_scene") == MENU
                and f.get("frame_window_end_scene") == MENU
                and f.get("frame_window_active_scene_stable","").lower() == "true"
                and f.get("frame_window_content_stable","").lower() == "true"
                and startup.positive(f.get("interval_frames"))):
            result.add(e["sequence"])
    return result


def transition_report(records, session, initial_seq, background_seq):
    bg = lifecycle_flags(event_window(records, session, initial_seq, background_seq))
    fg_records = event_window(records, session, background_seq)
    fg = lifecycle_flags(fg_records)
    resume_ids = [e["sequence"] for e in fg_records if e.get("area")=="lifecycle" and
                  (e.get("operation"), e.get("detail","").strip().lower()) in
                  {("focus","true"),("pause","false")}]
    resumed = {("focus","true"),("pause","false")}.issubset(fg)
    frames = main_frames(event_window(records, session, max(resume_ids))) if resumed and resume_ids else set()
    return dict(focus_lost=("focus","false") in bg, paused=("pause","true") in bg,
                focus_returned=("focus","true") in fg, unpaused=("pause","false") in fg,
                resumed_main_menu_frame_windows=len(frames))


def self_test():
    def event(seq, area, op, detail, session="current"):
        return dict(sequence=seq, area=area, operation=op, detail=detail, session=session)
    sample = ("interval_frames=8; scene=MainMenuScene; frame_window_start_scene=MainMenuScene; "
              "frame_window_end_scene=MainMenuScene; frame_window_active_scene_stable=True; "
              "frame_window_content_stable=True")
    records = [event(11,"lifecycle","focus","False"),event(12,"lifecycle","pause","True"),
               event(21,"lifecycle","pause","False"),event(22,"lifecycle","focus","True"),
               event(23,"performance","sample",sample),event(24,"performance","sample",sample)]
    expected = dict(focus_lost=True,paused=True,focus_returned=True,unpaused=True,
                    resumed_main_menu_frame_windows=2)
    audit.require(transition_report(records,"current",10,20)==expected,"Positive lifecycle control")
    cases = [
        ("foreign_session", [dict(e,session="other") for e in records], 10,20),
        ("stale_background", records,12,20),
        ("resume_missing", [e for e in records if e["sequence"]!=22],10,20),
        ("frames_before_resume", [dict(e,sequence=19) if e["area"]=="performance" else e for e in records],10,20),
        ("wrong_scene", [dict(e,detail=e["detail"].replace(MENU,"Other")) for e in records],10,20),
        ("unstable_scene", [dict(e,detail=e["detail"].replace("stable=True","stable=False")) for e in records],10,20),
        ("zero_frames", [dict(e,detail=e["detail"].replace("interval_frames=8","interval_frames=0")) for e in records],10,20),
    ]
    for label, data, a, b in cases:
        audit.require(transition_report(data,"current",a,b)!=expected,"False positive: "+label)
    print("LIFECYCLE_CONTROLS_PASS positive=1 negative=7",flush=True)
    continuity_self_test()


def menu_accessibility():
    # Discovery only. Unity may expose no accessibility elements; do not infer
    # positions or click. Never print the raw tree or unrestricted text.
    path="/data/local/tmp/raft-qa-menu-access.xml"
    labels={"new world","load world","play","new game","continue","settings","options"}
    try:
        startup.command("shell","rm","-f",path)
        rc,_=startup.command("shell","uiautomator","dump",path,timeout=35)
        if rc:
            return dict(status="dump_unavailable",rc=rc)
        rc,size=startup.command("shell","stat","-c","%s",path)
        if rc or not size.strip().isdecimal() or int(size.strip())>2*1024**2:
            return dict(status="unavailable_size")
        rc,xml=startup.command("exec-out","cat",path)
        if rc or len(xml)>2*1024**2 or "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
            return dict(status="unavailable_xml")
        try:
            root=ET.fromstring(xml)
        except ET.ParseError:
            return dict(status="malformed_xml")
        nodes=[n for n in root.iter("node") if n.get("package")==startup.PACKAGE]
        actions=[n for n in nodes if n.get("enabled")=="true" and n.get("clickable")=="true"]
        known=sorted({v for n in actions for a in ("text","content-desc")
                      if (v:=n.get(a,"").strip().casefold()) in labels})
        return dict(status="readable",target_nodes=len(nodes),clickable_target_nodes=len(actions),
                    known_menu_labels=known)
    finally:
        startup.command("shell","rm","-f",path)



def pid_probe():
    # Unlike startup.pids(), retain transport failure vs a successful query
    # returning no running PID. Never interpret an offline guest as app death.
    rc, state = startup.command("get-state", timeout=10)
    state = state.strip()
    if rc or state != "device":
        return "transport_unavailable", set()
    rc, raw = startup.command("shell","pidof",startup.PACKAGE,timeout=15)
    values = {v for v in raw.split() if v.isdecimal()}
    if rc == 0 and values:
        return "running", values
    if rc == 1 and not raw.strip():
        rc2, check = startup.command("get-state",timeout=10)
        if rc2 == 0 and check.strip() == "device":
            return "not_running", set()
    return "query_unavailable", set()


def continuity(initial, status, current, admitted, access, expected):
    if status == "running" and current != initial:
        return "pid_changed"
    if status == "not_running":
        return "pid_absent"
    if access == "readable" and admitted and admitted != expected:
        return "session_changed"
    if status != "running" or access != "readable" or not admitted:
        return "unavailable"
    return "same"


def emulator_health():
    # Report only bounded status facts, not raw device/emulator output.
    from pathlib import Path
    import os
    from collections import Counter
    rc, state = startup.command("get-state",timeout=10)
    _, serials = startup.command("devices",timeout=10)
    expected = next((line.split()[1] for line in serials.splitlines()
                     if line.startswith("emulator-5554\t") and len(line.split())>=2),None)
    log = Path(os.environ.get("RUNNER_TEMP","/tmp")) / "obb-emulator.log"
    markers = Counter()
    if log.is_file():
        with log.open("rb") as f:
            f.seek(max(0,log.stat().st_size-256*1024))
            tail=f.read().decode("utf-8","replace")
        for name, pattern in {
            "fatal":r"\bfatal\b", "segfault":r"segmentation fault|SIGSEGV",
            "oom":r"out of memory|oom.kill", "graphics":r"Vulkan.*(?:error|fail)|EGL.*(?:error|fail)",
            "shutdown":r"shutting down|shutdown requested", "adb_offline":r"device offline",
        }.items():
            markers[name]=len(re.findall(pattern,tail,re.I))
    return dict(adb_state_rc=rc,adb_device=(state.strip()=="device" and rc==0),
                expected_serial_state=expected if expected in ("device","offline","unauthorized") else "absent_or_unknown",
                emulator_log_marker_counts=dict(markers))


def capture_resumed(initial_pids):
    # A screenshot is optional evidence until the verified app owns the
    # foreground. Preserve independent lifecycle facts even if ADB fails.
    import subprocess
    attempts=[]
    for _ in range(5):
        status,pids=pid_probe()
        if status!="running" or pids!=initial_pids:
            attempts.append(status)
            time.sleep(3)
            continue
        pre=visual.surface_state()
        if not (pre["window_focused"] and pre["activity_resumed"] and pre["app_surfaceview_layer_count"]>0):
            attempts.append("no_foreground_context")
            time.sleep(3)
            continue
        try:
            screen,_=visual.capture()
        except (subprocess.SubprocessError,ValueError,OSError) as exc:
            attempts.append(type(exc).__name__+":"+str(getattr(exc,"returncode","unavailable")))
            time.sleep(3)
            continue
        post=visual.surface_state()
        status,pids=pid_probe()
        if (status=="running" and pids==initial_pids and post["window_focused"]
                and post["activity_resumed"] and post["app_surfaceview_layer_count"]>0):
            return screen,True,attempts
        attempts.append("post_context_unverified")
        time.sleep(3)
    return None,False,attempts


def continuity_self_test():
    initial={"123"}
    cases=[
        ("same", "running", {"123"}, "s", "readable", "same"),
        ("offline", "transport_unavailable", set(), None, "not_accessible_or_not_created", "unavailable"),
        ("unreadable_log", "running", {"123"}, None, "not_accessible_or_not_created", "unavailable"),
        ("query_failed", "query_unavailable", set(), "s", "readable", "unavailable"),
        ("actual_pid_changed", "running", {"124"}, "s", "readable", "pid_changed"),
        ("actual_pid_absent", "not_running", set(), "s", "readable", "pid_absent"),
        ("actual_session_changed", "running", {"123"}, "other", "readable", "session_changed"),
    ]
    for label,status,ids,session,access,expected in cases:
        audit.require(continuity(initial,status,ids,session,access,"s")==expected,"Continuity control: "+label)
    print("LIFECYCLE_CONTINUITY_CONTROLS_PASS count="+str(len(cases)),flush=True)

def observe():
    initial_pids=startup.pids()
    audit.require(len(initial_pids)==1,"No unique initial PID")
    audit.require(visual.surface_state()["window_focused"],"No initial game focus")
    records,access=startup.get_records()
    session=admitted_session(records)
    audit.require(access=="readable" and session and startup.summarize(records)["obb_samples"],
                  "No admitted application session")
    audit.require(main_frames(event_window(records,session,0)),"No stable MainMenuScene frame window")
    print("MENU_ACCESSIBILITY_DISCOVERY "+json.dumps(menu_accessibility(),sort_keys=True),flush=True)
    # Recheck after UIAutomator (which may temporarily alter focus).
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        if startup.pids()==initial_pids and visual.surface_state()["window_focused"]:
            break
        time.sleep(3)
    audit.require(startup.pids()==initial_pids and visual.surface_state()["window_focused"],
                  "Focus/PID lost during accessibility observation")
    records,access=startup.get_records()
    audit.require(admitted_session(records)==session,"Session changed before Home")
    initial_seq=max(e["sequence"] for e in event_window(records,session,0))
    rc,_=startup.command("shell","input","keyevent","KEYCODE_HOME")
    audit.require(rc==0,"Home command failed")
    print("LIFECYCLE_HOME_REQUEST rc=0",flush=True)
    deadline=time.monotonic()+90
    background=False
    background_seq=initial_seq
    while time.monotonic()<deadline:
        if startup.pids()!=initial_pids:
            break
        records,_=startup.get_records()
        later=event_window(records,session,initial_seq)
        if later:
            background_seq=max(background_seq,later[-1]["sequence"])
        flags=lifecycle_flags(later)
        if (not startup.resumed() and {("pause","true"),("focus","false")}.issubset(flags)):
            background=True
            break
        time.sleep(3)
    alive_before_return=startup.pids()==initial_pids
    print("LIFECYCLE_BACKGROUND "+json.dumps(dict(background_observed=background,
          same_pid=alive_before_return, sequence_boundary=background_seq),sort_keys=True),flush=True)
    # Return normally to the installed launcher, no force-stop or app data change.
    rc,result=startup.command("shell","am","start","-W","-a","android.intent.action.MAIN",
                              "-c","android.intent.category.LAUNCHER","-n",COMPONENT,timeout=120)
    print("LIFECYCLE_RETURN_REQUEST rc="+str(rc),flush=True)
    deadline=time.monotonic()+180
    report={}
    same_session=False
    observations={}
    missing_streak=0
    records_by_id={}
    while time.monotonic()<deadline:
        status,current=pid_probe()
        records,access=startup.get_records() if status=="running" else ([],"transport_unavailable")
        admitted=admitted_session(records)
        check=continuity(initial_pids,status,current,admitted,access,session)
        observations[check]=observations.get(check,0)+1
        if check=="same":
            same_session=True
            for e in records:
                records_by_id[(e["session"],e["sequence"])]=e
            report=transition_report(records_by_id.values(),session,initial_seq,background_seq)
        elif check in ("pid_changed","session_changed"):
            same_session=False
            print("LIFECYCLE_CONFIRMED_IDENTITY_CHANGE kind="+check,flush=True)
            break
        # Two successful no-PID queries are required before classifying
        # disappearance. Unavailable transport/logs remain unknown.
        missing_streak=missing_streak+1 if check=="pid_absent" else 0
        print("LIFECYCLE_RETURN_POLL "+json.dumps(dict(status=status,continuity=check,
              diagnostic_access=access,**report),sort_keys=True),flush=True)
        if missing_streak>=2:
            print("LIFECYCLE_PID_ABSENT_CONFIRMED",flush=True)
            break
        if (check=="same" and startup.resumed() and report.get("focus_returned")
                and report.get("unpaused") and report.get("resumed_main_menu_frame_windows",0)>=2):
            break
        time.sleep(5)
    print("LIFECYCLE_TRANSPORT_HEALTH "+json.dumps(emulator_health(),sort_keys=True),flush=True)
    screen,foreground,capture_attempts=capture_resumed(initial_pids)
    final_status,final_pids=pid_probe()
    final_records,final_access=startup.get_records() if final_status=="running" else ([],"transport_unavailable")
    final_session=admitted_session(final_records)
    same_session=final_access=="readable" and final_session==session
    if same_session:
        for e in final_records:
            records_by_id[(e["session"],e["sequence"])]=e
        report=transition_report(records_by_id.values(),session,initial_seq,background_seq)
    same_pid=alive_before_return and final_status=="running" and final_pids==initial_pids
    print("LIFECYCLE_RESUME_OBSERVATION "+json.dumps(dict(
          **report, same_pid=same_pid,same_session=same_session,
          foreground_surface=foreground,screen_nonuniform=bool(screen and screen["nonuniform"]),
          screen_rgb_sha256=screen["rgb_sha256"] if screen else None,
          capture_attempts=capture_attempts,continuity_observations=observations,
          final_pid_query=final_status,final_diagnostic_access=final_access),sort_keys=True),flush=True)
    passed=(background and rc==0 and same_pid and same_session and foreground
            and screen and screen["nonuniform"] and report.get("focus_lost") and report.get("paused")
            and report.get("focus_returned") and report.get("unpaused")
            and report.get("resumed_main_menu_frame_windows",0)>=2
            and not observations.get("pid_changed") and not observations.get("session_changed")
            and missing_streak<2)
    print("HISTORICAL_LIFECYCLE_GATES build=112 "
          f"background_resume_verified={str(bool(passed)).lower()} "
          "world_entry_verified=false gameplay_verified=false screenshots_published=false",flush=True)
    audit.require(passed,"Lifecycle evidence gates not established")
