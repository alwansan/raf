"""Disposable standard Android instrumentation, never installed in the game."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import old_obb_audit as audit
import old_release_startup as startup

PACKAGE="org.raft.qa.mouse"
COMPONENT=PACKAGE+"/.MouseProbe"
fixture_verified=False
game_request_sent=False


def classify(rc,output,mode):
    marker="QA_MOUSE_FIXTURE" if mode=="fixture" else "QA_MOUSE_GAME_INJECTION"
    values=re.findall(r"^INSTRUMENTATION_RESULT: "+marker+r"=(.*)$",output,re.M)
    codes=re.findall(r"^INSTRUMENTATION_CODE: (-?\d+)$",output,re.M)
    failures=re.findall(r"^INSTRUMENTATION_RESULT: QA_MOUSE_FAILURE=([A-Za-z_]+:[A-Za-z]+)$",output,re.M)
    receiver=re.findall(r"^INSTRUMENTATION_RESULT: QA_MOUSE_RECEIVER=down=(\d+) up=(\d+) invalid=(\d+) duration_ms=(\d+)$",output,re.M)
    proof=None
    if len(receiver)==1:
        d,u,b,t=map(int,receiver[0])
        proof=dict(down=d,up=u,invalid=b,duration_ms=t)
    passed=(rc==0 and values==["pass"] and codes==["-1"] and not failures
            and (mode!="fixture" or (proof and d==1 and u==1 and b==0 and t>=2300)))
    return dict(passed=bool(passed),command_rc=rc,receiver=proof,failure=failures[:2])


def self_test():
    base="INSTRUMENTATION_RESULT: QA_MOUSE_FIXTURE=pass\nINSTRUMENTATION_RESULT: QA_MOUSE_RECEIVER=down=1 up=1 invalid=0 duration_ms=2400\nINSTRUMENTATION_CODE: -1\n"
    game="INSTRUMENTATION_RESULT: QA_MOUSE_GAME_INJECTION=pass\nINSTRUMENTATION_CODE: -1\n"
    cases=[(0,base,"fixture",True),(0,game,"game",True),
           (1,base,"fixture",False),(0,base.replace("invalid=0","invalid=1"),"fixture",False),
           (0,base.replace("duration_ms=2400","duration_ms=10"),"fixture",False),
           (0,base.replace("up=1","up=0"),"fixture",False),
           (0,base.replace("INSTRUMENTATION_CODE: -1","INSTRUMENTATION_CODE: 0"),"fixture",False),
           (0,game,"fixture",False),(0,base+base,"fixture",False)]
    for rc,out,mode,expected in cases:
        audit.require(classify(rc,out,mode)["passed"]==expected,"Mouse receiver control")
    print("MOUSE_INSTRUMENTATION_CONTROLS_PASS count="+str(len(cases)),flush=True)


def invoke(mode,*args):
    rc,raw=startup.command("shell","am","instrument","-w","-r","-e","mode",mode,*args,COMPONENT,timeout=90)
    result=classify(rc,raw,mode)
    print("MOUSE_INSTRUMENTATION_"+mode.upper()+" "+json.dumps(result,sort_keys=True),flush=True)
    audit.require(result["passed"],"Mouse instrumentation "+mode+" not verified")


def prepare():
    global fixture_verified
    with tempfile.TemporaryDirectory(prefix="raft-mouse-fixture-") as temp:
        subprocess.run(["bash","qa/build_mouse_fixture.sh",temp],check=True,timeout=180)
        rc,out=startup.command("install",str(Path(temp)/"fixture.apk"),timeout=90)
        audit.require(rc==0 and out.strip()=="Success","Mouse test APK installation failed")
    invoke("fixture")
    fixture_verified=True


def game_click(point):
    global game_request_sent
    audit.require(fixture_verified and not game_request_sent,"Mouse receiver not verified or duplicate request")
    game_request_sent=True
    invoke("game","-e","x",str(point[0]),"-e","y",str(point[1]))


def cleanup():
    rc,_=startup.command("uninstall",PACKAGE,timeout=30)
    print("MOUSE_FIXTURE_UNINSTALL rc="+str(rc),flush=True)
