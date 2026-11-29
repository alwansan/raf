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


def wm_focus(raw):
    # The displays dump is where recent Android builds report mCurrentFocus;
    # the windows dump may omit that field entirely.
    return [focus_owner(m.group(1)) for line in raw.splitlines()
            if (m := re.match(r"^\s*mCurrentFocus\s*=\s*(.*?)\s*$", line))]


def input_focus(raw):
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
            result.append(focus_owner(match.group(1)) if match else "unparsed")
        return result
    return []


def focus_decision(displays, windows, inputs):
    # Missing fields are not contradictory evidence, but a reported foreign,
    # null or unparseable current window never passes. A positive InputDispatcher
    # current-window report can support focus if WM omits the field.
    evidence = dict(wm_displays=wm_focus(displays), wm_windows=wm_focus(windows),
                    input_display0=input_focus(inputs))
    claims = [v for values in evidence.values() for v in values]
    focused = bool(claims) and all(v == "target" for v in claims)
    return focused, evidence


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
        actual, _ = focus_decision(a, b, c)
        audit.require(actual == expected, "Focus control failed: " + label)
        print("VISUAL_FOCUS_CONTROL_PASS " + label)
    print("VISUAL_FOCUS_CONTROLS_PASS count=" + str(len(tests)), flush=True)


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
    focus, evidence = focus_decision(outputs["wm_displays"], outputs["wm_windows"], outputs["input"])
    return dict(app_surfaceview_layer_count=len(app_layers), window_focused=focus,
                focus_evidence=evidence, focus_command_rc=codes,
                activity_resumed=startup.resumed())

def baseline():
    audit.require(not startup.pids(), "App unexpectedly running before capture")
    report, thumb = capture()
    print("VISUAL_PRELAUNCH_SCREEN " + json.dumps(report, sort_keys=True), flush=True)
    return thumb


def observe(before):
    initial_pids = startup.pids()
    audit.require(len(initial_pids) == 1, "No unique foreground app process after startup")
    samples = []
    for i in range(3):
        if i:
            time.sleep(6)
        pre = surface_state()
        pre_pid = startup.pids()
        report, thumb = capture()
        post = surface_state()
        post_pid = startup.pids()
        bound = (pre_pid == initial_pids == post_pid and all(
            state["activity_resumed"] and state["window_focused"] and
            state["app_surfaceview_layer_count"] > 0 for state in (pre, post)))
        report.update(sample=i+1, foreground_surface_context=bound,
                      pre=pre, post=post, mean_rgb_difference_from_prelaunch=round(difference(thumb,before), 4))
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
          samples=len(samples), diagnostics=access, loaded_scene_names=sorted(scenes),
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
