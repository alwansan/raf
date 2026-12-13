#!/usr/bin/env python3
"""Same installed authored Unity APK, two clean process/data starts, one injection each."""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
from clients.IN_GAME_PROOF.menu_route_receipt import guest_receipt
from clients.IN_GAME_PROOF.touch_menu_receipt import classify,focus_exact,png_size,uptime_ms

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"input-module-lineage"))
from private_touch_fixture_driver import negative_controls,messages
sys.path.insert(0,str(HERE.parent/"input-source-explicit"))
from source_receipt import os_match,transport_receipt
PKG="com.alwansan.raft.proofcanary"
HELPER="com.alwansan.raft.sourceinjector"
ADB=["adb","-s","emulator-5554"]
LIMIT=8*1024*1024
EDGE=re.compile(r"RAFT_UNITY_SOURCE_EDGE mode=(TOUCH|MOUSE) phase=(DOWN|UP) hit=(true|false) touches=([01]) frame=([0-9]{1,9}) calls=([0-9]{1,3})")
AFTER=re.compile(r"RAFT_UNITY_SOURCE_AFTER seq=([1-3]) calls=([0-9]{1,3}) wrong=([0-9]{1,3}) argument=(true|false) panel=(true|false) selectable=([0-9]{1,4}) same_scene=(true|false)")

# Independent metadata observations. Never infer Process execution from metadata or hit.
MODULE=re.compile(r"RAFT_MODULE_RUNTIME stage=(READY|TOUCH_DOWN|TOUCH_UP|MOUSE_DOWN|MOUSE_UP|AFTER[1-3]) frame=([0-9]{1,9}) status=(EXACT_VIRTUAL_SLOT|INVALID_TYPE|METHOD_UNAVAILABLE|SLOT_NOT_EXACT|AMBIGUOUS|UNAVAILABLE) lineage=(UNKNOWN|EXACT_STANDALONE|DERIVED_STANDALONE|EXACT_TOUCH|DERIVED_TOUCH|DERIVED_POINTER|OTHER_BASE) module=(UNKNOWN|UGUI|PLAYER_SCRIPT|OTHER_ASSEMBLY) process=(UNKNOWN|UGUI|PLAYER_SCRIPT|OTHER_ASSEMBLY) declaration=(UNKNOWN|SELF|INHERITED) current=(true|false) stable=(true|false) selected=(NONE|TARGET|OTHER) hit=(NA|true|false)")

def module_audit(log,run,p):
    pending=None;expected=[];rows=[];bad=0
    suffix=" run="+run
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or int(m[1])!=p or m[2].strip()!="Unity":continue
        v=m[3].strip()
        if not v.startswith(("RAFT_MODULE_RUNTIME","RAFT_UNITY_SOURCE_")):continue
        if not v.endswith(suffix):bad+=1;continue
        v=v[:-len(suffix)]
        if v.startswith("RAFT_UNITY_SOURCE_"):
            if pending is not None:bad+=1
            if v=="RAFT_UNITY_SOURCE_READY baseline=true":
                pending=("READY",None,"NA")
            elif (e:=EDGE.fullmatch(v)):
                pending=(e[1]+"_"+e[2],int(e[5]),e[3])
            elif (a:=AFTER.fullmatch(v)):
                pending=("AFTER"+a[1],None,"NA")
            else:
                bad+=1;pending=None
            if pending is not None:expected.append(pending)
        else:
            a=MODULE.fullmatch(v)
            if not a or pending is None or len(rows)>=8:
                bad+=1;pending=None;continue
            stage,frame,status,lineage,origin,process,decl,current,stable,selected,hit=a.groups()
            frame=int(frame)
            if stage!=pending[0] or (pending[1] is not None and frame!=pending[1]) or hit!=pending[2]:
                bad+=1
            if rows and frame<rows[-1]["frame"]:bad+=1
            rows.append(dict(stage=stage,frame=frame,status=status,lineage=lineage,module_origin=origin,
                process_origin=process,declaration=decl,current=current=="true",stable=stable=="true",
                selected=selected,hit=hit))
            pending=None
    if pending is not None:bad+=1
    metadata=bool(rows and not bad and len(rows)==len(expected) and rows[0]["stage"]=="READY" and
        all((x["status"],x["lineage"],x["module_origin"],x["process_origin"],x["declaration"])==
        ("EXACT_VIRTUAL_SLOT","DERIVED_STANDALONE","PLAYER_SCRIPT","UGUI","INHERITED") and
        x["current"] and x["stable"] for x in rows))
    ready=bool(metadata and len(rows)==1)
    edges=[x for x in rows if x["stage"].endswith(("_DOWN","_UP"))]
    final=bool(metadata and len(edges) in (2,4) and all(x["hit"]=="true" for x in edges) and
        [x["stage"] for x in rows[-3:]]==["AFTER1","AFTER2","AFTER3"])
    return dict(module_pre_ready=ready,module_runtime_admitted=final,module_metadata_exact=metadata,
        malformed_count=bad,observations=rows,process_execution_verified=False,
        independent_raycast_not_dispatch=True,fixture_only=True,original_game=False)

def module_self_test():
    run="123-1";pid=321
    def l(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+" run="+run+"\n"
    def row(stage,frame,hit="NA"):
        return l(f"RAFT_MODULE_RUNTIME stage={stage} frame={frame} status=EXACT_VIRTUAL_SLOT lineage=DERIVED_STANDALONE module=PLAYER_SCRIPT process=UGUI declaration=INHERITED current=true stable=true selected=NONE hit={hit}")
    pre=l("RAFT_UNITY_SOURCE_READY baseline=true")+row("READY",10)
    good=pre
    for phase,frame in (("DOWN",20),("UP",30)):
        good+=l(f"RAFT_UNITY_SOURCE_EDGE mode=MOUSE phase={phase} hit=true touches=0 frame={frame} calls=0")+row("MOUSE_"+phase,frame,"true")
    for n in (1,2,3):
        good+=l(f"RAFT_UNITY_SOURCE_AFTER seq={n} calls=1 wrong=0 argument=true panel=true selectable=3 same_scene=true")+row("AFTER"+str(n),30+n)
    def check(s):return module_audit(s,run,pid)
    assert check(pre)["module_pre_ready"] and not check(pre)["module_runtime_admitted"]
    assert check(good)["module_runtime_admitted"] and not check(good)["process_execution_verified"]
    for bad in (good.replace("stable=true","stable=false"),good.replace("current=true","current=false"),
                good.replace("process=UGUI","process=OTHER_ASSEMBLY"),good.replace("declaration=INHERITED","declaration=SELF"),
                good.replace("stage=MOUSE_UP frame=30","stage=MOUSE_UP frame=29"),
                good.replace(row("MOUSE_DOWN",20,"true"),""),good+row("AFTER3",33),
                good.replace("hit=true run=","hit=false run="),
                good.replace("run=123-1","run=124-1"),good.replace("321 322","322 322")):
        assert not check(bad)["module_runtime_admitted"]
    print("RAFT_MODULE_RUNTIME_SELF_TEST cases=12")

def publish(q,path,marker):
    path.write_text(json.dumps(q,sort_keys=True)+"\n")
    print(marker+" "+json.dumps(q,sort_keys=True),flush=True)

def scoped_rows(log,run,p):
    rows=[]
    for l in log.splitlines():
        m=LINE.fullmatch(l)
        if m and int(m[1])==p and m[2].strip()=="Unity":
            v=m[3].strip()
            if v.startswith(("RAFT_UNITY_SOURCE_","RAFT_PROOF_RECEIVER_","RAFT_TOUCH_FIXTURE_CALL ","RAFT_RECEIVER_DECOY ")):
                rows.append(v)
    return rows

def audit(log,run,case,p):
    rows=scoped_rows(log,run,p)
    suffix=" run="+run
    ready=0;bad=0;edges=[];after=[];entry=[];other=[];calls=[];decoy=[];order=[]
    for i,v in enumerate(rows):
        if v.startswith("RAFT_UNITY_SOURCE_"):
            if not v.endswith(suffix):bad+=1;continue
            v=v[:-len(suffix)]
            if v=="RAFT_UNITY_SOURCE_READY baseline=true":
                if ready or edges or after:bad+=1
                ready+=1
            elif (m:=EDGE.fullmatch(v)):
                if ready!=1 or len(edges)>=8:bad+=1;continue
                row=dict(mode=m[1],phase=m[2],hit=m[3]=="true",touches=int(m[4]),frame=int(m[5]),calls=int(m[6]))
                edges.append(row);order.append((i,m[1],m[2]))
            elif (m:=AFTER.fullmatch(v)):
                if not edges or len(after)>=3:bad+=1;continue
                after.append(dict(seq=int(m[1]),calls=int(m[2]),wrong=int(m[3]),argument=m[4]=="true",panel=m[5]=="true",selectable=int(m[6]),same_scene=m[7]=="true"))
            else:bad+=1
        elif v.startswith("RAFT_PROOF_RECEIVER_ENTRY "):
            m=re.fullmatch(r"RAFT_PROOF_RECEIVER_ENTRY run="+re.escape(run)+r" count=([0-9]{1,2}) exact_argument=(true|false) phase=([012])",v)
            if not m or len(entry)>=8:bad+=1;continue
            entry.append(dict(count=int(m[1]),exact=m[2]=="true",phase=int(m[3])))
            order.append((i,"ENTRY","CALL"))
        elif v.startswith("RAFT_PROOF_RECEIVER_OTHER "):
            if v!="RAFT_PROOF_RECEIVER_OTHER run="+run+" count=1":bad+=1
            other.append(i)
        elif v.startswith("RAFT_TOUCH_FIXTURE_CALL "):
            if v!="RAFT_TOUCH_FIXTURE_CALL run="+run+" count=1 exact_argument=true fixture_only=true":bad+=1
            calls.append(i)
        elif v.startswith("RAFT_RECEIVER_DECOY "):
            if v!="RAFT_RECEIVER_DECOY run="+run+" fixture_only=true":bad+=1
            decoy.append(i)
        elif v not in ["RAFT_PROOF_RECEIVER_"+x+" run="+run for x in ("READY","BEGIN","END")]:
            bad+=1
    expected=case.upper()
    e=[x for x in edges if x["mode"]==expected]
    touch=[x for x in edges if x["mode"]=="TOUCH"]
    mouse=[x for x in edges if x["mode"]=="MOUSE"]
    phases=bool(ready==1 and not bad and len(e)==2 and [x["phase"] for x in e]==["DOWN","UP"]
        and all(x["hit"] and x["calls"]==0 and x["touches"]==(1 if case=="touch" else 0) for x in e)
        and e[0]["frame"]<e[1]["frame"] and (case=="touch" or not touch))
    release=[i for i,m,k in order if m==expected and k=="UP"]
    method=[i for i,m,k in order if m=="ENTRY"]
    entry_ok=bool(phases and entry==[dict(count=1,exact=True,phase=2 if case=="touch" else 0)]
        and len(other)==len(decoy)==len(calls)==len(method)==len(release)==1
        and other[0]<decoy[0]<release[0]<method[0]<calls[0])
    effect=bool(len(after)==3 and [x["seq"] for x in after]==[1,2,3] and
        all(x["calls"]==1 and x["wrong"]==0 and x["argument"] and x["panel"] and x["selectable"]==3 and x["same_scene"] for x in after))
    return dict(trial=case,ready_count=ready,malformed_count=bad,edges=edges,after=after,
        touch_edges=len(touch),mouse_edges=len(mouse),expected_unity_phases=phases,
        exact_receiver_after_release=entry_ok,receiver_entries=len(entry),exact_receiver_entries=sum(x["exact"] for x in entry),
        native_fixture_receiver_calls=len(calls),decoy_calls=len(decoy),ui_effect_observed=effect,
        unity_mouse_without_touch=case=="mouse" and phases and not touch,fixture_only=True,original_game=False,
        world_entry_verified=False,white_mesh_repair_verified=False,physical_device_tested=False)

def self_test():
    r="123-1";p=321
    def line(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+"\n"
    def edge(m,phase,frame,touches):return line(f"RAFT_UNITY_SOURCE_EDGE mode={m} phase={phase} hit=true touches={touches} frame={frame} calls=0 run={r}")
    def good(case):
        m=case.upper();t=int(case=="touch")
        return (line("RAFT_PROOF_RECEIVER_READY run="+r)+line("RAFT_PROOF_RECEIVER_OTHER run="+r+" count=1")+
            line("RAFT_RECEIVER_DECOY run="+r+" fixture_only=true")+line("RAFT_UNITY_SOURCE_READY baseline=true run="+r)+
            edge(m,"DOWN",20,t)+edge(m,"UP",30,t)+
            line("RAFT_PROOF_RECEIVER_ENTRY run="+r+" count=1 exact_argument=true phase="+str(2 if t else 0))+
            line("RAFT_TOUCH_FIXTURE_CALL run="+r+" count=1 exact_argument=true fixture_only=true")+
            "".join(line(f"RAFT_UNITY_SOURCE_AFTER seq={i} calls=1 wrong=0 argument=true panel=true selectable=3 same_scene=true run={r}") for i in (1,2,3)))
    def check(s,case="mouse"):return audit(s,r,case,p)
    m=good("mouse");t=good("touch")
    for s,case in ((m,"mouse"),(t,"touch")):
        q=check(s,case);assert q["expected_unity_phases"] and q["exact_receiver_after_release"] and q["ui_effect_observed"]
    assert check(m)["unity_mouse_without_touch"]
    assert not check(m.replace("mode=MOUSE","mode=TOUCH"))["expected_unity_phases"]
    assert not check(m.replace("touches=0","touches=1"))["expected_unity_phases"]
    assert not check(m.replace("frame=30","frame=20"))["expected_unity_phases"]
    assert not check(m.replace("hit=true","hit=false"))["expected_unity_phases"]
    assert not check(m.replace("exact_argument=true phase=0","exact_argument=false phase=0"))["exact_receiver_after_release"]
    assert not check(m.replace("phase=0\n","phase=2\n"))["exact_receiver_after_release"]
    assert not check(m.replace("selectable=3","selectable=1"))["ui_effect_observed"]
    assert not check(m+edge("MOUSE","UP",40,0))["expected_unity_phases"]
    assert not check(m.replace("321 322","322 322"))["expected_unity_phases"]
    assert not check(m.replace("run=123-1","run=124-1"))["expected_unity_phases"]
    assert not check(m.replace("same_scene=true","same_scene=false"))["ui_effect_observed"]
    print("RAFT_UNITY_SOURCE_SELF_TEST cases=14")

def adb(*a,timeout=20,binary=False):
    p=subprocess.run(ADB+list(a),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode or len(p.stdout)>LIMIT:raise RuntimeError("adb_failed")
    return p.stdout if binary else p.stdout.decode(errors="replace")

def pid():
    p=subprocess.run(ADB+["shell","pidof",PKG],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8)
    s=p.stdout.decode("ascii",errors="ignore").strip()
    if p.returncode==1 and not s and not p.stderr.strip():return None
    if p.returncode!=0 or not re.fullmatch(r"[1-9][0-9]*",s):raise RuntimeError("pid_query_failed")
    return int(s)

def focus():return focus_exact(adb("shell","dumpsys","window",timeout=12),PKG)
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def installed(package,local,out):
    paths=re.findall(r"(?m)^package:(/data/app/[^\r\n]+/base\.apk)\s*$",adb("shell","pm","path",package))
    if len(paths)!=1:raise RuntimeError("installed_package_path")
    adb("pull",paths[0],str(out),timeout=90)
    h=digest(local)
    if digest(out)!=h:raise RuntimeError("installed_hash_mismatch")
    return h

def trial(run,case,root,d,build):
    adb("shell","am","force-stop",PKG)
    if adb("shell","pm","clear",PKG).strip()!="Success" or pid() is not None:raise RuntimeError("clean_start_failed")
    adb("logcat","-c")
    launch=subprocess.run([sys.executable,"-B",str(HERE.parent/"receiver-compiler-fixture/guest_launch_receipt.py"),"launch"],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=70)
    launch_path=root/"guest-launch.json"
    q=json.loads(launch_path.read_text())
    publish(q,root/(case+"-launch.json"),"RAFT_UNITY_SOURCE_LAUNCH")
    if launch.returncode or not q["launch_admitted"] or q["launch_attempts"]!=1:raise RuntimeError("launch_failed")
    stop=time.monotonic()+190;live=None;point=None;last={};module_pre={}
    while time.monotonic()<stop:
        p=pid()
        if not p or not focus():time.sleep(1);continue
        if live is None:live=p
        if live!=p:raise RuntimeError("pid_changed_before_input")
        screen=d/(case+".png")
        screen.write_bytes(adb("exec-out","screencap","-p",timeout=15,binary=True))
        log=adb("logcat","-d","-v","threadtime",timeout=15)
        focused=focus();after=pid();t0=time.monotonic()
        now=uptime_ms(adb("shell","cat","/proc/uptime",timeout=8))
        last,pt=classify(log,run,p,after,build,png_size(screen),now,focused)
        witness=audit(log,run,case,p)
        module_pre=module_audit(log,run,p)
        controls=negative_controls(messages(log,p,run),run)
        if pt is None or not controls or witness["ready_count"]!=1 or witness["edges"] or witness["malformed_count"] or witness["receiver_entries"] or not module_pre["module_pre_ready"]:
            time.sleep(1);continue
        if pid()!=p or time.monotonic()-t0>.9:continue
        point=pt;break
    last.update(trial=case,negative_controls_admitted=bool(point),dispatch_attempts=0,module_pre=module_pre)
    publish(last,root/(case+"-point.json"),"RAFT_UNITY_SOURCE_POINT")
    if point is None:raise RuntimeError("no_admitted_point")
    pre=adb("shell","dumpsys","input")
    if pid()!=live or not focus():raise RuntimeError("pre_input_focus")
    # Only one instrumentation request; no retry or substitute gesture.
    now=time.monotonic()
    raw=adb("shell","am","instrument","-w","-e","run",run,"-e","trial",case,
        "-e","x",str(point[0]),"-e","y",str(point[1]),HELPER+"/.SourceInstrumentation",timeout=40)
    receipt=transport_receipt(raw)
    post=adb("shell","dumpsys","input")
    elapsed=int((time.monotonic()-now)*1000)
    osq=os_match(pre,post,point,"TOUCHSCREEN" if case=="touch" else "MOUSE",elapsed)
    end=time.monotonic()+30
    while time.monotonic()<end:
        if pid()!=live:break
        log=adb("logcat","-d","-v","threadtime",timeout=15)
        result=audit(log,run,case,live)
        if len(result["after"])==3:break
        time.sleep(1)
    time.sleep(2)
    log=adb("logcat","-d","-v","threadtime",timeout=15)
    final=audit(log,run,case,live)
    final.update(osq)
    final["module_runtime"]=module_audit(log,run,live)
    stable=pid()==live and focus()
    final.update(run_id=run,clean_start=True,dispatch_attempts=1,pid_stable=stable,
        instrumentation_receipt=receipt,instrumentation_transport_verified=receipt["verified"],
        android_vulkan_menu_admitted=guest_receipt(log,run,live,live if stable else None,build)["menu_route_ready_admitted"],
        synthetic_source=True,negative_controls_admitted=True,point_admitted=True)
    final["case_pass"]=bool(stable and final["android_vulkan_menu_admitted"] and receipt["verified"] and
        osq["android_recent_source_exact"] and final["expected_unity_phases"] and final["exact_receiver_after_release"] and
        final["ui_effect_observed"] and final["module_runtime"]["module_runtime_admitted"] and (case=="touch" or final["unity_mouse_without_touch"]))
    publish(final,root/(case+"-unity.json"),"RAFT_UNITY_SOURCE_TRIAL")
    return final,live

def main():
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    if not RUN.fullmatch(run) or os.environ["GITHUB_REPOSITORY"]!="alwansan/raf" or os.environ["GITHUB_REF"]!="refs/heads/experiment/raft-in-game-proof":raise RuntimeError("scope")
    root=Path(os.environ["RUNNER_TEMP"])/"touch-safe"
    d=Path("proof-native-private/touch-guest")
    build=json.loads((root/"menu-build.json").read_text())
    apk=Path("proof-native-private/builds/TouchFixture.apk")
    helper=d/"helper.apk"
    h=installed(PKG,apk,d/"installed.apk")
    hh=installed(HELPER,helper,d/"helper-installed.apk")
    assert h==json.loads((root/"build.json").read_text())["apk_sha256"]
    t,p=trial(run,"touch",root,d,build)
    m,q=trial(run,"mouse",root,d,build)
    same=installed(PKG,apk,d/"installed.apk")==h and installed(HELPER,helper,d/"helper-installed.apk")==hh
    out=dict(run_id=run,apk_sha256=h,helper_sha256=hh,same_installed_bytes=same,distinct_processes=p!=q,
        clean_starts=True,touch_case_pass=t["case_pass"],mouse_case_pass=m["case_pass"],
        mouse_without_touch=m["unity_mouse_without_touch"],comparison_pass=bool(same and p!=q and t["case_pass"] and m["case_pass"]),
        fixture_only=True,original_game=False,world_entry_verified=False,white_mesh_repair_verified=False,physical_device_tested=False)
    publish(out,root/"source-comparison.json","RAFT_UNITY_SOURCE_COMPARISON")
    if not out["comparison_pass"]:raise RuntimeError("comparison_not_admitted")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test();module_self_test()
    else:
        try:main()
        except Exception as e:
            code=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r"[a-z_]+",str(e)) else type(e).__name__
            print("RAFT_UNITY_SOURCE_FAILURE kind="+code)
            raise SystemExit(1) from None
