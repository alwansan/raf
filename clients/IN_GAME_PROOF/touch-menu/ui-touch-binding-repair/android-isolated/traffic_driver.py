#!/usr/bin/env python3
"""Separate clean authored Android touch/mouse trials. No original game."""
import json,os,re,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"module-runtime-audit"))
from unity_source_driver import (adb,pid,focus,installed,publish,os_match,transport_receipt,
    PKG,HELPER,RUN,LINE,png_size)
FIELDS=("rows","raw","handled","point","down","up","other","positive")
READY=re.compile(r"RAFT_TRAFFIC_ANDROID_READY run=([0-9]+-[0-9]+) width=([0-9]{1,5}) height=([0-9]{1,5}) exact_type=true current=true hit=true vulkan=true")
SAMPLE=re.compile(r"RAFT_TRAFFIC_ANDROID_SAMPLE run=([0-9]+-[0-9]+) seq=([0-9]{1,3}) calls=([0-9]{1,5}) effect=(true|false) current=(true|false)"+ "".join(" "+d+"_"+k+r"=([0-9]{1,6})" for d in ("mouse","touch") for k in FIELDS))
def parse(log,run,p):
    ready=[];samples=[];bad=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or int(m[1])!=p or m[2].strip()!="Unity":continue
        s=m[3].strip()
        if not s.startswith("RAFT_TRAFFIC_ANDROID_"):continue
        a=READY.fullmatch(s)
        if a and a[1]==run and not samples and not ready:
            w,h=map(int,a.groups()[1:]);ready.append((w,h))
            if not (100<=w<=8192 and 100<=h<=8192):bad+=1
            continue
        a=SAMPLE.fullmatch(s)
        if not a or a[1]!=run or len(ready)!=1 or len(samples)>=120:
            bad+=1;continue
        seq,calls=int(a[2]),int(a[3]);v=list(map(int,a.groups()[5:]))
        q=dict(seq=seq,calls=calls,effect=a[4]=="true",current=a[5]=="true")
        q.update({d:dict(zip(FIELDS,v[i*len(FIELDS):(i+1)*len(FIELDS)])) for i,d in enumerate(("mouse","touch"))})
        if seq!=len(samples)+1 or not q["current"] or calls>100:bad+=1
        for d in ("mouse","touch"):
            r=q[d]
            if r["rows"]>8 or r["positive"]>r["rows"] or r["handled"]>r["raw"] or any(x>8*65535 for x in r.values()):bad+=1
            if samples and any(r[k]<samples[-1][d][k] for k in FIELDS):bad+=1
        if samples and calls<samples[-1]["calls"]:bad+=1
        samples.append(q)
    return dict(ready_count=len(ready),size=ready[0] if len(ready)==1 else None,samples=samples,malformed_count=bad)
def scope_proof(log,run,p):
    scopes=[];proofs=[];bad=0
    scope=re.compile(r"RAFT_UI_BINDING_ANDROID_SCOPE run=([0-9]+-[0-9]+) group_preserved=true exact_delta=true user_associated=true unpaired_excluded=true other_actions_unchanged=true live_edit=true isolated_large_map=true unrelated_callbacks=true")
    proof=re.compile(r"RAFT_UI_BINDING_ANDROID_PROOF run=([0-9]+-[0-9]+) paired=true point=([0-9]{1,2}) click=([0-9]{1,2}) group_preserved=true exact_delta=true actual_button=true unpaired_excluded=true")
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or int(m[1])!=p or m[2].strip()!="Unity":continue
        t=m[3].strip()
        if not t.startswith("RAFT_UI_BINDING_ANDROID_"):continue
        a=scope.fullmatch(t)
        if a and a[1]==run and not scopes and not proofs:
            scopes.append(True);continue
        a=proof.fullmatch(t)
        if a and a[1]==run and len(scopes)==1 and not proofs and 2<=int(a[2])<=64 and 2<=int(a[3])<=64:
            proofs.append(dict(point=int(a[2]),click=int(a[3])));continue
        bad+=1
    return dict(scope_admitted=len(scopes)==1 and not bad,proof_admitted=len(scopes)==1 and len(proofs)==1 and not bad,
        proof=proofs[0] if len(proofs)==1 else None,malformed=bad)
def baseline(q):
    if q["ready_count"]!=1 or q["malformed_count"] or not q["samples"]:return False
    return all(x["calls"]==0 and not x["effect"] and all(x[d]["down"]==x[d]["up"]==x[d]["positive"]==0 for d in ("touch","mouse")) for x in q["samples"])
def classify(q,b,case):
    d=case;o="mouse" if case=="touch" else "touch"
    ss=q["samples"];ok=bool(q["ready_count"]==1 and not q["malformed_count"] and ss and b and len(ss)>b["seq"] and ss[b["seq"]-1]==b)
    f=ss[-1] if ss else None
    raw=bool(ok and f[d]["raw"]-b[d]["raw"]>=2)
    actions=bool(ok and f[d]["point"]>b[d]["point"] and f[d]["down"]>b[d]["down"] and f[d]["up"]>b[d]["up"])
    exact=bool(raw and actions and f[d]["positive"]==1 and f[d]["other"]==0)
    isolated=bool(ok and f[o]["down"]==b[o]["down"] and f[o]["up"]==b[o]["up"] and f[o]["positive"]==0)
    effect=bool(ok and len(ss)>=3 and ss[-3]["seq"]>b["seq"] and all(x["calls"]==1 and x["effect"] for x in ss[-3:]))
    return dict(observation_admitted=ok,source_raw_observed=raw,source_actions_observed=actions,
        same_device_positive=exact,other_source_click_absent=isolated,ui_effect_observed=effect,
        sample_count=len(ss),malformed_count=q["malformed_count"],before=b,after=f,
        process_execution_instrumented=False,fixture_only=True,original_game=False,
        physical_device_tested=False,white_mesh_repair_verified=False)
def self_test():
    run="123-1";p=321
    def line(s):return "12-11 00:00:00.001 321 322 I Unity : "+s+"\n"
    def sample(i,calls=0,source="touch"):
        t="RAFT_TRAFFIC_ANDROID_SAMPLE run="+run+" seq="+str(i)+" calls="+str(calls)+" effect="+("true" if calls else "false")+" current=true"
        for d in ("mouse","touch"):
            vals=(1,3,0,1,1,1,0,1) if calls and d==source else (0,0,0,0,0,0,0,0)
            t+="".join(" "+d+"_"+k+"="+str(v) for k,v in zip(FIELDS,vals))
        return line(t)
    pre=line("RAFT_TRAFFIC_ANDROID_READY run="+run+" width=1280 height=720 exact_type=true current=true hit=true vulkan=true")+sample(1)
    q=parse(pre,run,p);assert baseline(q)
    b=q["samples"][-1]
    for d in ("touch","mouse"):
        good=pre+"".join(sample(i,1,d) for i in (2,3,4));r=classify(parse(good,run,p),b,d)
        assert all(r[k] for k in ("observation_admitted","source_raw_observed","source_actions_observed","same_device_positive","other_source_click_absent","ui_effect_observed"))
        assert not classify(parse(good.replace("current=true","current=false"),run,p),b,d)["observation_admitted"]
        assert not classify(parse(good.replace(d+"_positive=1",d+"_positive=0"),run,p),b,d)["same_device_positive"]
        assert not classify(parse(good.replace("calls=1","calls=2"),run,p),b,d)["ui_effect_observed"]
    assert not baseline(parse(pre.replace("hit=true","hit=false"),run,p))
    assert not baseline(parse(pre.replace("321 322","322 322"),run,p))
    scoped=line("RAFT_UI_BINDING_ANDROID_SCOPE run="+run+" group_preserved=true exact_delta=true user_associated=true unpaired_excluded=true other_actions_unchanged=true live_edit=true isolated_large_map=true unrelated_callbacks=true")
    verified=line("RAFT_UI_BINDING_ANDROID_PROOF run="+run+" paired=true point=10 click=10 group_preserved=true exact_delta=true actual_button=true unpaired_excluded=true")
    assert scope_proof(scoped,run,p)["scope_admitted"] and not scope_proof(scoped,run,p)["proof_admitted"]
    assert scope_proof(scoped+verified,run,p)["proof_admitted"]
    assert not scope_proof(verified+scoped,run,p)["proof_admitted"]
    assert not scope_proof(scoped+verified+verified,run,p)["proof_admitted"]
    assert not scope_proof(scoped+verified.replace("point=10","point=0"),run,p)["proof_admitted"]
    print("RAFT_UI_BINDING_ANDROID_SELF_TEST cases=16")
def trial(run,case,root,d):
    adb("shell","am","force-stop",PKG)
    if adb("shell","pm","clear",PKG).strip()!="Success" or pid() is not None:raise RuntimeError("clean_start_failed")
    adb("logcat","-c")
    launch=subprocess.run([sys.executable,"-B",str(HERE.parent.parent/"receiver-compiler-fixture/guest_launch_receipt.py"),"launch"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=70)
    q=json.loads((root/"guest-launch.json").read_text())
    publish(q,root/(case+"-launch.json"),"RAFT_TRAFFIC_ANDROID_LAUNCH")
    if launch.returncode or not q["launch_admitted"] or q["launch_attempts"]!=1:raise RuntimeError("launch_failed")
    end=time.monotonic()+150;live=None;point=None;b=None;preq=None
    while time.monotonic()<end:
        p=pid()
        if not p or not focus():time.sleep(1);continue
        if live is None:live=p
        if p!=live:raise RuntimeError("pid_changed")
        logs=adb("logcat","-d","-v","threadtime",timeout=15)
        q=parse(logs,run,p)
        scope=scope_proof(logs,run,p)
        preq=q
        if q["malformed_count"]:break
        if not baseline(q) or not scope["scope_admitted"] or scope["proof_admitted"]:time.sleep(1);continue
        png=d/(case+".png");png.write_bytes(adb("exec-out","screencap","-p",timeout=15,binary=True))
        if png_size(png)!=tuple(q["size"]) or pid()!=live or not focus():time.sleep(1);continue
        w,h=q["size"];point=(w//2,h//2);b=q["samples"][-1];break
    publish(dict(run_id=run,trial=case,ready=bool(point),malformed_count=preq["malformed_count"] if preq else None,fixture_only=True),root/(case+"-ready.json"),"RAFT_TRAFFIC_ANDROID_PRE")
    if point is None:return dict(case_pass=False,trial=case,first_unmet_gate="READY"),live
    pre=adb("shell","dumpsys","input")
    if pid()!=live or not focus():raise RuntimeError("pre_input_focus")
    t0=time.monotonic()
    raw=adb("shell","am","instrument","-w","-e","run",run,"-e","trial",case,"-e","x",str(point[0]),"-e","y",str(point[1]),HELPER+"/.SourceInstrumentation",timeout=40)
    transport=transport_receipt(raw);post=adb("shell","dumpsys","input")
    osq=os_match(pre,post,point,"TOUCHSCREEN" if case=="touch" else "MOUSE",int((time.monotonic()-t0)*1000))
    time.sleep(6)
    logs=adb("logcat","-d","-v","threadtime",timeout=15)
    q=parse(logs,run,live)
    final=classify(q,b,case);stable=pid()==live and focus()
    final["binding_scope"]=scope_proof(logs,run,live)
    final.update(osq);final.update(run_id=run,trial=case,clean_start=True,dispatch_attempts=1,pid_stable=stable,instrumentation_receipt=transport,synthetic_source=True)
    final["case_pass"]=bool(stable and transport["verified"] and osq["android_recent_source_exact"] and all(final[k] for k in ("observation_admitted","same_device_positive","other_source_click_absent","ui_effect_observed")))
    final["case_pass"]=bool(final["case_pass"] and final["binding_scope"]["scope_admitted"] and (case!="touch" or final["binding_scope"]["proof_admitted"]))
    publish(final,root/(case+"-traffic.json"),"RAFT_TRAFFIC_ANDROID_TRIAL")
    return final,live
def main():
    run=os.environ["WM01_LAYOUT_RUN_ID"]
    if not RUN.fullmatch(run) or os.environ["GITHUB_REPOSITORY"]!="alwansan/raf" or os.environ["GITHUB_REF"]!="refs/heads/experiment/raft-in-game-proof":raise RuntimeError("scope")
    root=Path(os.environ["RUNNER_TEMP"])/"touch-safe";d=Path("proof-native-private/touch-guest")
    apk=Path("proof-native-private/builds/TouchFixture.apk");helper=d/"helper.apk"
    h=installed(PKG,apk,d/"installed.apk");hh=installed(HELPER,helper,d/"helper-installed.apk")
    assert h==json.loads((root/"build.json").read_text())["apk_sha256"]
    t,p=trial(run,"touch",root,d);m,q=trial(run,"mouse",root,d)
    same=installed(PKG,apk,d/"installed.apk")==h and installed(HELPER,helper,d/"helper-installed.apk")==hh
    out=dict(run_id=run,apk_sha256=h,helper_sha256=hh,same_installed_bytes=same,distinct_processes=bool(p and q and p!=q),
        touch_case_pass=t["case_pass"],mouse_case_pass=m["case_pass"],comparison_pass=bool(same and p and q and p!=q and t["case_pass"] and m["case_pass"]),
        fixture_only=True,original_game=False,physical_device_tested=False,white_mesh_repair_verified=False)
    publish(out,root/"traffic-comparison.json","RAFT_TRAFFIC_ANDROID_COMPARISON")
    mouse_observed=bool(m.get("observation_admitted") and m.get("pid_stable") and m.get("android_recent_source_exact") and m.get("instrumentation_receipt",{}).get("verified") and m.get("binding_scope",{}).get("scope_admitted"))
    out.update(touch_repair_fixture_pass=bool(same and p and q and p!=q and t["case_pass"] and mouse_observed),
        mouse_transport_observed=mouse_observed,mouse_actions_required=False)
    publish(out,root/"binding-comparison.json","RAFT_UI_BINDING_ANDROID_COMPARISON")
    if not out["touch_repair_fixture_pass"]:raise RuntimeError("scoped_touch_not_admitted")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:
        try:main()
        except Exception as e:
            code=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r"[a-z_]+",str(e)) else type(e).__name__
            print("RAFT_TRAFFIC_ANDROID_FAILURE kind="+code)
            raise SystemExit(1) from None
