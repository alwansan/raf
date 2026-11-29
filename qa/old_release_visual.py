#!/usr/bin/env python3
"""Bounded screen composition evidence for unchanged historical build 112.

Images stay in process memory; publish only numeric measurements and digests.
A nonuniform foreground screen is not proof of menu identity or correct graphics.
"""
from collections import Counter
import hashlib
import io
import json
import math
import re
import subprocess
import time

from PIL import Image
import old_obb_audit as audit
import old_release_startup as startup


def metrics(image):
    rgb = image.convert("RGB")
    w, h = rgb.size
    audit.require(w >= 100 and h >= 100, "Unexpected screenshot size")
    # Exclude edge/system-bar regions. Use actual crop pixels for statistics,
    # and a normalized thumbnail only for comparisons across orientations.
    crop = rgb.crop((w // 10, h // 10, w - w // 10, h - h // 10))
    pixels = crop.getdata()
    count = crop.width * crop.height
    bins = Counter((r // 16, g // 16, b // 16) for r, g, b in pixels)
    black = sum(max(p) < 16 for p in pixels)
    white = sum(min(p) >= 240 for p in pixels)
    luminance = [(54*r + 183*g + 19*b) / 256 for r, g, b in pixels]
    mean = sum(luminance) / count
    sd = math.sqrt(sum((x - mean)**2 for x in luminance) / count)
    dominant = max(bins.values()) / count
    report = dict(width=w, height=h, center_pixels=count,
                  quantized_color_bins=len(bins), dominant_bin_fraction=round(dominant, 6),
                  near_black_fraction=round(black / count, 6),
                  near_white_fraction=round(white / count, 6),
                  luminance_sd=round(sd, 4),
                  rgb_sha256=hashlib.sha256(rgb.tobytes()).hexdigest())
    report["nonuniform"] = (len(bins) >= 8 and dominant < 0.98 and sd >= 4
                            and black / count < 0.99 and white / count < 0.99)
    return report, list(crop.resize((64, 64), Image.Resampling.BOX).getdata())


def difference(a, b):
    audit.require(len(a) == len(b) == 4096, "Thumbnail size mismatch")
    return sum(sum(abs(x-y) for x, y in zip(p, q)) for p, q in zip(a, b)) / (4096*3)


def self_test():
    black = Image.new("RGB", (128, 128), (0, 0, 0))
    white = Image.new("RGB", (128, 128), (255, 255, 255))
    flat = Image.new("RGB", (128, 128), (85, 115, 145))
    border = black.copy()
    for x in range(128):
        for y in range(10):
            border.putpixel((x,y), (x*2, 255-x*2, 80))
    rich = Image.new("RGB", (128, 128))
    for y in range(128):
        for x in range(128):
            rich.putpixel((x,y), (x*2, y*2, (x+y)%256))
    for label, img in [("black",black), ("white",white), ("uniform",flat), ("edge_only",border)]:
        audit.require(not metrics(img)[0]["nonuniform"], "False positive " + label)
        print("VISUAL_CONTROL_REJECTED " + label)
    a, at = metrics(rich)
    _, bt = metrics(black)
    audit.require(a["nonuniform"] and difference(at, bt) > 20
                  and difference(at,at) == 0, "Positive or comparison control failed")
    print("VISUAL_CONTROLS_PASS positive=1 negative=4 comparison=2", flush=True)
    focus_self_test()
    confirmation_self_test()
    capture_context_self_test()


def capture():
    p = subprocess.run(["adb", "exec-out", "screencap", "-p"],
                       capture_output=True, check=True, timeout=45)
    audit.require(p.stdout.startswith(b"\x89PNG\r\n\x1a\n") and len(p.stdout) < 32*1024**2,
                  "Invalid or oversized PNG")
    with Image.open(io.BytesIO(p.stdout)) as image:
        audit.require(image.format == "PNG" and image.width*image.height <= 8_000_000,
                      "Unexpected decoded screenshot")
        image.load()
        return metrics(image)


def focus_owner(value):
    """Classify a single *current* window name, never a focused-app hint."""
    value = value.strip()
    if value in ("null", "None", "<none>"):
        return "null"
    # WindowManager and InputDispatcher both use a component name in an
    # activity window's title. Parse the complete package, not a substring.
    match = re.search(r"(?<![A-Za-z0-9_.])([A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+)/([A-Za-z0-9_.$]+)(?![A-Za-z0-9_.$])", value)
    if not match:
        if "PermissionController" in value or "permissioncontroller" in value.lower():
            return "other:permission_controller"
        return "unparsed"
    package, cls = match.groups()
    if package == startup.PACKAGE:
        if cls in ("com.unity3d.player.UnityPlayerActivity", ".UnityPlayerActivity"):
            return "target"
        return "other:target_package_other_window"
    return "other:" + package


def wm_values(raw):
    return [m.group(1) for line in raw.splitlines()
            if (m := re.match(r"^\s*mCurrentFocus\s*=\s*(.*?)\s*$", line))]


def input_values(raw):
    # Only the FocusedWindows section, NOT FocusedApplications, requests,
    # touch targets or a list of visible windows. Limit to display 0.
    lines = raw.splitlines()
    for i, line in enumerate(lines):
        if line.strip() != "FocusedWindows:":
            continue
        indent = len(line) - len(line.lstrip())
        result = []
        for row in lines[i+1:]:
            if not row.strip():
                continue
            if len(row) - len(row.lstrip()) <= indent:
                break
            display = re.search(r"\bdisplayId\s*=\s*(\d+)\b", row)
            if display is None or display.group(1) != "0":
                continue
            match = re.search(r"\bname\s*=\s*'([^']*)'", row)
            result.append(match.group(1) if match else "")
        return result
    return []


def window_identity(value):
    m = re.fullmatch(r"Window\{([a-fA-F0-9]+)\s+u0\s+(.+?)\}", value.strip())
    return (m.group(1), m.group(2)) if m else (None, None)


def safe_title(value):
    # Disposable emulator, no owner data: only selected window identifiers,
    # not the raw dumpsys output. Keep a bounded printable representation.
    return re.sub(r"[^A-Za-z0-9_.$/ :{},#=()'@-]", "?", value)[:180]


def owned_window(value, windows, uid):
    token, title = window_identity(value)
    result = dict(token=token, title=safe_title(title or value), record_count=0,
                  owner_uid_match=False, package_match=False,
                  base_application=False, activity_match=False)
    if not token or uid is None:
        return False, result
    # Match a WindowManager window record by its exact identity token, not
    # the human-visible title, which can be the same for unrelated windows.
    sections = re.split(r"(?m)(?=^\s*Window #\d+\s+Window\{)", windows)
    matches = []
    for block in sections:
        header = re.match(r"^\s*Window #\d+\s+(Window\{[^\n]+\})", block)
        if header and window_identity(header.group(1)) == (token, title):
            matches.append(block)
    result["record_count"] = len(matches)
    if len(matches) != 1:
        return False, result
    record = matches[0]
    owners = re.findall(r"\bmOwnerUid=(\d+)\b", record)
    packages = re.findall(r"\bpackage(?:Name)?=([A-Za-z0-9_.]+)\b", record)
    result["owner_uid_match"] = owners == [str(uid)]
    result["package_match"] = bool(packages) and all(p == startup.PACKAGE for p in packages)
    result["base_application"] = bool(re.search(r"\b(?:ty|type)=(?:BASE_APPLICATION|1)\b", record))
    result["activity_match"] = any(
        focus_owner(line) == "target"
        for line in record.splitlines()
        if "mActivityRecord=" in line or "mActivityRecord " in line)
    return all(result[k] for k in ("owner_uid_match", "package_match",
                                   "base_application", "activity_match")), result


def focus_decision(displays, windows, inputs, uid=None):
    display_values, window_values, input_names = wm_values(displays), wm_values(windows), input_values(inputs)
    wm_all = display_values + window_values
    verified = {}
    ownership = []
    for value in set(wm_all):
        # Never override explicit null or foreign/other activity reports.
        if focus_owner(value) == "unparsed":
            ok, report = owned_window(value, windows, uid)
            ownership.append(report)
            if ok:
                verified[value] = window_identity(value)
    # InputDispatcher can use a title without a component name. Corroborate
    # it only against the exact already-verified current WM record (token
    # + title, or unique matching title), not against a visible layer.
    def classify_wm(value):
        return "target" if value in verified else focus_owner(value)

    def classify_input(value):
        direct = focus_owner(value)
        if direct != "unparsed":
            return direct
        candidates = set(verified.values())
        if len(candidates) == 1:
            token, title = next(iter(candidates))
            if value.strip() in (title, token + " " + title):
                return "target"
        return direct

    evidence = dict(wm_displays=[classify_wm(v) for v in display_values],
                    wm_windows=[classify_wm(v) for v in window_values],
                    input_display0=[classify_input(v) for v in input_names])
    claims = [v for values in evidence.values() for v in values]
    focused = bool(claims) and all(v == "target" for v in claims)
    return focused, evidence, dict(
        wm_display_titles=[safe_title(v) for v in display_values],
        wm_window_titles=[safe_title(v) for v in window_values],
        input_display0_titles=[safe_title(v) for v in input_names],
        uid_available=uid is not None, ownership=ownership)

def focus_self_test():
    target = "Window{abc u0 " + startup.PACKAGE + "/com.unity3d.player.UnityPlayerActivity}"
    foreign = "Window{def u0 com.android.permissioncontroller/.GrantPermissionsActivity}"
    spoof = target.replace(startup.PACKAGE + "/", startup.PACKAGE + ".other/")
    target_wm = "  mCurrentFocus=" + target
    foreign_wm = "  mCurrentFocus=" + foreign
    target_input = "  FocusedWindows:\n    displayId=0, name='abc " + startup.PACKAGE + "/com.unity3d.player.UnityPlayerActivity'\n  FocusRequests:\n"
    other_input = target_input.replace(startup.PACKAGE + "/", "com.android.systemui/")
    tests = [
        ("displays_only", target_wm, "", "", True),
        ("windows_only", "", target_wm, "", True),
        ("input_only", "", "", target_input, True),
        ("agree", target_wm, target_wm, target_input, True),
        ("no_fields", "", "", "", False),
        ("foreign_dialog", foreign_wm, "", "", False),
        ("spoofed_package", "mCurrentFocus=" + spoof, "", "", False),
        ("null", "mCurrentFocus=null", "", "", False),
        ("focused_app_not_window", "mFocusedApp=" + target, "", "", False),
        ("input_apps_not_windows", "", "", target_input.replace("FocusedWindows:", "FocusedApplications:"), False),
        ("secondary_input_display", "", "", target_input.replace("displayId=0", "displayId=2"), False),
        ("conflicting_wm", target_wm, foreign_wm, "", False),
        ("conflicting_input", target_wm, "", other_input, False),
        ("null_not_overridden", "mCurrentFocus=null", "", target_input, False),
        ("unknown_window", "mCurrentFocus=Window{abc u0 unknown}", "", "", False),
        ("target_other_window", target_wm.replace("com.unity3d.player.UnityPlayerActivity", ".OtherActivity"), "", "", False),
    ]
    for label, a, b, c, expected in tests:
        actual, _, _ = focus_decision(a, b, c)
        audit.require(actual == expected, "Focus control failed: " + label)
        print("VISUAL_FOCUS_CONTROL_PASS " + label)
    print("VISUAL_FOCUS_CONTROLS_PASS count=" + str(len(tests)), flush=True)
    # The title is deliberately not a component name. It is admitted only
    # by the exact focused WindowState record, matching UID and package,
    # base application type and actual Unity ActivityRecord association.
    titled = "mCurrentFocus=Window{abc u0 Raft}"
    titled_input = "  FocusedWindows:\n    displayId=0, name='abc Raft'\n  FocusRequests:\n"
    record = ("  Window #0 Window{abc u0 Raft}:\n"
              "    mOwnerUid=10123 package=" + startup.PACKAGE + "\n"
              "    mAttrs={(0,0) ty=BASE_APPLICATION}\n"
              "    mActivityRecord=ActivityRecord{987 u0 " + startup.PACKAGE
              + "/com.unity3d.player.UnityPlayerActivity t1}\n")
    extra = [
        ("title_owned", titled, record, titled_input, 10123, True),
        ("title_uid_wrong", titled, record, titled_input, 10124, False),
        ("title_uid_missing", titled, record, titled_input, None, False),
        ("title_token_wrong", titled, record.replace("Window{abc", "Window{def"), titled_input, 10123, False),
        ("title_package_wrong", titled, record.replace("package=" + startup.PACKAGE, "package=com.other.app"), titled_input, 10123, False),
        ("title_dialog_type", titled, record.replace("ty=BASE_APPLICATION", "ty=APPLICATION_OVERLAY"), titled_input, 10123, False),
        ("title_wrong_activity", titled, record.replace("UnityPlayerActivity", "OtherActivity"), titled_input, 10123, False),
        ("title_wrong_input", titled, record, titled_input.replace("abc Raft", "other"), 10123, False),
        ("title_duplicate_record", titled, record + record, titled_input, 10123, False),
        ("title_foreign_conflict", titled + "\n" + foreign_wm, record, titled_input, 10123, False),
    ]
    for label, a, b, c, uid, expected in extra:
        actual, _, _ = focus_decision(a, b, c, uid)
        audit.require(actual == expected, "Ownership control failed: " + label)
        print("VISUAL_OWNERSHIP_CONTROL_PASS " + label)
    print("VISUAL_OWNERSHIP_CONTROLS_PASS count=" + str(len(extra)), flush=True)


def surface_state():
    rc, raw = startup.command("shell", "dumpsys", "SurfaceFlinger", "--list")
    app_layers = [line for line in raw.splitlines()
                  if startup.PACKAGE in line and "SurfaceView" in line
                  and "Background for" not in line] if rc == 0 else []
    # Do not remove focus from the foreground gate: query the actual display
    # state and input-dispatcher current-window records as well as windows.
    outputs = {}
    codes = {}
    for name, args in (
        ("wm_displays", ("window", "displays")),
        ("wm_windows", ("window", "windows")),
        ("input", ("input",)),
    ):
        code, data = startup.command("shell", "dumpsys", *args)
        codes[name] = code
        outputs[name] = data if code == 0 else ""
    code, data = startup.command("shell", "pm", "list", "packages", "-U", "--user", "0", startup.PACKAGE)
    found = [int(m.group(1)) for line in data.splitlines()
             if (m := re.fullmatch(r"package:" + re.escape(startup.PACKAGE) + r"\s+uid:(\d+)", line.strip()))]
    uid = found[0] if code == 0 and len(found) == 1 else None
    focus, evidence, detail = focus_decision(outputs["wm_displays"], outputs["wm_windows"], outputs["input"], uid)
    return dict(app_surfaceview_layer_count=len(app_layers), window_focused=focus,
                focus_evidence=evidence, focus_details=detail, focus_command_rc=codes,
                activity_resumed=startup.resumed())


def immersive_token(state):
    details = state["focus_details"]
    claims = [window_identity(v) for v in details["wm_display_titles"]]
    if len(claims) != 1:
        return None
    token, title = claims[0]
    if not token or title != "ImmersiveModeConfirmation":
        return None
    inputs = details["input_display0_titles"]
    if inputs != [token + " ImmersiveModeConfirmation"]:
        return None
    if any(window_identity(v) != (token, title) for v in details["wm_window_titles"]):
        return None
    records = details["ownership"]
    if (len(records) != 1 or records[0]["token"] != token or
            records[0]["record_count"] != 1 or not details["uid_available"] or
            records[0]["owner_uid_match"] or records[0]["package_match"]):
        return None
    if not state["activity_resumed"] or state["app_surfaceview_layer_count"] < 1:
        return None
    return token


def confirmation_button(xml, width, height):
    """Allow only the standard system immersive confirmation's own OK button."""
    import xml.etree.ElementTree as ET
    if len(xml) > 2*1024**2 or "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        return None
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return None
    if root.tag != "hierarchy":
        return None
    candidates = []
    for node in root.iter("node"):
        a = node.attrib
        if (a.get("package") not in ("android", "com.android.systemui")
                or a.get("resource-id") not in ("android:id/ok", "com.android.systemui:id/ok")
                or a.get("class") != "android.widget.Button"
                or a.get("text", "").strip().casefold() not in ("got it", "ok")
                or a.get("clickable") != "true" or a.get("enabled") != "true"):
            continue
        m = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", a.get("bounds", ""))
        if not m:
            continue
        x1,y1,x2,y2 = map(int,m.groups())
        if 0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height:
            candidates.append(((x1+x2)//2,(y1+y2)//2))
    return candidates[0] if len(candidates) == 1 else None


def confirmation_self_test():
    node = ('<node package="android" resource-id="android:id/ok" '
            'class="android.widget.Button" text="Got it" clickable="true" '
            'enabled="true" bounds="[10,20][90,60]" />')
    def xml(s):
        return "<hierarchy>" + s + "</hierarchy>"
    tests = [
        ("system_button", xml(node), (50,40)),
        ("app_button", xml(node.replace('package="android"', 'package="com.example.app"')), None),
        ("wrong_id", xml(node.replace("android:id/ok", "android:id/button1")), None),
        ("permission", xml(node.replace("Got it", "Allow")), None),
        ("disabled", xml(node.replace('enabled="true"', 'enabled="false"')), None),
        ("not_clickable", xml(node.replace('clickable="true"', 'clickable="false"')), None),
        ("out_of_bounds", xml(node.replace("[90,60]", "[999,60]")), None),
        ("duplicate", xml(node+node), None),
        ("malformed", node[:-1], None),
    ]
    for label, data, expected in tests:
        audit.require(confirmation_button(data, 100, 100) == expected, "Confirmation control failed: "+label)
    print("VISUAL_CONFIRMATION_CONTROLS_PASS count=" + str(len(tests)), flush=True)


def dismiss_immersive_confirmation(initial_pids):
    # Ordinary UI acknowledgment on the disposable emulator. No settings
    # writes, root, force-stop, permission grants, or blind coordinate taps.
    state = surface_state()
    if state["window_focused"]:
        print("IMMERSIVE_CONFIRMATION not_present target_already_focused=true", flush=True)
        return
    token = immersive_token(state)
    if not token:
        print("IMMERSIVE_CONFIRMATION no_verified_system_overlay", flush=True)
        return
    path = "/data/local/tmp/raft-qa-immersive-ui.xml"
    for attempt in range(2):
        try:
            startup.command("shell", "rm", "-f", path)
            rc, _ = startup.command("shell", "uiautomator", "dump", path, timeout=45)
            if rc != 0:
                print("IMMERSIVE_CONFIRMATION ui_dump_failed rc=" + str(rc), flush=True)
                continue
            rc, length = startup.command("shell", "stat", "-c", "%s", path)
            if rc or not length.strip().isdecimal() or int(length.strip()) > 2*1024**2:
                continue
            rc, xml = startup.command("exec-out", "cat", path)
            if rc:
                continue
            try:
                report, _ = capture()
            except (subprocess.SubprocessError,ValueError,OSError) as exc:
                print("IMMERSIVE_CONFIRMATION capture_unavailable="+type(exc).__name__,flush=True)
                continue
            button = confirmation_button(xml, report["width"], report["height"])
            if button is None:
                # Report only node counts and bounded system button identifiers;
                # do not reveal raw hierarchy or application text.
                import xml.etree.ElementTree as ET
                try:
                    nodes = list(ET.fromstring(xml).iter("node"))
                    ids = sorted({safe_title(n.get("resource-id","")) for n in nodes
                                  if n.get("package") in ("android","com.android.systemui")
                                  and n.get("class") == "android.widget.Button"})
                    print("IMMERSIVE_CONFIRMATION no_unique_system_button system_button_ids=" + json.dumps(ids[:20]), flush=True)
                except ET.ParseError:
                    print("IMMERSIVE_CONFIRMATION invalid_ui_xml", flush=True)
                continue
            if immersive_token(surface_state()) != token or startup.pids() != initial_pids:
                print("IMMERSIVE_CONFIRMATION focus_or_pid_changed_no_tap", flush=True)
                return
            rc, _ = startup.command("shell", "input", "tap", str(button[0]), str(button[1]))
            print("IMMERSIVE_CONFIRMATION normal_ui_tap rc=" + str(rc), flush=True)
            if rc:
                return
            for _ in range(12):
                time.sleep(3)
                if startup.pids() != initial_pids:
                    break
                after = surface_state()
                if after["window_focused"] and after["activity_resumed"]:
                    print("IMMERSIVE_CONFIRMATION dismissed_target_focus_verified=true", flush=True)
                    return
            print("IMMERSIVE_CONFIRMATION after_tap_target_focus_unverified", flush=True)
            return
        finally:
            startup.command("shell", "rm", "-f", path)
        time.sleep(3)
    print("IMMERSIVE_CONFIRMATION no_safe_acknowledgment", flush=True)


def sample_context(expected, pid, state):
    return bool(pid == expected and state["activity_resumed"] and
                state["window_focused"] and state["app_surfaceview_layer_count"] > 0)


def sample_failure(label, attempt, reason, **detail):
    print("VISUAL_CAPTURE_REJECTED "+json.dumps(dict(stage=label,attempt=attempt,
          reason=reason,**detail),sort_keys=True),flush=True)


def capture_foreground(expected, label, attempts=4):
    # Retry the read only, not the UI action or process launch. Every accepted
    # sample must be bracketed by fresh PID and foreground observations.
    import old_release_lifecycle as lifecycle
    failures=[]
    for attempt in range(1,attempts+1):
        status,pre_pid=lifecycle.pid_probe()
        if status=="running" and pre_pid!=expected:
            sample_failure(label,attempt,"pid_changed_before")
            raise ValueError("Game PID changed before visual observation")
        if status!="running":
            failures.append(status)
            sample_failure(label,attempt,status)
            time.sleep(4)
            continue
        pre=surface_state()
        if not sample_context(expected,pre_pid,pre):
            failures.append("pre_context_unverified")
            sample_failure(label,attempt,failures[-1],context=pre)
            time.sleep(4)
            continue
        try:
            report,thumb=capture()
        except (subprocess.SubprocessError,ValueError,OSError) as exc:
            failures.append(type(exc).__name__+":"+str(getattr(exc,"returncode","unavailable")))
            sample_failure(label,attempt,failures[-1],health=lifecycle.emulator_health())
            time.sleep(4)
            continue
        post=surface_state()
        status,post_pid=lifecycle.pid_probe()
        if status=="running" and post_pid!=expected:
            sample_failure(label,attempt,"pid_changed_after")
            raise ValueError("Game PID changed after visual observation")
        if status!="running" or not sample_context(expected,post_pid,post):
            failures.append("post_context_unverified")
            sample_failure(label,attempt,failures[-1],pid_status=status,context=post)
            time.sleep(4)
            continue
        report.update(foreground_surface_context=True,pre=pre,post=post,
                      capture_attempt=attempt,rejected_attempts=failures)
        return report,thumb
    print("VISUAL_CAPTURE_EXHAUSTED "+json.dumps(dict(stage=label,failures=failures,
          health=lifecycle.emulator_health()),sort_keys=True),flush=True)
    return None,None


def capture_context_self_test():
    p={"123"}
    state=dict(activity_resumed=True,window_focused=True,app_surfaceview_layer_count=1)
    for label,ids,st,expected in [
        ("valid",p,state,True),("wrong_pid",{"124"},state,False),
        ("missing_pid",set(),state,False),
        ("missing_focus",p,dict(state,window_focused=False),False),
        ("not_resumed",p,dict(state,activity_resumed=False),False),
        ("missing_surface",p,dict(state,app_surfaceview_layer_count=0),False)]:
        audit.require(sample_context(p,ids,st)==expected,"Visual context control "+label)
    print("VISUAL_CAPTURE_CONTEXT_CONTROLS_PASS count=6",flush=True)


def baseline():
    # The installed game must remain stopped before and after this read.
    import old_release_lifecycle as lifecycle
    for attempt in range(1,5):
        status,_=lifecycle.pid_probe()
        audit.require(status!="running","App unexpectedly running before capture")
        if status!="not_running":
            sample_failure("baseline",attempt,status)
            time.sleep(4)
            continue
        try:
            report,thumb=capture()
        except (subprocess.SubprocessError,ValueError,OSError) as exc:
            sample_failure("baseline",attempt,type(exc).__name__+":"+str(getattr(exc,"returncode","unavailable")))
            time.sleep(4)
            continue
        status,_=lifecycle.pid_probe()
        audit.require(status!="running","App unexpectedly started during baseline")
        if status!="not_running":
            sample_failure("baseline",attempt,status)
            time.sleep(4)
            continue
        print("VISUAL_PRELAUNCH_SCREEN "+json.dumps(report,sort_keys=True),flush=True)
        return thumb
    print("VISUAL_BASELINE_EXHAUSTED "+json.dumps(lifecycle.emulator_health(),sort_keys=True),flush=True)
    raise ValueError("No verified prelaunch baseline")

def observe(before):
    initial_pids = startup.pids()
    audit.require(len(initial_pids) == 1, "No unique foreground app process after startup")
    dismiss_immersive_confirmation(initial_pids)
    samples = []
    for i in range(3):
        if i:
            time.sleep(6)
        report,thumb=capture_foreground(initial_pids,"foreground_"+str(i+1))
        if report is None:
            continue
        report.update(sample=i+1,mean_rgb_difference_from_prelaunch=round(difference(thumb,before),4))
        samples.append(report)
        print("VISUAL_FOREGROUND_SCREEN " + json.dumps(report, sort_keys=True), flush=True)
    records, access = startup.get_records()
    summary = startup.summarize(records)
    sessions = set()
    backends = set()
    for e in records:
        if (e.get("area"), e.get("operation")) == ("startup", "logger.ready"):
            f = startup.fields(e["detail"])
            if f.get("package") == startup.PACKAGE and f.get("version") == startup.READY_VERSION:
                sessions.add(e["session"])
                if re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", f.get("graphics","")):
                    backends.add(f["graphics"])
    scenes = set()
    fps = []
    for e in records:
        if e["session"] not in sessions:
            continue
        if (e.get("area"), e.get("operation")) == ("scene", "loaded"):
            name = e["detail"].split("; mode=",1)[0]
            if re.fullmatch(r"[A-Za-z0-9_. -]{1,64}",name):
                scenes.add(name)
        if (e.get("area"), e.get("operation")) == ("performance","sample"):
            f = startup.fields(e["detail"])
            try:
                v = float(f.get("fps","nan"))
                if math.isfinite(v) and 0 < v <= 1000 and startup.positive(f.get("interval_frames")):
                    fps.append(round(v,3))
            except ValueError:
                pass
    qualified = sum(s["nonuniform"] and s["foreground_surface_context"]
                    and s["mean_rgb_difference_from_prelaunch"] >= 3 for s in samples)
    print("VISUAL_OBSERVATION " + json.dumps(dict(qualified_screens=qualified,
          samples=len(samples), requested_samples=3, diagnostics=access, loaded_scene_names=sorted(scenes),
          graphics_backends=sorted(backends), unity_reported_fps_windows=fps,
          **summary), sort_keys=True), flush=True)
    passed = (qualified >= 2 and summary["positive_frame_windows"] >= 2
              and summary["scene_loaded_events"] > 0 and bool(summary["obb_samples"])
              and startup.pids() == initial_pids)
    print("HISTORICAL_SCREEN_OBSERVATION build=112 "
          f"nonuniform_foreground_screens_verified={str(passed).lower()} "
          "screenshots_published=false menu_identity_verified=false "
          "engine_obb_resource_load_verified=false graphics_correctness_verified=false "
          "gameplay_verified=false", flush=True)
    audit.require(passed, "Foreground screen observation gates not established")
