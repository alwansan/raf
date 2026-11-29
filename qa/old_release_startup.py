#!/usr/bin/env python3
"""Observe unchanged build 112's ordinary launch and its own existing diagnostics.
No game interaction, privileged access, raw logs, screenshots or game artifacts.
"""
import json
import re
import subprocess
import sys
import time

import old_obb_audit as audit
import old_obb_guest as guest

PACKAGE = guest.PACKAGE
LOGDIR = "/sdcard/Android/data/" + PACKAGE + "/files/raft-logs"
READY_VERSION = "1.1.01"
STARTUP_MARKER = "RAFT_ANDROID_DEVICE_TEST earlyStartupCandidate=true gameplayVerified=false"
FILE_PATTERN = re.compile(r"raft-[A-Za-z0-9_.-]+-[0-9]{4}\.jsonl")


def fields(text):
    result = {}
    for part in text.split(";"):
        if "=" in part:
            key, val = part.strip().split("=", 1)
            if key in result:
                return {}
            result[key] = val
    return result


def positive(value):
    return isinstance(value, str) and value.isdecimal() and int(value) > 0


def summarize(records):
    # Only events in a session with the exact package and version logger-ready
    # marker are eligible; never treat arbitrary log text as a positive result.
    sessions = set()
    for event in records:
        if (event.get("area"), event.get("operation")) == ("startup", "logger.ready"):
            f = fields(event.get("detail", ""))
            if f.get("package") == PACKAGE and f.get("version") == READY_VERSION and f.get("unity"):
                sessions.add(event.get("session"))
    sessions.discard(None)
    sessions.discard("")
    valid = [e for e in records if e.get("session") in sessions]
    obb = set()
    failures = set()
    scenes = set()
    frames = set()
    for e in valid:
        area, op = e.get("area"), e.get("operation")
        detail = e.get("detail", "")
        f = fields(detail)
        key = (e.get("session"), e.get("sequence"))
        if (area, op) == ("storage", "obb.unity_zip_read_sample"):
            if (f.get("installed_version_code") == "112"
                    and f.get("status") == "unity_zip_first_byte_readable"
                    and f.get("error_type") == "none"
                    and f.get("obb_bytes") == str(audit.TOTAL)
                    and positive(f.get("zip_entries"))
                    and positive(f.get("unity_data_entries"))
                    and f.get("unity_zip_first_byte_read") == "true"
                    and f.get("unity_engine_resource_load_verified") == "false"):
                obb.add((int(f["zip_entries"]), int(f["unity_data_entries"])))
            else:
                failures.add(key)
        elif (area, op) == ("storage", "obb.unity_zip_read_probe_unavailable"):
            failures.add(key)
        elif (area, op) == ("scene", "loaded"):
            if "; mode=" in detail:
                scenes.add(key)
        elif (area, op) == ("performance", "sample"):
            if positive(f.get("interval_frames")):
                frames.add(key)
    return dict(ready_sessions=len(sessions), obb_samples=sorted(obb),
                obb_nonpositive=len(failures), scene_loaded_events=len(scenes),
                positive_frame_windows=len(frames))


def self_test():
    def event(area, operation, detail, session="fresh", sequence=1):
        return dict(area=area, operation=operation, detail=detail, session=session, sequence=sequence)
    ready = event("startup", "logger.ready", f"version={READY_VERSION}; unity=2021.3; package={PACKAGE}")
    data = ("installed_version_code=112; status=unity_zip_first_byte_readable; error_type=none; "
            f"obb_bytes={audit.TOTAL}; zip_entries=39; unity_data_entries=12; "
            "unity_zip_first_byte_read=true; unity_engine_resource_load_verified=false")
    obb = event("storage", "obb.unity_zip_read_sample", data, sequence=2)
    s = summarize([ready, obb, event("scene", "loaded", "fixture; mode=Single", sequence=3),
                   event("performance", "sample", "interval_frames=23; fps=4.6", sequence=4)])
    audit.require(s["obb_samples"] == [(39, 12)] and s["scene_loaded_events"] == 1
                  and s["positive_frame_windows"] == 1, "Positive classifier control failed")
    variants = [
        ("no_ready", [obb]),
        ("wrong_session", [ready, dict(obb, session="other")]),
        ("wrong_version", [ready, dict(obb, detail=data.replace("version_code=112", "version_code=89"))]),
        ("wrong_size", [ready, dict(obb, detail=data.replace(str(audit.TOTAL), "42"))]),
        ("read_false", [ready, dict(obb, detail=data.replace("first_byte_read=true", "first_byte_read=false"))]),
        ("text_only", [ready, event("unity", "Log", data, sequence=2)]),
        ("duplicate_field", [ready, dict(obb, detail=data + "; installed_version_code=89")]),
    ]
    for label, records in variants:
        audit.require(not summarize(records)["obb_samples"], "False positive " + label)
        print("STARTUP_CONTROL_REJECTED " + label)
    print("STARTUP_CLASSIFIER_CONTROLS_PASS positive=1 negative=7", flush=True)


def command(*args, timeout=30):
    try:
        p = subprocess.run(["adb", *args], capture_output=True, text=True,
                           errors="replace", timeout=timeout)
        return p.returncode, p.stdout.replace("\r", "")
    except subprocess.TimeoutExpired:
        return -1, ""


def get_records():
    rc, names = command("shell", "ls", "-1", LOGDIR)
    if rc:
        return [], "not_accessible_or_not_created"
    names = sorted(n for n in names.splitlines() if FILE_PATTERN.fullmatch(n))
    if len(names) > 16:
        return [], "log_segment_limit"
    records = {}
    read = 0
    for name in names:
        path = LOGDIR + "/" + name
        rc, length = command("shell", "stat", "-c", "%s", path)
        if rc or not length.strip().isdecimal() or int(length.strip()) > 8 * 1024**2:
            continue
        rc, raw = command("exec-out", "cat", path)
        if rc:
            continue
        read += 1
        for line in raw.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if (isinstance(e, dict) and isinstance(e.get("session"), str)
                    and isinstance(e.get("sequence"), int)
                    and isinstance(e.get("detail"), str)):
                records[(e["session"], e["sequence"])] = e
    return list(records.values()), "readable" if read else "no_readable_segments"


def pids():
    rc, raw = command("shell", "pidof", PACKAGE)
    return {p for p in raw.split() if p.isdecimal()} if rc == 0 else set()


def resumed():
    rc, raw = command("shell", "dumpsys", "activity", "activities")
    return rc == 0 and any(PACKAGE + "/" in line and
                           ("topResumedActivity" in line or "mResumedActivity" in line)
                           for line in raw.splitlines())


def observe():
    # Fresh installation already admitted exact APK+OBB bytes. Do not use
    # permissions, root, run-as, hooks or modified application binaries.
    audit.require(not pids(), "Unexpected running app before ordinary launch")
    rc, existing = command("shell", "ls", "-1", LOGDIR)
    audit.require(rc != 0 or not any(FILE_PATTERN.fullmatch(n) for n in existing.splitlines()),
                  "Unexpected old application diagnostics in fresh guest")
    rc, resolution = command("shell", "cmd", "package", "resolve-activity",
                             "--brief", "-a", "android.intent.action.MAIN",
                             "-c", "android.intent.category.LAUNCHER", PACKAGE)
    component = resolution.strip().splitlines()[-1] if resolution.strip() else ""
    audit.require(rc == 0 and re.fullmatch(re.escape(PACKAGE) + r"/[A-Za-z0-9_.$]+", component),
                  "No valid published launcher component")
    audit.require(command("logcat", "-b", "main", "-b", "system", "-b", "crash", "-c")[0] == 0,
                  "Unable to clear disposable guest log buffers")
    command("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    command("shell", "wm", "dismiss-keyguard")
    print("APP_LAUNCH_REQUEST component=" + component, flush=True)
    rc, result = command("shell", "am", "start", "-W", "-n", component, timeout=120)
    start_ok = rc == 0 and bool(re.search(r"^Status:\s*ok\s*$", result, re.M))
    print("APP_ACTIVITY_START status_ok=" + str(start_ok).lower() + " command_rc=" + str(rc), flush=True)
    seen = set()
    marker_seen = False
    ever_resumed = False
    accumulated = {}
    log_state = "not_observed"
    deadline = time.monotonic() + 180
    while True:
        current = pids()
        seen.update(current)
        ever_resumed |= resumed()
        for pid in seen:
            log_rc, raw = command("logcat", "-d", "-b", "main", "-v", "threadtime", "--pid", pid)
            if log_rc == 0:
                # The exact marker comes from the pinned source's BeforeSceneLoad
                # hook. Only a Unity tag and an exact message count.
                marker_seen |= any(re.search(r"\bI Unity\s*:\s*" + re.escape(STARTUP_MARKER) + r"\s*$", l)
                                   for l in raw.splitlines())
        records, state = get_records()
        if state == "readable" or log_state != "readable":
            log_state = state
        for e in records:
            accumulated[(e["session"], e["sequence"])] = e
        summary = summarize(accumulated.values())
        if time.monotonic() >= deadline:
            break
        if (current and ever_resumed and summary["obb_samples"]
                and summary["scene_loaded_events"] and summary["positive_frame_windows"] >= 2):
            break
        time.sleep(10)
    final_pids = pids()
    final_resumed = resumed()
    # Count exact known path warning categories without printing raw log lines.
    main_warnings, patch_warnings = set(), set()
    crash_seen = False
    for pid in seen:
        rc, raw = command("logcat", "-d", "-b", "main", "-b", "crash", "-v", "threadtime", "--pid", pid)
        if rc:
            continue
        for line in raw.splitlines():
            if "Unable to load GUID" in line:
                if audit.OBB in line:
                    main_warnings.add(line)
                if "patch.112." + PACKAGE + ".obb" in line:
                    patch_warnings.add(line)
            if "FATAL EXCEPTION" in line or "Fatal signal" in line:
                crash_seen = True
    print("APP_STARTUP_OBSERVATION " + json.dumps(dict(
        activity_start_ok=start_ok, app_process_seen=bool(seen), app_process_alive=bool(final_pids),
        activity_resumed_seen=ever_resumed, activity_resumed_final=final_resumed,
        unity_before_scene_marker=marker_seen, diagnostic_access=log_state,
        main_obb_guid_warning_count=len(main_warnings), optional_patch_guid_warning_count=len(patch_warnings),
        app_pid_fatal_marker_seen=crash_seen, **summary), sort_keys=True), flush=True)
    # A source-attributed managed sample is actual app-side OBB read evidence,
    # but cannot prove Unity's internal engine resource loader or world entry.
    app_read = bool(summary["obb_samples"])
    unity_managed = bool(summary["ready_sessions"]) or marker_seen
    scene_loaded = summary["scene_loaded_events"] > 0
    print("HISTORICAL_STARTUP_GATES build=112 launch_requested=true "
          f"activity_start_ok={str(start_ok).lower()} "
          f"app_obb_read_verified={str(app_read).lower()} "
          f"unity_managed_started={str(unity_managed).lower()} "
          f"unity_scene_loaded={str(scene_loaded).lower()} "
          "unity_engine_obb_resource_load_verified=false gameplay_verified=false "
          "raw_logs_published=false", flush=True)
    audit.require(start_ok and bool(seen) and unity_managed and app_read
                  and scene_loaded and summary["positive_frame_windows"] > 0,
                  "One or more startup evidence gates not established; see independent summary")


def full(obb):
    guest.admission(obb)
    if __import__("os").environ.get("QA_MENU_MOUSE")=="true":
        import old_release_mouse as mouse
        try:
            mouse.prepare()
            observe_installed()
        finally:
            mouse.cleanup()
    else:
        observe_installed()


def observe_installed():
    if __import__("os").environ.get("QA_VISUAL_OBSERVATION") == "true":
        import old_release_visual as visual
        before = visual.baseline()
        observe()
        visual.observe(before)
        if __import__("os").environ.get("QA_LIFECYCLE_OBSERVATION") == "true":
            import old_release_lifecycle as lifecycle
            lifecycle.observe()
        if __import__("os").environ.get("QA_MENU_DISCOVERY") == "true":
            import old_release_menu as menu
            menu.observe()
    else:
        observe()


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif not sys.argv[1:]:
        audit.actual(consumer=full)
    else:
        raise SystemExit("Usage: old_release_startup.py [--self-test]")
