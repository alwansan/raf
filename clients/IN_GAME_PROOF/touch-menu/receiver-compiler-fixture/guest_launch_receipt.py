#!/usr/bin/env python3
"""One normal declared launcher invocation and bounded authored startup receipts."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PKG="com.alwansan.raft.proofcanary"
ADB=["adb","-s","emulator-5554"]
RUN=re.compile(r"[0-9]+-[0-9]+")
CLASS=re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+")
ROW=re.compile(r"^\d\d-\d\d\s+\d\d:\d\d:\d\d\.\d+\s+(\d+)\s+\d+\s+([VDIWEFAS])\s+([^:]+):\s*(.*)$")
LIMIT=16*1024**2
DETAIL_KEYS=("pid_rows","unity_tag_rows","unity_java_rows","native_bridge_rows","native_bridge_error_rows",
    "linker_rows","linker_error_rows","native_library_rows","java_runtime_rows","java_exception_rows",
    "activity_thread_rows","graphics_rows","graphics_error_rows","fatal_rows","launch_rows",
    "displayed_rows","resume_rows","bind_application_rows","am_anr_rows","am_death_rows")

def component(value):
    if not isinstance(value,str) or value.count("/")!=1:return None
    pkg,name=value.strip().split("/")
    if pkg!=PKG:return None
    if name.startswith("."):name=pkg+name
    return pkg+"/"+name if CLASS.fullmatch(name) else None

def declared(badging):
    names=re.findall(r"(?m)^launchable-activity: name='([^']+)'(?:\s|$)",badging)
    if len(names)!=1:return None
    return component(PKG+"/"+names[0])

def resolved(raw):
    candidates=[component(v.strip()) for v in raw.splitlines()]
    candidates=[v for v in candidates if v]
    return candidates[0] if len(candidates)==1 else None

def launch_result(raw,expected):
    q=dict(status_ok=False,activity_exact=False,launch_state="UNKNOWN",
           total_time_ms=None,wait_time_ms=None,warning_rows=0,error_rows=0)
    lines=raw.splitlines()
    q["status_ok"]=[v.strip() for v in lines if v.startswith("Status:")]==["Status: ok"]
    activities=[component(v.split(":",1)[1].strip()) for v in lines if v.startswith("Activity:")]
    q["activity_exact"]=activities==[expected] and expected is not None
    state=[v.split(":",1)[1].strip() for v in lines if v.startswith("LaunchState:")]
    if len(state)==1 and state[0] in ("COLD","WARM","HOT","UNKNOWN"):q["launch_state"]=state[0]
    for label,key in (("TotalTime","total_time_ms"),("WaitTime","wait_time_ms")):
        matches=[v.split(":",1)[1].strip() for v in lines if v.startswith(label+":")]
        if len(matches)==1 and re.fullmatch(r"[0-9]{1,7}",matches[0]):q[key]=int(matches[0])
    q["warning_rows"]=sum(v.lstrip().startswith("Warning:") for v in lines)
    q["error_rows"]=sum(v.lstrip().startswith(("Error:","Exception:","Security exception:")) for v in lines)
    return q

def detail(log,pid):
    q=dict.fromkeys(DETAIL_KEYS,0)
    for line in log.splitlines():
        m=ROW.fullmatch(line)
        if not m:continue
        p,level,tag,msg=m.groups();tag=tag.strip()
        if tag in ("ActivityManager","ActivityTaskManager","am_proc_start","am_proc_bound","am_anr","am_proc_died","am_resume_activity","wm_resume_activity","wm_activity_launch_time") and PKG in msg:
            q["launch_rows"]+=int(tag=="am_proc_start" or bool(re.search(r"\bSTART u[0-9]+\b|Start proc",msg)))
            q["displayed_rows"]+=int(tag=="wm_activity_launch_time" or bool(re.search(r"\bDisplayed\b",msg)))
            q["resume_rows"]+=int(tag in ("am_resume_activity","wm_resume_activity"))
            q["bind_application_rows"]+=int(tag=="am_proc_bound")
            q["am_anr_rows"]+=int(tag=="am_anr" or bool(re.search(r"\bANR\b|not responding",msg,re.I)))
            q["am_death_rows"]+=int(tag=="am_proc_died" or bool(re.search(r"has died|Killing |Force stopping",msg,re.I)))
        if int(p)!=pid:continue
        q["pid_rows"]+=1
        bridge=bool(re.search(r"native.?bridge|houdini|ndk.translation|libndk_translation",tag+" "+msg,re.I))
        linker=bool(re.search(r"\blinker(?:64)?\b|\bdlopen\b|\bdlsym\b|UnsatisfiedLinkError|cannot locate symbol|library .* not found",tag+" "+msg,re.I))
        graphics=bool(re.search(r"\bVulkan\b|\bEGL\b|GfxDevice|vkCreate|graphics device|libGLES|RenderThread",tag+" "+msg,re.I))
        err=level in ("E","F","A") or bool(re.search(r"\b(?:fail(?:ed|ure)?|error|unsupported|cannot|unable|not initialized)\b",msg,re.I))
        q["unity_tag_rows"]+=int(tag=="Unity")
        q["unity_java_rows"]+=int(bool(re.search(r"UnityPlayer(?:Activity)?|com\.unity3d\.player",tag+" "+msg,re.I)))
        q["native_bridge_rows"]+=int(bridge);q["native_bridge_error_rows"]+=int(bridge and err)
        q["linker_rows"]+=int(linker);q["linker_error_rows"]+=int(linker and err)
        q["native_library_rows"]+=int(bool(re.search(r"\blib(?:main|unity|il2cpp)\.so\b",msg,re.I)))
        q["java_runtime_rows"]+=int(tag=="AndroidRuntime")
        q["java_exception_rows"]+=int(tag=="AndroidRuntime" and bool(re.search(r"\b(?:Exception|Error)\b|[A-Za-z]+(?:Exception|Error)\b",msg)))
        q["activity_thread_rows"]+=int(tag=="ActivityThread")
        q["graphics_rows"]+=int(graphics);q["graphics_error_rows"]+=int(graphics and err)
        q["fatal_rows"]+=int(bool(re.search(r"FATAL EXCEPTION|Fatal signal [0-9]+",msg)))
    return q

def self_test():
    def row(p,level,tag,msg):return f"12-12 10:01:02.345 {p} 7 {level} {tag}: {msg}"
    c=PKG+"/com.unity3d.player.UnityPlayerActivity"
    assert declared("launchable-activity: name='com.unity3d.player.UnityPlayerActivity' label='private'\n")==c
    assert declared("launchable-activity: name='com.unity3d.player.UnityPlayerActivity'\nlaunchable-activity: name='other.Activity'\n") is None
    assert resolved("priority=0\n"+c+"\n")==c
    assert resolved("unrelated.package/.Activity\n") is None
    assert component(PKG+"/.MainActivity")==PKG+"/"+PKG+".MainActivity"
    q=launch_result("Status: ok\nLaunchState: COLD\nActivity: "+c+"\nTotalTime: 150\nWaitTime: 160\n",c)
    assert q["status_ok"] and q["activity_exact"] and q["launch_state"]=="COLD" and q["total_time_ms"]==150 and q["wait_time_ms"]==160
    q=launch_result("Status: timeout\nActivity: unrelated.package/.Activity\nError: private\n",c)
    assert not q["status_ok"] and not q["activity_exact"] and q["error_rows"]==1
    q=launch_result("Status: ok\nActivity: "+c+"\nWarning: Activity not started\n",c)
    assert q["warning_rows"]==1
    q=detail("\n".join([
        row(42,"I","NativeBridge","native bridge initialized"),
        row(42,"E","linker","dlopen failed: libunity.so private"),
        row(42,"E","AndroidRuntime","java.lang.UnsatisfiedLinkError"),
        row(42,"I","ActivityThread","UnityPlayerActivity"),
        row(42,"E","Unity","Vulkan unsupported"),
        row(43,"F","libc","Fatal signal 11"),
        row(1,"I","am_proc_start",PKG),
        row(1,"I","am_proc_bound",PKG),
        row(1,"I","ActivityTaskManager","Displayed "+PKG+"/.Activity"),
        row(1,"I","wm_resume_activity",PKG),
        row(1,"E","am_anr",PKG),
        row(1,"I","am_proc_died",PKG)
    ]),42)
    assert q["pid_rows"]==5 and q["native_bridge_rows"]==1 and q["native_bridge_error_rows"]==0
    assert q["linker_rows"]==2 and q["linker_error_rows"]==2 and q["native_library_rows"]==1
    assert q["unity_tag_rows"]==q["unity_java_rows"]==q["activity_thread_rows"]==q["java_exception_rows"]==q["java_runtime_rows"]==1
    assert q["graphics_rows"]==q["graphics_error_rows"]==1 and q["fatal_rows"]==0
    assert all(q[k]==1 for k in ("launch_rows","displayed_rows","resume_rows","bind_application_rows","am_anr_rows","am_death_rows"))
    assert not any("private" in str(v) for v in q.values())
    q=detail(row(42,"W","NativeBridge","failed to initialize"),42)
    assert q["native_bridge_rows"]==q["native_bridge_error_rows"]==1
    print("RAFT_GUEST_LAUNCH_DETAIL_SELF_TEST cases=10")

def call(*args,timeout=12):
    # Keep raw output in the private process. Never print command output.
    p=subprocess.run(ADB+list(args),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if len(p.stdout)>LIMIT or len(p.stderr)>LIMIT:raise RuntimeError("output_bound")
    return p.returncode,p.stdout.decode(errors="replace")

def guard():
    assert os.environ.get("GITHUB_REPOSITORY")=="alwansan/raf"
    assert os.environ.get("GITHUB_REF")=="refs/heads/experiment/raft-in-game-proof"
    run=os.environ["WM01_LAYOUT_RUN_ID"];assert RUN.fullmatch(run)
    safe=Path(os.environ["RUNNER_TEMP"])/"touch-safe"
    return run,safe

def publish(q,path,marker):
    path.write_text(json.dumps(q,sort_keys=True)+"\n")
    print(marker+" "+json.dumps(q,sort_keys=True),flush=True)

def launch():
    run,safe=guard()
    q=dict(run_id=run,fixture_only=True,original_game=False,declared_exact=False,
           resolve_exact=False,launch_attempts=0,launch_exit=None,launch_timeout=False,launch_admitted=False)
    q.update(launch_result("",None))
    try:
        badging=Path("proof-native-private/touch-guest/badging.log")
        assert badging.stat().st_size<=LIMIT
        expected=declared(badging.read_text(errors="replace"));q["declared_exact"]=bool(expected)
        if expected:
            rc,raw=call("shell","cmd","package","resolve-activity","--brief","-a","android.intent.action.MAIN",
                "-c","android.intent.category.LAUNCHER","-p",PKG)
            q["resolve_exact"]=rc==0 and resolved(raw)==expected
        if q["resolve_exact"]:
            q["launch_attempts"]=1
            try:
                rc,raw=call("shell","am","start","-W","-a","android.intent.action.MAIN","-c",
                    "android.intent.category.LAUNCHER","-n",expected,timeout=45)
                q["launch_exit"]=rc;q.update(launch_result(raw,expected))
            except subprocess.TimeoutExpired:q["launch_timeout"]=True
            q["launch_admitted"]=q["launch_exit"]==0 and q["status_ok"] and q["activity_exact"] and not q["warning_rows"] and not q["error_rows"]
    except (AssertionError,OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):pass
    publish(q,safe/"guest-launch.json","RAFT_TOUCH_LAUNCH_RESULT")
    return 0 if q["launch_admitted"] else 1

def observe():
    run,safe=guard()
    q=dict(run_id=run,fixture_only=True,original_game=False,pid_present=False,pid_stable=False,
           scoped_capture_ok=False,system_capture_ok=False)
    q.update(dict.fromkeys(DETAIL_KEYS,0))
    try:
        rc,raw=call("shell","pidof",PKG)
        before=raw.strip();q["pid_present"]=rc==0 and bool(re.fullmatch(r"[1-9][0-9]*",before))
        if q["pid_present"]:
            rc,pid_log=call("logcat","-b","all","-d","-v","threadtime","--pid="+before,"-t","12000")
            sc,system_log=call("logcat","-b","system","-b","events","-d","-v","threadtime","-t","12000")
            end,after=call("shell","pidof",PKG)
            q["pid_stable"]=end==0 and after.strip()==before
            if q["pid_stable"]:
                if rc==0:
                    q.update(detail(pid_log,int(before)));q["scoped_capture_ok"]=True
                if sc==0:
                    system=detail(system_log,-1)
                    for k in ("launch_rows","displayed_rows","resume_rows","bind_application_rows","am_anr_rows","am_death_rows"):q[k]=system[k]
                    q["system_capture_ok"]=True
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):pass
    publish(q,safe/"guest-launch-detail.json","RAFT_GUEST_STARTUP_DETAIL")
    return 0

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    elif sys.argv[1:]==["launch"]:raise SystemExit(launch())
    elif sys.argv[1:]==["observe"]:raise SystemExit(observe())
    else:raise SystemExit(2)
