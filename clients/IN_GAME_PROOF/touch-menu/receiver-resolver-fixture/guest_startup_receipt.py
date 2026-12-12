#!/usr/bin/env python3
"""Authored fixture startup diagnostics: fixed counters only, never raw logs."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PKG="com.alwansan.raft.proofcanary"
ROW=re.compile(r"^\d\d-\d\d\s+\d\d:\d\d:\d\d\.\d+\s+(\d+)\s+\d+\s+([VDIWEFAS])\s+([^:]+):\s*(.*)$")
KEYS=("process_rows","unity_rows","unity_error_rows","unity_version_rows","vulkan_rows",
      "graphics_failure_rows","native_bridge_rows","managed_exception_rows","fatal_rows",
      "menu_ready_rows","menu_unavailable_rows","fixture_phase_rows","touch_sample_rows",
      "wrong_run_marker_rows","package_anr_rows","package_death_rows")

def classify(log,pid,run):
    q=dict.fromkeys(KEYS,0)
    prefixes={"RAFT_PROOF_MENU_ROUTE_READY":"menu_ready_rows",
              "RAFT_PROOF_MENU_ROUTE_RUNTIME_UNAVAILABLE":"menu_unavailable_rows",
              "RAFT_TOUCH_FIXTURE_PHASE":"fixture_phase_rows",
              "RAFT_PRIVATE_TOUCH_SAMPLE":"touch_sample_rows"}
    for line in log.splitlines():
        m=ROW.fullmatch(line)
        if not m:continue
        p,level,tag,msg=m.groups()
        tag=tag.strip()
        if tag in ("ActivityManager","ActivityTaskManager") and PKG in msg:
            q["package_anr_rows"]+=int(bool(re.search(r"\bANR\b|not responding",msg,re.I)))
            q["package_death_rows"]+=int(bool(re.search(r"has died|Killing |Force stopping",msg,re.I)))
        if int(p)!=pid:continue
        q["process_rows"]+=1
        q["fatal_rows"]+=int(bool(re.search(r"FATAL EXCEPTION|Fatal signal [0-9]+",msg)))
        q["native_bridge_rows"]+=int(bool(re.search(r"native.?bridge|houdini|ndk.translation|libndk_translation",msg,re.I)))
        if tag!="Unity":continue
        q["unity_rows"]+=1
        q["unity_error_rows"]+=int(level in ("E","F","A"))
        q["unity_version_rows"]+=int(bool(re.search(r"Initialize engine version|Unity version",msg,re.I)))
        q["vulkan_rows"]+=int(bool(re.search(r"\bVulkan\b",msg,re.I)))
        q["graphics_failure_rows"]+=int(bool(re.search(r"(?:Vulkan|vkCreate|GfxDevice|graphics device).*(?:fail|error|unsupported)|VK_ERROR_",msg,re.I)))
        q["managed_exception_rows"]+=int(bool(re.search(r"\b(?:NullReference|MissingMethod|TypeLoad|FileNotFound|InvalidOperation|DllNotFound|Argument)Exception\b",msg)))
        for prefix,key in prefixes.items():
            if msg.startswith(prefix+" "):
                if re.search(r"(?:^| )run="+re.escape(run)+r"(?: |$)",msg):q[key]+=1
                else:q["wrong_run_marker_rows"]+=1
    return q

def self_test():
    def line(p,level,tag,msg):return f"12-12 10:01:02.345 {p} 7 {level} {tag}: {msg}"
    run="123-1"
    q=classify("\n".join([
        line(42,"I","Unity","Initialize engine version: 2021.3"),
        line(42,"E","Unity","Vulkan VK_ERROR_INITIALIZATION_FAILED private_path"),
        line(42,"E","Unity","NullReferenceException private_detail"),
        line(42,"I","Unity","RAFT_PROOF_MENU_ROUTE_READY run=123-1"),
        line(42,"I","Unity","RAFT_PRIVATE_TOUCH_SAMPLE run=999-1"),
        line(43,"I","Unity","RAFT_PRIVATE_TOUCH_SAMPLE run=123-1"),
        line(42,"F","libc","Fatal signal 11"),
        line(1,"E","ActivityManager","ANR in "+PKG),
        line(1,"I","ActivityManager","Process "+PKG+" has died"),
    ]),42,run)
    assert q["process_rows"]==6 and q["unity_rows"]==5 and q["unity_error_rows"]==2
    assert q["unity_version_rows"]==q["vulkan_rows"]==q["graphics_failure_rows"]==1
    assert q["managed_exception_rows"]==q["fatal_rows"]==q["menu_ready_rows"]==1
    assert q["touch_sample_rows"]==0 and q["wrong_run_marker_rows"]==1
    assert q["package_anr_rows"]==q["package_death_rows"]==1
    assert not any("private" in str(v) for v in q.values())
    print("RAFT_GUEST_STARTUP_SELF_TEST cases=9")

def adb(*args):
    p=subprocess.run(["adb","-s","emulator-5554",*args],capture_output=True,timeout=12)
    if p.returncode:raise RuntimeError("adb_failure")
    return p.stdout

def capture():
    assert os.environ["GITHUB_REPOSITORY"]=="alwansan/raf"
    assert os.environ["GITHUB_REF"]=="refs/heads/experiment/raft-in-game-proof"
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    assert re.fullmatch(r"[0-9]+-[0-9]+",run)
    q=dict(run_id=run,fixture_only=True,original_game=False,capture_ok=False,
           pid_present=False,pid_stable=False,log_truncated=False)
    q.update(dict.fromkeys(KEYS,0))
    try:
        before=adb("shell","pidof",PKG).decode("ascii").strip()
        q["pid_present"]=bool(re.fullmatch(r"[1-9][0-9]*",before))
        raw=adb("logcat","-b","all","-d","-v","threadtime","-t","12000")
        after=adb("shell","pidof",PKG).decode("ascii").strip()
        q["pid_stable"]=q["pid_present"] and before==after
        q["log_truncated"]=len(raw)>16*1024**2
        if q["pid_stable"] and not q["log_truncated"]:
            q.update(classify(raw.decode(errors="replace"),int(before),run))
            q["capture_ok"]=True
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):pass
    path=Path(os.environ["RUNNER_TEMP"])/"touch-safe"/"guest-startup.json"
    path.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_GUEST_STARTUP_DIAGNOSTICS "+json.dumps(q,sort_keys=True))

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    elif not sys.argv[1:]:capture()
    else:raise SystemExit(2)
