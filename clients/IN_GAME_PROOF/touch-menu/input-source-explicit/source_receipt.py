#!/usr/bin/env python3
"""Observe separate native source trials, never publish coordinates, PIDs or raw dumps."""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
from clients.IN_GAME_PROOF.touch_menu_receipt import FOCUS

PKG="com.alwansan.raft.sourcefixture"
COMP=PKG+"/.SourceActivity"
HELPER="com.alwansan.raft.sourceinjector"
INSTRUMENT=HELPER+"/.SourceInstrumentation"
ADB=["adb","-s","emulator-5554"]
TAG="RaftSourceFixture"
PREFIX="RAFT_SOURCE_FIXTURE "
MOTION=re.compile(r"MOTION channel=(TOUCH_DISPATCH|GENERIC_DISPATCH) source=(TOUCHSCREEN|MOUSE|OTHER) action=(DOWN|UP|CANCEL|BUTTON_PRESS|BUTTON_RELEASE|MOVE|HOVER_MOVE|OTHER) tool=(FINGER|MOUSE|UNKNOWN|OTHER) primary=(true|false) single=(true|false) hit=(true|false)")
READY=re.compile(r"READY x=([0-9]{1,5}) y=([0-9]{1,5}) uptime=([0-9]{1,16}) calls=0")
CLICK=re.compile(r"CLICK count=([0-9]{1,3})")
MAX=8*1024*1024

def parse(log,run,trial,pid):
    suffix=" run="+run+" trial="+trial
    ready=[];motions=[];clicks=[];bad=0;order=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or int(m[1])!=pid or m[2].strip()!=TAG:continue
        v=m[3].strip()
        if not v.startswith(PREFIX):continue
        if not v.endswith(suffix):bad+=1;continue
        v=v[len(PREFIX):-len(suffix)]
        a=READY.fullmatch(v);b=MOTION.fullmatch(v);c=CLICK.fullmatch(v)
        if a:
            ready.append(tuple(map(int,a.groups())))
            if motions or clicks:bad+=1
        elif b:
            if len(ready)!=1 or len(motions)>=32:bad+=1;continue
            row=dict(zip(("channel","source","action","tool","primary","single","hit"),b.groups()))
            for k in ("primary","single","hit"):row[k]=row[k]=="true"
            motions.append(row);order.append(row["action"])
        elif c:
            clicks.append(int(c[1]));order.append("CLICK")
        else:bad+=1
    return ready,motions,clicks,bad,order

def recent(dump):
    # Android InputDispatcher dumps recent dispatched OR dropped events.
    # This establishes OS observation, not successful app delivery.
    lines=dump.splitlines();headers=[i for i,l in enumerate(lines) if re.fullmatch(r"\s*RecentQueue: length=\d+\s*",l)]
    if not headers:
        return [],bool(sum(l.strip()=="RecentQueue: <empty>" for l in lines)==1)
    if len(headers)!=1:return [],False
    i=headers[0];header=lines[i];n=int(header.split("=")[-1])
    if not 0<=n<=128:return [],False
    indent=len(header)-len(header.lstrip())
    entries=[]
    for l in lines[i+1:]:
        if not l.strip():break
        if len(l)-len(l.lstrip())<=indent:break
        entries.append(l.strip())
    if len(entries)!=n:return [],False
    rows=[]
    for l in entries:
        if not l.startswith("MotionEvent("):continue
        s=re.search(r"\bsource=0x([0-9a-fA-F]{1,8})\b",l)
        a=re.search(r"\baction=(DOWN|UP|MOVE|CANCEL|HOVER_MOVE|BUTTON_PRESS|BUTTON_RELEASE|[0-9]+)\b",l)
        age=re.search(r", age=(-?[0-9]+(?:\.[0-9]+)?)ms$",l)
        pt=re.search(r"\bpointers=\[\s*[0-9]+:\s*\((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\)\s*\]",l)
        if not(s and a and age and pt):continue
        source={0x1002:"TOUCHSCREEN",0x2002:"MOUSE"}.get(int(s[1],16),"OTHER")
        action={"0":"DOWN","1":"UP","2":"MOVE","3":"CANCEL","11":"BUTTON_PRESS","12":"BUTTON_RELEASE"}.get(a[1],a[1])
        rows.append(dict(source=source,action=action,age=float(age[1]),x=float(pt[1]),y=float(pt[2])))
    return rows,True

def os_match(before,after,point,source,elapsed_ms):
    pre,pre_ok=recent(before);post,post_ok=recent(after)
    def hit(r):return abs(r["x"]-point[0])<=1 and abs(r["y"]-point[1])<=1
    old=[r for r in pre if hit(r) and r["source"]==source and r["action"] in ("DOWN","UP") and -50<=r["age"]<=5000]
    fresh=[r for r in post if hit(r) and r["action"] in ("DOWN","UP","CANCEL") and -50<=r["age"]<=min(5000,elapsed_ms+250)]
    exact=bool(pre_ok and post_ok and not old and [(r["source"],r["action"]) for r in fresh]==[(source,"DOWN"),(source,"UP")])
    return dict(recent_queue_parsed=pre_ok and post_ok,preexisting_fresh_match=bool(old),
                fresh_target_rows=len(fresh),android_recent_source_exact=exact)

def classify(log,run,trial,pid,point):
    ready,motions,clicks,bad,order=parse(log,run,trial,pid)
    expected="TOUCHSCREEN" if trial=="touch" else "MOUSE"
    pairs=[r for r in motions if r["action"] in ("DOWN","UP","CANCEL")]
    exact=bool(len(ready)==1 and ready[0][:2]==point and not bad and
        [r["action"] for r in pairs]==["DOWN","UP"] and all(r["source"]==expected and r["single"] and r["hit"] for r in pairs)
        and all(r["source"]==expected for r in motions))
    # A native Button click is separate from input delivery, and not Unity.
    clicked=bool(exact and clicks==[1] and order.index("CLICK")>order.index("UP"))
    return dict(trial=trial,expected_source=expected,ready_count=len(ready),malformed_count=bad,
        motion_count=len(motions),states=motions if exact else [],android_activity_source_exact=exact,
        native_button_click_count=len(clicks),native_button_click_observed=clicked,
        mouse_tool_confirmed=bool(trial=="mouse" and exact and all(r["tool"]=="MOUSE" for r in pairs)),
        mouse_primary_down_confirmed=bool(trial=="mouse" and exact and pairs[0]["primary"]),
        unity_observed=False,original_game=False,white_mesh_repair_verified=False,physical_device_tested=False)

def explicit_tool(q):
    if not q["android_activity_source_exact"]:return False
    rows=[r for r in q["states"] if r["action"] in ("DOWN","UP","CANCEL")]
    if len(rows)!=2 or [r["action"] for r in rows]!=["DOWN","UP"]:return False
    tool="FINGER" if q["trial"]=="touch" else "MOUSE"
    return all(r["tool"]==tool for r in rows) and [r["primary"] for r in rows]==[q["trial"]=="mouse",False]

def transport_receipt(output):
    fields={}
    rules=dict(scope_exact=r"true|false",down_transport=r"true|false",up_transport=r"true|false",
        stage=r"ARGUMENTS|AUTOMATION|SCOPE|PREPARE|DOWN|UP|COMPLETE",
        failure=r"NONE|SECURITY|STATE|ARGUMENT|OTHER",scope_samples=r"[0-9]{1,2}",
        empty_roots=r"[0-9]{1,2}",other_roots=r"[0-9]{1,2}")
    valid=True
    for line in output.splitlines():
        if not line.startswith("INSTRUMENTATION_RESULT: "):continue
        m=re.fullmatch(r"INSTRUMENTATION_RESULT: ([a-z_]+)=(.*)",line)
        if not m or m[1] in fields or m[1] not in rules or not re.fullmatch(rules[m[1]],m[2]):
            valid=False;continue
        fields[m[1]]=m[2]
    codes=re.findall(r"(?m)^INSTRUMENTATION_CODE: (-?\d+)\s*$",output)
    valid=bool(valid and set(fields)==set(rules) and codes in (["-1"],["0"]))
    if not valid:return dict(receipt_valid=False,verified=False,stage="UNAVAILABLE")
    for k in ("scope_exact","down_transport","up_transport"):fields[k]=fields[k]=="true"
    for k in ("scope_samples","empty_roots","other_roots"):fields[k]=int(fields[k])
    scope=fields["scope_exact"];down=fields["down_transport"];up=fields["up_transport"]
    phase=fields["stage"];failure=fields["failure"];n=fields["scope_samples"]
    valid=bool(0<=n<=25 and fields["empty_roots"]+fields["other_roots"]<=n
        and (not scope or n>=1)
        and (not down or scope) and (not up or down)
        and (phase not in ("ARGUMENTS","AUTOMATION","SCOPE") or not(scope or down or up))
        and (phase not in ("PREPARE","DOWN","UP","COMPLETE") or scope)
        and (phase not in ("PREPARE","DOWN") or not(down or up))
        and (phase!="UP" or (down and not up))
        and (phase!="COMPLETE" or (scope and down and up and failure=="NONE"))
        and (phase=="COMPLETE" or failure!="NONE")
        and ((codes==["-1"])==(phase=="COMPLETE")))
    if not valid:return dict(receipt_valid=False,verified=False,stage="INCONSISTENT")
    fields.update(receipt_valid=True,verified=phase=="COMPLETE")
    return fields

def self_test():
    run="123-1";p=321;xy=(500,300)
    def row(v,trial="mouse",pid=p):return f"12-11 00:00:00.001 {pid} 322 I {TAG} : "+PREFIX+v+" run="+run+" trial="+trial+"\n"
    ready=row("READY x=500 y=300 uptime=1000 calls=0")
    down=row("MOTION channel=TOUCH_DISPATCH source=MOUSE action=DOWN tool=MOUSE primary=true single=true hit=true")
    up=row("MOTION channel=TOUCH_DISPATCH source=MOUSE action=UP tool=MOUSE primary=false single=true hit=true")
    click=row("CLICK count=1")
    good=ready+down+up+click
    def audit(v):return classify(v,run,"mouse",p,xy)
    assert audit(good)["android_activity_source_exact"] and audit(good)["native_button_click_observed"]
    assert audit(good)["mouse_tool_confirmed"] and audit(good)["mouse_primary_down_confirmed"]
    assert not audit(good.replace("source=MOUSE","source=TOUCHSCREEN"))["android_activity_source_exact"]
    assert not audit(good.replace("hit=true","hit=false"))["android_activity_source_exact"]
    assert not audit(ready+down+up)["native_button_click_observed"]
    assert not audit(ready+down+click+up)["native_button_click_observed"]
    assert not audit(good+click)["native_button_click_observed"]
    assert not audit(good.replace("trial=mouse","trial=touch"))["android_activity_source_exact"]
    assert not audit(good.replace("321 322","323 322"))["android_activity_source_exact"]
    assert not audit(good+down)["android_activity_source_exact"]
    pre="  RecentQueue: <empty>\n"
    post="  RecentQueue: length=2\n"+''.join(f"    MotionEvent(deviceId=2, source=0x00002002, displayId=0, action={a}, buttonState=0x00000000, pointers=[0: (500.0, 300.0)]), policyFlags=0x0, age=50ms\n" for a in ("DOWN","UP"))+"  PendingEvent: <none>\n"
    assert os_match(pre,post,xy,"MOUSE",500)["android_recent_source_exact"]
    assert not os_match(post,post,xy,"MOUSE",500)["android_recent_source_exact"]
    assert not os_match(pre,post.replace("00002002","00001002"),xy,"MOUSE",500)["android_recent_source_exact"]
    assert not os_match(pre,post.replace("age=50ms","age=8000ms"),xy,"MOUSE",500)["android_recent_source_exact"]
    focused="  mCurrentFocus=Window{123abc u0 "+PKG+"/.SourceActivity}\n"
    assert fixture_focus_exact(focused)
    assert not fixture_focus_exact(focused.replace(PKG,"com.alwansan.raft.androidtest"))
    assert not fixture_focus_exact(focused+focused)
    assert not fixture_focus_exact("  mCurrentFocus=null\n")
    assert not fixture_focus_exact(focused.replace("u0 ","u10 "))
    assert explicit_tool(audit(good))
    assert not explicit_tool(audit(good.replace("tool=MOUSE","tool=UNKNOWN")))
    assert not explicit_tool(audit(good.replace("primary=true","primary=false")))
    assert not explicit_tool(audit(good.replace("primary=false","primary=true")))
    touch=good.replace("trial=mouse","trial=touch").replace("source=MOUSE","source=TOUCHSCREEN").replace("tool=MOUSE","tool=FINGER").replace("primary=true","primary=false")
    assert explicit_tool(classify(touch,run,"touch",p,xy))
    assert not explicit_tool(classify(touch.replace("tool=FINGER","tool=UNKNOWN"),run,"touch",p,xy))
    transport="INSTRUMENTATION_RESULT: scope_exact=true\nINSTRUMENTATION_RESULT: down_transport=true\nINSTRUMENTATION_RESULT: up_transport=true\nINSTRUMENTATION_RESULT: stage=COMPLETE\nINSTRUMENTATION_RESULT: failure=NONE\nINSTRUMENTATION_RESULT: scope_samples=2\nINSTRUMENTATION_RESULT: empty_roots=1\nINSTRUMENTATION_RESULT: other_roots=0\nINSTRUMENTATION_CODE: -1\n"
    assert transport_receipt(transport)["verified"]
    assert not transport_receipt(transport.replace("up_transport=true","up_transport=false"))["verified"]
    assert not transport_receipt(transport.replace("CODE: -1","CODE: 0"))["receipt_valid"]
    assert not transport_receipt(transport+"INSTRUMENTATION_RESULT: scope_exact=true\n")["receipt_valid"]
    scope_fail=transport.replace("scope_exact=true","scope_exact=false").replace("down_transport=true","down_transport=false").replace("up_transport=true","up_transport=false").replace("stage=COMPLETE","stage=SCOPE").replace("failure=NONE","failure=STATE").replace("CODE: -1","CODE: 0")
    assert transport_receipt(scope_fail)["receipt_valid"] and not transport_receipt(scope_fail)["verified"]
    assert not transport_receipt(transport.replace("scope_samples=2","scope_samples=26"))["receipt_valid"]
    assert not transport_receipt(transport.replace("empty_roots=1","empty_roots=3"))["receipt_valid"]
    assert not transport_receipt(scope_fail.replace("down_transport=false","down_transport=true"))["receipt_valid"]
    assert not transport_receipt(scope_fail.replace("failure=STATE","failure=NONE"))["receipt_valid"]
    assert not transport_receipt(transport.replace("stage=COMPLETE","stage=UP"))["receipt_valid"]
    print("RAFT_SOURCE_FIXTURE_SELF_TEST cases=35")

def adb(*args,timeout=20):
    p=subprocess.run(ADB+list(args),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode or len(p.stdout)>MAX:raise RuntimeError("adb_failed")
    return p.stdout.decode("utf-8",errors="replace")

def pid():
    p=subprocess.run(ADB+["shell","pidof",PKG],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8)
    s=p.stdout.decode("ascii",errors="ignore").strip()
    if p.returncode==1 and not s and not p.stderr.strip():return None
    if p.returncode!=0 or not re.fullmatch(r"[1-9][0-9]*",s):raise RuntimeError("pid_query_failed")
    return int(s)

def fixture_focus_exact(text):
    # Shared game/Unity helper whitelists only androidtest and proofcanary.
    # This independent native fixture admits exactly its own package, never
    # broadens the original game's foreground gate.
    fields=[x for x in text.splitlines() if x.strip().startswith("mCurrentFocus=")]
    return len(fields)==1 and FOCUS.findall(text)==[PKG]

def focus():
    return fixture_focus_exact(adb("shell","dumpsys","window",timeout=12))

def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def trial(run,case,root):
    adb("shell","am","force-stop",PKG)
    if adb("shell","pm","clear",PKG).strip()!="Success":raise RuntimeError("clean_data_failed")
    if pid() is not None:raise RuntimeError("process_not_clean")
    adb("logcat","-c")
    launch=adb("shell","am","start","-W","-n",COMP,"--es","run",run,"--es","trial",case,timeout=35)
    if not re.search(r"(?m)^Status: ok\s*$",launch):raise RuntimeError("launch_failed")
    d=time.monotonic()+40;p=None;point=None
    stats=dict(run_id=run,trial=case,samples=0,pid_samples=0,focus_samples=0,
        ready_peak=0,motion_peak=0,click_peak=0,malformed_peak=0,
        stable_ready=False,dispatch_attempts=0,fixture_only=True,original_game=False)
    live=None
    while time.monotonic()<d:
        p=pid()
        stats["samples"]+=1
        if p:
            stats["pid_samples"]+=1
            if live is None:live=p
            if live!=p:break
            focused=focus()
            stats["focus_samples"]+=int(focused)
            log=adb("logcat","-d","-v","threadtime")
            r,m,c,b,_=parse(log,run,case,p)
            for key,value in (("ready_peak",len(r)),("motion_peak",len(m)),("click_peak",len(c)),("malformed_peak",b)):
                stats[key]=max(stats[key],value)
            if focused and len(r)==1 and not(m or c or b) and pid()==p:
                point=r[0][:2];stats["stable_ready"]=True;break
        time.sleep(.3)
    (root/(case+"-readiness.json")).write_text(json.dumps(stats,sort_keys=True)+"\n")
    print("RAFT_SOURCE_READINESS "+json.dumps(stats,sort_keys=True),flush=True)
    if point is None:raise RuntimeError("no_clean_ready_point")
    if not (0<point[0]<10000 and 0<point[1]<10000):raise RuntimeError("point_bound")
    before=adb("shell","dumpsys","input")
    if not focus() or pid()!=p:raise RuntimeError("focus_before")
    # One source-specific down/up pair through a separate instrumented
    # helper. It is real dispatcher delivery but not a physical peripheral.
    now=time.monotonic()
    response=adb("shell","am","instrument","-w","-e","run",run,"-e","trial",case,
                 "-e","x",str(point[0]),"-e","y",str(point[1]),INSTRUMENT,timeout=40)
    transport=transport_receipt(response)
    transport_ok=transport["verified"]
    after=adb("shell","dumpsys","input")
    elapsed=int((time.monotonic()-now)*1000)
    time.sleep(1.5)
    log=adb("logcat","-d","-v","threadtime")
    stable=pid()==p and focus()
    q=classify(log,run,case,p,point)
    q.update(os_match(before,after,point,q["expected_source"],elapsed))
    q.update(run_id=run,pid_stable=stable,clean_start=True,dispatch_attempts=1,transport_exit_zero=True,
        instrumentation_transport_verified=transport_ok,instrumentation_receipt=transport,explicit_tool_and_button_state=explicit_tool(q),
        synthetic_source=True,fixture_only=True)
    # No raw log, coordinate, process identifier or device identity is published.
    (root/(case+".json")).write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_SOURCE_TRIAL "+json.dumps(q,sort_keys=True),flush=True)
    return q,p

def main():
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    if not RUN.fullmatch(run) or os.environ["GITHUB_REPOSITORY"]!="alwansan/raf" or os.environ["GITHUB_REF"]!="refs/heads/experiment/raft-in-game-proof":raise RuntimeError("scope")
    root=Path(os.environ["RUNNER_TEMP"])/"input-source-safe"
    private=Path(os.environ["RUNNER_TEMP"])/"input-source-private"
    apk=private/"fixture.apk"
    h=digest(apk)
    a=adb("shell","pm","path",PKG)
    paths=re.findall(r"(?m)^package:(/data/app/[^\r\n]+/base\.apk)\s*$",a)
    if len(paths)!=1:raise RuntimeError("package_path")
    installed=private/"installed.apk"
    adb("pull",paths[0],str(installed),timeout=30)
    if digest(installed)!=h:raise RuntimeError("installed_hash")
    helper=private/"helper.apk"
    helper_hash=digest(helper)
    hpaths=re.findall(r"(?m)^package:(/data/app/[^\r\n]+/base\.apk)\s*$",adb("shell","pm","path",HELPER))
    if len(hpaths)!=1:raise RuntimeError("helper_package_path")
    helper_installed=private/"helper-installed.apk"
    adb("pull",hpaths[0],str(helper_installed),timeout=30)
    if digest(helper_installed)!=helper_hash:raise RuntimeError("helper_installed_hash")
    t,p=trial(run,"touch",root)
    m,q=trial(run,"mouse",root)
    if digest(apk)!=h:raise RuntimeError("local_hash_changed")
    adb("pull",paths[0],str(installed),timeout=30)
    if digest(installed)!=h:raise RuntimeError("installed_hash_changed")
    adb("pull",hpaths[0],str(helper_installed),timeout=30)
    if digest(helper)!=helper_hash or digest(helper_installed)!=helper_hash:raise RuntimeError("helper_hash_changed")
    exact=bool(p!=q and all(x["pid_stable"] and x["android_activity_source_exact"] and x["android_recent_source_exact"]
        and x["instrumentation_transport_verified"] and x["explicit_tool_and_button_state"] and x["native_button_click_observed"] for x in (t,m)))
    out=dict(run_id=run,apk_sha256=h,helper_sha256=helper_hash,same_installed_helper=True,
        same_installed_apk=True,clean_starts=True,distinct_processes=p!=q,
        explicit_touch_tool_and_state=t["explicit_tool_and_button_state"],
        explicit_mouse_tool_and_state=m["explicit_tool_and_button_state"],
        source_contrast_verified=exact,android_recent_queue_both=t["android_recent_source_exact"] and m["android_recent_source_exact"],
        native_touch_click=t["native_button_click_observed"],native_mouse_click=m["native_button_click_observed"],
        mouse_tool_confirmed=m["mouse_tool_confirmed"],mouse_primary_down_confirmed=m["mouse_primary_down_confirmed"],
        fixture_only=True,original_game=False,unity_observed=False,physical_device_tested=False,white_mesh_repair_verified=False)
    (root/"comparison.json").write_text(json.dumps(out,sort_keys=True)+"\n")
    print("RAFT_SOURCE_COMPARISON "+json.dumps(out,sort_keys=True))
    if not exact:raise RuntimeError("source_contrast_not_admitted")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:
        try:main()
        except Exception as e:
            code=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r"[a-z_]+",str(e)) else type(e).__name__
            print("RAFT_SOURCE_FIXTURE_FAILURE kind="+code)
            raise SystemExit(1) from None
