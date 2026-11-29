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
    deadline=time.monotonic()+120
    report={}
    same_session=False
    while time.monotonic()<deadline:
        records,_=startup.get_records()
        report=transition_report(records,session,initial_seq,background_seq)
        same_session=admitted_session(records)==session
        if startup.pids()!=initial_pids or not same_session:
            break
        if (startup.resumed() and report["focus_returned"] and report["unpaused"]
                and report["resumed_main_menu_frame_windows"]>=2):
            break
        time.sleep(5)
    pre=visual.surface_state()
    screen,_=visual.capture()
    post=visual.surface_state()
    foreground=all(x["window_focused"] and x["activity_resumed"]
                   and x["app_surfaceview_layer_count"]>0 for x in (pre,post))
    same_pid=alive_before_return and startup.pids()==initial_pids
    print("LIFECYCLE_RESUME_OBSERVATION "+json.dumps(dict(
          **report, same_pid=same_pid,same_session=same_session,
          foreground_surface=foreground,screen_nonuniform=screen["nonuniform"],
          screen_rgb_sha256=screen["rgb_sha256"]),sort_keys=True),flush=True)
    passed=(background and rc==0 and same_pid and same_session and foreground
            and screen["nonuniform"] and report.get("focus_lost") and report.get("paused")
            and report.get("focus_returned") and report.get("unpaused")
            and report.get("resumed_main_menu_frame_windows",0)>=2)
    print("HISTORICAL_LIFECYCLE_GATES build=112 "
          f"background_resume_verified={str(bool(passed)).lower()} "
          "world_entry_verified=false gameplay_verified=false screenshots_published=false",flush=True)
    audit.require(passed,"Lifecycle evidence gates not established")
