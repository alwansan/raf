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



def installation_result(rc, stdout, stderr):
    # adb may prefix an exact Success line with a transport-mode banner.
    # Never accept substring matches, nonzero exit, or an installer failure.
    lines=[line.strip() for line in stdout.splitlines() if line.strip()]
    errors=re.findall(r"\b(?:INSTALL_FAILED_[A-Z0-9_]+|INSTALL_PARSE_FAILED_[A-Z0-9_]+)\b",
                      stdout+"\n"+stderr)
    failed=bool(re.search(r"(?im)^\s*(?:failure\b|error:|adb:\s+(?:failed|error))",
                          stdout+"\n"+stderr))
    return dict(passed=rc==0 and lines.count("Success")==1 and not errors and not failed,
                command_rc=rc,exact_success_lines=lines.count("Success"),
                streamed_install_banner="Performing Streamed Install" in lines,
                failure_codes=sorted(set(errors))[:8],failure_marker=failed)


def installed_identity(path_rc,path_output,instrument_rc,instrument_output):
    paths=[line.strip() for line in path_output.splitlines() if line.strip()]
    instruments=[line.strip() for line in instrument_output.splitlines() if line.strip()]
    # Package-specific pm queries: require a single base APK and exactly the
    # instrumentation component registered for its own synthetic package.
    path_ok=(path_rc==0 and len(paths)==1 and
             bool(re.fullmatch(r"package:/data/app/[^\r\n]+/base\.apk",paths[0])))
    expected="instrumentation:"+PACKAGE+"/"
    matches=[line for line in instruments if line.startswith(expected)]
    component_ok=(instrument_rc==0 and len(matches)==1 and matches[0] in (
        "instrumentation:"+PACKAGE+"/.MouseProbe (target="+PACKAGE+")",
        "instrumentation:"+PACKAGE+"/"+PACKAGE+".MouseProbe (target="+PACKAGE+")"))
    return dict(base_apk_verified=path_ok,instrumentation_self_target_verified=component_ok,
                passed=path_ok and component_ok)


def installation_self_test():
    tests=[
        (0,"Success\n","",True),
        (0,"Performing Streamed Install\r\nSuccess\r\n","",True),
        (0,"Performing Incremental Install\nSuccess\n","",True),
        (1,"Success\n","",False),
        (0,"Not Success\n","",False),
        (0,"Success\nFailure [INSTALL_FAILED_INVALID_APK]\n","",False),
        (0,"Success\n","adb: failed to install fixture.apk",False),
        (0,"Success\nSuccess\n","",False),
        (0,"Performing Streamed Install\n","",False),
    ]
    for rc,out,err,expected in tests:
        audit.require(installation_result(rc,out,err)["passed"]==expected,"Mouse installation output control")
    base="package:/data/app/~~fixture/org.raft.qa.mouse-test/base.apk\n"
    registered="instrumentation:"+PACKAGE+"/"+PACKAGE+".MouseProbe (target="+PACKAGE+")\n"
    for path_rc,paths,instrument_rc,instruments,expected in [
        (0,base,0,registered,True),
        (0,base,0,registered.replace(PACKAGE+".MouseProbe",".MouseProbe"),True),
        (1,base,0,registered,False),
        (0,base+base,0,registered,False),
        (0,base,0,registered.replace("target="+PACKAGE,"target=com.other.app"),False),
        (0,base,0,registered.replace(".MouseProbe",".Different"),False),
        (0,base,1,registered,False),
    ]:
        audit.require(installed_identity(path_rc,paths,instrument_rc,instruments)["passed"]==expected,
                      "Mouse installation identity control")
    print("MOUSE_INSTALLATION_CONTROLS_PASS count="+str(len(tests)+7),flush=True)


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
    installation_self_test()


def invoke(mode,*args):
    rc,raw=startup.command("shell","am","instrument","-w","-r","-e","mode",mode,*args,COMPONENT,timeout=90)
    result=classify(rc,raw,mode)
    print("MOUSE_INSTRUMENTATION_"+mode.upper()+" "+json.dumps(result,sort_keys=True),flush=True)
    audit.require(result["passed"],"Mouse instrumentation "+mode+" not verified")


def prepare():
    global fixture_verified
    with tempfile.TemporaryDirectory(prefix="raft-mouse-fixture-") as temp:
        subprocess.run(["bash","qa/build_mouse_fixture.sh",temp],check=True,timeout=180)
        # Capture both output streams but publish only bounded status facts.
        # The fixture is built from local authored source and is disposable.
        try:
            proc=subprocess.run(["adb","install",str(Path(temp)/"fixture.apk")],
                                capture_output=True,text=True,errors="replace",timeout=90)
            install=installation_result(proc.returncode,proc.stdout,proc.stderr)
        except subprocess.TimeoutExpired:
            install=dict(passed=False,command_rc=-1,timeout=True)
        print("MOUSE_FIXTURE_INSTALL_RESULT "+json.dumps(install,sort_keys=True),flush=True)
        audit.require(install["passed"],"Mouse test APK installation failed")
        path_rc,path_out=startup.command("shell","pm","path",PACKAGE)
        instrument_rc,instrument_out=startup.command("shell","pm","list","instrumentation",PACKAGE)
        identity=installed_identity(path_rc,path_out,instrument_rc,instrument_out)
        print("MOUSE_FIXTURE_INSTALL_IDENTITY "+json.dumps(identity,sort_keys=True),flush=True)
        audit.require(identity["passed"],"Mouse fixture installed identity not verified")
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
